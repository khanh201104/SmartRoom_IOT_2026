# Hướng dẫn Phối hợp & Bàn giao Kỹ thuật Nhóm — SmartRoom Mini (IT4735)

> **Mục đích:** Tài liệu hướng dẫn công khai trên nhánh `main` giúp **Dũng (TV 1)**, **Đạt (TV 2)** và **Phúc (TV 4)** nắm rõ phân công, ranh giới code chống xung đột, hợp đồng dữ liệu JSON/MQTT (`v=1`) và cách ghép nối với Backend ThingsBoard do **TV 3** đã dựng sẵn.  
> **Bảo mật:** Tài liệu này **KHÔNG** chứa mật khẩu, Access Token hay chứng chỉ PEM. Các thông tin nhạy cảm (`ca.crt`, `TB_ACCESS_TOKEN`, mật khẩu đăng nhập ThingsBoard LAN) được TV 3 gửi qua kênh riêng.

---

## 1. Bảng Phân công Thành viên & Nhánh Git Cá nhân

| Thành viên | Phụ trách chính | Thư mục / File độc quyền | Nhánh Git cá nhân | Trạng thái hiện tại |
| :--- | :--- | :--- | :--- | :--- |
| **Dũng (TV 1)** | Phần cứng ESP32, Cảm biến (`DHT22`, `PIR`, `LDR`), Chấp hành 5V DC, LCD 16x2, 4 luật tự động biên & Wokwi | `firmware/src/hw_edge/`, `firmware/wokwi/` | `feat/tv1-hw-edge` | Sẵn sàng kéo `dev` để code/ghép mạch |
| **Đạt (TV 2)** | Firmware Mạng Wi-Fi + Hotspot 4G dự phòng, NTP UTC, MQTTS TLS `8883`, JSON v1 & bộ đệm vòng `LittleFS` | `firmware/src/net_mqtt/` | `feat/tv2-mqtt-tls` | Sẵn sàng kéo `dev` & ghép MQTTS `8883` |
| **TV 3 (PM & QA)** | Docker ThingsBoard CE, MQTTS TLS `8883`, Rule Engine, Bộ test Postman/API (`401/403`), 4 kịch bản bất lợi & Hồ sơ | `backend/`, `docker-compose.yml`, `docs/` | `feat/tv3-backend-qa` | Đã xong M1–M4 & mở **PR #1** vào `dev` |
| **Phúc (TV 4)** | Web Dashboard ThingsBoard (`UTC+7`), Ảnh chụp UI, Video dự phòng 3 phút & Slide thuyết trình 10 phút | `web/`, `docs/slides/`, `docs/demo/` | `feat/tv4-frontend-ui` | Sẵn sàng kéo `dev` & thiết kế Dashboard |

---

## 2. Quy trình Git Chống Xung đột (Zero-Conflict Workflow)

1. **Cập nhật code mới nhất trước khi làm việc:** Sau khi TV 3 merge **PR #1 (`feat/tv3-backend-qa → dev`)**, mỗi thành viên chạy trên nhánh của mình:
   ```bash
   git checkout <ten-nhanh-cua-ban>
   git pull origin dev
   ```
2. **Tuân thủ tuyệt đối ranh giới thư mục:**
   - **Dũng** chỉ chỉnh sửa trong `firmware/src/hw_edge/` và `firmware/wokwi/`.
   - **Đạt** chỉ chỉnh sửa trong `firmware/src/net_mqtt/`.
   - **Phúc** chỉ chỉnh sửa trong `web/`, `docs/slides/`, `docs/demo/`.
   - **Không tự ý sửa file dùng chung/khóa cứng** (`firmware/include/config.h`, `firmware/include/state.h`, `firmware/src/main.cpp`) khi chưa thống nhất với cả nhóm và TV 3.
3. **Tuyệt đối KHÔNG commit các file bí mật lên GitHub:**
   - `firmware/include/secrets.h`, `firmware/include/ca_cert.h` *(chỉ giữ trên máy cá nhân, tạo từ file `.example`)*.
   - `.env`, `.env.runtime`, `backend/thingsboard/tb.env`, `backend/certs/*.key`, `backend/certs/*.crt`, `backend/certs/*.srl`.
   - Các ghi chú nội bộ local (`AUTH.md`, `test.md`).
4. **Quy ước Commit & PR:** Đặt message rõ `[TV1] ...`, `[TV2] ...`, `[TV4] ...`, không `git push --force` lên `main` hoặc `dev`, và tạo PR vào `dev` để TV 3 review trước khi ghép.

---

## 3. Hợp đồng JSON / MQTT (`v = 1`) Khớp với Backend Rule Chain

Backend ThingsBoard (`smartroom_root_rule.json` & `device_profile.json`) đã được kiểm thử hoạt động theo đúng hợp đồng sau — **không tự ý đổi tên key/topic**:

| Luồng dữ liệu | Topic / Endpoint | Payload chuẩn (`v = 1`) & Quy tắc Backend |
| :--- | :--- | :--- |
| **1. Telemetry** *(ESP32 gửi mỗi 5s)* | `v1/devices/me/telemetry` | `{"ts":1775372400000,"values":{"v":1,"temp":29.4,"hum":64.2,"light_pct":35,"motion":0}}`<br>*Rule Chain lọc chặt:* `temp ∈ [-20, 100]`, `hum ∈ [0, 100]`, `light_pct ∈ [0, 100]`, `motion ∈ {0, 1}`. Sai kiểu hoặc ngoài khoảng bị loại bỏ. |
| **2. Client Attributes** *(ESP32 báo trạng thái thật)* | `v1/devices/me/attributes` | `{"v":1,"fw_ver":"1.0.0","light_on":true,"fan_on":false,"away_mode":false,"auto_mode":true,"source":"remote","offline_buffered":0}`<br>*Lưu ý quan trọng:* Key **`away_mode`** (boolean) phải gửi chính xác — Rule Chain đọc `cs_away_mode` kết hợp `motion == 1` để sinh/xóa cảnh báo xâm nhập. |
| **3. Shared Attributes** *(Web chỉnh ngưỡng xuống ESP32)* | `v1/devices/me/attributes` | `{"temp_fan_on":32,"temp_fan_off":30,"temp_alarm":38,"light_th":40,"timeout_s":60}` |
| **4. Downlink RPC** *(Web điều khiển ESP32)* | `v1/devices/me/rpc/request/+`<br>Phản hồi: `v1/devices/me/rpc/response/$id` | Các method bắt buộc hỗ trợ: `setLight`, `setFan`, `setAwayMode`, `setAutoMode`, `silenceBuzzer`. |
| **5. Alarm & Online/Offline** *(Rule Chain & Profile)* | Tự động trên ThingsBoard | - **Quá nhiệt (`Overheat`):** `temp > 38°C` → sinh Alarm `MAJOR`; `temp <= 35°C` → tự `Clear`.<br>- **Xâm nhập (`Intrusion`):** `away_mode == true && motion == 1` → sinh Alarm `CRITICAL`; tắt `away_mode` hoặc `motion == 0` → tự `Clear`.<br>- **Online/Offline:** `inactivityTimeout = 20000 ms` (20 giây). |

---

## 4. Hướng dẫn Chi tiết cho Từng Thành viên

### 4.1. Dành cho Dũng (Thành viên 1 — Phần cứng & Tự động hóa Biên)
- Đọc và giữ nguyên bảng phân chân trong `firmware/include/config.h` (`DHT22=GPIO4`, `PIR=GPIO27`, `LDR=GPIO34/ADC1`, `LCD SDA/SCL=21/22`, `LIGHT=GPIO26`, `FAN=GPIO25`, `BUZZER=GPIO18`, `BTN_LIGHT=GPIO32`, `BTN_FAN=GPIO33`).
- Giao tiếp với code mạng của Đạt duy nhất qua struct trong `firmware/include/state.h` (`SensorData`, `DeviceState`, `Thresholds`).
- **An toàn điện vật lý:** Toàn bộ tải mô phỏng dùng nguồn **5V DC** (LED/Relay 5V), tuyệt đối không đấu nối điện lưới `220V AC`.
- Mỗi khi nút bấm cục bộ hoặc 4 luật tự động hóa (`hw_edge/auto_edge.cpp`) làm đổi trạng thái Đèn/Quạt/Away/Auto/Buzzer, nhớ bật cờ `g_ctx.device.state_dirty = true` và cập nhật `last_source` (`"local_button"` / `"auto"`) để Đạt đẩy Client Attributes lên Web ngay.
- Tham chiếu ngưỡng mặc định trong `state.h` khớp Rule Chain: `temp_alarm = 38.0f`, quạt Hysteresis `32.0f / 30.0f`, đèn tối `light_dark_th = 40`, timeout không người `60s`.

### 4.2. Dành cho Đạt (Thành viên 2 — Firmware Mạng, MQTTS/TLS & LittleFS)
- Nhận trực tiếp từ TV 3 qua tin nhắn riêng:
  1. Nội dung chứng chỉ gốc `ca.crt` để tạo `firmware/include/ca_cert.h` (dựa trên `ca_cert.h.example`).
  2. `TB_ACCESS_TOKEN` của thiết bị `SmartRoom_Node01` và IP LAN máy chạy ThingsBoard để tạo `firmware/include/secrets.h` (dựa trên `secrets.h.example`).
- **Yêu cầu bắt buộc về MQTTS TLS:**
  - Kết nối vào cổng **`8883`** qua `WiFiClientSecure` + `setCACert(ROOT_CA_CERT)`. **Tuyệt đối không dùng `setInsecure()`**.
  - Phải đồng bộ giờ **UTC qua NTP** (`pool.ntp.org`, `time.google.com`) **trước** khi thực hiện TLS handshake để xác minh hạn chứng chỉ và gắn mốc `"ts"` (ms UTC) cho mỗi bản tin.
  - Nếu trong quá trình ghép mạch đổi mạng Wi-Fi hoặc Hotspot sang IP LAN khác với IP đã ký trong `server.crt`, báo TV 3 chạy lại `backend/certs/gen_certs.ps1` và nhận `ca.crt` mới.
- **Chống mất mạng & phục hồi:** Cài đặt *Exponential Backoff* (`2s → 4s → 8s → 16s → max 30s`) khi reconnect MQTTS; khi mất mạng thì ghi bản tin kèm `ts` UTC vào `LittleFS` (`/offline_queue.jsonl`, tối đa 100 gói) và xả bù dần `200ms/gói` khi có mạng lại.

### 4.3. Dành cho Phúc (Thành viên 4 — Frontend Dashboard, Video & Slide)
- **2 cách truy cập ThingsBoard để làm Dashboard:**
  - *Cách 1 (khuyến nghị — kết nối trực tiếp LAN tới máy TV 3):* Dùng URL, tài khoản `tenant@thingsboard.org` (thiết kế Dashboard) và `room1@smartroom.local` (kiểm thử quyền Customer) nhận riêng từ TV 3.
  - *Cách 2 (chạy độc lập trên máy cá nhân):* Kéo nhánh `dev` sau khi PR #1 được merge → chạy `docker compose up -d` → import `backend/thingsboard/device_profile.json` và `backend/thingsboard/rule_chains/smartroom_root_rule.json`.
- **Yêu cầu kỹ thuật Dashboard (`web/dashboards/smartroom_main_dashboard.json`):**
  - Biểu đồ đọc 4 key `temp`, `hum`, `light_pct`, `motion`, hiển thị múi giờ **`UTC+7`** và cấu hình `limit` truy vấn hợp lý (`NFR-03 <= 1,5s`).
  - 4 công tắc RPC (`setLight`, `setFan`, `setAwayMode`, `setAutoMode`) + nút `silenceBuzzer` đồng bộ trạng thái thật từ **Client Attributes** (`light_on`, `fan_on`, `away_mode`, `auto_mode`, `fw_ver`).
  - Bảng cấu hình ngưỡng ghi **Shared Attributes** (`temp_fan_on`, `temp_fan_off`, `temp_alarm`, `light_th`, `timeout_s`), bảng Alarm hỗ trợ Ack/Clear và đèn trạng thái Online/Offline.
  - Hoàn thiện xong export JSON Dashboard lưu đúng vào `web/dashboards/smartroom_main_dashboard.json` và lưu ảnh UI vào `web/screenshots/`.
- **Tư liệu Slide 10–12 & Báo cáo cuối kỳ đã có sẵn từ TV 3 (trong nhánh `feat/tv3-backend-qa` / `dev`):**
  - Ảnh minh chứng bảo mật, Wireshark trước/sau TLS & Postman `401/403`: `docs/security/evidences/` (`m1_*`, `m2_*`, `m3_01_*`).
  - Ảnh minh chứng 4 kịch bản bất lợi, đo độ tin cậy & kiểm toán Git: `docs/testing/evidences/` (`m3_02_*`, `m3_03_*`, `m4_01_*`, `m4_02_*`).
  - Số liệu bảng biểu & đối chiếu: `docs/security/security_checklist_12.md`, `docs/testing/test_results_and_error_log.md`, `docs/report/economic_analysis.md`.

---

## 5. Mốc Ghép Mạch & Chạy thử Liên tục 24–72 giờ (Chốt NFR-04 & Mục #12)

Khi **Dũng** và **Đạt** nạp xong firmware hoàn chỉnh lên mạch ESP32 thật và kết nối ổn định qua MQTTS `8883` tới ThingsBoard của **TV 3**, nhóm sẽ cho mạch chạy liên tục **24–72 giờ** để **TV 3** chạy lệnh tổng hợp số liệu thực tế từ PostgreSQL REST API:

```powershell
python backend/tests/reliability_summary.py --from-api --duration-hours 24 --expected-interval 5 --interventions 0
```

Kết quả đo được sẽ cập nhật trực tiếp vào **Mục #12** trong `docs/security/security_checklist_12.md` và `docs/testing/test_results_and_error_log.md` trước khi nhóm ghép Slide thuyết trình cuối kỳ.
