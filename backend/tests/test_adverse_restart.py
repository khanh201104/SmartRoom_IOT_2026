"""
Kich ban bat loi 2 (KB-2 - Chuong 3 & 5): Tat/bat lai Server Docker & Exponential Backoff.
- Gui 1 ban tin truoc khi restart (temp=27.7).
- Chay `docker compose restart`.
- Chay vong lap Exponential Backoff (2s -> 4s -> 8s -> max 30s) ket noi lai MQTTS 8883.
- Gui 1 ban tin sau khi server len (temp=28.8) & xac nhan DB van giu du lieu truoc khi restart.
"""

import argparse
import json
import os
import ssl
import subprocess
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
RUNTIME_ENV_PATH = os.path.join(REPO_ROOT, ".env.runtime")
CA_CERT_PATH = os.path.join(REPO_ROOT, "backend", "certs", "ca.crt")
DOCKER_EXE = r"C:\Program Files\Docker\Docker\resources\bin\docker.exe"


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


def mqtts_pub(host: str, port: int, token: str, payload: dict):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kb2_restart_sim")
    c.username_pw_set(token)
    c.tls_set(ca_certs=CA_CERT_PATH, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    c.connect(host, port, 30)
    c.loop_start()
    info = c.publish("v1/devices/me/telemetry", json.dumps(payload), qos=1)
    info.wait_for_publish(timeout=5)
    c.loop_stop()
    c.disconnect()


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

    # 1. Gui moc truoc restart
    ts_pre = int(time.time() * 1000)
    mqtts_pub(mq_host, mq_port, token, {"ts": ts_pre, "values": {"v": 1, "temp": 27.7, "hum": 61.0, "light_pct": 50, "motion": 0}})
    time.sleep(1.5)
    print(f"[KB-2] Da gui ban tin truoc restart (ts={ts_pre}, temp=27.7)")

    # 2. Restart Docker ThingsBoard
    dk = DOCKER_EXE if os.path.exists(DOCKER_EXE) else "docker"
    sub_env = os.environ.copy()
    sub_env["PATH"] = r"C:\Program Files\Docker\Docker\resources\bin;" + sub_env.get("PATH", "")
    print("[KB-2] Dang chay `docker compose restart`...")
    t_start = time.time()
    cp = subprocess.run([dk, "compose", "restart"], cwd=REPO_ROOT, env=sub_env, capture_output=True, text=True)
    if cp.returncode != 0:
        raise RuntimeError(f"docker compose restart failed: {cp.stderr}")

    # 3. Exponential Backoff reconnect loop (2s -> 4s -> 8s -> 16s -> max 30s)
    backoff = 2
    attempts = 0
    reconnected = False
    while (time.time() - t_start) < 180:
        attempts += 1
        try:
            ts_post = int(time.time() * 1000)
            mqtts_pub(mq_host, mq_port, token, {"ts": ts_post, "values": {"v": 1, "temp": 28.8, "hum": 61.5, "light_pct": 52, "motion": 0}})
            reconnected = True
            break
        except Exception:
            print(f"[KB-2] Thu ket noi lai lan #{attempts} chua san sang -> cho {backoff}s (Exponential Backoff)...")
            time.sleep(backoff)
            backoff = min(backoff * 2, 30)

    recovery_s = round(time.time() - t_start, 2)
    if not reconnected:
        raise RuntimeError("Khong ket noi lai duoc MQTTS 8883 sau khi restart Docker!")

    # Cho REST API san sang va xac nhan ca 2 moc du lieu deu con trong DB
    tok = None
    for _ in range(20):
        try:
            r_auth = requests.post(
                f"{base_url}/api/auth/login",
                json={"username": "tenant@thingsboard.org", "password": env["TB_TENANT_NEW_PASS"]},
                timeout=5,
            )
            if r_auth.status_code == 200 and r_auth.text.strip().startswith("{"):
                tok = r_auth.json().get("token")
                if tok:
                    break
        except Exception:
            pass
        time.sleep(2)

    if not tok:
        raise RuntimeError("REST API khong phan hoi sau restart!")

    time.sleep(1.5)
    r = requests.get(
        f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries",
        headers={"X-Authorization": f"Bearer {tok}"},
        params={"keys": "temp", "startTs": ts_pre - 1000, "endTs": int(time.time() * 1000) + 1000, "limit": 50, "useStrictDataTypes": "true"},
        timeout=10,
    )
    r.raise_for_status()
    rows = {int(pt["ts"]): float(pt["value"]) for pt in r.json().get("temp", [])}
    pre_intact = rows.get(ts_pre) == 27.7
    post_intact = rows.get(ts_post) == 28.8
    passed = reconnected and pre_intact and post_intact
    print(f"[KB-2] Phuc hoi sau {recovery_s}s ({attempts} lan thu) | Du lieu truoc={pre_intact} (27.7) | sau={post_intact} (28.8) | {'PASS' if passed else 'FAIL'}")

    summary = {
        "scenario": "KB-2",
        "recovery_seconds": recovery_s,
        "backoff_attempts": attempts,
        "pre_restart_intact": pre_intact,
        "post_restart_intact": post_intact,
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
