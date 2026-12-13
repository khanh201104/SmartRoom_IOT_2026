# Nhật ký triển khai TV1 — Phần cứng & Tự động hóa tại biên

> SmartRoom Mini — IT4735 (IoT và Ứng dụng, HUST). Người phụ trách: Dũng (TV 1).
> Mục đích: ghi lại từng bước làm, lý do kỹ thuật, lỗi gặp phải và cách sửa — dùng để ôn và trả lời khi bảo vệ đồ án.
> Nhánh: `feat/tv1-hw-edge` → PR vào `dev` (TV 3 duyệt).

## Trạng thái hiện tại (cập nhật 2026-12-13)

| Bước | Trạng thái |
|---|---|
| 0. Khảo sát repo | ✅ Xong |
| 1. Cài PlatformIO + Wokwi, `pio run` | ✅ `pio run` SUCCESS (RAM 16 %, Flash 88 %); ⏳ Wokwi chưa chạy thử |
| 2–5. Code `actuators` / `auto_edge` / `sensors` / `lcd_display` | ✅ Xong, test logic trên PC 34/34 pass, đã push |
| 6. `diagram.json` theo mạch thật | ✅ Viết xong, ⚠️ chưa mở Wokwi kiểm tra tên chân |
| 7. Kịch bản test 4 luật trên Wokwi + danh sách ảnh `screenshots/` | ✅ TC0–TC6 chạy xong, đủ 14 ảnh; TC7 (luật 3) chờ tích hợp |
| 8. Lắp mạch thật (checklist từng module, quét địa chỉ I2C LCD) | 🔄 Đã có phần cứng; hướng dẫn B0–B10 ở [HUONG_DAN_LAP_MACH.md](HUONG_DAN_LAP_MACH.md); ✅ B1 nạp code (COM5), ✅ B2–B3 LCD, ✅ B4 DHT22, ✅ B5 LDR, ✅ B6 PIR + luật 1 (D:ON), ✅ B7 nút; ✅ B8 relay + LED, ✅ B9 còi (luật 4 chờ nguồn nóng); 🔄 B10: 6 ảnh mạch thật + Serial; TC2/TC3/TC4/TC6 quay video |
| 9. Mở PR `feat/tv1-hw-edge` → `dev` (TV 3 duyệt) | ✅ PR #2 đã merge; 12 commit tài liệu sau đó + hướng dẫn test chưa vào `dev` → mở PR mới sau khi test tích hợp |
| 10. Test tích hợp mạch thật (code `dev` gồm TV2/TV3/TV4) | 🔄 Đã gộp `dev` vào nhánh TV1, build OK, test logic 34/34; viết [HUONG_DAN_TEST_MACH_THAT.md](HUONG_DAN_TEST_MACH_THAT.md); chờ cắm mạch + `secrets.h`/`ca_cert.h` thật |

**Việc tiếp theo:** xem mục "Việc còn lại đến khi hoàn thành" ngay dưới. Hạn demo: thứ Năm 17/12/2026.

### Việc còn lại đến khi hoàn thành (lập 2026-12-10)

**A. TV1 tự làm được — xong trước Thứ Bảy 12/12**
- [ ] A1. Quay video demo TC2 (che LDR + vẫy → đèn bật; ra khỏi tầm PIR 60 s → tắt; phòng sáng + vẫy → không bật) và TC3 (đang bật, bấm nút 1 tắt, vẫy tiếp → không tự bật lại). Chụp kèm 3–4 khung hình chính → `screenshots/real_*.jpg`.
- [ ] A2. Mượn máy sấy → TC4 (quạt bật > 32 °C, giữ bật 30–32 °C, tắt < 30 °C) và TC6 (> 38 °C còi + quạt, giữ nút 2 tắt còi, ≤ 35 °C hết quá nhiệt). Video + ảnh + ảnh Serial `[LUAT4]`.
- [ ] A3. Cấp **nguồn 5 V riêng** cho relay + PIR (adapter jack DC của đế hoặc củ sạc), GND chung. Bắt buộc trước khi chạy liên tục 24–72 h — USB laptop đã gây brownout ở B8 và laptop ngủ sẽ cắt nguồn.
- [ ] A4. Cố định mạch: dán nhãn thanh 5V/3V3, gom dây, kiểm vít cầu đấu relay; chụp lại ảnh toàn mạch gọn để vào báo cáo.
- [ ] A5. Vẽ **sơ đồ đấu nối mạch thật** (khác `diagram.json` ở nguồn: khối 2×2 của đế, 2 thanh nguồn breadboard) cho mục "Sơ đồ kết nối" của báo cáo.
- [ ] A6. Gửi TV 3 nội dung phần TV1 cho `docs/testing/test_results_and_error_log.md` (Error Log: LCD 3.3 V, cột V của đế, ký tự rác, PIR M=1, brownout, cầu đấu vít, thanh nguồn chưa có 5 V, LED hỏng) — `docs/` là của TV 3, TV1 không tự sửa.

**B. Tích hợp — phụ thuộc TV 2 / TV 3, mục tiêu 12–14/12**
- [x] B1. PR #2 đã được TV 3 merge vào `dev` (cùng PR #3 TV2, PR #4 TV4). Gộp `dev` vào nhánh TV1 ngày 13/12.
- [ ] B2. Nhận từ TV 2/TV 3: WiFi thật, địa chỉ ThingsBoard, access token, `ca_cert.h` → điền `secrets.h` (không commit), nạp mạch → LCD hiện `ONL`, Serial MQTTS kết nối OK.
- [ ] B3. Kiểm 2 chiều: telemetry lên ThingsBoard mỗi 5 s; bấm nút/luật đổi trạng thái → Client Attributes `light_on/fan_on/source` cập nhật ngay (`state_dirty`); RPC từ Web `setLight`, `setFan`, `setAutoMode`, `silenceBuzzer` → relay/LED phản hồi, `source = "remote"`.
- [ ] B4. TC7 — luật 3 chống trộm: Web bật `setAwayMode` + vẫy tay → còi kêu + Alarm `CRITICAL`; luật 4 → Alarm `MAJOR`, tự Clear khi ≤ 35 °C.
- [ ] B5. Ngưỡng từ Web (Shared Attributes `temp_fan_on/temp_fan_off/temp_alarm/light_th/timeout_s`) → mạch đổi hành vi theo (ví dụ hạ `temp_alarm` để demo luật 4 không cần máy sấy).
- [ ] B6. Kịch bản mất mạng: tắt WiFi → LCD `OFF`, 4 luật vẫn chạy, Serial đệm LittleFS → bật lại WiFi → gửi bù, LCD `ONL`.
- [ ] B7. Chạy liên tục **24–72 h** (cần A3) để TV 3 chạy `reliability_summary.py` lấy số liệu Mục #12. Phải bắt đầu **muộn nhất 14/12**.

**C. Chuẩn bị bảo vệ — 15–16/12**
- [ ] C1. Gửi TV 4 nội dung slide phần TV1 (~2,5 phút): phần cứng + bảng chân, 4 luật biên, ảnh/video mạch thật, 2–3 lỗi tiêu biểu & cách sửa.
- [ ] C2. Ôn §6 "Câu hỏi dự kiến khi bảo vệ" + §2 lý do chọn chân.
- [ ] C3. Tổng duyệt demo với cả nhóm; mang theo nguồn 5 V riêng, cáp USB dự phòng, dây dự phòng, LED dự phòng (đã từng hỏng 1 LED đỏ).
- [ ] C4. Sau khi merge: cập nhật bảng trạng thái, commit cuối `[TV1] ...`.

Ký hiệu bằng chứng: **[ĐÃ KIỂM]** = đã chạy/đọc thấy; **[SUY RA]** = suy luận từ bằng chứng; **[CHƯA KIỂM]** = chưa chạy được.

---

## 1. Phạm vi của TV1

| Hạng mục | File |
|---|---|
| Đọc cảm biến DHT22 / PIR / LDR | `firmware/src/hw_edge/sensors.cpp` |
| Đèn / Quạt / Còi + 2 nút bấm | `firmware/src/hw_edge/actuators.cpp` |
| LCD 16x2 I2C | `firmware/src/hw_edge/lcd_display.cpp` |
| `hw_init`/`hw_loop`, hàm `hw_set_*` cho RPC, 4 luật tự động | `firmware/src/hw_edge/auto_edge.cpp` |
| Mô phỏng | `firmware/wokwi/diagram.json`, `firmware/wokwi/wokwi.toml` |

Chỉ đọc, không tự sửa: `firmware/include/*.h`, `firmware/src/main.cpp`, `firmware/platformio.ini` (khóa cứng, đổi phải cả nhóm duyệt), `net_mqtt/` (TV 2), `backend/`, `docs/` (TV 3), `web/` (TV 4).

Giao tiếp với TV 2 qua biến dùng chung `g_ctx` (`SystemContext` trong `state.h`):
- TV1 **ghi** `g_ctx.sensor.*` (temp, hum, light_pct, motion) và `g_ctx.device.*` (light_on, fan_on, buzzer_on…).
- TV2 **đọc** để gửi telemetry; khi nhận RPC thì gọi `hw_set_light/fan/away/auto`, `hw_silence_buzzer`.
- Mỗi lần trạng thái đổi: cập nhật GPIO + ghi `last_source` (`"auto"` / `"local_button"` / `"remote"`) + đặt `state_dirty = true` → TV2 đẩy Client Attributes ngay.

---

## 2. Phần cứng thực tế & bảng chân

| Thiết bị | GPIO (macro trong `config.h`) | Ghi chú đấu nối |
|---|---|---|
| ESP32 DevKit V1 30 chân (CH340) + đế S-V-G | — | Logic 3.3 V, toàn bộ tải 5 V DC, **không** dùng 220 V |
| DHT22 (3 chân, có sẵn trở kéo lên) | 4 (`PIN_DHT22`) | VCC 3.3 V |
| PIR HC-SR501 | 27 (`PIN_PIR`) | VCC 5 V, OUT ra 3.3 V nên nối thẳng ESP32 |
| LDR module 4 chân (LM393) | 34 (`PIN_LDR_AO`) | **Bắt buộc dùng chân AO**; GPIO34 là ADC1 |
| LCD 1602 I2C | SDA 21 / SCL 22, địa chỉ 0x27 | Không hiện chữ → thử 0x3F, chỉnh biến trở tương phản |
| Nút 1 — Đèn | 32 (`PIN_BTN_LIGHT`) | `INPUT_PULLUP`, nút nối xuống GND |
| Nút 2 — Quạt / tắt còi | 33 (`PIN_BTN_FAN`) | Bấm ngắn = đảo quạt; giữ 2 s = tắt còi |
| Đèn = Relay kênh 1 + LED xanh lá + trở 200 Ω | 26 (`PIN_LIGHT_OUT`) | Jumper relay đặt **H** (khớp `RELAY_ON_LEVEL HIGH`) |
| Quạt = Relay kênh 2 + LED đỏ + trở 200 Ω | 25 (`PIN_FAN_OUT`) | như trên |
| Còi chủ động | 18 (`PIN_BUZZER`) | **Kích mức THẤP**: LOW = kêu, HIGH = tắt |

### Lý do chọn chân (hay bị hỏi khi bảo vệ)
- **LDR ở GPIO34 (ADC1), không dùng ADC2:** trên ESP32, khi Wi-Fi hoạt động thì driver Wi-Fi chiếm ADC2 nên `analogRead` trên ADC2 lỗi. GPIO34 còn là chân chỉ-vào, hợp với cảm biến.
- **Tránh chân strapping 0, 2, 12, 15:** các chân này quyết định chế độ khởi động; nối tải vào có thể làm ESP32 không boot hoặc không nạp được code.
- **I2C 21/22:** chân I2C mặc định của ESP32 Arduino core; LCD chỉ tốn 2 dây.
- **Nút dùng `INPUT_PULLUP`:** dùng trở kéo lên nội, không cần trở ngoài; nhả = HIGH, bấm = LOW.
- **Trở 200 Ω cho LED:** (3.3 V − ~2.0 V) / 200 Ω ≈ 6.5 mA, nằm trong giới hạn an toàn của một chân GPIO (khuyến nghị dưới ~12 mA mỗi chân) mà LED vẫn đủ sáng. **[SUY RA]** LED xanh lá loại 3 V sẽ sáng mờ hơn LED đỏ vì sụt áp lớn hơn.

---

## 3. Kiến trúc chương trình

- `main.cpp` (khóa cứng): `setup()` gọi `hw_init(&g_ctx)` rồi `net_init(&g_ctx)`; `loop()` gọi liên tục `hw_loop()` + `net_loop()`.
- **Non-blocking hoàn toàn:** không dùng `delay()` trong vòng lặp; mọi chu kỳ đo bằng `millis()`:
  - PIR: đọc mỗi vòng lặp (phản hồi tức thì).
  - DHT22 + LDR: 2 s (`SENSOR_READ_INTERVAL_MS`) — DHT22 không đọc nhanh hơn ~2 s được.
  - LCD: 1 s (`LCD_REFRESH_INTERVAL_MS`).
  - Debounce: 50 ms; giữ nút: 2 s; manual override: 120 s.
- **Lý do không dùng `delay()`:** `hw_loop` và `net_loop` chạy chung một luồng. Nếu `delay()`, MQTT không giữ được kết nối (keepalive), không nhận RPC kịp và nút bấm bị trễ.
- Thứ tự trong `hw_loop()`: đọc cảm biến → đọc nút → chạy 4 luật → xuất GPIO → cập nhật LCD.

### 3.1. Bức tranh toàn dự án (để trả lời "hệ thống này giải quyết gì?")

**Bài toán:** mô hình một phòng thông minh (tải 5 V DC, không đụng điện 220 V):
1. Tự làm việc lặp lại: có người + trời tối → bật đèn; nóng → bật quạt.
2. Bảo vệ an toàn: vắng nhà mà có người → hú còi; quá nóng → còi + quạt.
3. Chủ nhà xem và điều khiển từ xa qua Web.
4. Mất Internet vẫn chạy (luật nằm ngay trên ESP32).

| Thành phần | Ai | Chức năng |
|---|---|---|
| ESP32 — phần cứng & luật tại chỗ | **TV1** | Đọc cảm biến, LCD, 2 nút, 4 luật, bật/tắt đèn/quạt/còi ("bộ não tại chỗ") |
| ESP32 — mạng | TV2 | Wi-Fi + MQTTS 8883 (TLS, kiểm CA), telemetry 5 s, nhận RPC/ngưỡng, lưu đệm LittleFS khi mất mạng rồi gửi bù |
| ThingsBoard (Docker) | TV3 | Lưu lịch sử ≥ 30 ngày, lọc gói sai, sinh Alarm, chuyển lệnh Web → thiết bị, đăng nhập JWT |
| Web Dashboard | TV4 | Xem số đo + biểu đồ (UTC+7), công tắc 2 chiều, chỉnh ngưỡng, xem cảnh báo, online/offline |

**Web làm được gì:**
- Giám sát nhiệt độ/độ ẩm/ánh sáng/chuyển động mỗi 5 s + biểu đồ lịch sử.
- Công tắc Đèn, Quạt, Away Mode, Auto Mode, Tắt còi (RPC `setLight`, `setFan`, `setAwayMode`, `setAutoMode`, `silenceBuzzer`). Công tắc **chỉ đổi màu khi ESP32 báo lại trạng thái thật** (Client Attributes, ≤ 2 s) → Web không bao giờ hiện sai.
- Hiện `source`: `auto` / `local_button` / `remote` — biết ai vừa đổi.
- Chỉnh ngưỡng (Shared Attributes `temp_fan_on`, `temp_fan_off`, `temp_alarm`, `light_th`, `timeout_s`).
- Cảnh báo: **CRITICAL** = đột nhập khi Away Mode; **MAJOR** = quá nhiệt > 38 °C (tự xóa khi ≤ 35 °C).

**5 luồng chính:**
1. **Giám sát (lên):** cảm biến → TV1 ghi `g_ctx.sensor` → TV2 đóng JSON mỗi 5 s → MQTTS → ThingsBoard lọc + lưu → Web vẽ.
2. **Tự động tại chỗ:** cảm biến → 4 luật (TV1) → GPIO → `state_dirty = true` → TV2 gửi trạng thái → Web cập nhật (`source = "auto"`).
3. **Điều khiển từ Web (xuống rồi xác nhận lên):** Web → RPC → ThingsBoard → TV2 → `hw_set_light(..., "remote")` (TV1) → GPIO + manual override 120 s → `state_dirty` → Web mới đổi màu.
4. **Cảnh báo:** TV1 bật còi ngay tại phòng (không chờ server); Rule Chain của TV3 xét **cùng điều kiện** trên telemetry → Alarm → Web. Còi và Alarm luôn khớp.
5. **Edge Mode:** mất Wi-Fi → LCD `OFF`, luật + nút vẫn chạy → TV2 lưu telemetry kèm giờ UTC vào LittleFS (≤ 100 bản tin ≈ 8 phút) → có mạng gửi bù đúng mốc thời gian → biểu đồ không bị đứt.

**Thứ tự ưu tiên điều khiển:** (1) An toàn — quá nhiệt ép bật quạt, luật 3/4 chạy cả khi tắt Auto; (2) Con người — nút/Web làm luật nhường 120 s; (3) Luật tự động.

### 3.2. Biến dùng chung `g_ctx` (`state.h`) và biến riêng của TV1

| Nhóm | Biến | Ý nghĩa |
|---|---|---|
| `sensor` (TV1 ghi, TV2 đọc) | `temp`, `hum`, `dht_valid` | °C, %; `dht_valid = false` khi DHT22 lỗi → luật 2/4 bỏ qua |
| | `light_pct` | 0–100 % (100 = sáng nhất), trung bình 5 mẫu, mỗi 2 s |
| | `motion`, `last_motion_ms` | PIR đọc mỗi vòng lặp; mốc thấy người cuối → tính 60 s tắt đèn |
| `device` (hai bên) | `light_on`, `fan_on`, `buzzer_on` | Trạng thái logic, `actuators_apply()` xuất ra GPIO |
| | `auto_mode` | `false` → luật 1, 2 nghỉ; luật 3, 4 vẫn chạy |
| | `away_mode` | Chỉ bật qua RPC từ Web (không có nút cục bộ) |
| | `manual_*_override`, `manual_*_until_ms` | Người bấm tay → luật nhường 120 s |
| | `is_online` | TV2 đặt; LCD hiện `ONL`/`OFF` |
| | `state_dirty` | TV1 đặt `true` khi trạng thái đổi → TV2 gửi Client Attributes ngay |
| | `last_source` | `"auto"` / `"local_button"` / `"remote"` |
| | `offline_buffered_count` | Số bản tin TV2 đang giữ (≤ 100) |
| `cfg` (Web đổi được) | `temp_fan_on=32`, `temp_fan_off=30`, `temp_alarm=38`, `light_dark_th=40`, `no_motion_timeout_s=60` | Ngưỡng các luật |
| Riêng `auto_edge.cpp` | `g_overheat` | Đã chốt quá nhiệt: bật > 38 °C, chỉ xóa ≤ 35 °C (vùng trễ 3 °C) |
| | `g_alarm_silenced` | Người dùng đã tắt còi trong đợt báo động này; tự nạp lại khi hết báo động |

Mọi thay đổi thiết bị đều đi qua `hw_set_light` / `hw_set_fan` / `set_buzzer` → cùng làm 3 việc: cập nhật GPIO, ghi `last_source`, đặt `state_dirty = true`.

**Test trên Wokwi (không server) chứng minh luồng 2 và 5**; luồng 1, 3, 4 và luật 3 (TC7) test ở buổi tích hợp cả nhóm.

---

## 4. Bốn luật tự động tại biên (chạy cả khi mất mạng, `is_online == false`)

| Luật | Điều kiện | Hành động | Ghi chú |
|---|---|---|---|
| 1. Đèn tự động | `auto_mode` và `motion == 1` và `light_pct < 40` | Bật đèn | Tắt sau 60 s không có chuyển động; bỏ qua khi đang manual override |
| 2. Quạt có trễ (hysteresis) | `auto_mode` và `temp > 32` | Bật quạt | Chỉ tắt khi `temp < 30`. Khoảng 30–32 °C giữ nguyên trạng thái → tránh relay bật/tắt liên tục |
| 3. Chống trộm | `away_mode` và `motion == 1` | Bật còi | Backend sinh Alarm CRITICAL |
| 4. Quá nhiệt | `temp > 38` | Bật quạt + còi | Backend sinh Alarm MAJOR, tự Clear khi `temp <= 35` |

**Ý nghĩa Edge Mode (điểm cộng khi bảo vệ):** logic an toàn nằm ngay trên ESP32, nên khi mất Wi-Fi/server phòng vẫn tự bật quạt và báo động; server chỉ dùng để giám sát và cấu hình ngưỡng.

**Manual override:** khi người dùng bấm nút hoặc điều khiển từ Web, luật tự động tạm dừng 120 s cho thiết bị đó; nếu không, luật sẽ đảo lại ngay lựa chọn của người dùng.

---

## 5. Nhật ký các bước

### Bước 0 — Khảo sát repo (2026-12-08) — XONG
- **[ĐÃ KIỂM]** `feat/tv1-hw-edge` trùng `dev` tại commit khung `eddc999`; working tree sạch.
- **[ĐÃ KIỂM]** 4 file `hw_edge/` và `diagram.json` đã có code khung; nhiệm vụ là sửa lỗi và hoàn thiện.
- **[ĐÃ KIỂM]** PlatformIO chưa cài trên máy → build **[CHƯA KIỂM]**.
- Tên thật trong repo: `g_ctx`, `PIN_BTN_LIGHT`, `PIN_BTN_FAN`, `PIN_LIGHT_OUT`, `PIN_FAN_OUT`, `PIN_DHT22`, `PIN_LDR_AO`, `cfg.light_dark_th`, `cfg.no_motion_timeout_s`.

**Lỗi tìm thấy trong code khung:**

| # | File | Lỗi | Hậu quả | Hướng sửa |
|---|---|---|---|---|
| 1 | `actuators.cpp` | Còi coi HIGH = kêu, khởi tạo LOW | Còi kích mức thấp sẽ **hú ngay khi bật nguồn** | Hằng số `BUZZER_ON_LEVEL LOW`; ghi HIGH ngay sau `pinMode` |
| 2 | `auto_edge.cpp` | Tắt còi xong, vòng sau luật 3/4 bật lại | Nút/RPC "tắt còi" vô tác dụng khi điều kiện còn | Cờ "đã tắt tay", xóa khi hết điều kiện báo động |
| 3 | `auto_edge.cpp` | Còi không tự tắt khi hết điều kiện | Còi kêu mãi | Tắt khi hết xâm nhập / nhiệt độ hạ |
| 4 | `auto_edge.cpp` | Luật 1 tắt đèn ngay khi `!is_dark` | Đèn sáng → LDR thấy sáng → tắt → tối → bật (dao động) | Chỉ tắt theo timeout không có người |
| 5 | `auto_edge.cpp` | So sánh `now > until_ms` | Sai khi `millis()` tràn số (~49.7 ngày) | Dùng phép trừ `(long)(now - until) >= 0` |
| 6 | `auto_edge.cpp` | `source = "auto_alarm"/"auto_overheat"` | Trái hợp đồng (`auto`/`local_button`/`remote`) | Đổi về `"auto"` |
| 7 | `actuators.cpp` | Nút 2 chưa debounce đúng | Rung phím làm sai thời điểm giữ 2 s | Máy trạng thái debounce chung cho 2 nút |
| 8 | `lcd_display.cpp` | Dòng in ngắn hơn 16 ký tự, không đệm | Ký tự cũ còn sót trên LCD | Luôn in đủ 16 ký tự (đệm khoảng trắng) |
| 9 | `lcd_display.cpp` | Đặc tả `T:29.4C H:64% L:35%` dài 19 ký tự | Không vừa LCD 16 cột | Rút gọn định dạng (chờ chốt) |
| 10 | `sensors.cpp` | Chiều LDR cố định | **[SUY RA]** Module thật (sáng → AO thấp) và Wokwi có thể ngược chiều nhau | Hằng số đảo chiều trong `sensors.cpp` |
| 11 | `diagram.json` | Thiếu relay, LED sai màu/trở, còi nối kích mức cao, board DevKit-C | Mô phỏng không khớp mạch thật | Vẽ lại theo bảng §2 |

**Quyết định (2026-12-08):**
- [x] Còi: chỉ đảo logic (LOW = kêu) bằng hằng số cục bộ `BUZZER_ON_LEVEL`/`BUZZER_OFF_LEVEL` trong `actuators.cpp`, có `#ifndef` để sau này nhóm chuyển vào `config.h` nếu muốn.
- [x] LCD: dòng 1 `T:29.4 H:64 L:35`, dòng 2 `D:ON  Q:OFF  ONL` (hoặc `OFF` khi mất mạng).

### Bước 1 — Cài công cụ & build mốc — BUILD XONG (2026-12-08), Wokwi chưa chạy thử
- [x] `pip install -U platformio` → PlatformIO Core 6.2.0 **[ĐÃ KIỂM]**.
- [x] Copy `secrets.h.example` → `secrets.h`, `ca_cert.h.example` → `ca_cert.h` (giá trị mẫu, không commit).
- [x] `cd firmware; pio run` → `[SUCCESS] Took 950.68 seconds` **[ĐÃ KIỂM]**:
  - Platform tự tải bản mới nhất: `espressif32@9.0.0`, Arduino core 4.0.0, toolchain GCC 15.2; thư viện PubSubClient 2.8.0, ArduinoJson 7.4.3, DHT 1.4.7, Adafruit Unified Sensor 1.1.15, LiquidCrystal_I2C 1.1.4.
  - **RAM 16.0 %** (52 516 / 327 680 B), **Flash 88.2 %** (1 156 587 / 1 310 720 B).
  - 9 file nguồn của nhóm biên dịch không lỗi, không cảnh báo; chỉ có cảnh báo `'B00000100' is deprecated` nằm trong thư viện LiquidCrystal_I2C (không phải code nhóm, bỏ qua được).
- Lần build đầu mất khoảng 16 phút vì phải biên dịch cả lõi Arduino; các lần sau dùng cache nên nhanh hơn.
- ⚠️ **Đề xuất gửi nhóm** (vì `platformio.ini` là file khóa, TV1 không tự sửa):
  1. Ghim phiên bản platform (ví dụ `platform = espressif32@9.0.0`) để 4 máy build cùng phiên bản.
  2. Flash đã dùng 88 %, phân vùng app mặc định chỉ có 1,25 MB → còn khoảng 150 KB. Nếu TV 2 thêm code thì có nguy cơ tràn. Có thể chọn `board_build.partitions = min_spiffs.csv` (app 1,9 MB, vẫn giữ phân vùng dữ liệu cho LittleFS) **[SUY RA, chưa thử]**.
- [x] Chạy Wokwi trong VS Code: `Wokwi: Select Config File` → `firmware/wokwi/wokwi.toml` → `Wokwi: Start Simulator`; mô phỏng hiện lên (Dũng báo 2026-12-08). Lỗi gặp: chỉ chọn file cấu hình thì chưa có màn hình — phải chạy thêm lệnh Start Simulator.
- [x] Lần chạy đầu **[ĐÃ KIỂM qua ảnh Dũng gửi]**: đủ linh kiện, LCD `T:29.4 H:64 L:75` / `D:OFF Q:OFF  OFF`, Serial `[TV1][SENS] T=29.4C H=64% L=75% (raw 1001) M=0`, TV2 báo `[TV2][OFFLINE] Da luu dem LittleFS` (đúng Edge Mode vì chưa có Wi-Fi).
  - L = 75 % ở mức mặc định 500 lux khớp ước tính ≈ 76 % → mô hình quy đổi lux → L% ở bước 7 đúng.
  - Lỗi: log Serial bị "bậc thang" (mỗi dòng lệch sang phải) vì `printf` chỉ xuống dòng bằng `
` (LF), terminal Wokwi không tự về đầu dòng. Sửa: thêm `"serialMonitor": { "display": "terminal", "convertEol": true }` vào `diagram.json` (Wokwi tự đổi LF → CRLF) — sửa một chỗ, áp dụng cho cả log của TV 2, không phải đụng code.

### Bước 2 — `actuators.cpp` — XONG (2026-12-08)
- Còi kích mức thấp: `BUZZER_ON_LEVEL = LOW`. Trong `actuators_init()` ghi HIGH **trước và ngay sau** `pinMode(OUTPUT)` → không hú lúc khởi động.
- `hw_init()` gọi `actuators_init()` **đầu tiên** (trước DHT/LCD) để còi về trạng thái im sớm nhất.
- Viết lại 2 nút bằng một hàm debounce chung `button_update()`: chỉ nhận mức mới khi tín hiệu thô ổn định ≥ 50 ms.
- Nút 2: nhả trước 2 s = bấm ngắn (đảo quạt); giữ đủ 2 s = tắt còi **ngay khi đang giữ**, lúc nhả không đảo quạt.
- Lỗi đã sửa: #1, #7.

### Bước 3 — `auto_edge.cpp` — XONG (2026-12-08)
- **Còi theo "đợt báo động":** cờ `g_alarm_silenced` bật khi người dùng tắt còi (nút giữ 2 s / RPC `silenceBuzzer`), chỉ xóa khi hết điều kiện báo động → tắt còi có tác dụng thật, đợt sau vẫn kêu lại.
- **Còi tự tắt** khi hết xâm nhập (`motion == 0` hoặc tắt away) và khi hết quá nhiệt — khớp cách backend tự Clear Alarm.
- **Quá nhiệt có trễ 38/35 °C** (`OVERHEAT_CLEAR_DELTA_C = 3`), khớp backend (Clear khi `temp <= 35`); quá nhiệt ép bật quạt kể cả khi đang manual override (ưu tiên an toàn).
- Luật 1 chỉ tắt đèn theo timeout 60 s, bỏ điều kiện `!is_dark` (tránh dao động đèn ↔ LDR).
- Hàm `time_reached()` so sánh bằng phép trừ → đúng khi `millis()` tràn.
- `last_source` chỉ dùng `"auto"`, `"local_button"`, `"remote"` đúng hợp đồng.
- Lỗi đã sửa: #2, #3, #4, #5, #6.

### Bước 4 — `sensors.cpp` — XONG (2026-12-08)
- Hằng số `LDR_BRIGHT_IS_LOW_VOLTAGE = true`: module LM393 và photoresistor Wokwi đều mắc LDR ở nửa dưới cầu phân áp → sáng nhiều thì AO thấp. **[SUY RA]** cần xác nhận lại trên Wokwi (bước 7) và mạch thật; nếu ngược thì đổi thành `false`.
- DHT22: loại NaN và giá trị ngoài dải datasheet (−40…80 °C, 0…100 %RH).
- Log Serial mỗi 2 s: `[TV1][SENS] T=.. H=.. L=..% (raw ..) M=..` — dùng để chụp ảnh minh chứng.
- Lỗi đã xử lý: #10.

### Bước 5 — `lcd_display.cpp` — XONG (2026-12-08)
- Hai dòng luôn đúng 16 ký tự (`pad16()`); H và L hiển thị tối đa 99 để không tràn cột.
- Chỉ ghi lại dòng khi nội dung đổi (so với `g_shown`) → không chớp, giảm tải I2C trong vòng lặp chung với MQTT.
- DHT lỗi hiển thị `T:--.- H:-- L:xx`.
- Lỗi đã sửa: #8, #9.

### Kiểm thử logic trên máy tính (2026-12-08)
- **Cách làm:** biên dịch 4 file `hw_edge/*.cpp` bằng g++ (MinGW 9.2, `-Wall -Wextra`) với các file giả lập `Arduino.h`, `DHT.h`, `Wire.h`, `LiquidCrystal_I2C.h` (giả lập GPIO, `millis()`, cảm biến, LCD), rồi chạy 34 kịch bản.
- **[ĐÃ KIỂM] Kết quả: 34 passed, 0 failed, không có warning.** Các kịch bản gồm:
  - Khởi động: chân còi HIGH (im), mọi đầu ra tắt.
  - LCD: `T:25.0 H:60 L:80` / `D:OFF Q:OFF  OFF`, chuyển `ONL` khi online, `--.-` khi DHT lỗi.
  - Luật 2: 33 °C bật; 31 °C vẫn bật (vùng trễ); 29.5 °C tắt.
  - Luật 4: 39 °C còi + quạt; tắt còi thì không kêu lại khi vẫn 39 °C hay 36 °C; xuống 35 °C rồi lên 39 °C thì kêu lại; 34 °C còi tự tắt.
  - Luật 3: away + có người → còi; hết chuyển động → tắt; luật 1 không bật đèn khi away.
  - Luật 1: có người + tối → bật; phòng sáng lên không tắt đèn; tắt sau đúng 60 s không người.
  - Nút 1 có rung phím chỉ đảo 1 lần; override 120 s chặn luật 1, hết override thì luật 1 chạy lại.
  - Nút 2: bấm ngắn đảo quạt; giữ 2 s tắt còi và không đảo quạt.
  - Tràn `millis()`: override không hết hạn sớm (code cũ sẽ hết hạn ngay).
- **[CHƯA KIỂM]:** build thật bằng PlatformIO cho ESP32, chạy Wokwi, chạy trên mạch thật.
- **Lưu ý trung thực khi bảo vệ:** đây là test logic trên PC, không thay cho test phần cứng; thời gian chạy của DHT/I2C thật không được mô phỏng.
### Bước 5b — Comment tiếng Việt & prompt cài đặt — XONG (2026-12-08)
- Toàn bộ comment và log Serial trong 4 file `hw_edge/*.cpp` chuyển sang **tiếng Việt không dấu** (cùng kiểu code cũ của nhóm) để đọc khi phản biện. Code giữ nguyên; **[ĐÃ KIỂM]** chạy lại test trên máy tính: 34/34 pass.
- Log Serial mới: `[TV1][SENS] ...`, `[TV1][BTN1] Den -> ON`, `[TV1][BTN2] Quat -> ON`, `[TV1][BTN2] Giu 2s -> Tat coi`, `[TV1][LUAT4] Qua nhiet ...`, `[TV1][LUAT4] Het qua nhiet`.
- Tạo [`firmware/wokwi/PROMPT_CAI_DAT.md`](../../wokwi/PROMPT_CAI_DAT.md): prompt tự đủ ngữ cảnh để dán vào AI bên ngoài, hướng dẫn cài PlatformIO, driver CH340, build, Wokwi VS Code / wokwi.com, nạp mạch thật. Không chứa token/mật khẩu.

### Bước 6 — `diagram.json` — XONG (2026-12-08), chưa chạy thử
- Board đổi sang `wokwi-esp32-devkit-v1` (DOIT DevKit V1 30 chân, giống mạch thật); chân ghi kiểu `D4`, `D27`, `VIN`, `GND.1`…
- Thêm 2 `wokwi-relay-module` (relay1 ← D26, relay2 ← D25), cấp nguồn VIN (5 V). Mỗi GPIO vừa kích relay vừa nối LED qua trở 200 Ω: **Đèn = LED xanh lá**, **Quạt = LED đỏ** — đúng như mạch thật.
- **Còi nối kiểu kích mức thấp:** chân + (`bz:2`) lên 3V3, chân − (`bz:1`) vào D18 → GPIO18 = LOW thì có dòng chạy qua còi → kêu. Mô phỏng khớp logic code.
- DHT22 và LDR cấp **3V3**; PIR, LCD, relay cấp **VIN (5 V)**.
- DHT22 đặt sẵn 29.4 °C / 64 % (giống ví dụ LCD trong đề).
- Nối Serial Monitor (`TX0/RX0`).
- **[ĐÃ KIỂM]** File JSON hợp lệ (14 linh kiện, 33 dây).
- **[CHƯA KIỂM]** Tên chân của `wokwi-esp32-devkit-v1` và `wokwi-relay-module` viết theo hiểu biết của tôi, chưa mở Wokwi để xem. Khi chạy, nếu dây nào bị lơ lửng / báo lỗi chân thì ghi lại tên chân sai để sửa.
- **Lưu ý mạch thật:**
  - Module LDR phải cấp **3.3 V**, không cấp 5 V: chân AO có thể lên tới VCC, mà ADC ESP32 chỉ đo tới ~3.3 V (quá áp có thể hỏng chân).
  - LCD I2C cấp 5 V có điện trở kéo lên SDA/SCL lên 5 V; thực tế đa số chạy được với ESP32, nhưng nếu muốn an toàn tuyệt đối thì dùng module chuyển mức hoặc tháo trở kéo lên trên backpack.
  - Relay cấp 5 V từ VIN; IN kích bằng 3.3 V của ESP32 — module có opto nên thường nhận được, nếu relay không đóng thì thử jumper L/H hoặc đo lại.
### Git — đẩy code lên nhánh cá nhân (2026-12-08)
Quy trình: commit nhỏ theo từng phần, message `[TV1] ...` không dấu, chỉ push `feat/tv1-hw-edge` (không đụng `dev`/`main`); khi xong và đã chạy Wokwi mới mở PR vào `dev` cho TV 3 duyệt.

| Commit | Nội dung |
|---|---|
| `c8c06e6` | Còi kích mức thấp + chống dội 2 nút |
| `bf73ccf` | Hoàn thiện 4 luật tự động tại biên |
| `3b9d36a` | Cảm biến: chiều LDR, kiểm tra DHT22, log Serial |
| `e5abdd3` | LCD 16 cột không chớp |
| `213b7fb` | Sơ đồ Wokwi theo mạch thật |
| `a729358` | Nhật ký + prompt cài đặt |

**[ĐÃ KIỂM]** `git push origin feat/tv1-hw-edge`: `eddc999..a729358`. Chưa mở PR.

### Bước 7 — Kịch bản test 4 luật + danh sách ảnh `screenshots/` — VIẾT XONG (2026-12-08), chờ chạy
- File `firmware/wokwi/KICH_BAN_TEST.md`: TC0–TC7 (khởi động, cảm biến, luật 1 + timeout, BTN1 override, luật 2 hysteresis, BTN2 ngắn, luật 4 + giữ BTN2 tắt còi) và bảng 14 ảnh cần chụp.
- Tất cả test chạy khi Wi-Fi chưa kết nối (LCD `OFF`) → đồng thời là minh chứng **Edge Mode**.
- **Luật 3 không test được trên Wokwi một mình:** `away_mode` chỉ bật qua RPC `setAwayMode` (không có nút cục bộ). Logic đã kiểm bằng hosttest; ảnh chụp khi tích hợp với ThingsBoard **[CHƯA KIỂM trên Wokwi]**.
- **TC2 (Luật 1) [ĐÃ KIỂM qua ảnh Dũng gửi, 2026-12-08]:** 10 lux → `L=16%` (raw 3413); Simulate motion → `D:ON`, LED xanh + relay 1 sáng; sau > 60 s không chuyển động → `D:OFF`. 1000 lux → `L=83%` (raw 680). 1047 lux + Simulate motion → Serial `L=83% (raw 662) M=1`, LCD vẫn `D:OFF` → đèn không bật khi phòng sáng ✅ (ảnh `06_luat1_phong_sang.png`). **TC2 xong.**
- Serial trong tab Wokwi của VS Code vẫn bị bậc thang dù đã đặt `convertEol` → thêm `rfc2217ServerPort = 4000` vào `wokwi.toml` để xem Serial bằng `pio device monitor --port rfc2217://localhost:4000` (terminal Windows tự xử lý LF) **[CHƯA KIỂM]**.
- Log của TV 2 thấy `E (...) wifi:sta is connecting, cannot set config` (gọi `WiFi.begin` khi lần kết nối trước chưa xong) và `Khong mount duoc LittleFS!` → báo Đạt, không thuộc phần TV1.
- **Lỗi LittleFS trên Wokwi — tìm ra nguyên nhân (2026-12-08):** log khởi động có `E esp_littlefs: partition "spiffs" could not be found`. Bảng phân vùng do PlatformIO build (`partitions.bin`) **có** `spiffs` ở 0x290000 (đã giải mã kiểm tra) **[ĐÃ KIỂM]**, nhưng `wokwi.toml` chỉ nạp `firmware.bin` (app ở 0x10000) nên Wokwi dùng bảng phân vùng mặc định của nó, không có `spiffs` **[SUY RA]**. Sửa trong vùng TV1: thêm `firmware/wokwi/build_wokwi.ps1` (chạy `pio run` rồi `esptool merge-bin` bootloader 0x1000 + partitions 0x8000 + boot_app0 0xE000 + app 0x10000 → `firmware.merged.bin`) và trỏ `wokwi.toml` tới file ghép. Script đã chạy thành công; LittleFS mount được trên Wokwi hay chưa **[CHƯA KIỂM]** — chờ Dũng chạy lại.
- Ảnh `02_khoi_dong.png` thay bằng ảnh có `Firmware version: 1.0.0`, `[TV1] hw_edge san sang`. Ảnh 1047 lux chưa dùng làm `06` vì lúc chụp `M=0` (chưa kích PIR).
- **TC3 (BTN1 + manual override) [ĐÃ KIỂM qua ảnh]:** 10 lux, `M=1` nhưng LCD `D:OFF` sau khi bấm BTN1 tắt đèn → luật 1 nhường quyền (ảnh `07`). Phát hiện hạn chế "hết 120 s, người ngủ trở mình đèn bật lại" → ghi ở §7, không sửa giai đoạn này.
- **TC4 (Luật 2 quạt hysteresis) [ĐÃ KIỂM qua ảnh]:** 34.1 °C → `Q:ON`; 30.7 °C → vẫn `Q:ON` (vùng trễ 30–32 °C); 28.2 °C → `Q:OFF` (ảnh `08`, `09`, `10`). **TC4 xong.**
- **TC5 (BTN2 bấm ngắn) [ĐÃ KIỂM qua ảnh]:** 28.2 °C (dưới ngưỡng tắt 30 °C) bấm BTN2 → LCD `Q:ON`, LED đỏ sáng, quạt giữ nhờ manual override (ảnh `11`). Dòng log `[TV1][BTN2] Quat -> ON` đã trôi khỏi khung khi chụp.
- **TC6 bước 1 [ĐÃ KIỂM qua ảnh]:** 39.2 °C → Serial `[TV1][LUAT4] Qua nhiet 39.2C > 38.0C`, `Q:ON`, `D:OFF` (luật 4 không đụng đèn — đúng).
  - Lỗi mô phỏng: còi Wokwi chỉ hiện nốt nhạc một thoáng rồi im, dù code giữ GPIO18 = LOW suốt lúc quá nhiệt. Nguyên nhân **[SUY RA]**: `wokwi-buzzer` mô phỏng còi thụ động (piezo) — chỉ phát tiếng khi chân bị đảo mức (tone/PWM), mức DC cố định chỉ tạo một tiếng "tách" lúc chuyển mức. Còi thật của nhóm là còi **chủ động** (có mạch dao động bên trong) nên DC là kêu liên tục → không phải lỗi code, không đổi code sang `tone()`.
  - Cách xử lý: thêm LED vàng "Coi" + trở 200 Ω vào `diagram.json`, nối 3V3 → trở → LED → GPIO18 (giống hệt cách nối còi kích mức thấp): GPIO18 = LOW thì LED sáng = còi đang kêu. Dùng LED này làm minh chứng trong ảnh.
  - Sau khi thêm LED vàng **[ĐÃ KIỂM qua ảnh]**: 40.9 °C → LED vàng "Coi" sáng, `Q:ON`, LED đỏ sáng (ảnh `12`).
- **TC6 bước 2–4 [ĐÃ KIỂM qua ảnh]:** 40.1 °C giữ BTN2 → `[TV1][BTN2] Giu 2s -> Tat coi`, LED vàng tắt, quạt vẫn bật (ảnh `13`). Hạ nhiệt → khi đọc được 34.1 °C in `[TV1][LUAT4] Het qua nhiet`, 33.3 °C quạt vẫn `Q:ON` vì > 32 °C (ảnh `14`). **TC6 xong → toàn bộ TC0–TC6 trên Wokwi xong, đủ 14 ảnh (+ `04b`).**
- Quy đổi lux → L% (≈ 10 lux → 17 %, ranh giới ≈ 55 lux) là **[SUY RA]** từ mô hình LDR Wokwi (RL10 = 50 kΩ, gamma 0.7, trở 10 kΩ); kiểm lại bằng số `L=` trong Serial.

---

### Bước 8 — Lắp mạch thật — ĐANG LÀM (bắt đầu 2026-12-09)
- Phần cứng đã về. Viết `HUONG_DAN_LAP_MACH.md`: 11 bước B0–B10, mỗi lần thêm một module (nạp code ESP32 trần → nguồn/GND → LCD → DHT22 → LDR → PIR → nút → relay+LED → còi → chạy lại TC0–TC6), mỗi bước có cách nối, log Serial đúng, lỗi hay gặp, link tìm video YouTube.
- Lý do thêm từng module: lỗi xuất hiện ngay sau module vừa thêm thì khoanh vùng được nguyên nhân.
- Log Serial trong hướng dẫn lấy từ code thật (`[TV1][SENS]`, `[TV1][BTN1]`, `[TV1][LUAT4]`...) **[ĐÃ KIỂM]** bằng đọc code; kết quả trên mạch thật **[CHƯA KIỂM]**.
- **B1 — Nạp code ESP32 trần — XONG (2026-12-09) [ĐÃ KIỂM]:** Windows nhận `USB-SERIAL CH340 (COM5)`; `pio run -t upload --upload-port COM5` SUCCESS (18.6 s, hash verified, không phải giữ nút BOOT).
  Serial 115200: `=== SmartRoom Mini IoT (IT4735) - Booting ===` → `[TV1] hw_edge san sang` → mỗi 2 s một dòng `[TV1][SENS]`.
  Chưa cắm module nên `WARN Doc DHT22 that bai` và `L=100% (raw 0)` (chân 34 thả nổi) là bình thường.
  TV2 báo `[TV2][WIFI] Dang ket noi toi Ten_WiFi_Chinh...` → `secrets.h` còn SSID mẫu; firmware vẫn chạy chế độ Edge và đệm telemetry vào LittleFS — đúng thiết kế offline. Điền WiFi thật khi tới bước tích hợp.
- **B3 — LCD (2026-12-09), lỗi & cách sửa [ĐÃ KIỂM]:**
  1. LCD cắm VCC vào 3.3 V → đèn nền sáng nhưng không có chữ. Nạp chương trình quét I2C riêng (ngoài repo) → `Found device at 0x27`: dây SDA/SCL và địa chỉ đúng, lỗi là nguồn. LCD 1602 cần ~5 V để đủ tương phản → chuyển VCC sang 5 V.
  2. Cắm VCC vào cột **V** của đế S-V-G → LCD tắt hẳn, Serial dừng sau dòng `Booting` (không có `[TV1]`). Nguyên nhân: cột V của đế chỉ có điện khi cấp nguồn jack DC; LCD không có nguồn nên chip PCF8574 kéo SDA/SCL xuống, ESP32 kẹt ở `lcd.init()`. Sửa: cắm VCC vào cột **S** của hàng **VIN** (chân cuối cột trái, cạnh USB) → Serial chạy lại bình thường.
  3. LCD hiện ký tự rác 1 dòng: bật nguồn LCD khi ESP32 đang chạy → lệch nhịp giao tiếp 4 bit. Sửa: reset ESP32 khi LCD đã có điện (rút USB → đổi dây → cắm USB).
  4. Sau reset, chữ rất mờ dù vặn hết biến trở. Thử chương trình riêng in `HELLO LCD 1602` (ACK 0x27 đều) → vẫn mờ ⇒ không phải lỗi code. Nguyên nhân: dây **VCC** của LCD cắm vào chân chưa đủ 5 V. Chuyển VCC sang chân **ngay dưới D13 ở cột trái** → chữ rõ ngay. GND vẫn ở cột phải. [ĐÃ KIỂM] Dũng đọc nhãn: đế có **khối nguồn 2×2** cạnh D13: 2 chân **5V** (hàng trên, cạnh D13) + 2 chân **3.3V** (hàng dưới); khối này có điện khi chỉ cắm USB. [SUY RA] chân cắm cũ cho điện áp thấp hơn 5 V.
  - **B3 XONG:** VCC → chân **5V** của khối nguồn 2×2 cạnh D13, GND → GND cột phải, SDA → 21, SCL → 22, địa chỉ 0x27 giữ nguyên, không cần đổi `config.h`.
  - Bài học: trên đế S-V-G, cột S nối thẳng chân ESP32; cột V/G là nguồn riêng của đế (cần jack DC). Rút USB trước khi đổi dây.
  - Hạn chế ghi nhận: LCD chạy 5 V nên trở kéo lên I2C kéo SDA/SCL lên ~5 V, vượt mức 3.3 V của ESP32; demo chấp nhận được (trở 4.7 kΩ, dòng nhỏ), chuẩn là dùng mạch chuyển mức logic.
- **B4 — DHT22 — XONG (2026-12-09) [ĐÃ KIỂM]:** VCC → chân 3.3V khối nguồn 2×2, GND → GND, DATA → D4.
  Serial: `[TV1][SENS] T=27.8C H=78%` đều đặn mỗi 2 s, hết dòng `WARN Doc DHT22 that bai`.
  `L` nhảy lung tung 0–100 % (raw 0…4095) là bình thường vì GPIO34 chưa nối LDR (chân thả nổi) — sẽ hết ở B5.
  Ghi chú: cắm lại USB vào cổng khác thì Windows đổi CH340 từ COM5 sang **COM6** → nạp code dùng `--upload-port COM6` (hoặc để PlatformIO tự dò).
- **B5 — LDR — XONG (2026-12-09) [ĐÃ KIỂM]:** VCC → 3.3V, GND → cột **G** của đế, AO → D34, DO để trống.
  Đúng chiều, **không cần sửa `sensors.cpp`**: phòng `L≈59–74 %` (raw ~1000–1650); che tay `L=21–26 %` (raw ~3000–3200); rọi đèn pin `L=93 %` (raw ~262).
  Module này: sáng → raw thấp, tối → raw cao; code đảo lại thành % sáng. Che tay chưa xuống 0 % vì tay không kín hẳn, vẫn dưới ngưỡng tối 40 % nên luật 1 dùng được.
  Sự cố: thiếu chân GND trên đế nên tạm rút GND của DHT22 → DHT22 báo `WARN` lại. Sửa: dùng cột **G** của hàng S-V-G (luôn nối GND, kể cả khi chỉ cắm USB) → cả hai chạy.
  Kế hoạch nguồn cho B6–B9: khối 2×2 chỉ có 2 chân 5V + 2 chân 3.3V, không đủ cho 3 module mỗi loại → kéo ra thanh nguồn breadboard (thanh 3V3: DHT22/LDR/còi; thanh 5V: LCD/PIR/relay).
- **B6 — PIR HC-SR501 — XONG (2026-12-09) [ĐÃ KIỂM]:** VCC → chân 5V khối nguồn 2×2, GND → cột G, OUT → D27.
  Sự cố 1: vừa cắm PIR thì Windows mất CH340 (USB ngắt) → rút ra kiểm tra dây, cắm lại thì board chạy bình thường. [SUY RA] chạm/chập dây nguồn lúc cắm.
  Sự cố 2: `M=1` liên tục kể cả khi ngồi yên; code đọc thẳng `digitalRead(27)` mỗi vòng, không chốt giá trị → lỗi ở chỉnh PIR. Sau khi Dũng chỉnh lại PIR (biến trở Time/Sensitivity, chờ ổn định) → `M=0` khi yên, `M=1` khi vẫy.
  **Luật 1 trên mạch thật:** che LDR (`L=29–31 %` < 40 %) + vẫy tay (`M=1`) → LCD `D:ON`. Luật 1 không in log Serial riêng (chỉ LUAT4 và nút có log) → kiểm bằng LCD.
- **B7 — 2 nút bấm — XONG (2026-12-09) [ĐÃ KIỂM]:** nút 1: D32 ↔ cột G; nút 2: D33 ↔ cột G (2 chân chéo của nút 4 chân, `INPUT_PULLUP`, không trở ngoài).
  Bấm nút 1 → LCD `D:ON`; bấm ngắn nút 2 → LCD `Q:ON` (nhiệt 28.4 °C < 32 °C nên chắc chắn do nút, không phải luật 2); giữ nút 2 → Serial `[TV1][BTN2] Giu 2s -> Tat coi`.
  Còi chưa lắp nên lệnh tắt còi chỉ thấy qua log; LCD không có ô trạng thái còi. Kiểm hiệu lực thật ở B9 (luật 4).
  Log lạ của TV2 trong lúc test: `wifi:sta is connecting, cannot set config` và `LittleFS (100/100)` — do `secrets.h` còn SSID mẫu, bộ đệm offline đầy → đè gói cũ; không thuộc phần TV1.
- **B8 — Relay + LED — XONG (2026-12-10) [ĐÃ KIỂM]:**
  Nối: D26 → a20 (IN1 + LED xanh lá, Đèn), D25 → a25 (IN2 + LED đỏ, Quạt); relay loại *2 Relay Module High/Low Level Trigger*, chân điều khiển là cầu đấu vít.
  Hiện tượng: (1) mỗi lần mở cổng Serial (ESP32 reset) thì cả mạch tắt, Windows mất CH340, phải rút cắm lại; (2) sau khi nối chặt relay vào 5V, LCD nhấp nháy `SmartRoom Mini` liên tục.
  Serial xác nhận vòng lặp: `[TV1] hw_edge san sang` → `E BOD: Brownout detector was triggered` → `rst:0x3 (SW_RESET)` → `Booting` ... lặp lại.
  Phân tích: lỗi xảy ra ngay sau `hw_init`, đúng lúc `net_init` bật Wi-Fi (dòng đỉnh vài trăm mA). Cổng USB laptop phải nuôi ESP32 + Wi-Fi + LCD + PIR + 2 cuộn relay → điện áp sụt dưới ngưỡng brownout → ESP32 tự reset; nặng hơn thì laptop ngắt cổng USB (quá dòng).
  Hướng sửa: cấp **nguồn 5 V riêng** cho relay (+ PIR), GND nối chung với ESP32. Không tắt brownout detector — chỉ che triệu chứng, ESP32 chạy dưới áp sẽ treo/hỏng flash.
  Kết quả xử lý: chuyển cáp sang cổng USB laptop khác (cổng từng chạy ổn ở B4–B7) → hết brownout, kể cả khi relay đã cấp DC+. [SUY RA] cổng cũ cấp dòng yếu hơn. Vẫn khuyến nghị nguồn 5 V riêng khi demo cho chắc.
  Lỗi 2 — relay không phản ứng, đèn nguồn relay tắt: dây cắm vào **lỗ trên đầu vít** của cầu đấu (lỗ cho tua vít, không có kẹp). Sửa: nới vít, luồn dây vào **lỗ mặt bên**, vặn chặt.
  Lỗi 3 — LED và relay cùng không chạy dù LCD `D:ON Q:ON`: **thanh nguồn breadboard chưa có 5 V** (dây 5V từ khối 2×2 chưa nối sang hàng +). Dấu hiệu nhận ra: mọi thứ dùng chung thanh nguồn cùng chết. Sửa: cấp 5 V vào hàng + breadboard.
  Lỗi 4 — LED đỏ không sáng dù relay 2 tách: **LED hỏng**, thay LED khác → sáng.
  Kết quả cuối: `D:ON` → relay 1 tách + LED xanh lá sáng; `Q:ON` → relay 2 tách + LED đỏ sáng. Jumper H khớp `RELAY_ON_LEVEL HIGH`, không phải sửa code.
- **B9 — Còi — PHẦN CỨNG XONG (2026-12-10), luật 4 CHƯA KIỂM:** VCC → thanh **3V3** breadboard (kéo từ chân 3.3V khối 2×2, LDR chuyển sang cùng thanh), GND → hàng −, I/O → D18.
  [ĐÃ KIỂM] Rút I/O chạm GND → còi kêu ⇒ module kích mức THẤP, khớp code (`LOW` = kêu, khởi động đặt `HIGH`).
  [CHƯA KIỂM] Luật 4 (T > 38 °C → còi + quạt, giữ nút 2 tắt còi): chưa có máy sấy/nguồn nóng; làm cùng TC6 ở B10.
- **B10 — Chạy lại TC trên mạch thật — ĐANG LÀM (2026-12-10):** đã có 5 ảnh trong `firmware/wokwi/screenshots/`:
  `real_01_toan_mach.jpg` (toàn mạch: ESP32 + đế, breadboard, relay 2 kênh, LCD, DHT22, LDR, PIR, còi, 2 nút, 2 LED);
  `real_02_lcd_tat_ca_off.jpg` (TC0: `D:OFF Q:OFF OFF`); `real_03_lcd_doc_cam_bien.jpg` (TC1: `T:28.1 H:55 L:48`);
  `real_07_btn1_den_on_led_xanh.jpg` (`D:ON` khi `L:50` > 40 % ⇒ do nút 1, không phải luật 1; LED xanh sáng);
  `real_11_btn2_quat_on_led_do.jpg` (TC5: `Q:ON`, LED đỏ sáng).
  `real_12_serial_khoi_dong_nut.png` (Serial thật, đã cắt viền: `Booting` → `hw_edge san sang` → `[SENS]` mỗi 2 s → `[BTN1] Den -> ON` → `[BTN2] Quat -> ON` → `[BTN2] Giu 2s -> Tat coi`; có cả log TV2 chuyển WiFi dự phòng `Hotspot_4G_Du_Phong` và đệm offline 100/100).
  Còn lại (Dũng quay **video demo** thay ảnh, chụp kèm vài khung hình cho báo cáo): TC2 luật 1 (phòng tối + vẫy → bật, chờ 60 s → tắt), TC3 override, TC4 & TC6 (cần nguồn nóng).

### Bước 10 — Lấy code tích hợp & viết hướng dẫn test mạch thật — XONG (2026-12-13)

- **Việc đã làm:** `git fetch` thấy PR #1–#4 đã merge vào `dev`; nhánh TV2/TV3/TV4 không còn commit nào ngoài `dev`. Gộp `origin/dev` vào `feat/tv1-hw-edge` (merge, không xung đột vì TV3 không sửa `hw_edge/`). Sau khi gộp, code `firmware/` trùng `dev`, chỉ khác 3 file tài liệu của TV1. **[ĐÃ KIỂM]**
- `pio run` trên code `dev`: SUCCESS, RAM 16,1 %, Flash 89,2 % (tăng ~1 % so với trước khi có code mạng). Test logic PC: 34/34 pass. **[ĐÃ KIỂM]**
- Đọc kiến trúc TV2: task `net_mqtt` chạy Core 0 (WiFi, NTP, TLS, LittleFS) nhưng **không chạm `g_ctx`**; RPC/ngưỡng đi qua hàng đợi FreeRTOS và được áp dụng trong `net_loop()` trên Core 1 → `hw_set_*` của TV1 không bị gọi song song với `hw_loop()`, không cần mutex. **[ĐÃ KIỂM]** (đọc `mqtt_tls.cpp` `net_loop`)
- Viết [HUONG_DAN_TEST_MACH_THAT.md](HUONG_DAN_TEST_MACH_THAT.md): cắm gì, 2 file cần thêm (`secrets.h`, `ca_cert.h`), test offline TC0–TC6, test online + điện thoại TC7–TC11, bảng lỗi mạng. Sửa dòng log cũ `[TV2][OFFLINE]` → `[TV2][BUF]` trong HUONG_DAN_CHAY.md.
- **Phát hiện:** `secrets.h` và `ca_cert.h` trên máy vẫn là bản mẫu → hiện chỉ test offline được. Repo **không có app điện thoại riêng**; "test trên điện thoại" = mở dashboard ThingsBoard (`:8080`) hoặc Web React (`npm run dev -- --host`, `:5173`) qua trình duyệt điện thoại cùng mạng. **[ĐÃ KIỂM]**
- **Lưu ý thiết kế TV2:** khi chưa đồng bộ NTP, bản tin **không** được lưu đệm (`Chua dong bo NTP -> khong luu dem`) vì chưa có mốc giờ thật → TC10 phải làm sau khi đã online ít nhất 1 lần. **[ĐÃ KIỂM]** (đọc code)
- **Việc kế tiếp:** cắm mạch (COM5) → nạp → TC0–TC6 offline; xin TV3 IP + token + `ca.crt` → TC7–TC11 trên điện thoại.

## 6. Câu hỏi dự kiến khi bảo vệ

1. **Tại sao LDR phải dùng ADC1?** — Wi-Fi chiếm ADC2 → đọc ADC2 lỗi khi đang kết nối. GPIO34 thuộc ADC1.
2. **Tại sao không dùng `delay()`?** — Chung vòng lặp với MQTT; `delay` làm mất keepalive, trễ RPC và nút bấm. Dùng `millis()` để chia thời gian.
3. **Hysteresis là gì, tại sao quạt cần?** — Hai ngưỡng bật/tắt khác nhau (32/30 °C). Một ngưỡng thì nhiệt độ dao động quanh ngưỡng làm relay bật/tắt liên tục, hại relay.
4. **Debounce là gì?** — Tiếp điểm nút rung vài ms tạo nhiều xung giả; chỉ chấp nhận trạng thái mới khi ổn định ≥ 50 ms.
5. **Mất mạng thì hệ thống ra sao?** — 4 luật chạy trên ESP32 (Edge Mode), LCD hiện `OFF`; TV2 lưu telemetry vào LittleFS và gửi bù khi có mạng.
6. **Làm sao Web biết trạng thái thật khi bấm nút cứng?** — `state_dirty = true` + `last_source = "local_button"` → TV2 gửi Client Attributes ngay.
7. **Còi kích mức thấp xử lý thế nào?** — Ghi HIGH ngay sau `pinMode` để không hú khi khởi động; mức kích gom vào một hằng số.
8. **Tại sao kiểm tra `isnan()` với DHT22?** — Đọc lỗi (dây lỏng, đọc quá nhanh) trả NaN; nếu đưa NaN vào luật/telemetry sẽ bật quạt sai hoặc bị backend loại gói.
9. **Xử lý tràn `millis()`?** — Dùng phép trừ không dấu `now - start >= interval`, luôn đúng khi tràn.
10. **Bấm tắt còi nhưng trộm vẫn còn trong phòng thì sao?** — Còi im cho tới hết "đợt" báo động hiện tại (cờ `g_alarm_silenced`); đợt mới (hết rồi lại có điều kiện) sẽ kêu lại. Alarm trên ThingsBoard vẫn tồn tại để Web theo dõi.
11. **Vì sao quá nhiệt tắt ở 35 °C chứ không phải 38 °C?** — Trễ 3 °C để còi/quạt không bật-tắt liên tục quanh 38 °C, và khớp ngưỡng Clear Alarm của backend.
12. **Kiểm thử thế nào khi chưa có mạch?** — Biên dịch code biên bằng g++ với thư viện Arduino giả lập, chạy 34 kịch bản tự động; sau đó mới chạy Wokwi và mạch thật.
13. **Sao LDR cấp 3.3 V còn PIR, relay cấp 5 V?** — AO của LDR đi thẳng vào ADC (tối đa ~3.3 V) nên nguồn module phải 3.3 V. PIR HC-SR501 cần ≥ 4.5 V để chạy nhưng chân OUT ra 3.3 V; relay cần 5 V để hút cuộn dây, còn tín hiệu IN đi qua opto nên kích được bằng 3.3 V.
14. **Còi kích mức thấp nối trong Wokwi thế nào?** — Chân + lên 3V3, chân − vào GPIO18; GPIO18 = LOW thì có chênh áp → kêu, HIGH thì hai đầu bằng nhau → im.
15. **An toàn điện?** — Toàn bộ tải 5 V DC, relay có opto cách ly, không nối điện lưới 220 V.
16. **Người ngồi im làm việc / đang ngủ thì đèn có tắt nhầm, bật lại không?** — Có, đây là giới hạn của PIR: nó đo *chuyển động*, không đo *sự có mặt*; hệ thống coi "có chuyển động trong 60 s gần nhất" là có người. Hiện xử lý bằng: chỉnh `timeout_s` từ Web theo loại phòng (hành lang 60 s, phòng làm việc 5–15 phút), tắt Auto Mode khi đi ngủ. Hướng phát triển ở §7.
17. **Code mạng của TV2 chạy task trên Core 0, có tranh chấp `g_ctx` với `hw_loop()` không?** — Không. Task Core 0 chỉ lo WiFi/NTP/TLS/LittleFS và không đụng `g_ctx`; lệnh RPC và ngưỡng được đẩy qua hàng đợi FreeRTOS, `net_loop()` lấy ra và gọi `hw_set_*` ngay trên Core 1, cùng luồng với `hw_loop()`. Vì vậy TLS có chặn vài giây thì nút bấm và 4 luật vẫn phản hồi < 0,2 s.

---

## 7. Hạn chế đã biết & hướng phát triển

> Quyết định 2026-12-08: BTL 2 tín chỉ, mục tiêu là **demo hoàn chỉnh trước thứ Năm 17/12/2026**. Các điểm dưới đây **không sửa trong giai đoạn này**, chỉ ghi lại làm hướng phát triển.

| # | Hạn chế | Nguyên nhân | Cách xử lý hiện có | Hướng phát triển |
|---|---|---|---|---|
| 1 | Ngồi im làm việc > 60 s → đèn tự tắt dù có người | PIR chỉ phát hiện chuyển động; timeout 60 s là "đại diện" cho sự có mặt | Tăng `timeout_s` từ Web (phòng làm việc 5–15 phút); vẫy tay đèn bật lại | Cảm biến radar mmWave (vd HLK-LD2410) phát hiện cả hơi thở; LCD/còi báo trước khi tắt; tự tăng timeout sau lần tắt nhầm |
| 2 | Tắt đèn bằng tay để ngủ → sau 120 s trở mình đèn bật lại | Manual override hết hạn cố định 120 s | Tắt Auto Mode trên Web khi đi ngủ | Override giữ tới khi người rời phòng (120 s **và** 60 s không chuyển động) |
| 3 | Đèn đang sáng, trời sáng dần → đèn vẫn sáng tới khi người rời phòng | Cố ý không tắt theo ánh sáng để tránh đèn chớp (đèn tự làm LDR thấy sáng) | Tắt tay | Đặt LDR xa đèn / đo ánh sáng trước khi bật đèn rồi khóa giá trị |
| 4 | Luật 3 (chống trộm) không test được khi không có Web | `away_mode` chỉ bật qua RPC | Test ở buổi tích hợp; logic đã kiểm bằng hosttest | Thêm thao tác cục bộ (vd giữ BTN1 2 s) để bật Away Mode |
| 5 | Tài liệu nhóm (README, đề xuất §8) chưa nêu các hạn chế trên | — | Ghi ở đây | Gợi ý TV3 thêm rủi ro "PIR nhận sai sự có mặt" vào sổ rủi ro, sửa README "60 s không có **chuyển động**" |
