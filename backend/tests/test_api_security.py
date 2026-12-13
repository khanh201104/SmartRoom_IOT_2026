"""
Milestone 3 — Bo kiem thu tu dong REST API, JWT, RPC 2 chieu & Co lap Customer (TV 3)
Khop 100% voi 9 request trong backend/tests/SmartRoom_API.postman_collection.json.
"""

import argparse
import json
import os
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


def start_rpc_responder(host: str, port: int, token: str, ca_path: str):
    ready_ev = threading.Event()

    def on_connect(client, userdata, flags, rc, properties=None):
        client.subscribe("v1/devices/me/rpc/request/+", qos=1)
        ready_ev.set()

    def on_message(client, userdata, msg):
        topic = msg.topic
        req_id = topic.split("/")[-1]
        try:
            body = json.loads(msg.payload.decode("utf-8"))
        except Exception:
            body = {}
        param = bool(body.get("params", False))
        resp = {"ok": True, "method": body.get("method"), "light_on": param}
        client.publish(f"v1/devices/me/rpc/response/{req_id}", json.dumps(resp), qos=1)
        client.publish("v1/devices/me/attributes", json.dumps({"light_on": param, "source": "remote"}), qos=1)

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="m3_rpc_responder")
    c.username_pw_set(token)
    c.tls_set(ca_certs=ca_path, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(host, port, 60)
    c.loop_start()
    ready_ev.wait(timeout=5)
    time.sleep(0.4)
    return c


def login(base_url: str, email: str, password: str) -> tuple[int, str | None, float]:
    t0 = time.perf_counter()
    r = requests.post(f"{base_url}/api/auth/login", json={"username": email, "password": password}, timeout=10)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    tok = r.json().get("token") if r.status_code == 200 else None
    return r.status_code, tok, ms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary-out", default="")
    args = ap.parse_args()

    env = load_envs()
    base_url = env.get("TB_BASE_URL", "http://localhost:8080").rstrip("/")
    mq_host = "localhost"
    mq_port = int(env.get("TB_MQTTS_PORT", "8883"))
    dev_id = env["TB_DEVICE_ID"]
    token = env["TB_ACCESS_TOKEN"]

    checks = []
    rpc_client = start_rpc_responder(mq_host, mq_port, token, CA_CERT_PATH)
    try:
        # 1. Login Tenant Admin
        c1, tok_admin, ms1 = login(base_url, "tenant@thingsboard.org", env["TB_TENANT_NEW_PASS"])
        checks.append({"id": "API-01", "name": "Login Tenant Admin (JWT)", "http": c1, "expected": 200, "ms": ms1, "passed": c1 == 200 and bool(tok_admin)})

        # 2. Login Room1 Owner
        c2, tok_r1, ms2 = login(base_url, env["TB_ROOM1_EMAIL"], env["TB_ROOM1_PASS"])
        checks.append({"id": "API-02", "name": "Login Customer Room1 (Owner)", "http": c2, "expected": 200, "ms": ms2, "passed": c2 == 200 and bool(tok_r1)})

        # 3. Login Other Customer
        c3, tok_oth, ms3 = login(base_url, env["TB_OTHER_EMAIL"], env["TB_OTHER_PASS"])
        checks.append({"id": "API-03", "name": "Login Customer Other (Non-Owner)", "http": c3, "expected": 200, "ms": ms3, "passed": c3 == 200 and bool(tok_oth)})

        h_r1 = {"Content-Type": "application/json", "X-Authorization": f"Bearer {tok_r1}"}
        h_oth = {"Content-Type": "application/json", "X-Authorization": f"Bearer {tok_oth}"}

        # 4. Get 24h Telemetry (NFR-03 <= 1500ms)
        end_ts = int(time.time() * 1000)
        start_ts = end_ts - 24 * 3600 * 1000
        t0 = time.perf_counter()
        r4 = requests.get(
            f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries",
            headers=h_r1,
            params={"keys": "temp,hum,light_pct,motion", "startTs": start_ts, "endTs": end_ts, "limit": 100},
            timeout=10,
        )
        ms4 = round((time.perf_counter() - t0) * 1000, 1)
        checks.append({
            "id": "API-04",
            "name": "GET 24h Telemetry (limit=100, NFR-03<=1500ms)",
            "http": r4.status_code,
            "expected": 200,
            "ms": ms4,
            "passed": r4.status_code == 200 and ms4 <= 1500.0 and isinstance(r4.json(), dict),
        })

        # 5. Send Two-Way RPC (NFR-01 <= 2000ms)
        t0 = time.perf_counter()
        r5 = requests.post(
            f"{base_url}/api/rpc/twoway/{dev_id}",
            headers=h_r1,
            json={"method": "setLight", "params": True, "timeout": 5000},
            timeout=10,
        )
        ms5 = round((time.perf_counter() - t0) * 1000, 1)
        rpc_ok = (r5.status_code == 200 and r5.json().get("ok") is True and ms5 <= 2000.0)
        checks.append({
            "id": "API-05",
            "name": "POST Two-Way RPC setLight (NFR-01<=2000ms)",
            "http": r5.status_code,
            "expected": 200,
            "ms": ms5,
            "passed": rpc_ok,
        })

        # 6. Get Device Alarms (Room1)
        t0 = time.perf_counter()
        r6 = requests.get(f"{base_url}/api/alarm/DEVICE/{dev_id}", headers=h_r1, params={"pageSize": 20, "page": 0}, timeout=10)
        ms6 = round((time.perf_counter() - t0) * 1000, 1)
        checks.append({
            "id": "API-06",
            "name": "GET Device Alarms (Room1 Owner)",
            "http": r6.status_code,
            "expected": 200,
            "ms": ms6,
            "passed": r6.status_code == 200 and isinstance(r6.json().get("data"), list),
        })

        # 7. Anonymous GET Telemetry -> 401
        t0 = time.perf_counter()
        r7 = requests.get(f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries?keys=temp&limit=10", timeout=10)
        ms7 = round((time.perf_counter() - t0) * 1000, 1)
        checks.append({"id": "API-07", "name": "Security: GET Telemetry khong JWT", "http": r7.status_code, "expected": 401, "ms": ms7, "passed": r7.status_code == 401})

        # 8. Other Customer GET Telemetry -> 403
        t0 = time.perf_counter()
        r8 = requests.get(f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries?keys=temp&limit=10", headers=h_oth, timeout=10)
        ms8 = round((time.perf_counter() - t0) * 1000, 1)
        checks.append({"id": "API-08", "name": "Security: Other Customer GET Room1", "http": r8.status_code, "expected": 403, "ms": ms8, "passed": r8.status_code == 403})

        # 9. Other Customer POST RPC -> 403
        t0 = time.perf_counter()
        r9 = requests.post(f"{base_url}/api/rpc/twoway/{dev_id}", headers=h_oth, json={"method": "setLight", "params": False, "timeout": 3000}, timeout=10)
        ms9 = round((time.perf_counter() - t0) * 1000, 1)
        checks.append({"id": "API-09", "name": "Security: Other Customer RPC Room1", "http": r9.status_code, "expected": 403, "ms": ms9, "passed": r9.status_code == 403})
    finally:
        rpc_client.loop_stop()
        rpc_client.disconnect()

    for ch in checks:
        st = "PASS" if ch["passed"] else "FAIL"
        print(f"[{ch['id']}] {ch['name']:46s} | HTTP {ch['http']} (exp {ch['expected']}) | {ch['ms']:5.1f} ms | {st}")

    all_ok = all(ch["passed"] for ch in checks)
    summary = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "checks": checks,
        "all_passed": all_ok,
    }
    if args.summary_out:
        os.makedirs(os.path.dirname(args.summary_out), exist_ok=True)
        with open(args.summary_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    if not all_ok:
        raise SystemExit(1)
    print(f"[M3][API] HOAN TAT {len(checks)}/{len(checks)} KIEM THU API & BAO MAT!")


if __name__ == "__main__":
    main()
