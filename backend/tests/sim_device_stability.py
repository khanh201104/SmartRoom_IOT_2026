"""
Gia lap thiet bi ESP32 gui telemetry lien tuc qua MQTTS TLS 8883 (xac minh CA)
de do 3 chi tieu do tin cay van hanh thu (Chuong 5: ty le nhan du >= 98%,
uptime lien tuc, so lan can thiep thu cong).

Mac dinh chay nhanh 60 giay (12 goi, chu ky 5s) cho kiem thu tu dong,
hoac truyen --hours 24 / --hours 72 de chay thu lien tuc dai ngay.
"""

import argparse
import json
import math
import os
import ssl
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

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
    ap = argparse.ArgumentParser(description="Simulate continuous MQTTS 8883 telemetry for reliability testing.")
    ap.add_argument("--duration-seconds", type=int, default=60, help="Thoi luong chay thu (giay), mac dinh 60s")
    ap.add_argument("--hours", type=float, default=None, help="Neu dat, ghi de duration-seconds (vi du: 24 hoac 72)")
    ap.add_argument("--interval", type=int, default=5, help="Chu ky gui telemetry (giay), mac dinh 5s")
    ap.add_argument("--summary-out", default="", help="Duong dan file JSON luu tom tat phien chay")
    args = ap.parse_args()

    if args.interval <= 0:
        raise SystemExit("ERROR: --interval phai > 0")

    duration_s = int(round(args.hours * 3600)) if args.hours is not None else args.duration_seconds
    if duration_s <= 0:
        raise SystemExit("ERROR: duration phai > 0")

    env = load_envs()
    mq_host = "localhost"
    mq_port = int(env.get("TB_MQTTS_PORT", "8883"))
    token = env["TB_ACCESS_TOKEN"]
    if not os.path.exists(CA_CERT_PATH):
        raise SystemExit(f"ERROR: Khong tim thay CA cert tai {CA_CERT_PATH}")

    total_packets = max(1, duration_s // args.interval)
    print(f"[STABILITY-SIM] Ket noi MQTTS {mq_host}:{mq_port} (TLS CA-verified), du kien gui {total_packets} goi (chu ky {args.interval}s)...")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smartroom_stability_sim")
    client.username_pw_set(token)
    client.tls_set(ca_certs=CA_CERT_PATH, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    client.connect(mq_host, mq_port, 60)
    client.loop_start()

    # Dong bo Client Attributes dung hop dong JSON v1 trong README.md
    init_attrs = {
        "v": 1,
        "fw_ver": "1.0.0-sim",
        "light_on": False,
        "fan_on": False,
        "away_mode": False,
        "auto_mode": True,
        "source": "sim_stability",
        "offline_buffered": 0,
    }
    attr_info = client.publish("v1/devices/me/attributes", json.dumps(init_attrs), qos=1)
    attr_info.wait_for_publish(timeout=5)

    sent_ok = 0
    send_failures = 0
    interventions = 0
    start_ts_ms = int(time.time() * 1000)
    t_start_mono = time.monotonic()

    try:
        for i in range(total_packets):
            target_mono = t_start_mono + i * args.interval
            sleep_for = target_mono - time.monotonic()
            if sleep_for > 0:
                time.sleep(sleep_for)

            ts_ms = int(time.time() * 1000)
            temp_val = round(27.8 + 0.3 * math.sin(i * 0.5), 2)
            hum_val = round(61.2 + 0.8 * math.cos(i * 0.4), 2)
            payload = {
                "ts": ts_ms,
                "values": {
                    "v": 1,
                    "temp": temp_val,
                    "hum": hum_val,
                    "light_pct": 48,
                    "motion": 0,
                },
            }
            try:
                info = client.publish("v1/devices/me/telemetry", json.dumps(payload), qos=1)
                info.wait_for_publish(timeout=5)
                sent_ok += 1
                print(f"  [{i + 1:03d}/{total_packets:03d}] ts={ts_ms} temp={temp_val}C hum={hum_val}% -> PUBLISHED")
            except Exception as exc:
                send_failures += 1
                print(f"  [{i + 1:03d}/{total_packets:03d}] FAILED: {exc}")

        end_ts_ms = int(time.time() * 1000)
        actual_duration_s = round(time.monotonic() - t_start_mono, 2)
        # Cho ThingsBoard Rule Engine luu ban tin cuoi vao PostgreSQL
        time.sleep(2.0)
    finally:
        client.loop_stop()
        client.disconnect()

    summary = {
        "start_ts_ms": start_ts_ms,
        "end_ts_ms": end_ts_ms,
        "interval_s": args.interval,
        "expected_packets": total_packets,
        "sent_ok": sent_ok,
        "send_failures": send_failures,
        "interventions": interventions,
        "actual_duration_s": actual_duration_s,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }

    print(
        f"[STABILITY-SIM] Hoan tat: sent_ok={sent_ok}/{total_packets}, "
        f"send_failures={send_failures}, actual_duration_s={actual_duration_s}s"
    )

    if args.summary_out:
        out_dir = os.path.dirname(args.summary_out)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.summary_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    if send_failures > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
