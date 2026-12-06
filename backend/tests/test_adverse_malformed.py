"""
Kich ban bat loi 3 (Chuong 3 & 5): Gui payload JSON sai dinh dang / gia tri rac.
Muc tieu: Xac nhan Rule Engine loc bo an toan, khong lam sap ThingsBoard hay meo bieu do.
Cai dat: pip install paho-mqtt
"""
import os
import ssl
import time
import paho.mqtt.client as mqtt

HOST = os.getenv("TB_HOST", "localhost")
PORT = int(os.getenv("TB_MQTTS_PORT", "8883"))
TOKEN = os.getenv("TB_ACCESS_TOKEN", "PASTE_TOKEN_HERE")
CA_CERT = os.getenv("TB_CA_CERT", "backend/certs/ca.crt")

BAD_PAYLOADS = [
    "{temp: 25, invalid_json",               # Sai cu phap JSON
    '{"v": 1, "temp": "abc", "hum": null}',  # Sai kieu du lieu
    '{"v": 1, "temp": 999.9, "hum": -50}',   # Gia tri vo ly vuot nguong vat ly
    '{}',                                    # Payload rong
]

def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(TOKEN)
    if PORT == 8883 and os.path.exists(CA_CERT):
        client.tls_set(ca_certs=CA_CERT, cert_reqs=ssl.CERT_REQUIRED)
    client.connect(HOST, PORT, 60)
    client.loop_start()

    for idx, p in enumerate(BAD_PAYLOADS, 1):
        res = client.publish("v1/devices/me/telemetry", p, qos=1)
        res.wait_for_publish()
        print(f"[{idx}/{len(BAD_PAYLOADS)}] Da gui payload loi: {p}")
        time.sleep(1)

    client.loop_stop()
    client.disconnect()
    print("HOAN TAT! Kiem tra ThingsBoard UI: bieu do KHONG co diem 999.9 va server van hoat dong binh thuong.")

if __name__ == "__main__":
    main()
