"""
Kich ban bat loi 1 (KB-1 - Chuong 3 & 5): Mat mang & Gui bu giu nguyen moc thoi gian UTC goc.
- Mo phong mat ket noi 15s, ghi 5 ban tin cach nhau 3s vao bo dem tam (LittleFS sim) kem ts qua khu.
- Ket noi lai qua MQTTS 8883 (xac minh CA), xa hang doi theo thu tu (200ms/goi).
- Kiem tra DB qua REST API xac nhan du 5/5 diem du lieu dung moc ts qua khu (0% mat du lieu).
"""

import argparse
import json
import os
import ssl
import tempfile
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
RUNTIME_ENV_PATH = os.path.join(REPO_ROOT, ".env.runtime")
CA_CERT_PATH = os.path.join(REPO_ROOT, "backend", "certs", "ca.crt")


def load_envs() -> dict:
    env = {}
    for p in (ENV_PATH, RUNTIME_ENV_PATH):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary-out", default="")
    args = ap.parse_args()

    env = load_envs()
    base_url = env.get("TB_BASE_URL", "http://localhost:8080").rstrip("/")
    mq_host = "localhost"
    mq_port = int(env.get("TB_MQTTS_PORT", "8883"))
    token = env["TB_ACCESS_TOKEN"]
    dev_id = env["TB_DEVICE_ID"]

    # 1. Mo phong mat mang va luu dem 5 ban tin voi moc thoi gian qua khu (cach nhau 3s)
    base_past_ms = int(time.time() * 1000) - 90000
    expected_points = []
    tmp_dir = tempfile.mkdtemp(prefix="sr_kb1_")
    queue_file = os.path.join(tmp_dir, "offline_queue.jsonl")

    with open(queue_file, "w", encoding="utf-8") as f:
        for i in range(5):
            ts_ms = base_past_ms + i * 3000
            temp_val = round(26.1 + i * 0.1, 1)
            msg = {
                "ts": ts_ms,
                "values": {"v": 1, "temp": temp_val, "hum": 60.0 + i, "light_pct": 45, "motion": 0},
            }
            f.write(json.dumps(msg) + "\n")
            expected_points.append((ts_ms, temp_val))
    print(f"[KB-1] Da luu dem 5 ban tin vao hang doi cuc bo ({queue_file}) khi mat mang.")

    # 2. Khi co mang tro lai: ket noi MQTTS 8883 & xa hang doi gui bu
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kb1_recovery_sim")
    c.username_pw_set(token)
    c.tls_set(ca_certs=CA_CERT_PATH, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    c.connect(mq_host, mq_port, 60)
    c.loop_start()

    drained = 0
    with open(queue_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            info = c.publish("v1/devices/me/telemetry", line, qos=1)
            info.wait_for_publish(timeout=5)
            drained += 1
            time.sleep(0.2)
    c.loop_stop()
    c.disconnect()
    os.remove(queue_file)
    os.rmdir(tmp_dir)
    time.sleep(2.0)

    # 3. Truy van REST API kiem tra ca 5 moc ts qua khu da duoc luu dung trong PostgreSQL
    tok = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": "tenant@thingsboard.org", "password": env["TB_TENANT_NEW_PASS"]},
        timeout=10,
    ).json()["token"]
    r = requests.get(
        f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries",
        headers={"X-Authorization": f"Bearer {tok}"},
        params={
            "keys": "temp",
            "startTs": base_past_ms - 1000,
            "endTs": base_past_ms + 20000,
            "limit": 100,
            "useStrictDataTypes": "true",
        },
        timeout=10,
    )
    r.raise_for_status()
    rows = {int(pt["ts"]): float(pt["value"]) for pt in r.json().get("temp", [])}

    matched = sum(1 for ts_ms, val in expected_points if rows.get(ts_ms) == val)
    passed = (drained == 5) and (matched == 5)
    print(f"[KB-1] Da xa hang doi: {drained}/5 | DB xac nhan dung moc ts qua khu: {matched}/5 | {'PASS' if passed else 'FAIL'}")

    summary = {
        "scenario": "KB-1",
        "buffered_sent": drained,
        "db_matched_past_ts": matched,
        "expected_total": len(expected_points),
        "passed": passed,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    if args.summary_out:
        os.makedirs(os.path.dirname(args.summary_out), exist_ok=True)
        with open(args.summary_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
