# 🏠 SmartRoom Mini — Hệ thống Phòng Thông Minh IoT (IT4735)

> **Học phần:** IT4735 – IoT và Ứng dụng (SoICT – HUST)  
> **Thời gian thực hiện:** 07 ngày (01 tuần)  
> **Quy mô nhóm:** 04 thành viên *(02 Thiết bị & Firmware • 01 PM & Backend • 01 Frontend & Demo)*  
> **Tài liệu liên quan:** [Đề xuất dự án chi tiết](De_Xuat_Du_An_SmartHome_IT4735.md) • [Báo cáo tổng quan trực quan](Bao_Cao_Tong_Quan_Du_An_SmartRoom_Mini.docx)

---

## 1. Tổng quan Dự án

**SmartRoom Mini** là hệ thống IoT Smart Home gọn nhẹ, an toàn (toàn bộ tải mô phỏng ở mức **5V DC**, không đấu nối trực tiếp điện lưới 220V), chạy được song song trên **mạch ESP32 thật** và **mô phỏng Wokwi**.

### Tính năng cốt lõi
1. **Giám sát môi trường thời gian thực (chu kỳ 5 giây):** Đo Nhiệt độ & Độ ẩm (`DHT22`), Chuyển động (`PIR HC-SR501`), Ánh sáng (`LDR 4 chân`) và hiển thị đồng thời trên màn hình `LCD 16x2 I2C` và Web Dashboard (tự quy đổi múi giờ `UTC+7`).
2. **4 chế độ tự động hóa chạy ngay trên ESP32 (không phụ thuộc mạng):**
   - **Đèn tự động:** Có người (`PIR = 1`) **và** trời tối (`LDR < 40%`) → tự bật Đèn; tự tắt sau 60s không có người *(hỗ trợ `Manual Override` khi người dùng chủ động tắt)*.
   - **Quạt tự động có Hysteresis:** Nhiệt độ `> 32°C` → tự bật Quạt; giảm `< 30°C` → tự tắt *(chống bật/tắt chập chờn)*.
   - **Báo động chống trộm (`Away Mode`):** Khi vắng nhà mà `PIR = 1` → hú còi `Buzzer` + gửi `CRITICAL Alarm` lên Web.
   - **Cảnh báo quá nhiệt:** Nhiệt độ `> 38°C` → tự bật Quạt + hú còi + gửi `MAJOR Alarm` lên Web.
3. **Điều khiển 2 chiều có xác nhận trạng thái thật (độ trễ ≤ 2 giây):** Công tắc Web gửi lệnh RPC qua **MQTTS (TLS cổng 8883)** và chỉ đổi màu sau khi ESP32 gửi ngược trạng thái thực tế (`Client Attributes`).
4. **Tự chủ tại chỗ khi mất Internet (`Edge Mode`) & Lưu đệm gửi bù (`LittleFS`):** Mất mạng vẫn bấm được 2 nút vật lý & chạy 4 luật tự động (`< 0,2s`); bản tin đo được lưu kèm mốc giờ `UTC` vào bộ đệm vòng `LittleFS` (tối đa 100 bản tin) và tự đẩy bù khi có mạng lại.

### Phân công 4 Thành viên & Vùng Sở hữu Code (Code Ownership)

| Thành viên | Vai trò chính | Thư mục độc quyền | Nhánh Git cá nhân |
| :--- | :--- | :--- | :--- |
| **Thành viên 1** | Phần cứng, Cảm biến & Tự động hóa Biên | `firmware/src/hw_edge/`, `firmware/wokwi/` | `feat/tv1-hw-edge` |
| **Thành viên 2** | Firmware Mạng, MQTTS/TLS & Bộ đệm LittleFS | `firmware/src/net_mqtt/` | `feat/tv2-mqtt-tls` |
| **Thành viên 3** | **PM**, Backend Docker/ThingsBoard, Bảo mật & Kiểm thử | `backend/`, `docker-compose.yml`, `docs/` | `feat/tv3-backend-qa` |
| **Thành viên 4** | **Frontend** Web Dashboard, Trải nghiệm, Video & Slide | `web/`, `docs/slides/`, `docs/demo/` | `feat/tv4-frontend-ui` |

---

## 2. Kiến trúc 4 Lớp & Hợp đồng Giao tiếp Chung

```mermaid
flowchart TB
    subgraph L1["LỚP 1: CẢM NHẬN & BIÊN — TV 1 (hw_edge) + TV 2 (net_mqtt)"]
        SENS["Cảm biến & Nút bấm (TV 1)<br/>DHT22 (GPIO4) • PIR (GPIO27)<br/>LDR (GPIO34/ADC1) • 2 Nút (GPIO32,33)"]
        ESP["ESP32 DevKit V1 (30 pin)<br/>hw_edge.cpp (TV 1) ↔ state.h ↔ net_mqtt.cpp (TV 2)<br/>Edge Mode • NTP UTC • MQTTS TLS • LittleFS"]
        ACT["Chấp hành 5V DC (TV 1)<br/>Đèn (GPIO26) • Quạt (GPIO25)<br/>Buzzer (GPIO18) • LCD I2C (GPIO21,22)"]
        SENS --> ESP --> ACT
    end

    subgraph L2["LỚP 2: MẠNG & TRUYỀN TẢI"]
        WIFI["Wi-Fi 2.4GHz (Router gia đình / Hotspot 4G dự phòng)"]
    end

    subgraph L3["LỚP 3: NỀN TẢNG IOT CLOUD (Docker) — TV 3 (PM & Backend)"]
        TB["ThingsBoard CE (MQTTS 8883 + CA TLS)<br/>Rule Engine (Lọc lỗi + Alarm) • PostgreSQL (≥30 ngày) • REST/WS (JWT)"]
    end

    subgraph L4["LỚP 4: ỨNG DỤNG & KIỂM THỬ — TV 4 (Frontend) & TV 3 (QA)"]
        UI["Web Dashboard UTC+7 (TV 4)<br/>Biểu đồ • RPC 2 chiều • Ngưỡng • Alarm"]
        QA["Postman Suite & Script Test Bất lợi (TV 3)<br/>JWT 401/403 • Wireshark TLS • 4 Kịch bản"]
    end

    ESP <-->|"MQTTS (TLS 8883) • JSON v1 • QoS 1"| WIFI
    WIFI <-->|"TCP/IP • Port 8883"| TB
    TB <-->|"WebSocket / HTTPS (JWT)"| UI
    TB <-->|"REST API (JWT)"| QA
```

### Hợp đồng Giao tiếp Chung (KHÔNG tự ý đổi tên key/topic khi chưa báo TV 3)

| Luồng dữ liệu | Topic MQTT / Endpoint | Định dạng Payload JSON chuẩn (`v = 1`) |
| :--- | :--- | :--- |
| **1. Gửi dữ liệu đo** *(Uplink 5s)* | `v1/devices/me/telemetry` | `{"ts":1775372400000,"values":{"v":1,"temp":29.4,"hum":64.2,"light_pct":35,"motion":1}}` |
| **2. Lệnh điều khiển từ Web** *(Downlink RPC)* | `v1/devices/me/rpc/request/+` | `{"method":"setLight","params":true}` *(các method: `setLight`, `setFan`, `setAwayMode`, `setAutoMode`)* |
| **3. Xác nhận trạng thái thật** *(Uplink ACK)* | `v1/devices/me/rpc/response/$id`<br>`v1/devices/me/attributes` | `{"v":1,"fw_ver":"1.0.0","light_on":true,"fan_on":false,"away_mode":false,"auto_mode":true,"source":"remote"}` |
| **4. Đổi ngưỡng từ xa** *(Downlink Shared Attr)* | `v1/devices/me/attributes` | `{"temp_fan_on":32,"temp_fan_off":30,"temp_alarm":38,"light_th":40,"timeout_s":60}` |
| **5. Truy vấn lịch sử REST API** *(JWT)* | `POST /api/auth/login`<br>`GET /api/plugins/telemetry/DEVICE/{id}/values/timeseries` | Header: `X-Authorization: Bearer <JWT>`<br>Query: `keys=temp,hum,light_pct,motion&startTs=...&endTs=...&limit=100` |

---

## 3. Cấu trúc Thư mục & Cây File Toàn Dự án

Toàn bộ kho mã nguồn được tách rạch ròi theo vai trò từng thành viên để **4 người code song song mà không bị ghi đè file của nhau**:

```text
SmartRoom_IOT_2026/
├── README.md                                      # Tài liệu hướng dẫn kiến trúc, cây thư mục & quy tắc Git (file này)
├── .gitignore                                     # Chặn commit tệp bí mật (.env, secrets.h, *.key) & file build rác
├── .env.example                                   # Mẫu biến môi trường cho Docker Compose (copy sang .env khi chạy)
├── docker-compose.yml                             # Dựng toàn bộ hạ tầng ThingsBoard CE + PostgreSQL bằng 01 lệnh
│
├── firmware/                                      # [TV 1 + TV 2] Toàn bộ mã nguồn ESP32 & mô phỏng Wokwi
│   ├── platformio.ini                             # Cấu hình board ESP32, tốc độ Serial & danh sách thư viện chuẩn
│   ├── include/                                   # Các tệp header giao diện & cấu hình dùng chung
│   │   ├── config.h                               # [KHÓA CỨNG] Bảng chân GPIO (Pinout), chu kỳ 5s, kích thước đệm LittleFS
│   │   ├── state.h                                # [HỢP ĐỒNG TV1↔TV2] Struct SensorData, DeviceState, Thresholds dùng chung
│   │   ├── hw_edge.h                              # Khai báo hàm public của TV 1 (hw_init, hw_loop, hw_apply_cmd...)
│   │   ├── net_mqtt.h                             # Khai báo hàm public của TV 2 (net_init, net_loop, net_publish_state...)
│   │   ├── secrets.h.example                      # Mẫu Wi-Fi SSID/Pass, Hotspot dự phòng, IP server & Device Access Token
│   │   └── ca_cert.h.example                      # Mẫu chứng chỉ gốc CA (PEM) để WiFiClientSecure xác minh TLS 8883
│   ├── src/
│   │   ├── main.cpp                               # [SIÊU MỎNG ~35 DÒNG] Chỉ gọi hw_init/net_init & hw_loop/net_loop
│   │   ├── hw_edge/                               # [ĐỘC QUYỀN TV 1] Phần cứng, cảm biến, LCD & tự động hóa tại biên
│   │   │   ├── sensors.cpp                        # Đọc DHT22 (GPIO4), PIR (GPIO27), LDR (GPIO34/ADC1) có lọc nhiễu
│   │   │   ├── actuators.cpp                      # Điều khiển Đèn (GPIO26), Quạt (GPIO25), Buzzer (GPIO18) & 2 nút bấm
│   │   │   ├── lcd_display.cpp                    # Hiển thị số đo, trạng thái thiết bị & ONLINE/OFFLINE lên LCD 16x2 I2C
│   │   │   └── auto_edge.cpp                      # 4 luật tự động (Hysteresis Quạt, PIR+LDR, Away, Quá nhiệt) + Edge Mode
│   │   └── net_mqtt/                              # [ĐỘC QUYỀN TV 2] Kết nối mạng, bảo mật TLS, JSON & lưu đệm gửi bù
│   │       ├── wifi_ntp.cpp                       # Kết nối Wi-Fi chính + Hotspot 4G dự phòng & đồng bộ giờ UTC qua NTP
│   │       ├── mqtt_tls.cpp                       # Kết nối MQTTS cổng 8883 xác minh CA, Backoff reconnect, callback RPC
│   │       ├── json_codec.cpp                     # Đóng gói/giải mã JSON v1 (Telemetry, Client/Shared Attributes, RPC)
│   │       └── offline_buffer.cpp                 # Bộ đệm vòng LittleFS (max 100 gói kèm ts UTC) & xả gửi bù khi có mạng
│   └── wokwi/                                     # [ĐỘC QUYỀN TV 1] Môi trường chạy mô phỏng phần cứng trên Wokwi
│       ├── diagram.json                           # Sơ đồ nối dây mạch ESP32 + cảm biến + LCD + LED + Buzzer + 2 nút bấm
│       └── wokwi.toml                             # Cấu hình liên kết firmware build từ PlatformIO sang Wokwi
│
├── backend/                                       # [ĐỘC QUYỀN TV 3 — PM & Backend] Cloud, TLS, Rule Chain & Kiểm thử
│   ├── certs/
│   │   ├── gen_certs.ps1                          # Script OpenSSL sinh CA tự ký & chứng chỉ máy chủ cho cổng MQTTS 8883
│   │   └── README_CERTS.md                        # Hướng dẫn tạo cert, gắn vào Docker và xuất ca_cert.h cho TV 2
│   ├── thingsboard/
│   │   ├── tb.env.example                         # Biến môi trường cấu hình ThingsBoard (bật TLS 8883, TTL lưu ≥30 ngày)
│   │   ├── device_profile.json                    # File export Device Profile (ngưỡng Inactivity Timeout phát hiện Offline)
│   │   └── rule_chains/
│   │       └── smartroom_root_rule.json           # File export Rule Chain: lọc JSON lỗi, tạo/xóa Alarm quá nhiệt & xâm nhập
│   └── tests/
│       ├── SmartRoom_API.postman_collection.json  # Bộ test Postman: JWT login, lấy telemetry, gửi RPC, test 401/403
│       ├── SmartRoom_Local.postman_environment.json # Mẫu biến môi trường Postman (URL, deviceId — không chứa pass thật)
│       ├── test_adverse_malformed.py              # Kịch bản bất lợi 3: gửi payload JSON lỗi/rác (temp=999, sai kiểu)
│       ├── test_adverse_burst.py                  # Kịch bản bất lợi 4: giả lập 10 thiết bị gửi tải đột biến 200 gói/phút
│       └── reliability_summary.py                 # Script tổng hợp 3 chỉ tiêu độ tin cậy từ log vận hành liên tục 24–72h
│
├── web/                                           # [ĐỘC QUYỀN TV 4 — Frontend] Giao diện Dashboard & Ảnh minh họa UI
│   ├── dashboards/
│   │   └── smartroom_main_dashboard.json          # File JSON export ThingsBoard Dashboard hoàn chỉnh (nhập lại bằng 1 click)
│   ├── widgets/
│   │   └── custom_styles.css                      # CSS tùy chỉnh màu thẻ trạng thái Online/Offline & cảnh báo Alarm (nếu có)
│   └── screenshots/                               # Ảnh chụp Dashboard thực tế (Online, Offline, Alarm) cho Báo cáo & Slide
│
└── docs/                                          # [TV 3 quản lý chung • TV 4 lo slides/demo] Hồ sơ bàn giao môn IT4735
    ├── proposal/
    │   └── De_Xuat_Du_An_SmartHome_IT4735.md      # Đề cương đồ án chi tiết (đủ 7 mục chuẩn Chương 5)
    ├── report/
    │   ├── Bao_Cao_Tong_Quan_Du_An_SmartRoom_Mini.docx # Báo cáo tổng quan trực quan & khung báo cáo cuối kỳ
    │   └── economic_analysis.md                   # Bảng BOM, CapEx, OpEx, TCO 5 năm & phân tích độ nhạy 2 kịch bản
    ├── security/
    │   ├── security_checklist_12.md               # Danh mục 12 mục bảo mật trước bàn giao, OWASP IoT Top 10 & Luật 2025
    │   └── evidences/                             # Ảnh chụp đổi mật khẩu mặc định ThingsBoard & Wireshark trước/sau TLS
    ├── testing/
    │   └── test_results_and_error_log.md          # Kết quả 3 mức kiểm thử, 4 kịch bản bất lợi, log chạy thử & nhật ký lỗi
    ├── slides/
    │   └── SmartRoom_Mini_Presentation.pptx       # [TV 4] Slide thuyết trình 10 phút chia đều 4 thành viên (2,5 phút/người)
    └── demo/
        └── demo_script.md                         # [TV 4] Kịch bản demo 3 tình huống ăn điểm + link video dự phòng 3 phút
```

---

## 4. Mô tả Chi tiết Chức năng Từng File & Quyền Chỉnh sửa

> **Ký hiệu mức độ bảo vệ file:**
> - 🟢 **Độc quyền (Tự do sửa trên nhánh cá nhân):** Chỉ 01 thành viên chỉnh sửa → **0% nguy cơ xung đột merge**.
> - 🟡 **Dùng chung có kiểm soát (PR bắt buộc):** Cần thống nhất ở họp tối 21h00 và được TV 3 (PM) duyệt trước khi merge.
> - 🔴 **Bí mật (Cấm commit):** Chỉ tồn tại trên máy cá nhân, đã bị `.gitignore` chặn.

### 4.1. Thư mục gốc (`/`)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `README.md` | Hướng dẫn tổng quan dự án, cấu trúc thư mục, quy tắc Git & cách dựng hệ thống. | TV 3 | 🟡 |
| `.gitignore` | Bỏ qua `.env`, `secrets.h`, `ca_cert.h` (nếu tùy biến), `*.key`, `.pio/`, `__pycache__/`, `tb-data/`. | TV 3 | 🟡 |
| `.env.example` | Mẫu biến môi trường (cổng HTTP/MQTTS, mật khẩu DB, đường dẫn cert). Không chứa mật khẩu thật. | TV 3 | 🟢 |
| `docker-compose.yml` | Khai báo container `thingsboard/tb-postgres` + gắn volume dữ liệu bền vững + gắn chứng chỉ TLS cổng `8883`. | TV 3 | 🟡 |

### 4.2. Thư mục `firmware/` (Trọng tâm của TV 1 & TV 2)

#### A. Giao diện dùng chung & Điều phối (`include/` và `main.cpp`)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `firmware/platformio.ini` | Khai báo board `esp32dev`, tốc độ nạp/Serial `115200`, hệ thống tệp `littlefs` và đúng phiên bản thư viện (`PubSubClient`, `ArduinoJson`, `DHT`, `LiquidCrystal_I2C`). | TV 1 & TV 2 | 🟡 |
| `firmware/include/config.h` | Định nghĩa hằng số **Pinout ESP32** (`PIN_DHT=4`, `PIN_PIR=27`, `PIN_LDR=34`, `PIN_LCD_SDA=21`, `PIN_LCD_SCL=22`, `PIN_LIGHT=26`, `PIN_FAN=25`, `PIN_BUZZER=18`, `PIN_BTN1=32`, `PIN_BTN2=33`), chu kỳ gửi `5000ms`, `MAX_OFFLINE_BUFFER=100`. | Khóa cứng Ngày 1 | 🟡 |
| `firmware/include/state.h` | **Cầu nối trung tâm giữa TV 1 và TV 2.** Chứa 3 `struct` chuẩn: `SensorData` (nhiệt, ẩm, ánh sáng, chuyển động), `DeviceState` (trạng thái Đèn/Quạt/Away/Auto/Buzzer, cờ `is_online`, cờ `state_dirty` báo cần đồng bộ lên Cloud), và `Thresholds` (ngưỡng nhiệt/sáng/timeout). | TV 1 & TV 2 | 🟡 |
| `firmware/include/hw_edge.h` | Khai báo các hàm TV 2 có thể gọi sang phần cứng: `hw_init()`, `hw_loop()`, `hw_set_light(bool, const char* src)`, `hw_set_fan(...)`, `hw_set_away(...)`, `hw_set_auto(...)`. | TV 1 | 🟡 |
| `firmware/include/net_mqtt.h` | Khai báo các hàm TV 1 có thể gọi sang mạng: `net_init()`, `net_loop()`, `net_notify_state_changed()`, `net_get_utc_ms()`. | TV 2 | 🟡 |
| `firmware/src/main.cpp` | Tệp khởi chạy siêu gọn (~35 dòng): khởi tạo `Serial`, `LittleFS`, gọi `hw_init(&g_state)` và `net_init(&g_state)` trong `setup()`; gọi liên tục `hw_loop()` và `net_loop()` không dùng `delay()` trong `loop()`. | Khóa sau Ngày 1 | 🟡 |
| `firmware/include/secrets.h.example` | Tệp mẫu thông số mạng (`WIFI_SSID`, `WIFI_PASS`, `BACKUP_SSID`, `BACKUP_PASS`, `TB_HOST`, `TB_TOKEN`). Mỗi thành viên tự copy thành `secrets.h` (🔴 cấm commit). | TV 2 | 🟢 |
| `firmware/include/ca_cert.h.example` | Tệp mẫu nhúng chuỗi chứng chỉ gốc `ROOT_CA_CERT` (PEM) nhận từ TV 3 để xác minh kết nối TLS cổng 8883. | TV 2 | 🟢 |

#### B. Module Phần cứng & Tự động hóa Biên (`firmware/src/hw_edge/` & `wokwi/` — Độc quyền TV 1)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `hw_edge/sensors.cpp` | Đọc `DHT22` mỗi 2–5s (kiểm tra `isnan()` chống số liệu rác), đọc `PIR`, đọc `LDR` trên `ADC1` (`GPIO 34`) lấy trung bình 5 mẫu và quy đổi `0–100%`, ghi vào `g_state.sensor`. | TV 1 | 🟢 |
| `hw_edge/actuators.cpp` | Điều khiển chân `GPIO 26` (Đèn), `GPIO 25` (Quạt), `GPIO 18` (Buzzer); đọc 2 nút bấm `INPUT_PULLUP` (`GPIO 32`, `33`) có chống dội phím (`debounce 50ms`), phân biệt bấm ngắn (đảo Quạt) và bấm giữ 2s (tắt còi báo động). | TV 1 | 🟢 |
| `hw_edge/lcd_display.cpp` | Cập nhật `LCD 16x2 I2C` (địa chỉ `0x27`/`0x3F`) chu kỳ 1s không gây chớp màn hình: Dòng 1 hiện `T:29.4C H:64% L:35%`, Dòng 2 hiện trạng thái `D:ON Q:OFF [ONL/OFF]`. | TV 1 | 🟢 |
| `hw_edge/auto_edge.cpp` | Thực thi **4 luật tự động hóa** (Đèn PIR+LDR, Quạt Hysteresis 32°C/30°C, Chống trộm Away+PIR, Quá nhiệt >38°C), cơ chế `Manual Override` khi người dùng chủ động tắt/bật, và đảm bảo chạy độc lập 100% khi `g_state.is_online == false`. Mỗi khi trạng thái thiết bị đổi → bật cờ `state_dirty = true` để TV 2 gửi ngay lên Web. | TV 1 | 🟢 |
| `wokwi/diagram.json` | File cấu hình mạch mô phỏng Wokwi khớp chính xác 100% bảng Pinout trong `config.h` để test nhanh không cần mạch thật. | TV 1 | 🟢 |
| `wokwi/wokwi.toml` | Khai báo đường dẫn file `.bin`/`.elf` và chuyển tiếp mạng (nếu chạy Wokwi VS Code) cho mô phỏng. | TV 1 | 🟢 |

#### C. Module Mạng, MQTTS/TLS & Gửi bù (`firmware/src/net_mqtt/` — Độc quyền TV 2)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `net_mqtt/wifi_ntp.cpp` | Tự động kết nối Wi-Fi chính; nếu thất bại sau 15s tự chuyển sang **Hotspot 4G dự phòng**. Khi có mạng lập tức đồng bộ giờ **UTC** qua `configTime(0, 0, "pool.ntp.org", "time.google.com")` (bắt buộc để kiểm tra hạn chứng chỉ TLS và gắn mốc `ts`). | TV 2 | 🟢 |
| `net_mqtt/mqtt_tls.cpp` | Khởi tạo `WiFiClientSecure` + `setCACert(ROOT_CA_CERT)` (**tuyệt đối không `setInsecure()`**), kết nối `PubSubClient` tới cổng `8883` bằng `TB_TOKEN`. Quản lý kết nối lại theo **Exponential Backoff** (`2s → 4s → 8s → 16s → max 30s`). Subscribe `v1/devices/me/rpc/request/+` và `v1/devices/me/attributes` rồi điều hướng sang `hw_edge` khi có lệnh mới. | TV 2 | 🟢 |
| `net_mqtt/json_codec.cpp` | Dùng `ArduinoJson` tạo chuỗi JSON Telemetry (`{"ts":...,"values":{"v":1,...}}`), JSON Client Attributes (`light_on`, `fan_on`, `away_mode`, `auto_mode`, `fw_ver`, `source`), JSON phản hồi RPC và phân tích cú pháp lệnh RPC/ngưỡng Shared Attributes (có kiểm tra lỗi parse). | TV 2 | 🟢 |
| `net_mqtt/offline_buffer.cpp` | Khi `is_online == false`, ghi bản tin JSON telemetry (đã gắn sẵn `ts` UTC gốc) vào bộ đệm vòng trên phân vùng **LittleFS** (tối đa **100 bản tin**; đầy thì ghi đè bản tin cũ nhất, giữ bản tin mới nhất). Khi kết nối lại thành công, tự động đọc và đẩy dần từng gói (mỗi 200ms/gói tránh nghẽn) lên ThingsBoard rồi xóa hàng đợi. | TV 2 | 🟢 |

### 4.3. Thư mục `backend/` (Độc quyền TV 3 — PM & Backend)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `backend/certs/gen_certs.ps1` | Script PowerShell chạy OpenSSL sinh cặp khóa CA gốc (`ca.crt`, `ca.key`) và chứng chỉ server (`server.crt`, `server.key`) có SAN khớp IP máy chủ LAN / tên miền demo cho MQTTS `8883`. | TV 3 | 🟢 |
| `backend/certs/README_CERTS.md` | Hướng dẫn 3 bước sinh chứng chỉ mới trên máy bất kỳ và cách copy `ca.crt` cho TV 2 nhúng vào ESP32. | TV 3 | 🟢 |
| `backend/thingsboard/tb.env.example` | Cấu hình biến môi trường bật MQTTS (`MQTT_SSL_ENABLED=true`, `MQTT_SSL_BIND_PORT=8883`), cấu hình thời gian lưu giữ chuỗi thời gian `SQL_TTL_TS_TS_KEY_VALUE_TTL` (≥ 30 ngày). | TV 3 | 🟢 |
| `backend/thingsboard/device_profile.json` | Export cấu hình Device Profile chuẩn cho `SmartRoom_Node01` (gồm `inactivityTimeout = 20s` để Dashboard báo Offline tự động). | TV 3 | 🟢 |
| `backend/thingsboard/rule_chains/smartroom_root_rule.json` | File JSON Rule Chain hoàn chỉnh: lọc bỏ gói tin lỗi (`temp < -20 \|\| temp > 100`), lưu Telemetry/Attributes, tạo & tự xóa Alarm (`MAJOR` khi `temp > 38`, `CRITICAL` khi `away_mode && motion == 1`). | TV 3 | 🟢 |
| `backend/tests/SmartRoom_API.postman_collection.json` | Bộ kiểm thử REST API tự động: (1) Đăng nhập lấy JWT Admin & Customer, (2) Truy vấn telemetry có `startTs/endTs/limit`, (3) Gửi lệnh RPC, (4) Gọi API không JWT → kỳ vọng `401`, (5) Customer khác truy cập thiết bị → kỳ vọng `403`. | TV 3 | 🟢 |
| `backend/tests/SmartRoom_Local.postman_environment.json` | Mẫu biến môi trường Postman (`base_url`, `device_id`, chỗ trống điền tài khoản test). | TV 3 | 🟢 |
| `backend/tests/test_adverse_malformed.py` | Script Python chạy **Kịch bản bất lợi 3**: gửi JSON hỏng cú pháp và dữ liệu vô lý (`temp: 999`, `temp: "abc"`) qua MQTTS để chứng minh Rule Engine lọc sạch không làm sập server/méo biểu đồ. | TV 3 | 🟢 |
| `backend/tests/test_adverse_burst.py` | Script Python chạy **Kịch bản bất lợi 4**: giả lập 10 thiết bị đồng thời bắn 200 bản tin/phút trong 2 phút để kiểm tra chịu tải. | TV 3 | 🟢 |
| `backend/tests/reliability_summary.py` | Script đọc dữ liệu xuất từ ThingsBoard trong đợt chạy thử 24–72h để tự động tính 3 chỉ tiêu: tỷ lệ bản tin nhận đủ (%), thời gian chạy liên tục dài nhất, số lần can thiệp thủ công. | TV 3 | 🟢 |

### 4.4. Thư mục `web/` (Độc quyền TV 4 — Frontend)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `web/dashboards/smartroom_main_dashboard.json` | File JSON export toàn bộ giao diện Web Dashboard ThingsBoard (biểu đồ Nhiệt/Ẩm/Ánh sáng UTC+7 có `limit`, 4 công tắc RPC đọc trạng thái thật từ `Client Attributes`, bảng chỉnh ngưỡng `Shared Attributes`, bảng Alarm + `Ack/Clear`, đèn Online/Offline). | TV 4 | 🟢 |
| `web/widgets/custom_styles.css` | Các đoạn CSS tùy biến (nếu dùng trong Markdown/HTML Card của ThingsBoard) giúp giao diện trực quan và đồng bộ màu sắc. | TV 4 | 🟢 |
| `web/screenshots/` | Thư mục lưu ảnh chụp màn hình Dashboard (đặt tên rõ ràng: `01_dashboard_online.png`, `02_alarm_critical.png`, `03_offline_recovery.png`) để nhúng vào Báo cáo và Slide. | TV 4 | 🟢 |

### 4.5. Thư mục `docs/` (Hồ sơ nộp bài & Minh chứng — TV 3 tổng hợp, TV 4 lo Slide/Demo)

| File | Chức năng chi tiết | Chủ sở hữu | Mức độ |
| :--- | :--- | :---: | :---: |
| `docs/proposal/De_Xuat_Du_An_SmartHome_IT4735.md` | Đề cương dự án đầy đủ 7 mục theo mẫu Chương 5 (Bài toán, FR/NFR, Kiến trúc, Lập luận chọn công nghệ, Bảo mật, Kinh tế, Rủi ro, Tiến độ). | TV 3 | 🟢 |
| `docs/report/Bao_Cao_Tong_Quan_Du_An_SmartRoom_Mini.docx` | Báo cáo trực quan nhiều sơ đồ/biểu đồ phục vụ cả nhóm nắm kiến trúc và làm khung cho báo cáo cuối kỳ. | TV 3 | 🟢 |
| `docs/report/economic_analysis.md` | Bảng BOM giá thị trường VN, tính CapEx, OpEx, TCO 5 năm & phân tích độ nhạy 2 kịch bản (Cơ sở vs. Thận trọng). | TV 3 | 🟢 |
| `docs/security/security_checklist_12.md` | Bảng nghiệm thu **12 mục bảo mật trước bàn giao** (Chương 4), đối chiếu OWASP IoT Top 10 & lưu ý Luật Bảo vệ dữ liệu cá nhân 2025. | TV 3 | 🟢 |
| `docs/security/evidences/` | Chứa ảnh chụp minh chứng bắt buộc: `01_change_default_pw.png`, `02_wireshark_before_tls.png`, `03_wireshark_after_tls.png`, `04_postman_401_403.png`. | TV 3 | 🟢 |
| `docs/testing/test_results_and_error_log.md` | Bảng kết quả 3 mức kiểm thử, 4 kịch bản bất lợi, thống kê chạy thử 24–72h và **Nhật ký lỗi & bài học kinh nghiệm (Error Log)**. | TV 3 (cả nhóm đóng góp) | 🟡 |
| `docs/slides/SmartRoom_Mini_Presentation.pptx` | Bộ slide thuyết trình 10 phút bám sát thang điểm Rubric 100 điểm, chia đều 2,5 phút / thành viên. | TV 4 | 🟢 |
| `docs/demo/demo_script.md` | Kịch bản demo 3 tình huống ăn điểm (điều khiển 2 chiều + nút bấm, báo động Away Mode, ngắt mạng → chạy cục bộ → gửi bù) kèm link video dự phòng 3 phút. | TV 4 | 🟢 |

---

## 5. Quy trình Git & Nguyên tắc Chống Xung đột (Zero-Conflict Workflow)

### 5.1. Cơ chế tách file để TV 1 và TV 2 KHÔNG BAO GIỜ xung đột trong `firmware/`
```text
TV 1 chỉ sửa:  firmware/src/hw_edge/*.cpp      ──┐
                                                 ├──▶ giao tiếp qua firmware/include/state.h
TV 2 chỉ sửa:  firmware/src/net_mqtt/*.cpp     ──┘    (main.cpp chỉ gọi hw_loop() & net_loop())
```
- **Nguyên tắc 1:** TV 1 không mở sửa bất kỳ file nào trong `net_mqtt/`; TV 2 không mở sửa bất kỳ file nào trong `hw_edge/`.
- **Nguyên tắc 2:** Nếu cần thêm 1 trường dữ liệu mới vào `state.h` (hoặc thêm key JSON mới), **phải nhắn vào nhóm trước**, thống nhất tên biến/kiểu dữ liệu rồi chỉ **01 người** tạo Pull Request nhỏ sửa riêng `state.h` → TV 3 merge vào `dev` → cả 2 bạn `git pull origin dev` về rồi mới code tiếp.
- **Nguyên tắc 3:** File JSON export từ ThingsBoard (`smartroom_main_dashboard.json`, `smartroom_root_rule.json`) thuộc độc quyền 1 người (`web/` của TV 4, `backend/` của TV 3) nên không bao giờ bị xung đột JSON.

### 5.2. Cấu trúc Nhánh & Quy trình Làm việc Hằng ngày

```text
main  ◄── (chỉ merge từ dev ở 3 Mốc tích hợp: Ngày 2, Ngày 4, Ngày 6)
 ▲
dev   ◄── (nhánh tích hợp hằng ngày — TV 3 duyệt PR trước khi merge)
 ▲
 ├── feat/tv1-hw-edge       (Thành viên 1)
 ├── feat/tv2-mqtt-tls      (Thành viên 2)
 ├── feat/tv3-backend-qa    (Thành viên 3)
 └── feat/tv4-frontend-ui   (Thành viên 4)
```

**5 lệnh chuẩn mỗi ngày (tránh tuyệt đối `git push --force` lên `main`/`dev`):**
```bash
# 1. Đầu ngày: cập nhật code mới nhất từ nhánh tích hợp dev vào nhánh của mình
git checkout feat/tv1-hw-edge
git pull origin dev

# 2. Code xong một tính năng nhỏ → kiểm tra lại danh sách file thay đổi (chắc chắn không có secrets.h / .env!)
git status

# 3. Commit rõ ràng theo chuẩn: [TVx] <hành động ngắn gọn>
git add firmware/src/hw_edge/
git commit -m "[TV1] Hoan thien luat tu dong quat co Hysteresis 32C-30C"

# 4. Đẩy lên nhánh cá nhân
git push origin feat/tv1-hw-edge

# 5. Lên GitHub tạo Pull Request: feat/tv1-hw-edge -> dev (tag TV 3 review & merge trước 21h00)
```

### 5.3. Quy tắc Xử lý nếu Lỡ Gặp Merge Conflict
1. **Tuyệt đối không bấm xóa bừa** code của đồng đội trên giao diện Web GitHub.
2. Kéo nhánh `dev` về máy: `git pull origin dev` để mở file bị xung đột trực tiếp trên VS Code.
3. Gọi nhanh người sửa cùng file đó (trong 2 phút) xác nhận giữ cả hai thay đổi, sau đó test biên dịch (`pio run` hoặc `docker compose config`) chạy xanh 100% rồi mới `git commit` và `git push`.

### 5.4. Danh sách File Bí mật TUYỆT ĐỐI KHÔNG Đẩy lên Git
- `.env` và `backend/thingsboard/tb.env`
- `firmware/include/secrets.h` *(chứa mật khẩu Wi-Fi & Device Access Token)*
- `backend/certs/*.key`, `backend/certs/ca.srl` *(khóa bí mật tạo chứng chỉ TLS)*
- File dữ liệu database nội bộ (`tb-data/`, `tb-logs/`)

---

## 6. Hướng dẫn Khởi chạy Nhanh (Quick Start — Dưới 3 Phút)

### Bước 1: Chuẩn bị môi trường & chứng chỉ TLS (TV 3)
```bash
git clone https://github.com/khanh201104/SmartRoom_IOT_2026.git
cd SmartRoom_IOT_2026

# Copy tệp mẫu biến môi trường và đổi mật khẩu theo máy cá nhân
cp .env.example .env
cp backend/thingsboard/tb.env.example backend/thingsboard/tb.env

# Sinh chứng chỉ CA & server cert cho cổng MQTTS 8883
powershell -ExecutionPolicy Bypass -File backend/certs/gen_certs.ps1
```

### Bước 2: Khởi chạy toàn bộ Backend bằng 01 lệnh Docker (NFR-07)
```bash
docker compose up -d
```
- Chờ khoảng 60–90 giây rồi truy cập ThingsBoard tại `http://localhost:8080`.
- **Bắt buộc ngay lần đăng nhập đầu tiên:** Đổi toàn bộ mật khẩu mặc định (`sysadmin`, `tenant`, `customer`) và chụp ảnh lưu vào `docs/security/evidences/`.

### Bước 3: Import Cấu hình Backend & Dashboard
1. Vào **Device Profiles** → Import `backend/thingsboard/device_profile.json`.
2. Vào **Rule Chains** → Import `backend/thingsboard/rule_chains/smartroom_root_rule.json`.
3. Tạo thiết bị `SmartRoom_Node01`, copy **Access Token** và phân quyền cho tài khoản `Customer`.
4. Vào **Dashboards** → Import `web/dashboards/smartroom_main_dashboard.json` và gán thiết bị `SmartRoom_Node01`.

### Bước 4: Cấu hình & Nạp Firmware ESP32 hoặc Chạy Wokwi (TV 1 & TV 2)
```bash
cp firmware/include/secrets.h.example firmware/include/secrets.h
cp firmware/include/ca_cert.h.example firmware/include/ca_cert.h
```
- Điền Wi-Fi SSID/Pass, IP máy chạy Docker ThingsBoard và Access Token vào `firmware/include/secrets.h`.
- Dán nội dung chứng chỉ `ca.crt` (TV 3 cung cấp) vào `firmware/include/ca_cert.h`.
- Biên dịch & nạp mạch thật bằng PlatformIO (`pio run -t upload && pio device monitor`) hoặc mở `firmware/wokwi/diagram.json` để chạy mô phỏng Wokwi.

### Bước 5: Chạy Kiểm thử API & 4 Kịch bản Bất lợi (TV 3)
- Import `backend/tests/SmartRoom_API.postman_collection.json` vào Postman và bấm **Run Collection** để xác nhận toàn bộ test JWT, truy vấn chuỗi thời gian, RPC và cô lập `401/403` đều **PASS**.
- Chạy `python backend/tests/test_adverse_malformed.py` và `python backend/tests/test_adverse_burst.py` để nghiệm thu kịch bản payload lỗi và tải đột biến.
