"""
Kich ban bat loi 3 (KB-3 - Chuong 3 & 5): Gui payload JSON sai dinh dang / gia tri rac.
- Gui moc chuan (temp=29.1) qua MQTTS 8883.
- Ban 5 payload doc hai: JSON hong, sai kieu du lieu, temp=999.9, motion=9, {}.
  (Luu y: Broker ThingsBoard se tu dong ngat ket noi client gui JSON hong cu phap -> script tu ket noi lai de gui tiep cac mau sau).
- Kiem tra REST API: server van song (HTTP 200) & gia tri temp moi nhat van la 29.1 (da loc sach rac).
"""

import argparse
import json
import os
import ssl
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
RUNTIME_ENV_PATH = os.path.join(REPO_ROOT, ".env.runtime")
CA_CERT_PATH = os.path.join(REPO_ROOT, "backend", "certs", "ca.crt")

BAD_PAYLOADS = [
    "{temp: 25, invalid_json",
    '{"v": 1, "temp": "abc", "hum": null}',
    '{"v": 1, "temp": 999.9, "hum": -50}',
    '{"v": 1, "motion": 9}',
    "{}",
]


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


def mqtts_pub_once(host: str, port: int, token: str, payload_str: str) -> str:
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"kb3_{int(time.time()*1000)%100000}")
    c.username_pw_set(token)
    c.tls_set(ca_certs=CA_CERT_PATH, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    c.connect(host, port, 60)
    c.loop_start()
    try:
        info = c.publish("v1/devices/me/telemetry", payload_str, qos=1)
        info.wait_for_publish(timeout=3)
        return "published_then_rule_filtered"
    except Exception:
        return "broker_rejected_disconnected"
    finally:
        try:
            c.loop_stop()
            c.disconnect()
        except Exception:
            pass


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

    # 1. Gui moc hop le 29.1C (motion=0)
    mqtts_pub_once(mq_host, mq_port, token, json.dumps({"v": 1, "temp": 29.1, "hum": 62.0, "light_pct": 40, "motion": 0}))
    time.sleep(1.5)

    # 2. Ban 5 payload rac
    outcomes = []
    for idx, p in enumerate(BAD_PAYLOADS, 1):
        res = mqtts_pub_once(mq_host, mq_port, token, p)
        outcomes.append({"payload": p, "handling": res})
        print(f"[KB-3][{idx}/{len(BAD_PAYLOADS)}] {p} => {res}")
        time.sleep(0.3)

    time.sleep(2.0)

    # 3. Xac nhan server con song va temp trong DB khong bi ghi de boi rac
    tok = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": "tenant@thingsboard.org", "password": env["TB_TENANT_NEW_PASS"]},
        timeout=10,
    ).json()["token"]
    r = requests.get(
        f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries",
        headers={"X-Authorization": f"Bearer {tok}"},
        params={"keys": "temp,motion", "useStrictDataTypes": "true"},
        timeout=10,
    )
    latest = r.json()
    latest_temp = latest.get("temp", [{}])[0].get("value")
    latest_motion = latest.get("motion", [{}])[0].get("value")
    passed = (r.status_code == 200 and latest_temp == 29.1 and latest_motion == 0)
    print(f"[KB-3] DB temp={latest_temp} (ky vong 29.1), motion={latest_motion} (ky vong 0) | {'PASS' if passed else 'FAIL'}")

    summary = {
        "scenario": "KB-3",
        "bad_payloads_sent": len(BAD_PAYLOADS),
        "outcomes": outcomes,
        "db_latest_temp": latest_temp,
        "db_latest_motion": latest_motion,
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
