"""
Kich ban bat loi 4 (Chuong 3 & 5): Gia lap tai dot bien (Burst Load).
Gia lap 10 thiet bi gui dong thoi tong cong 200 ban tin/phut trong 2 phut.
Cai dat: pip install paho-mqtt
"""
import json
import os
import random
import ssl
import threading
import time
import paho.mqtt.client as mqtt

HOST = os.getenv("TB_HOST", "localhost")
PORT = int(os.getenv("TB_MQTTS_PORT", "8883"))
TOKEN = os.getenv("TB_ACCESS_TOKEN", "PASTE_TOKEN_HERE")
CA_CERT = os.getenv("TB_CA_CERT", "backend/certs/ca.crt")

NUM_WORKERS = 10
MSGS_PER_WORKER = 40   # 10 * 40 = 400 ban tin trong 2 phut (200 tin/phut)
INTERVAL_S = 3.0

sent_ok = 0
lock = threading.Lock()

def worker(wid: int):
    global sent_ok
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"burst_sim_{wid}")
    c.username_pw_set(TOKEN)
    if PORT == 8883 and os.path.exists(CA_CERT):
        c.tls_set(ca_certs=CA_CERT, cert_reqs=ssl.CERT_REQUIRED)
    c.connect(HOST, PORT, 60)
    c.loop_start()
    for _ in range(MSGS_PER_WORKER):
        payload = json.dumps({
            "v": 1,
            "temp": round(random.uniform(25.0, 33.0), 1),
            "hum": round(random.uniform(55.0, 75.0), 1),
            "light_pct": random.randint(20, 80),
            "motion": random.randint(0, 1)
        })
        info = c.publish("v1/devices/me/telemetry", payload, qos=1)
        info.wait_for_publish()
        with lock:
            sent_ok += 1
        time.sleep(INTERVAL_S)
    c.loop_stop()
    c.disconnect()

def main():
    t0 = time.time()
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(NUM_WORKERS)]
    for t in threads: t.start()
    for t in threads: t.join()
    dt = time.time() - t0
    print(f"HOAN TAT BURST TEST: {sent_ok}/{NUM_WORKERS * MSGS_PER_WORKER} ban tin trong {dt:.1f}s.")

if __name__ == "__main__":
    main()
