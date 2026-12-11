# Hướng dẫn Lắp ráp Phần cứng & Kiểm thử Toàn diện trên Mạch Thật (Nhánh `dev`)

> **Dự án:** SmartRoom Mini — Hệ thống Phòng Thông Minh IoT (IT4735 – SoICT – HUST)  
> **Đối tượng sử dụng:** Thành viên 1 (Phần cứng & Tự động hóa biên) phối hợp TV2, TV3, TV4 khi ghép mạch thật.  
> **Phiên bản mã nguồn chuẩn:** Nhánh `dev` (từ commit `ebf0a59` trở lên — đã tích hợp & đồng nhất đủ cả 4 thành viên TV1 + TV2 + TV3 + TV4).  
> **Nguyên tắc an toàn điện:** Toàn bộ tải mô phỏng dùng nguồn **5V DC** (USB / Relay cách ly 5V kích LED 3V–5V). **TUYỆT ĐỐI KHÔNG đấu nối điện lưới 220V AC.**

---

## 1. Danh mục Linh kiện Chuẩn (theo Báo cáo Tổng quan Dự án)

Kiểm tra đủ bộ linh kiện trước khi lắp mạch:

| STT | Linh kiện | SL | Lưu ý kỹ thuật quan trọng |
| :---: | :--- | :---: | :--- |
| 1 | **Kit ESP32 DevKit V1 (30 chân, chip CH340/CP2102)** | 1 | Logic GPIO **3.3V**; nên gắn lên đế mở rộng S-V-G hoặc Breadboard MB-102 |
| 2 | **Cáp USB truyền dữ liệu (4 lõi Data)** | 1 | Phải là cáp Data (tránh cáp chỉ sạc sẽ không nhận cổng COM) |
| 3 | **Module cảm biến DHT22 (AM2302, 3 chân)** | 1 | Loại 3 chân có sẵn điện trở kéo lên; cấp nguồn **3.3V** |
| 4 | **Cảm biến chuyển động PIR HC-SR501** | 1 | Cấp nguồn **5V (VIN)**, chân `OUT` xuất mức **3.3V** (an toàn nối thẳng ESP32) |
| 5 | **Module cảm biến ánh sáng LDR (4 chân, LM393)** | 1 | **Bắt buộc nối chân `AO`** (Analog Out), không dùng `DO` |
| 6 | **Màn hình LCD 1602 kèm module I2C hàn sẵn** | 1 | 4 dây (`VCC`, `GND`, `SDA`, `SCL`), địa chỉ mặc định `0x27` (hoặc `0x3F`) |
| 7 | **Module Relay 2 kênh 5V** *(và/hoặc 2 LED 5mm + trở 200–220Ω)* | 1 bộ | LED xanh lá = Đèn, LED đỏ = Quạt; nếu dùng Relay chọn mức kích **HIGH** (jumper `H`) |
| 8 | **Module Còi Buzzer chủ động 5V (Active Buzzer)** | 1 | Kiểm tra loại kích mức thấp (`LOW = kêu`) hay mức cao (`HIGH = kêu`) *(xem mục 2.2)* |
| 9 | **Nút bấm nhấn nhả (2 nút)** | 2 | Nối 1 chân vào GPIO, 1 chân xuống `GND` (dùng `INPUT_PULLUP` nội, không cần trở ngoài) |
| 10 | **Breadboard MB-102 (830 lỗ) & Dây Jumper** | 1 bộ | Đủ 3 loại Đực-Đực, Đực-Cái, Cái-Cái; cấp chung đường `GND` toàn mạch |

---

## 2. Sơ đồ Đấu nối Chân (Khớp cứng 100% `firmware/include/config.h`)

![Sơ đồ đấu nối mạch SmartRoom Mini chuẩn Wokwi](docs/so_do_mach_wokwi.png)

> *(Mở bản vector sắc nét tại `docs/so_do_mach_wokwi.svg` hoặc mở trực tiếp mô phỏng tương tác Wokwi tại `firmware/wokwi/diagram.json`)*

### 2.1. Bảng phân chân ESP32 DevKit V1 (30 pin)

| Linh kiện | Chân linh kiện | Chân ESP32 | Macro trong `config.h` | Nguồn & Chế độ |
| :--- | :--- | :---: | :--- | :--- |
| **DHT22** | `DATA` (`OUT`) | **GPIO 4** | `PIN_DHT22` | `VCC → 3V3`, `GND → GND` (Digital I/O) |
| **PIR HC-SR501** | `OUT` | **GPIO 27** | `PIN_PIR` | `VCC → VIN (5V)`, `GND → GND` (Digital IN) |
| **LDR (4 chân)** | `AO` | **GPIO 34** | `PIN_LDR_AO` | `VCC → 3V3`, `GND → GND` (**ADC1** — không dùng ADC2 vì bị khóa khi bật Wi-Fi) |
| **LCD 16x2 I2C** | `SDA` / `SCL` | **GPIO 21 / 22** | `PIN_LCD_SDA`, `PIN_LCD_SCL` | `VCC → VIN (5V)`, `GND → GND` (I2C, địa chỉ `0x27`) |
| **Đèn (Relay 1 / LED xanh)** | `IN1` / `LED+` | **GPIO 26** | `PIN_LIGHT_OUT` | Digital OUT (`HIGH = BẬT`); nối tiếp trở `200–220Ω` nếu dùng LED |
| **Quạt (Relay 2 / LED đỏ)** | `IN2` / `LED+` | **GPIO 25** | `PIN_FAN_OUT` | Digital OUT (`HIGH = BẬT`); nối tiếp trở `200–220Ω` nếu dùng LED |
| **Còi Active Buzzer 5V** | `I/O` (`S`) | **GPIO 18** | `PIN_BUZZER` | `VCC → 3V3/5V`, `GND → GND` (tránh GPIO 14 để không bíp khi boot) |
| **Nút bấm 1 (Đèn)** | 1 chân ↔ `GND` | **GPIO 32** | `PIN_BTN_LIGHT` | `INPUT_PULLUP` (nhả = `HIGH`, bấm = `LOW`) |
| **Nút bấm 2 (Quạt / Tắt còi)** | 1 chân ↔ `GND` | **GPIO 33** | `PIN_BTN_FAN` | `INPUT_PULLUP` (bấm ngắn = đảo Quạt; **giữ ≥ 2s** = tắt còi) |

> **Lưu ý tránh chân strapping:** Tuyệt đối không chuyển tải/cảm biến sang **GPIO 0, 2, 12, 15** để tránh ESP32 không nạp được code hoặc lỗi khởi động.

### 2.2. Kiểm tra 4 chi tiết phần cứng dễ sai trên mạch thật
1. **Chiều kích Relay:** Trong `config.h` đang để `RELAY_ON_LEVEL = HIGH`. Trên module Relay 2 kênh có jumper `H/L` → cắm jumper sang **`H`**. Nếu Relay chỉ có loại kích mức thấp (Active-LOW), báo cả nhóm để đồng bộ.
2. **Chiều kích Còi Buzzer:** Trong `firmware/src/hw_edge/actuators.cpp` đang cấu hình **`BUZZER_ON_LEVEL = LOW`** (phù hợp module còi 3 chân kích mức thấp của mạch thật TV1). Nếu còi của bạn là loại **kêu khi cấp `HIGH`**, kiểm tra lúc khởi động: nếu vừa cắm điện còi hú liên tục không tắt thì đổi `BUZZER_ON_LEVEL` thành `HIGH` và `BUZZER_OFF_LEVEL` thành `LOW` trong `actuators.cpp`.
3. **Chống sụt áp khi đóng Relay:** Khi 2 cuộn hút Relay 5V cùng đóng, dòng tăng đột ngột có thể làm ESP32 reset (`Brownout detector was triggered`). Hãy dùng cáp USB tốt / cổng USB 5V ≥ 1A–2A (hoặc cấp nguồn 5V riêng cho Relay/LCD nhưng **bắt buộc nối chung `GND`** với ESP32).
4. **Cân chỉnh cảm biến vật lý trước khi test:**
   - **LCD 16x2:** Nếu sáng đèn nền nhưng không thấy chữ → vặn biến trở màu xanh ở mặt sau mạch I2C để chỉnh độ tương phản; nếu vẫn trắng màn hình → kiểm tra lại địa chỉ `0x27` / `0x3F`.
   - **PIR HC-SR501:** Cần khoảng **30–60 giây** ổn định sau khi cấp nguồn; vặn biến trở thời gian giữ (`Time Delay`) về mức nhỏ nhất (xoay ngược chiều kim đồng hồ) để dễ test timeout.
   - **LDR 4 chân:** Mặc định `LDR_BRIGHT_IS_LOW_VOLTAGE = true` (càng sáng điện áp `AO` càng thấp → `light_pct` càng cao). Che tay vào LDR xem log Serial `L=` có giảm xuống `< 40%` hay không.

---

## 3. Chuẩn bị Mã nguồn (`dev`), Cấu hình Bảo mật & Nạp Firmware

### Bước 1: Kéo mã nguồn mới nhất từ nhánh `dev`
```powershell
git fetch --all --prune
git checkout dev
git pull origin dev
git log -n 3 --oneline
```
Xác nhận `HEAD` đã có commit đồng nhất mới nhất (`ebf0a59` trở lên).

### Bước 2: Tạo 2 file cấu hình cục bộ (KHÔNG commit lên Git)
Copy từ 2 file mẫu trong `firmware/include/`:
```powershell
copy firmware\include\secrets.h.example firmware\include\secrets.h
copy firmware\include\ca_cert.h.example firmware\include\ca_cert.h
```
1. Mở `firmware/include/secrets.h` và điền thông số thực tế (nhận `TB_ACCESS_TOKEN` và IP LAN máy chạy Docker ThingsBoard từ TV3):
   ```cpp
   #define WIFI_SSID       "Ten_WiFi_2.4GHz_Cua_Ban"   // ESP32 chi ho tro Wi-Fi 2.4GHz!
   #define WIFI_PASS       "Mat_Khau_WiFi"
   #define BACKUP_SSID     "Hotspot_4G_Du_Phong"       // Dung khi demo / Wi-Fi chinh mat mang
   #define BACKUP_PASS     "Mat_Khau_Hotspot"
   #define TB_HOST         "192.168.x.x"               // IP LAN may chay Docker ThingsBoard (khop SAN trong server.crt)
   #define TB_MQTTS_PORT   8883
   #define TB_ACCESS_TOKEN "DAN_ACCESS_TOKEN_SMARTROOM_NODE01"
   ```
   > **Quan trọng:** Nếu đổi sang mạng Wi-Fi/Hotspot khác làm IP máy chạy Docker ThingsBoard thay đổi, báo TV3 chạy lại `backend/certs/gen_certs.ps1` với IP mới và gửi lại `ca.crt` mới.
2. Mở `firmware/include/ca_cert.h` và dán toàn bộ nội dung file `backend/certs/ca.crt` (TV3 cung cấp, từ `-----BEGIN CERTIFICATE-----` đến `-----END CERTIFICATE-----`) vào giữa `R"EOF(` và `)EOF"`.

### Bước 3: Kiểm tra Backend & Frontend đã sẵn sàng (phối hợp TV3/TV4)
Trên máy chạy ThingsBoard Docker:
```powershell
docker compose up -d
```
- Đảm bảo ThingsBoard lên tại `http://<TB_HOST>:8080`, đã import:
  - `backend/thingsboard/device_profile.json` (`inactivityTimeout = 20000 ms`)
  - `backend/thingsboard/rule_chains/smartroom_root_rule.json` *(bản mới nhất đã hỗ trợ `temp_alarm` động)*
  - `web/dashboards/smartroom_main_dashboard.json` *(bản mới nhất đã đồng nhất miền ngưỡng & vá lỗi tooltip)*
- Hoặc mở giao diện Web độc lập tại `web/` bằng `npm run dev` → truy cập `http://127.0.0.1:5173/`.

### Bước 4: Biên dịch, nạp code lên ESP32 & mở Serial Monitor
```powershell
cd firmware
pio run -t upload
pio device monitor -b 115200
```
*(Nếu máy cài PlatformIO qua Python thì thay `pio` bằng `python -m platformio`)*.

---

## 4. Kịch bản Kiểm thử Đầy đủ 12 Chức năng trên Mạch Thật (TC0 – TC11)

> **Ghi chú:** Hãy kiểm thử lần lượt từng mục và đánh dấu `[x]` vào checklist. Nếu có lỗi, xem ngay Mục 6 (Xử lý sự cố).

### Phần A — Khởi động & Cảm biến tại chỗ

- [ ] **TC0 — Khởi động an toàn & LittleFS:**
  - **Thao tác:** Cắm cáp USB / bấm nút `EN` (Reset) trên ESP32.
  - **Kỳ vọng:**
    - Còi Buzzer **im tuyệt đối** lúc khởi động.
    - Serial Monitor hiện đầy đủ:
      - `=== SmartRoom Mini IoT (IT4735) - Booting ===`
      - `[TV1] hw_edge san sang`
      - `[TV2][CFG] Nguong khoi dong: fanOn=32.0 fanOff=30.0 alarm=38.0 light=40 timeout=60s`
      - `[TV2][BUF] LittleFS san sang, dang co ... ban tin cho gui bu`
      - `[TV2][NET] Task mang da chay tren Core 0`
    - LCD 16x2 hiện dòng 1 `T:xx.x H:xx L:xx`, dòng 2 `D:OFF Q:OFF  OFF` (sau khi vào MQTTS sẽ đổi thành `ONL`).

- [ ] **TC1 — Đọc cảm biến thời gian thực (chu kỳ 2s) & LCD không chớp:**
  - **Thao tác:** Quan sát Serial & LCD 10 giây; hà hơi nhẹ vào `DHT22`, lấy tay che `LDR`, vẫy tay trước `PIR`.
  - **Kỳ vọng:**
    - Log `[TV1][SENS] T=..C H=..% L=..% (raw ..) M=0/1` cập nhật đều mỗi 2 giây.
    - Hà hơi vào `DHT22` → độ ẩm/nhiệt độ tăng (không báo `NaN`).
    - Che tay `LDR` → `L=` giảm xuống `< 40%`; soi đèn điện thoại → `L=` tăng `> 60%`.
    - Vẫy tay trước `PIR` → `M=1` ngay lập tức.
    - LCD cập nhật mượt mỗi 1 giây, **không chớp màn hình**.

---

### Phần B — 4 Luật Tự động hóa & 2 Nút bấm Vật lý

- [ ] **TC2 — Luật 1: Đèn tự động (`PIR = 1` & `LDR < 40%` & Timeout `60s`):**
  - **Thao tác:**
    1. Che kín `LDR` để `L < 40%` (phòng tối) rồi vẫy tay trước `PIR` (`M=1`).
    2. Đứng yên / che `PIR` không tạo chuyển động trong > 60 giây *(mẹo demo: có thể chỉnh `timeout_s = 15` từ Web để test nhanh)*.
    3. Soi sáng `LDR` (`L > 50%`) rồi vẫy tay trước `PIR`.
  - **Kỳ vọng:**
    1. Relay 1 đóng / LED xanh sáng, LCD hiện `D:ON`, Web cập nhật `Đèn: Đang bật`.
    2. Sau `timeout_s`, Đèn tự tắt (`D:OFF`), Web cập nhật `Đèn: Đang tắt`.
    3. Phòng đủ sáng → Đèn **không** tự bật.

- [ ] **TC3 — Nút bấm 1 (`BTN1` – GPIO32) & Manual Override 120s:**
  - **Thao tác:**
    1. Trong phòng tối (`L < 40%`), kích `PIR` cho Đèn tự bật.
    2. Bấm `BTN1` để chủ động tắt Đèn.
    3. Vẫy tay trước `PIR` ngay sau đó.
  - **Kỳ vọng:**
    - Serial hiện `[TV1][BTN1] Den -> OFF`, Đèn tắt ngay `< 0.2s`, Web đổi `Đèn: Đang tắt`.
    - Vẫy tay lại trong vòng 120s → Đèn **vẫn giữ tắt** (Manual Override tôn trọng thao tác người dùng).

- [ ] **TC4 — Luật 2: Quạt tự động có Hysteresis (`> 32°C` bật, `< 30°C` tắt):**
  - **Thao tác:** Dùng máy sấy tóc (chế độ ấm nhẹ, giữ khoảng cách an toàn) hoặc nguồn nhiệt nhẹ làm ấm `DHT22` vượt `32°C`, rồi để nguội dần qua vùng `31°C` xuống dưới `30°C`. *(Hoặc tạm hạ ngưỡng `temp_fan_on = 28, temp_fan_off = 26` từ Web nếu trời lạnh)*.
  - **Kỳ vọng:**
    - Nhiệt độ `> temp_fan_on` → Relay 2 đóng / LED đỏ sáng, LCD `Q:ON`, Web `Quạt: Đang bật`.
    - Nhiệt độ hạ về giữa `temp_fan_off .. temp_fan_on` (vd `31°C`) → Quạt **vẫn chạy** (chống bật/tắt chập chờn).
    - Nhiệt độ `< temp_fan_off` → Quạt tự tắt (`Q:OFF`).

- [ ] **TC5 — Nút bấm 2 (`BTN2` – GPIO33) bấm ngắn:**
  - **Thao tác:** Khi nhiệt độ bình thường (`< 30°C`), bấm ngắn `BTN2` (< 2 giây).
  - **Kỳ vọng:** Serial hiện `[TV1][BTN2] Quat -> ON`, Quạt bật ngay và giữ bật trong 120s (`Manual Override`), Web đổi `Quạt: Đang bật`. Bấm ngắn lần nữa → Quạt tắt.

- [ ] **TC6 — Luật 4: Cảnh báo quá nhiệt (`> 38°C`) & giữ `BTN2` 2s tắt còi:**
  - **Thao tác:**
    1. Làm ấm `DHT22` vượt `38°C` *(hoặc tạm đặt `temp_alarm = 32` trên Web để test an toàn hơn)*.
    2. Khi còi đang hú, **nhấn giữ `BTN2` ≥ 2 giây**.
    3. Để `DHT22` nguội xuống `≤ temp_alarm - 3°C` (`≤ 35°C`).
  - **Kỳ vọng:**
    1. Serial `[TV1][LUAT4] Qua nhiet ...`, **Quạt ép bật** (kể cả khi đang tắt Auto / đang Manual Override) + **Còi hú** + Web hiện Alarm **`Quá nhiệt` (`MAJOR`)**.
    2. Giữ `BTN2` ≥ 2s → Serial `[TV1][BTN2] Giu 2s -> Tat coi`, **Còi im ngay**, **Quạt vẫn chạy** để làm mát.
    3. Hạ xuống `≤ 35°C` → Serial `[TV1][LUAT4] Het qua nhiet`, Alarm `Quá nhiệt` trên Web tự chuyển `Đã đóng` (`Clear`).

---

### Phần C — Mạng MQTTS TLS `8883`, RPC 2 chiều, Ngưỡng từ xa & Chống trộm

- [ ] **TC7 — Kết nối Wi-Fi, NTP UTC & MQTTS TLS `8883` xác minh CA:**
  - **Thao tác:** Cấp điện ESP32 trong vùng phủ Wi-Fi có Internet và kết nối được tới máy chạy Docker ThingsBoard.
  - **Kỳ vọng:**
    - Serial lần lượt hiện:
      - `[TV2][WIFI] Da vao "<SSID>" | IP ESP32=...`
      - `[TV2][NTP] Da dong bo gio UTC: ...`
      - `[TV2][MQTTS] Ket noi TLS thanh cong sau ... ms (lan 1, da xac minh CA)`
    - LCD dòng 2 đổi `OFF` → **`ONL`**.
    - Trên Web Dashboard: thẻ *Kết nối thiết bị* báo **`Online`**, `Firmware: 1.0.0`, biểu đồ 4 cảm biến nhảy đều mỗi 5 giây theo múi giờ **`UTC+7`**, di chuột lên biểu đồ hiện tooltip giờ `UTC+7` chính xác.

- [ ] **TC8 — Điều khiển RPC 2 chiều từ Web (độ trễ ≤ 2 giây):**
  - **Thao tác:** Trên Web Dashboard, lần lượt bật/tắt 4 công tắc **Đèn**, **Quạt**, **Away**, **Auto**.
  - **Kỳ vọng:**
    - Trong `≤ 2 giây`, Relay/LED tương ứng trên mạch ESP32 đóng/ngắt ngay.
    - Serial hiện `[TV2][RPC] setLight(true) -> da ap dung xuong phan cung`.
    - Công tắc trên Web chỉ xác nhận (`"Đèn · Đã bật."`) sau khi ESP32 gửi ngược `Client Attributes`.
    - Bấm nút vật lý `BTN1`/`BTN2` trên mạch → công tắc trên Web cũng tự cập nhật đồng bộ theo.

- [ ] **TC9 — Luật 3: Báo động chống trộm (`Away Mode`) & Đổi ngưỡng từ xa (NVS):**
  - **Thao tác:**
    1. Trên Web bật công tắc **`Away`** → chờ 1s rồi vẫy tay trước `PIR`.
    2. Bấm nút **`Tắt còi`** trên Web (hoặc giữ `BTN2` 2s).
    3. Bấm **`Ack`** / **`Clear`** trên bảng *Nhật ký cảnh báo*, sau đó tắt **`Away`**.
    4. Vào mục **Ngưỡng tự động** trên Web, thử nhập sai `temp_fan_on = 19` (bị chặn bởi miền `[20..50]`), sau đó nhập ngưỡng hợp lệ (vd `temp_fan_on = 31`, `timeout_s = 15`) → bấm **Lưu ngưỡng**.
    5. Rút điện ESP32 cắm lại (Reset).
  - **Kỳ vọng:**
    - Khi `Away = ON` + `PIR = 1` → Còi hú ngay + Web hiện Alarm **`Xâm nhập` (`CRITICAL`)** + nút `Tắt còi` sáng lên.
    - Bấm `Tắt còi` → còi trên mạch tắt ngay (`"Còi báo · Đã tắt."`).
    - Sau khi bấm *Lưu ngưỡng* → Serial hiện `[TV2][CFG] Ap dung nguong moi: ...`; sau khi rút điện cắm lại vẫn đọc đúng ngưỡng vừa lưu từ **NVS** (`[TV2][CFG] Nguong khoi dong: ...`).

---

### Phần D — Tự chủ khi mất mạng (`Edge Mode`), Hotspot 4G dự phòng & Lưu đệm gửi bù LittleFS

- [ ] **TC10 — Ngắt Internet / Tắt Wi-Fi (`Edge Mode` + Lưu đệm LittleFS):**
  - **Thao tác:** Tắt bộ phát Wi-Fi (hoặc tắt router / rút mạng máy chạy ThingsBoard) trong khoảng **1–2 phút**. Trong lúc mất mạng, bấm `BTN1`, `BTN2` và thử kích hoạt Luật 1 / Luật 2.
  - **Kỳ vọng:**
    - LCD chuyển sang **`OFF`**; Web Dashboard chuyển **`Offline`** sau ~20–25 giây (`inactivityTimeout = 20s`).
    - Bấm `BTN1`/`BTN2` và 4 luật tự động vẫn hoạt động mượt (`< 0.2s`), **không hề bị đơ**.
    - Serial hiện `[TV2][BUF] Mat mang -> luu dem LittleFS (1/100)`, `(2/100)`... đều đặn mỗi 5 giây (tối đa 100 gói).
    - Nếu tắt Wi-Fi chính quá 15 giây, Serial hiện tự chuyển sang **`BACKUP_SSID` (Hotspot 4G dự phòng)**.

- [ ] **TC11 — Khôi phục mạng, Exponential Backoff & Xả bù nối liền biểu đồ:**
  - **Thao tác:** Bật lại Wi-Fi / bật lại ThingsBoard (`docker compose start`).
  - **Kỳ vọng:**
    - Serial hiện chuỗi thử lại **Exponential Backoff** (`2s → 4s → 8s → 16s → max 30s`) rồi kết nối lại TLS `8883` thành công mà **không cần bấm Reset ESP32**.
    - LCD chuyển lại **`ONL`**, Web chuyển **`Online`**.
    - Serial hiện xả bù dần mỗi 200ms: `[TV2][BUF] Da gui bu 1 goi, con lai ... goi` cho đến khi còn `0`.
    - Ô **`Gói chờ gửi bù`** trên Web tự cập nhật về **`0`** ngay sau khi xả xong.
    - Mở biểu đồ trên Web: **các điểm đo trong lúc mất mạng xuất hiện đầy đủ theo đúng mốc giờ `UTC+7` quá khứ, đường biểu đồ nối liền không bị đứt đoạn**.

---

## 5. Mốc Chạy thử Liên tục 24–72 giờ (Nghiệm thu NFR-04 & Mục #12)

Sau khi 12 kịch bản TC0–TC11 đều **PASS**, đặt mạch chạy ổn định liên tục **24–72 giờ** kết nối tới ThingsBoard Docker của TV3. Kết thúc đợt chạy, TV3 chạy lệnh tổng hợp độ tin cậy tự động:

```powershell
python backend/tests/reliability_summary.py --from-api --duration-hours 24 --expected-interval 5 --interventions 0
```

Ghi kết quả (tỷ lệ bản tin nhận đủ ≥ 98%, thời gian chạy liên tục, số lần can thiệp thủ công = 0) vào `docs/testing/test_results_and_error_log.md` và hoàn tất Mục #12 trong `docs/security/security_checklist_12.md`.

---

## 6. Bảng Xử lý Sự cố Thường gặp trên Mạch Thật (Troubleshooting)

| Triệu chứng gặp phải | Nguyên nhân thường gặp | Cách khắc phục nhanh |
| :--- | :--- | :--- |
| **Không nạp được code / Không thấy cổng COM** | Thiếu driver CH340/CP2102 hoặc dùng cáp sạc không có lõi Data | Cài driver CH340, đổi cáp USB Data; giữ nút `BOOT` trên ESP32 lúc `Connecting...` |
| **ESP32 tự reset khi bật Relay (`Brownout`)** | Nguồn USB yếu, sụt áp 5V khi cuộn hút Relay đóng | Đổi cổng USB 5V ≥ 1A–2A / cáp ngắn dày, hoặc cấp nguồn 5V ngoài cho Relay (chung `GND`) |
| **LCD sáng đèn nền nhưng không có chữ** | Biến trở tương phản chưa chỉnh hoặc địa chỉ I2C là `0x3F` | Vặn biến trở xanh sau module I2C; nếu vẫn không lên kiểm tra lại `SDA=21, SCL=22` và `LCD_I2C_ADDR` |
| **Serial báo `[TV1][WARN] Doc DHT22 that bai`** | Lỏng dây `GPIO 4` / cấp nhầm chân hoặc DHT22 chưa ổn định | Kiểm tra đúng thứ tự chân `VCC(3V3) - DATA(GPIO4) - GND`, rút cắm chắc dây jumper |
| **Còi kêu liên tục ngay khi vừa cắm điện** | Mua nhầm loại Buzzer kích mức `HIGH` trong khi code đặt `LOW` | Đổi `BUZZER_ON_LEVEL` / `BUZZER_OFF_LEVEL` trong `firmware/src/hw_edge/actuators.cpp` |
| **MQTTS báo `rc=-2` (lỗi TCP/TLS)** | Sai `TB_HOST`, tường lửa Windows chặn cổng `8883`, Docker chưa bật, hoặc IP LAN đổi khác SAN trong `server.crt` | Kiểm tra `docker ps` (`healthy`), mở Firewall inbound port `8883`, xác nhận IP LAN khớp SAN `server.crt` và `ca_cert.h` khớp `ca.crt` |
| **MQTTS báo `rc=4` hoặc `rc=5`** | Sai `TB_ACCESS_TOKEN` trong `firmware/include/secrets.h` | Copy lại đúng Access Token của `SmartRoom_Node01` từ TV3 |
| **Web báo `Offline` dù ESP32 đang chạy** | Mất Wi-Fi, sai `TB_HOST`, hoặc `inactivityTimeout` chưa cấu hình | Xem LCD đang hiện `ONL` hay `OFF` và đọc log `[TV2][WIFI]` / `[TV2][MQTTS]` trên Serial |
