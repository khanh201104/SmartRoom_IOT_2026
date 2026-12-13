# Danh mục 12 Mục Kiểm tra Bảo mật Trước Bàn giao (Chương 4, Mục 4.5.5)

> **Phạm vi kiểm toán:** Hạ tầng Cloud Backend ThingsBoard CE, MQTTS TLS `8883`, Rule Engine, REST API JWT/RBAC và kiểm toán Git trên nhánh `feat/tv3-backend-qa` (cập nhật: `2026-12-08`).

- [x] **1. Đã đổi toàn bộ mật khẩu mặc định ThingsBoard (`sysadmin`, `tenant`, `customer`)** — Cả 3 tài khoản mặc định bị từ chối khi dùng mật khẩu cũ (`HTTP 401`) và đăng nhập thành công bằng mật khẩu mạnh trong `.env` cục bộ (`HTTP 200`). Minh chứng: [m1_02_change_default_pw.png](evidences/m1_02_change_default_pw.png).
- [x] **2. Mỗi thiết bị có `Access Token` riêng biệt** — Thiết bị `SmartRoom_Node01` dùng token riêng (hiển thị che một phần `8MqJ...wiKk`, lưu trong `.env.runtime` cục bộ); các thiết bị giả lập tải đột biến `SmartRoom_Burst_01..10` được cấp token riêng biệt và xóa sạch sau kiểm thử. Minh chứng: [m1_03_device_profile_customers.png](evidences/m1_03_device_profile_customers.png).
- [x] **3. Đã bật MQTTS cổng `8883` xác minh CA (`setCACert`, KHÔNG dùng `setInsecure()`)** — Root CA X.509 v3 (`BasicConstraints=CA:TRUE`) + Server Cert PKCS#8 (`server.crt: OK`), giao thức `TLSv1.3 (TLS_AES_256_GCM_SHA384)`. Kết nối từ chối tin cậy CA bị chặn (`SSLCertVerificationError`); bắt gói tin thực tế `tshark` chứng minh cổng `1883` lộ payload JSON còn cổng `8883` có **0 frame** lộ `'temp'`. Minh chứng: [m2_01_wireshark_before_tls.png](evidences/m2_01_wireshark_before_tls.png) & [m2_02_wireshark_after_tls.png](evidences/m2_02_wireshark_after_tls.png). *(TV 2 áp dụng `backend/certs/ca.crt` vào `firmware/include/ca_cert.h` khi nạp ESP32).*
- [x] **4. Không có mật khẩu Wi-Fi, Token, JWT, khóa riêng bị đẩy lên Git** — `.gitignore` và `.git/info/exclude` chặn tuyệt đối `.env`, `.env.runtime`, `*.key`, `*.crt`, `*.srl`, `secrets.h`, `test.md`. Rà soát `git log` & `git diff` sạch 100%, không dùng `setInsecure()`/`CERT_NONE`. Minh chứng: [m4_02_git_audit_and_pr.png](../testing/evidences/m4_02_git_audit_and_pr.png).
- [x] **5. API bắt buộc đăng nhập JWT & cô lập Customer (`401` & `403`)** — Bộ test 9 request ([SmartRoom_API.postman_collection.json](../../backend/tests/SmartRoom_API.postman_collection.json) & [test_api_security.py](../../backend/tests/test_api_security.py)) đạt **9/9 PASS**: gọi API không JWT → `HTTP 401`; `SmartRoom_Other` đọc telemetry hoặc gửi RPC sang `SmartRoom_Node01` của `SmartRoom_Room1` → `HTTP 403`. Minh chứng: [m3_01_api_security_401_403.png](evidences/m3_01_api_security_401_403.png).
- [x] **6. Đã đóng các cổng không dùng trong `docker-compose.yml`** — Container `smartroom_thingsboard` chỉ mở cổng `8080` (HTTP Web/REST), `8883` (MQTTS TLS) và `1883` (phục vụ so sánh Wireshark M2 & mạng LAN thử nghiệm); toàn bộ cổng CoAP (`5683–5688/udp`) và cổng DB PostgreSQL nội bộ không phơi ra ngoài host. *(Khuyến nghị vận hành thực tế: đóng cổng `1883` trong `docker-compose.yml`, chỉ giữ `8883` & `8080` qua reverse proxy HTTPS).*
- [x] **7. Đã lọc payload sai định dạng & ngoài ngưỡng vật lý ở Rule Chain (và hợp đồng Firmware)** — Rule Chain [smartroom_root_rule.json](../../backend/thingsboard/rule_chains/smartroom_root_rule.json) dùng JS validator chặn bản tin rỗng, sai kiểu dữ liệu hoặc ngoài khoảng `temp ∈ [-20, 100]`, `hum ∈ [0, 100]`, `light_pct ∈ [0, 100]`, `motion ∈ {0, 1}`. Kiểm thử **5/5** payload rác (KB-3) bị loại bỏ hoàn toàn. Minh chứng: [m2_03_rule_chain_alarms.png](evidences/m2_03_rule_chain_alarms.png) & [m3_03_adverse_kb3_kb4.png](../testing/evidences/m3_03_adverse_kb3_kb4.png).
- [x] **8. Đã lập bảng danh mục tài sản (thiết bị, `fw_ver`, cổng dịch vụ)** — Xem **Bảng 1** bên dưới.
- [x] **9. Có quy trình cập nhật phiên bản firmware (`fw_ver` báo cáo lên Dashboard)** — Thiết bị gửi Client Attribute `fw_ver` theo hợp đồng `README.md` (`v=1`) khi kết nối (`sim_device_stability.py` đã xác nhận đồng bộ `fw_ver: "1.0.0-sim"` qua MQTTS `8883`). Quy trình cập nhật: đổi `FW_VER` → build/nạp có kiểm tra SHA-256 → xác nhận `fw_ver` mới hiển thị trên Dashboard ThingsBoard & lưu giữ bản firmware ổn định trước đó để rollback. *(Hoàn tất kiểm tra bản nạp thật cùng TV 1 & TV 2 ở bước tích hợp phần cứng).*
- [x] **10. Đảm bảo an toàn điện vật lý** — Toàn bộ tải mô phỏng dùng nguồn **5V DC** (cổng USB 5V 2A, Relay cách ly quang 5V kích LED/tải 5V), tuyệt đối **không đấu nối lưới điện xoay chiều 220V AC** trong mô hình đồ án.
- [x] **11. Chính sách lưu giữ 30–90 ngày & tuân thủ Luật Bảo vệ dữ liệu cá nhân 2025** — `SQL_TTL_TS_TS_KEY_VALUE_TTL=2592000` (30 ngày) cấu hình cứng trong `docker-compose.yml`; xem chi tiết đối chiếu **Bảng 2** bên dưới.
- [ ] **12. Nhật ký sự cố, 4 kịch bản bất lợi & log chạy thử 24–72h** — Đã hoàn thành đầy đủ **4/4 kịch bản bất lợi (KB-1..KB-4)**, **Nhật ký lỗi thực tế (6 lỗi)** và **phiên xác minh tự động 60s (`12/12` gói = `100%`, `0` can thiệp)** trong [test_results_and_error_log.md](../testing/test_results_and_error_log.md). **Còn chờ:** gộp log đợt chạy thử liên tục **24–72h** sau khi tích hợp mạch ESP32 vật lý với TV 1 & TV 2 trước ngày nghiệm thu cuối kỳ.

---

## Bảng 1: Danh mục Tài sản & Cổng Dịch vụ (Mục #8)

| Mã tài sản | Thành phần | Vị trí / Chủ sở hữu | Giao thức & Cổng | Cơ chế Xác thực & Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| `SR-SRV-01` | ThingsBoard CE (`tb-postgres:latest`) | Docker Host LAN (`smartroom_thingsboard`) | `8080/tcp` (HTTP API/UI), `8883/tcp` (MQTTS), `1883/tcp` (tạm cho LAN/M2) | JWT RBAC (3 cấp: SysAdmin, Tenant, Customer); CoAP & Postgres đóng với host |
| `SR-PROF-01` | Device Profile `SmartRoom_Profile` | ThingsBoard Tenant | MQTTS `8883` + Rule Chain `Root` | `inactivityTimeout = 20000 ms`; Rule Chain `smartroom_root_rule.json` |
| `SR-DEV-01` | Nút `SmartRoom_Node01` (`ESP32 DevKit V1`) | Phòng ngủ / `SmartRoom_Room1` | MQTTS `8883` (`TLSv1.3`) | `Access Token` riêng + xác minh CA `ca.crt`; `fw_ver` qua Client Attribute |
| `SR-USR-01` | Tài khoản `room1@smartroom.local` | Customer `SmartRoom_Room1` | HTTP `8080` (REST / Web UI) | JWT Customer; chỉ xem & RPC tới `SmartRoom_Node01` |
| `SR-USR-02` | Tài khoản `other@smartroom.local` | Customer `SmartRoom_Other` | HTTP `8080` (REST) | Tài khoản cô lập kiểm thử RBAC (`HTTP 403` khi truy cập `Room1`) |
| `SR-CA-01` | Root CA & Server Cert (`ca.crt`, `server.crt`) | `backend/certs/` (local, gitignored) | TLS X.509 v3 / PKCS#8 | `ca.crt` phân phối nội bộ cho TV 2; khóa riêng `*.key` không đưa lên Git |

---

## Bảng 2: Đối chiếu OWASP IoT Top 10 & Pháp lý Bảo vệ Dữ liệu Việt Nam (Mục #11)

| Chuẩn / Quy định | Nguy cơ / Yêu cầu | Biện pháp triển khai thực tế tại SmartRoom Mini | Minh chứng / Vị trí |
| :--- | :--- | :--- | :--- |
| **OWASP I1** | Weak, Guessable, or Hardcoded Passwords | Đổi toàn bộ 3 tài khoản mặc định (`401` mật khẩu cũ); không hardcode mật khẩu/token trong Git | [m1_02_change_default_pw.png](evidences/m1_02_change_default_pw.png), `.gitignore` |
| **OWASP I2** | Insecure Network Services | Chỉ mở cổng cần thiết trên Docker; đóng CoAP & cổng nội bộ; khuyến nghị tắt `1883` khi triển khai thật | `docker-compose.yml` |
| **OWASP I3** | Insecure Ecosystem Interfaces | API bắt buộc JWT + cô lập Customer (`401/403`); JS Rule Chain lọc kiểu dữ liệu & ngưỡng vật lý | [m3_01_api_security_401_403.png](evidences/m3_01_api_security_401_403.png), [smartroom_root_rule.json](../../backend/thingsboard/rule_chains/smartroom_root_rule.json) |
| **OWASP I6** | Insufficient Privacy Protection | Thu thập tối giản (chỉ trạng thái `motion: 0/1`, không camera/audio); TTL tự xóa dữ liệu sau **30 ngày** | `SQL_TTL_TS_TS_KEY_VALUE_TTL=2592000` |
| **OWASP I7** | Insecure Data Transfer and Storage | Bắt buộc MQTTS `8883` TLSv1.3 AES-256-GCM có xác minh `ca.crt` (cấm `setInsecure()`) | [m2_02_wireshark_after_tls.png](evidences/m2_02_wireshark_after_tls.png) |
| **Luật Bảo vệ Dữ liệu Cá nhân 2025** | Dữ liệu sinh hoạt/hiện diện hộ gia đình (`motion` PIR) cần tối giản hóa, đồng thuận & giới hạn lưu giữ | Chủ nhà tự host trên LAN, chỉ lưu cờ nhị phân `motion`, tự động xóa theo TTL **30 ngày** (`2.592.000s`), cô lập truy cập theo Customer | `docker-compose.yml`, phân quyền `SmartRoom_Room1` |
| **Luật An ninh mạng 116/2025/QH15** | Bảo đảm an toàn hệ thống thông tin, xác thực & lưu log sự cố | Xác thực token thiết bị + JWT người dùng, mã hóa đường truyền TLS, ghi nhật ký kiểm thử & sự cố đầy đủ | [test_results_and_error_log.md](../testing/test_results_and_error_log.md) |
