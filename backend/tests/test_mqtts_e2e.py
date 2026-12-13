"""
Milestone 2 — Kiem thu E2E MQTTS TLS 8883 & Rule Chain loc loi / Alarm (TV 3)
Kiem tra:
1. Ket noi MQTTS cong 8883 XAC MINH CHUNG CHI CA (backend/certs/ca.crt, KHONG CERT_NONE).
2. Negative test: Ket noi TLS khong tin cay ca.crt bi tu choi (SSLCertVerificationError).
3. Gui telemetry hop le {"v":1,"temp":29.4,...} -> xac nhan DB luu dung.
4. Gui payload sai nguong vat ly {"v":1,"temp":999.9,"hum":-50} -> Rule Engine loc bo, DB giu 29.4.
5. Overheat Alarm: temp=39.5 -> MAJOR ACTIVE; ha temp=34.0 -> CLEARED.
6. Intrusion Alarm: away_mode=true + motion=1 -> CRITICAL ACTIVE; away_mode=false + motion=0 -> CLEARED.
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


def tb_headers(base_url: str, email: str, password: str) -> dict:
    r = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": email, "password": password},
        timeout=10,
    )
    r.raise_for_status()
    tok = r.json()["token"]
    return {"Content-Type": "application/json", "X-Authorization": f"Bearer {tok}"}


def mqtts_publish(host: str, port: int, token: str, ca_path: str, topic: str, payload: dict):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"m2_e2e_{int(time.time()*1000)%100000}")
    c.username_pw_set(token)
    c.tls_set(ca_certs=ca_path, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    c.connect(host, port, 60)
    c.loop_start()
    info = c.publish(topic, json.dumps(payload), qos=1)
    info.wait_for_publish(timeout=5)
    c.loop_stop()
    c.disconnect()


def get_latest_telemetry(base_url: str, hdrs: dict, dev_id: str, keys: str) -> dict:
    r = requests.get(
        f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries",
        headers=hdrs,
        params={"keys": keys, "useStrictDataTypes": "true"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()


def get_alarms(base_url: str, hdrs: dict, dev_id: str) -> list:
    r = requests.get(
        f"{base_url}/api/alarm/DEVICE/{dev_id}",
        headers=hdrs,
        params={"pageSize": 20, "page": 0, "sortProperty": "createdTime", "sortOrder": "DESC"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json().get("data", [])


def find_alarm_status(alarms: list, alarm_type: str) -> tuple[str | None, str | None]:
    for a in alarms:
        if a.get("type") == alarm_type:
            return a.get("status"), a.get("severity")
    return None, None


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
    hdrs = tb_headers(base_url, "tenant@thingsboard.org", env["TB_TENANT_NEW_PASS"])

    results = {}

    # 1. Negative CA Test: khong tin cay ca.crt -> bat buoc that bai TLS
    ca_rejected = False
    try:
        bad_c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="m2_bad_ca")
        bad_c.username_pw_set(token)
        bad_c.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        bad_c.connect(mq_host, mq_port, 10)
        bad_c.disconnect()
    except ssl.SSLCertVerificationError:
        ca_rejected = True
    except Exception as ex:
        if "CERTIFICATE_VERIFY_FAILED" in str(ex) or "ssl" in str(ex).lower():
            ca_rejected = True
    results["negative_ca_rejected"] = ca_rejected
    print(f"[M2][1] Negative CA test (tu choi cert khong tin cay): {'PASS' if ca_rejected else 'FAIL'}")

    # 2. Valid MQTTS Telemetry + reset away_mode=false
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/attributes",
                  {"v": 1, "fw_ver": "1.0.0", "light_on": False, "fan_on": False, "away_mode": False, "auto_mode": True, "source": "e2e_test"})
    ts_now = int(time.time() * 1000)
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/telemetry",
                  {"ts": ts_now, "values": {"v": 1, "temp": 29.4, "hum": 64.2, "light_pct": 35, "motion": 0}})
    time.sleep(2.0)

    latest = get_latest_telemetry(base_url, hdrs, dev_id, "temp,hum,light_pct,motion")
    saved_temp = latest.get("temp", [{}])[0].get("value")
    saved_hum = latest.get("hum", [{}])[0].get("value")
    valid_ok = (saved_temp == 29.4) and (saved_hum == 64.2)
    results["valid_telemetry_ok"] = valid_ok
    results["saved_temp"] = saved_temp
    results["saved_hum"] = saved_hum
    print(f"[M2][2] MQTTS Telemetry hop le (temp={saved_temp}, hum={saved_hum}): {'PASS' if valid_ok else 'FAIL'}")

    # 3. Filter Bad Telemetry (temp = 999.9 -> bi chan, DB van giu 29.4)
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/telemetry",
                  {"ts": ts_now + 1000, "values": {"v": 1, "temp": 999.9, "hum": -50.0, "light_pct": 35, "motion": 0}})
    time.sleep(2.0)
    after_bad = get_latest_telemetry(base_url, hdrs, dev_id, "temp,hum")
    after_bad_temp = after_bad.get("temp", [{}])[0].get("value")
    filter_ok = (after_bad_temp == 29.4)
    results["bad_payload_filtered"] = filter_ok
    results["after_bad_temp"] = after_bad_temp
    print(f"[M2][3] Rule Engine loc payload rac (temp=999.9 -> DB van la {after_bad_temp}): {'PASS' if filter_ok else 'FAIL'}")

    # 4. Overheat Alarm: temp=39.5 -> MAJOR ACTIVE, temp=34.0 -> CLEARED
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/telemetry",
                  {"ts": int(time.time() * 1000), "values": {"v": 1, "temp": 39.5, "hum": 50.0, "light_pct": 60, "motion": 0}})
    time.sleep(2.5)
    st_hot, sev_hot = find_alarm_status(get_alarms(base_url, hdrs, dev_id), "Overheat")

    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/telemetry",
                  {"ts": int(time.time() * 1000), "values": {"v": 1, "temp": 34.0, "hum": 58.0, "light_pct": 60, "motion": 0}})
    time.sleep(2.5)
    st_cool, _ = find_alarm_status(get_alarms(base_url, hdrs, dev_id), "Overheat")

    overheat_ok = (st_hot in ("ACTIVE_UNACK", "ACTIVE_ACK") and sev_hot == "MAJOR" and
                   st_cool in ("CLEARED_UNACK", "CLEARED_ACK"))
    results["overheat_alarm"] = {"active_status": st_hot, "severity": sev_hot, "cleared_status": st_cool, "passed": overheat_ok}
    print(f"[M2][4] Overheat Alarm (>38C={st_hot}/{sev_hot}, <=35C={st_cool}): {'PASS' if overheat_ok else 'FAIL'}")

    # 5. Intrusion Alarm: away_mode=true + motion=1 -> CRITICAL ACTIVE, away_mode=false -> CLEARED
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/attributes", {"away_mode": True})
    time.sleep(1.5)
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/telemetry",
                  {"ts": int(time.time() * 1000), "values": {"v": 1, "temp": 28.0, "hum": 60.0, "light_pct": 20, "motion": 1}})
    time.sleep(2.5)
    st_intr, sev_intr = find_alarm_status(get_alarms(base_url, hdrs, dev_id), "Intrusion")

    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/attributes", {"away_mode": False})
    time.sleep(1.5)
    mqtts_publish(mq_host, mq_port, token, CA_CERT_PATH, "v1/devices/me/telemetry",
                  {"ts": int(time.time() * 1000), "values": {"v": 1, "temp": 28.0, "hum": 60.0, "light_pct": 20, "motion": 0}})
    time.sleep(2.5)
    st_safe, _ = find_alarm_status(get_alarms(base_url, hdrs, dev_id), "Intrusion")

    intrusion_ok = (st_intr in ("ACTIVE_UNACK", "ACTIVE_ACK") and sev_intr == "CRITICAL" and
                    st_safe in ("CLEARED_UNACK", "CLEARED_ACK"))
    results["intrusion_alarm"] = {"active_status": st_intr, "severity": sev_intr, "cleared_status": st_safe, "passed": intrusion_ok}
    print(f"[M2][5] Intrusion Alarm (Away+PIR={st_intr}/{sev_intr}, Safe={st_safe}): {'PASS' if intrusion_ok else 'FAIL'}")

    all_pass = ca_rejected and valid_ok and filter_ok and overheat_ok and intrusion_ok
    results["all_passed"] = all_pass
    results["timestamp_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    if args.summary_out:
        os.makedirs(os.path.dirname(args.summary_out), exist_ok=True)
        with open(args.summary_out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

    if not all_pass:
        raise SystemExit(1)
    print("[M2] HOAN TAT TAT CA KIEM TRA E2E MILESTONE 2!")


if __name__ == "__main__":
    main()
