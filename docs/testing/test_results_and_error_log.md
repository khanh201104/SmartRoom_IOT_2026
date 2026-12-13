# Kết quả Kiểm thử & Nhật ký Lỗi (Error Log — Chương 3 & Chương 5)

> **Nhánh kiểm thử:** `feat/tv3-backend-qa` | **Môi trường:** Docker ThingsBoard CE `4.2` (`thingsboard/tb-postgres:latest`), MQTTS TLS `8883` (`TLSv1.3`, `TLS_AES_256_GCM_SHA384`), Python `3.14` + `paho-mqtt` + `requests`.

---

## 1. Tổng hợp Kiểm thử Hạ tầng, TLS & REST API (Milestone 1 – Milestone 3)

| Mã kiểm thử | Hạng mục kiểm tra | Tiêu chuẩn | Kết quả đo thực tế | Đánh giá | Minh chứng |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **M1-INFRA** | Khởi chạy `docker compose up -d` | `NFR-07` ≤ 180s | `Up (healthy)` sau **46,85s**; `TTL = 2592000s` (30 ngày) | ✅ PASS | [m1_01_docker_compose_up.png](../security/evidences/m1_01_docker_compose_up.png) |
| **M1-PWD** | Đổi mật khẩu `sysadmin`, `tenant`, `customer` | Checklist #1 | 3/3 mật khẩu cũ → `HTTP 401`; mật khẩu mới → `HTTP 200` | ✅ PASS | [m1_02_change_default_pw.png](../security/evidences/m1_02_change_default_pw.png) |
| **M2-TLS** | MQTTS `8883` + Negative CA + Rule Engine | Checklist #3, #7 | **5/5 PASS**: `tshark` 1883 lộ JSON, 8883 **0 frame** lộ `'temp'`; CA giả bị từ chối; Alarm `Overheat` (`MAJOR`) & `Intrusion` (`CRITICAL`) tự tạo & Clear | ✅ PASS | [m2_02_wireshark_after_tls.png](../security/evidences/m2_02_wireshark_after_tls.png), [m2_03_rule_chain_alarms.png](../security/evidences/m2_03_rule_chain_alarms.png) |
| **API-01..03** | Đăng nhập JWT (`Tenant`, `Room1`, `Other`) | `HTTP 200` | `110,7 ms` / `137,3 ms` / `115,9 ms` | ✅ PASS | [m3_01_api_security_401_403.png](../security/evidences/m3_01_api_security_401_403.png) |
| **API-04** | `GET` Telemetry 24h (`limit=100`) | `NFR-03` ≤ 1500 ms | `HTTP 200` trong **353,3 ms** | ✅ PASS | [m3_01_api_security_401_403.png](../security/evidences/m3_01_api_security_401_403.png) |
| **API-05** | `POST` Two-Way RPC `setLight` qua MQTTS | `NFR-01` ≤ 2000 ms | `HTTP 200` trong **106,8 ms** | ✅ PASS | [m3_01_api_security_401_403.png](../security/evidences/m3_01_api_security_401_403.png) |
| **API-06** | `GET` Device Alarms (`SmartRoom_Room1`) | `HTTP 200` | `HTTP 200` trong **45,7 ms** | ✅ PASS | [m3_01_api_security_401_403.png](../security/evidences/m3_01_api_security_401_403.png) |
| **API-07** | Bảo mật: `GET` Telemetry không kèm JWT | `HTTP 401` | `HTTP 401` trong **12,2 ms** | ✅ PASS | [m3_01_api_security_401_403.png](../security/evidences/m3_01_api_security_401_403.png) |
| **API-08..09** | Bảo mật: `Other Customer` đọc & RPC sang `Room1` | `HTTP 403` | `HTTP 403` (`17,6 ms` & `41,6 ms`) | ✅ PASS | [m3_01_api_security_401_403.png](../security/evidences/m3_01_api_security_401_403.png) |

---

## 2. Kết quả 4 Kịch bản Kiểm thử Bất lợi Bắt buộc (Chương 3 & Chương 5)

> *Ghi chú phạm vi:* Kết quả bên dưới được đo trực tiếp trên Backend ThingsBoard + kênh MQTTS `8883` bằng bộ script mô phỏng tự động của TV 3. Phần phản hồi nút bấm vật lý và màn hình LCD 16x2 trong KB-1/KB-2 sẽ được xác nhận bổ sung trên mạch thật khi ghép code với TV 1 & TV 2.

| Kịch bản | Mô tả phép thử (Script) | Kết quả kỳ vọng | Trạng thái | Kết quả đo thực tế & Minh chứng |
| :--- | :--- | :--- | :---: | :--- |
| **KB-1: Mất mạng & gửi bù** | Giả lập mất mạng, ghi đệm 5 bản tin kèm mốc `ts` UTC quá khứ (cách 3s) rồi nối lại MQTTS `8883` xả hàng đợi ([test_adverse_offline_recovery.py](../../backend/tests/test_adverse_offline_recovery.py)) | 0% mất dữ liệu, DB lưu đủ điểm đúng mốc `ts` gốc | ✅ PASS | Xả **5/5** bản tin → DB khớp đủ **5/5** đúng mốc `ts` UTC quá khứ (`26.1°C..26.5°C`). Ảnh: [m3_02_adverse_kb1_kb2.png](evidences/m3_02_adverse_kb1_kb2.png) |
| **KB-2: Restart Server** | Gửi dữ liệu `27.7°C`, chạy `docker compose restart`, nối lại bằng Exponential Backoff (`2→4→8→16→30s`), gửi `28.8°C` ([test_adverse_restart.py](../../backend/tests/test_adverse_restart.py)) | Thiết bị tự nối lại; dữ liệu trước restart trong PostgreSQL không mất | ✅ PASS | Backoff nối lại thành công sau **65,78 giây** (6 lần thử); cả dữ liệu trước (`27.7°C`) & sau restart (`28.8°C`) đều nguyên vẹn. Ảnh: [m3_02_adverse_kb1_kb2.png](evidences/m3_02_adverse_kb1_kb2.png) |
| **KB-3: Payload lỗi & rác** | Gửi 5 mẫu rác: JSON vỡ `{temp: 25...`, sai kiểu `"abc"/null`, `temp=999.9, hum=-50`, `motion=9`, `{}` ([test_adverse_malformed.py](../../backend/tests/test_adverse_malformed.py)) | Rule Chain lọc bỏ, server ổn định, DB không lưu `999.9°C` | ✅ PASS | **5/5** mẫu bị loại bỏ (broker ngắt JSON vỡ cú pháp, Rule Chain lọc phần còn lại); DB vẫn giữ nguyên `29.1°C` & `motion=0`. Ảnh: [m3_03_adverse_kb3_kb4.png](evidences/m3_03_adverse_kb3_kb4.png) |
| **KB-4: Tải đột biến** | 10 thiết bị phụ (`SmartRoom_Burst_01..10`) gửi song song 200 tin + thiết bị thật `SmartRoom_Node01` gửi xen kẽ 9 gói qua `8883` ([test_adverse_burst.py](../../backend/tests/test_adverse_burst.py)) | Đạt ≥ 200 tin/phút, server ổn định, thiết bị thật không rớt | ✅ PASS | Tổng **200/200** bản tin trong **27,12 giây** (**~442,5 tin/phút**); `SmartRoom_Node01` gửi **9/9** thành công (**0 lần rớt**); dọn sạch 10 thiết bị tạm. Ảnh: [m3_03_adverse_kb3_kb4.png](evidences/m3_03_adverse_kb3_kb4.png) |

---

## 3. Thống kê Độ tin cậy & Vận hành Thử (Chương 5)

### 3.1. Kết quả Phiên Xác minh Tự động 60 giây (Xác thực Công cụ & Đường truyền MQTTS 8883)
Đã thực thi [sim_device_stability.py](../../backend/tests/sim_device_stability.py) kết hợp truy vấn trực tiếp từ ThingsBoard REST API qua [reliability_summary.py](../../backend/tests/reliability_summary.py) (`2026-12-08 05:35:33 UTC`):

- **Phạm vi đo:** Phiên kiểm thử tự động **60 giây** (chu kỳ **5 giây/gói**, cửa sổ UTC `1796708075833 → 1796708130836`). *(Đây là phiên xác minh ngắn hạn công cụ & pipeline trước khi ghép phần cứng chạy 24–72h liên tục).*
- **Chỉ tiêu 1 — Tỷ lệ bản tin nhận đủ (`NFR-04 ≥ 98%`):** `12 / 12` bản tin = **100,00%** (✅ ĐẠT).
- **Chỉ tiêu 2 — Chuỗi uptime liên tục dài nhất không gián đoạn:** **60,00 giây** (`0,0167 giờ`), độ gián đoạn tối đa giữa 2 gói (`max_gap_s`) = **5,00 giây**.
- **Chỉ tiêu 3 — Số lần phải can thiệp thủ công:** **0 lần**.
- **Ảnh minh chứng:** [m4_01_reliability_summary.png](evidences/m4_01_reliability_summary.png).

### 3.2. Hướng dẫn Đo Đợt Chạy thử Liên tục 24–72 giờ (Sau khi ghép ESP32 thật)
Khi TV 1 & TV 2 nạp firmware lên ESP32 chạy thử 24–72h, TV 3 chạy duy nhất lệnh sau để tổng hợp số liệu thật từ PostgreSQL/ThingsBoard API:
```powershell
python backend/tests/reliability_summary.py --from-api --duration-hours 24 --expected-interval 5 --interventions 0
```

---

## 4. Nhật ký Lỗi & Bài học Kinh nghiệm (Error Log Thực tế)

| Thời điểm | Thành viên | Lỗi / Vấn đề thực tế gặp phải | Nguyên nhân gốc | Cách khắc phục & Bài học |
| :--- | :---: | :--- | :--- | :--- |
| **M1** | TV 3 | Container `smartroom_thingsboard` kẹt mãi ở trạng thái `(health: starting)` dù dịch vụ đã mở cổng | Image `thingsboard/tb-postgres:latest` không cài sẵn `curl` nên healthcheck `curl -f` thất bại | Đổi lệnh healthcheck trong `docker-compose.yml` sang `wget -q --spider http://localhost:9090/api/noauth/userPasswordPolicy \|\| exit 1` → Container `healthy` sau **46,85s** |
| **M1** | TV 3 | Script `setup_thingsboard.py` đọc phản hồi `HTTP 200` rỗng khi container vừa khởi động | Spring Boot mở port 9090 trước khi nạp xong endpoint `/api/noauth/userPasswordPolicy` | Bổ sung kiểm tra nội dung JSON chứa `"minimumLength"` trong `wait_for_thingsboard()` trước khi login |
| **M2** | TV 3 | ThingsBoard từ chối mở cổng MQTTS `8883` và Python SSL `3.14` báo lỗi `SSLCertVerificationError` với Root CA | (1) ThingsBoard mặc định `MQTT_SSL_PEM_KEY_PASSWORD="server_key_password"` và Netty yêu cầu khóa **PKCS#8**; (2) OpenSSL 3.x đòi Root CA phải có X.509 v3 `BasicConstraints=CA:TRUE` | Set `MQTT_SSL_PEM_KEY_PASSWORD=` (rỗng) trong `docker-compose.yml`; nâng cấp `gen_certs.ps1` thêm file `ca.ext` (`CA:TRUE`) và chuyển khóa sang PKCS#8 (`openssl pkcs8 -topk8 -nocrypt`) |
| **M2** | TV 3 | Rule Engine dùng ngôn ngữ `TBEL` báo lỗi biên dịch với biểu thức `instanceof Number` trên ThingsBoard 4.2 | Cú pháp kiểm tra kiểu dữ liệu động trong TBEL khác chuẩn JavaScript | Kiểm thử bằng endpoint `/api/ruleChain/testScript` và chuẩn hóa Filter Node sang `scriptLang: "JS"` (`typeof msg.temp !== 'number' \|\| isNaN(msg.temp)`) |
| **M2** | TV 3 | `tshark` trên Windows không bắt được loopback/container traffic do thiếu Npcap | Windows host không có driver bắt gói ảo Docker | Chạy container `alpine + tcpdump` gắn `--net=container:smartroom_thingsboard` xuất file `.pcap` chuẩn rồi phân tích bằng `C:\Program Files\Wireshark\tshark.exe -r` (không cần Npcap) |
| **M3** | TV 3 | Khi chạy KB-3 gửi JSON vỡ cú pháp `{temp: 25...`, kết nối MQTT bị ThingsBoard ngắt ngay ở gói đầu tiên | Broker đóng kết nối theo chuẩn MQTT khi nhận frame payload hỏng cú pháp, làm gián đoạn các gói sau nếu dùng chung 1 session | Cập nhật `test_adverse_malformed.py` mở session MQTTS riêng cho từng mẫu test để kiểm chứng trọn vẹn **5/5** payload độc lập mà không dừng giữa chừng |
