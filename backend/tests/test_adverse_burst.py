"""
Kich ban bat loi 4 (KB-4 - Chuong 3 & 5): Gia lap tai dot bien (Burst Load >= 200 ban tin/phut).
- Tao tam 10 thiet bi ao (SmartRoom_Burst_01..10) voi Access Token rieng de dung chuan ThingsBoard.
- 10 luong MQTTS 8883 dong thoi gui moi luong 20 ban tin (cach 1.2s) => 200 ban tin trong ~25s (~480 tin/phut).
- Song song giu ket noi thiet bi that SmartRoom_Node01 kiem tra 0 lan rot ket noi.
- Tu dong don dep xoa 10 thiet bi ao trong block finally.
"""

import argparse
import json
import os
import random
import ssl
import threading
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
RUNTIME_ENV_PATH = os.path.join(REPO_ROOT, ".env.runtime")
CA_CERT_PATH = os.path.join(REPO_ROOT, "backend", "certs", "ca.crt")

NUM_WORKERS = 10
MSGS_PER_WORKER = 20   # 10 * 20 = 200 ban tin trong ~24s (~500 ban tin/phut)
INTERVAL_S = 1.2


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
    real_token = env["TB_ACCESS_TOKEN"]

    tok = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": "tenant@thingsboard.org", "password": env["TB_TENANT_NEW_PASS"]},
        timeout=10,
    ).json()["token"]
    hdrs = {"Content-Type": "application/json", "X-Authorization": f"Bearer {tok}"}

    temp_devices = []
    sent_ok = 0
    failed = 0
    real_drops = 0
    real_sent = 0
    lock = threading.Lock()
    stop_monitor = threading.Event()

    try:
        # 1. Tao 10 thiet bi ao cho Burst Test
        for i in range(1, NUM_WORKERS + 1):
            r = requests.post(
                f"{base_url}/api/device",
                headers=hdrs,
                json={"name": f"SmartRoom_Burst_{i:02d}", "type": "SmartRoom_Profile"},
                timeout=10,
            )
            r.raise_for_status()
            did = r.json()["id"]["id"]
            dtok = requests.get(f"{base_url}/api/device/{did}/credentials", headers=hdrs, timeout=10).json()["credentialsId"]
            temp_devices.append((did, dtok))

        # 2. Giu ket noi thiet bi that SmartRoom_Node01 theo doi rot mang
        def on_real_disconnect(client, userdata, disconnect_flags, rc, properties=None):
            nonlocal real_drops
            if not stop_monitor.is_set() and rc != 0:
                real_drops += 1

        real_cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kb4_real_monitor")
        real_cli.username_pw_set(real_token)
        real_cli.tls_set(ca_certs=CA_CERT_PATH, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        real_cli.on_disconnect = on_real_disconnect
        real_cli.connect(mq_host, mq_port, 60)
        real_cli.loop_start()

        def monitor_loop():
            nonlocal real_sent
            while not stop_monitor.is_set():
                p = json.dumps({"v": 1, "temp": 29.0, "hum": 62.0, "light_pct": 40, "motion": 0})
                info = real_cli.publish("v1/devices/me/telemetry", p, qos=1)
                info.wait_for_publish(timeout=5)
                real_sent += 1
                time.sleep(3.0)

        def burst_worker(wid: int, dtok: str):
            nonlocal sent_ok, failed
            c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"kb4_worker_{wid}")
            c.username_pw_set(dtok)
            c.tls_set(ca_certs=CA_CERT_PATH, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
            c.connect(mq_host, mq_port, 60)
            c.loop_start()
            for _ in range(MSGS_PER_WORKER):
                payload = json.dumps({
                    "v": 1,
                    "temp": round(random.uniform(25.0, 33.0), 1),
                    "hum": round(random.uniform(55.0, 75.0), 1),
                    "light_pct": random.randint(20, 80),
                    "motion": random.randint(0, 1),
                })
                try:
                    info = c.publish("v1/devices/me/telemetry", payload, qos=1)
                    info.wait_for_publish(timeout=5)
                    with lock:
                        sent_ok += 1
                except Exception:
                    with lock:
                        failed += 1
                time.sleep(INTERVAL_S)
            c.loop_stop()
            c.disconnect()

        t0 = time.time()
        mon_t = threading.Thread(target=monitor_loop)
        mon_t.start()
        threads = [threading.Thread(target=burst_worker, args=(idx, dtok)) for idx, (_, dtok) in enumerate(temp_devices)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        stop_monitor.set()
        mon_t.join()
        real_cli.loop_stop()
        real_cli.disconnect()

        dt = round(time.time() - t0, 2)
        rate_per_min = round((sent_ok / dt) * 60.0, 1)
        api_ok = requests.get(f"{base_url}/api/noauth/userPasswordPolicy", timeout=5).status_code == 200
        passed = (sent_ok >= int(NUM_WORKERS * MSGS_PER_WORKER * 0.99)) and (rate_per_min >= 200.0) and (real_drops == 0) and api_ok
        print(f"[KB-4] Burst: {sent_ok}/{NUM_WORKERS*MSGS_PER_WORKER} tin trong {dt}s (~{rate_per_min} tin/phut) | Real drops={real_drops} | {'PASS' if passed else 'FAIL'}")
    finally:
        # Don dep 10 thiet bi ao sau khi test
        for did, _ in temp_devices:
            try:
                requests.delete(f"{base_url}/api/device/{did}", headers=hdrs, timeout=5)
            except Exception:
                pass

    summary = {
        "scenario": "KB-4",
        "workers": NUM_WORKERS,
        "sent_ok": sent_ok,
        "total_expected": NUM_WORKERS * MSGS_PER_WORKER,
        "duration_s": dt,
        "rate_per_min": rate_per_min,
        "real_device_sent": real_sent,
        "real_device_drops": real_drops,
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
