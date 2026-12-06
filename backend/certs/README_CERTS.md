# Hướng dẫn Tạo Chứng chỉ TLS cho MQTTS (Cổng 8883) — TV 3

1. Kiểm tra địa chỉ IP LAN của máy chạy Docker (`ipconfig`), ví dụ `192.168.1.100`.
2. Chạy script sinh CA & Server Certificate:
   ```powershell
   powershell -ExecutionPolicy Bypass -File backend/certs/gen_certs.ps1 -ServerIP 192.168.1.100
   ```
3. Mở các dòng biến môi trường `MQTT_SSL_*` trong `docker-compose.yml` rồi chạy lại `docker compose up -d`.
4. Gửi tệp `ca.crt` cho **TV 2** để dán vào `firmware/include/ca_cert.h`.
5. **Lưu ý bảo mật:** Mọi tệp `*.key`, `*.crt` đã được chặn trong `.gitignore` — tuyệt đối không đẩy khóa bí mật lên GitHub.
