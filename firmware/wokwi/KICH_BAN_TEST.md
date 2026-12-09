# Kịch bản test TV1 trên Wokwi + danh sách ảnh cần chụp

> Dùng cho phần "Kết quả chạy" của báo cáo và khi demo bảo vệ.
> Chạy bằng extension Wokwi trong VS Code (`Wokwi: Start Simulator`) sau khi `pio run` báo SUCCESS.
> `secrets.h` để nguyên giá trị mẫu → Wi-Fi không kết nối → LCD hiện `OFF` = **Edge Mode**.
> Vì vậy mọi test dưới đây đồng thời chứng minh: **4 luật tự động chạy đúng khi mất mạng**.
> Ảnh lưu vào `firmware/wokwi/screenshots/` với đúng tên file trong bảng.

## Cách thao tác linh kiện trong Wokwi

| Linh kiện | Thao tác |
|---|---|
| DHT22 | Bấm vào cảm biến → kéo thanh **Temperature** / **Humidity** |
| LDR (photoresistor) | Bấm vào → kéo thanh **Illumination (lux)** |
| PIR | Bấm vào → **Simulate motion** (chân OUT lên HIGH vài giây rồi tự về LOW) |
| BTN1 (xanh, Đèn) | Click chuột = bấm ngắn |
| BTN2 (đỏ, Quạt/Còi) | Click = bấm ngắn (đảo quạt); **giữ chuột ≥ 2 s** = tắt còi |

Quy đổi lux → `L` (%) [SUY RA từ mô hình LDR của Wokwi, kiểm lại bằng số `L=` trong Serial]:
khoảng **10 lux → L ≈ 17 %** (tối, dưới ngưỡng 40 %); **≥ 100 lux → L > 50 %** (sáng). Ranh giới tối/sáng khoảng **55 lux**.

Đầu ra cần quan sát: **LED xanh lá = Đèn** (GPIO26 + relay 1), **LED đỏ = Quạt** (GPIO25 + relay 2), **còi** (GPIO18, kích mức thấp, có tiếng + biểu tượng âm thanh), **LCD**, **Serial Monitor**.

## Mỗi test ứng với chức năng gì của người dùng cuối

| Test | Tình huống thật của người dùng | Chức năng hệ thống chứng minh |
|---|---|---|
| TC0 | Cắm điện cho hệ thống, còi không kêu bậy, LCD báo trạng thái | Khởi động an toàn |
| TC1 | Liếc LCD biết ngay phòng bao nhiêu độ, ẩm, sáng | Giám sát môi trường tại chỗ |
| TC2 | Tối đi vào phòng đèn tự sáng; ra khỏi phòng 1 phút đèn tự tắt (tiết kiệm điện); ban ngày vào phòng đèn không bật vô ích | Đèn tự động (luật 1) |
| TC3 | Muốn ngủ nên tắt đèn bằng công tắc, dù vẫn nằm trong phòng (PIR còn thấy người) → đèn không tự bật lại làm phiền | Người dùng được ưu tiên hơn luật (manual override) |
| TC4 | Trưa nóng quạt tự chạy, mát thì tự tắt, nhiệt độ dao động quanh ngưỡng quạt không bật/tắt liên tục | Quạt tự động có vùng trễ (luật 2) |
| TC5 | Thấy hơi nóng dù chưa tới ngưỡng → bật quạt bằng nút | Điều khiển tay tại chỗ |
| TC6 | Phòng quá nóng (chập điện, nắng gắt) → còi báo + quạt chạy; người có mặt giữ nút tắt còi nhưng quạt vẫn chạy cho an toàn | Cảnh báo quá nhiệt (luật 4) |
| TC7 | Đi vắng, bật Away Mode trên điện thoại; có người lạ vào → còi hú + Web báo động | Chống trộm (luật 3) — cần Web |
| Tất cả | Rớt Wi-Fi mà phòng vẫn tự vận hành bình thường | Edge Mode |

## Các kịch bản

### TC0 — Khởi động
1. Start Simulator.
- **Mong đợi:** Serial có `=== SmartRoom Mini IoT (IT4735) - Booting ===` và `[TV1] hw_edge san sang`; LCD hiện `SmartRoom Mini` / `Initializing...` rồi chuyển sang `T:29.4 H:64 L:xx` / `D:OFF Q:OFF  OFF`. Còi **im** lúc khởi động.

### TC1 — Đọc cảm biến (mỗi 2 s)
1. Đổi nhiệt độ DHT22 sang 27.0, độ ẩm 70; đổi lux LDR qua lại.
- **Mong đợi:** dòng `[TV1][SENS] T=27.0C H=70% L=..% (raw ..) M=0` cập nhật mỗi 2 s, LCD dòng 1 đổi theo trong ≤ 1 s, màn hình không chớp.

### TC2 — Luật 1: Đèn tự động (PIR + LDR + timeout 60 s)
1. Đặt LDR ≈ 10 lux (L < 40). Bấm **Simulate motion** trên PIR.
   - **Mong đợi:** LED xanh sáng, LCD `D:ON`, Serial thấy `M=1`.
2. Không tạo chuyển động nữa, chờ khoảng 65 s.
   - **Mong đợi:** LED xanh tắt, LCD `D:OFF`.
3. Đặt LDR ≈ 1000 lux (sáng), bấm Simulate motion.
   - **Mong đợi:** đèn **không** bật (phòng đủ sáng).

### TC3 — Nút BTN1 + Manual Override 120 s
1. Phòng tối (≈ 10 lux), Simulate motion → đèn bật.
2. Bấm BTN1.
   - **Mong đợi:** Serial `[TV1][BTN1] Den -> OFF`, đèn tắt.
3. Simulate motion lại ngay.
   - **Mong đợi:** đèn **vẫn tắt** (luật 1 tạm dừng 120 s, tôn trọng lựa chọn của người dùng).

### TC4 — Luật 2: Quạt hysteresis (bật > 32 °C, tắt < 30 °C)
1. DHT22 = 33 °C → **Mong đợi:** LED đỏ sáng, LCD `Q:ON`.
2. DHT22 = 31 °C → **Mong đợi:** quạt **vẫn bật** (đang trong vùng trễ 30–32 °C).
3. DHT22 = 29 °C → **Mong đợi:** quạt tắt, LCD `Q:OFF`.

### TC5 — Nút BTN2 bấm ngắn
1. Nhiệt độ 27 °C, click BTN2.
- **Mong đợi:** Serial `[TV1][BTN2] Quat -> ON`, LED đỏ sáng; quạt giữ nguyên dù nhiệt độ thấp (manual override 120 s).

### TC6 — Luật 4: Quá nhiệt (> 38 °C) + tắt còi bằng BTN2
1. DHT22 = 39 °C.
   - **Mong đợi:** Serial `[TV1][LUAT4] Qua nhiet 39.0C > 38.0C`, quạt bật, **còi kêu** (trên Wokwi xem **LED vàng "Coi"** sáng — còi mô phỏng của Wokwi không kêu liên tục với mức DC).
2. Giữ BTN2 ≥ 2 s.
   - **Mong đợi:** Serial `[TV1][BTN2] Giu 2s -> Tat coi`, còi im (LED vàng tắt), **quạt vẫn bật**.
3. DHT22 = 36 °C → vẫn đang quá nhiệt (vùng trễ 3 °C), còi không kêu lại.
4. DHT22 = 35 °C.
   - **Mong đợi:** Serial `[TV1][LUAT4] Het qua nhiet`; hệ thống quay về luật 2 (35 > 32 → quạt vẫn bật).

### TC7 — Luật 3: Chống trộm — **không test được trên Wokwi khi không có server**
- `away_mode` mặc định `false` và chỉ bật được qua RPC `setAwayMode` từ Web/ThingsBoard (không có nút cục bộ).
- Logic đã được kiểm bằng test trên PC (`.claude/hosttest`, kịch bản chống trộm). Ảnh minh chứng luật 3 chụp ở buổi test tích hợp với TV 2/TV 3:
  bật Away Mode trên Web → Simulate motion → còi kêu + Alarm `CRITICAL` trên ThingsBoard.

## Danh sách ảnh cần chụp (`firmware/wokwi/screenshots/`)

Mỗi ảnh cần thấy rõ **khung mô phỏng (mạch + LCD) và Serial Monitor**; không cần khung code.

| File | Chụp lúc | Trong ảnh phải thấy |
|---|---|---|
| `01_so_do_mach.png` | Trước khi Start | Toàn bộ sơ đồ: ESP32, DHT22, PIR, LDR, LCD, 2 relay, 2 LED, còi, 2 nút |
| `02_khoi_dong.png` | TC0 | Serial `Booting` + `[TV1] hw_edge san sang`; LCD `D:OFF Q:OFF  OFF` |
| `03_doc_cam_bien.png` | TC1 | Nhiều dòng `[TV1][SENS] ...`; LCD dòng 1 khớp số trong Serial |
| `04_luat1_den_bat.png` | TC2 bước 1 | LDR ≈ 10 lux, PIR đang kích, LED xanh sáng, LCD `D:ON` |
| `05_luat1_den_tat_timeout.png` | TC2 bước 2 | LED xanh tắt, LCD `D:OFF`, Serial `M=0` |
| `06_luat1_phong_sang.png` | TC2 bước 3 | LDR sáng, PIR kích, đèn vẫn tắt |
| `07_btn1_manual_override.png` | TC3 bước 3 | Serial `[TV1][BTN1] Den -> OFF`, PIR kích nhưng đèn tắt |
| `08_luat2_quat_bat_33C.png` | TC4 bước 1 | DHT22 33 °C, LED đỏ sáng, LCD `Q:ON` |
| `09_luat2_vung_tre_31C.png` | TC4 bước 2 | DHT22 31 °C, quạt vẫn bật |
| `10_luat2_quat_tat_29C.png` | TC4 bước 3 | DHT22 29 °C, LED đỏ tắt, LCD `Q:OFF` |
| `11_btn2_dao_quat.png` | TC5 | Serial `[TV1][BTN2] Quat -> ON` |
| `12_luat4_qua_nhiet.png` | TC6 bước 1 | DHT22 39 °C, Serial `[TV1][LUAT4] Qua nhiet`, quạt bật, còi kêu |
| `13_btn2_giu_tat_coi.png` | TC6 bước 2 | Serial `Giu 2s -> Tat coi`, còi im, quạt vẫn bật |
| `14_luat4_het_qua_nhiet.png` | TC6 bước 4 | DHT22 35 °C, Serial `[TV1][LUAT4] Het qua nhiet` |

Ảnh luật 3 (`15_luat3_chong_trom.png`) và ảnh LCD `ONL` chụp sau, khi chạy tích hợp với ThingsBoard.
