# Hướng dẫn lắp mạch thật — SmartRoom Mini (TV1)

Làm lần lượt từ **B1 → B10**. Mỗi bước có: việc cần làm → cách nối → kết quả đúng → lỗi hay gặp → video tham khảo.
Mỗi lần chỉ thêm **một** module, kiểm xong mới thêm module tiếp theo, để khi lỗi thì biết ngay lỗi ở module vừa thêm.

> **Kẹt ở đâu thì chat ở đó.** Gửi theo mẫu:
> `Đang ở B5 (LDR). Đã nối: ... Serial in ra: <dán log>. LCD hiện: ... (kèm ảnh mạch nếu có)`
> Mã bước (B1, B2, …) giúp mình biết ngay bạn đang ở đâu mà không phải hỏi lại.

> **Video:** link dưới đây là link **tìm kiếm** YouTube (luôn mở được). Chọn video có ESP32 + đúng tên module.
> Video thường dùng Arduino IDE; dự án này dùng **PlatformIO**, nên chỉ xem phần **nối dây**, phần code đã có sẵn.

---

## Tiến độ (đánh dấu `[x]` khi xong)

- [x] B0. Chuẩn bị đồ & dụng cụ
- [x] B1. Nạp code vào ESP32 trần (COM5, 2026-12-09)
- [x] B2. Nguồn & dây GND chung trên breadboard
- [x] B3. LCD 1602 I2C (VCC → chân 5V khối nguồn 2×2 cạnh D13, GND → GND cột phải; xem WORKLOG bước 8)
- [x] B4. DHT22 (T=27.8C H=78%)
- [x] B5. LDR (đúng chiều: che 21 %, rọi 93 %)
- [x] B6. PIR (luật 1: che LDR + vẫy → D:ON)
- [x] B7. 2 nút bấm
- [x] B8. Relay + LED (Đèn, Quạt)
- [x] B9. Còi (I/O chạm GND kêu; luật 4 chờ máy sấy, làm ở TC6)
- [ ] B10. Chạy lại TC0–TC6 trên mạch thật & chụp ảnh

---

## Bảng nối dây tổng (tra nhanh)

> **Nguồn trên đế của nhóm:** khối 2×2 cạnh D13 — 2 chân **5V** (hàng trên) và 2 chân **3.3V** (hàng dưới), có điện khi cắm USB. Lấy 5 V / 3.3 V cho module ở đây. Cột V của hàng S-V-G chỉ có điện khi cắm jack DC; cột **G** luôn là GND — lấy GND cho module ở đây.

| Module | Chân module → ESP32 | Nguồn |
|---|---|---|
| LCD 1602 I2C | SDA → **21**, SCL → **22** | VCC → **VIN (5 V)** |
| DHT22 (3 chân) | DATA/OUT → **4** | VCC → **3V3** |
| LDR module 4 chân | **AO → 34** (DO để trống) | VCC → **3V3** |
| PIR HC-SR501 | OUT → **27** | VCC → **VIN (5 V)** |
| Nút 1 (Đèn) | một chân → **32**, chân kia → GND | không cần trở (dùng `INPUT_PULLUP`) |
| Nút 2 (Quạt / tắt còi) | một chân → **33**, chân kia → GND | như trên |
| Relay kênh 1 (Đèn) | IN1 → **26** | VCC → **VIN (5 V)**, jumper **H** |
| Relay kênh 2 (Quạt) | IN2 → **25** | như trên |
| LED xanh lá (Đèn) | **26** → trở 200 Ω → chân dài LED, chân ngắn → GND | — |
| LED đỏ (Quạt) | **25** → trở 200 Ω → chân dài LED, chân ngắn → GND | — |
| Còi (kích mức THẤP) | I/O → **18** | VCC → **3V3** |

**Mọi GND nối chung.** Không dùng các chân 0, 2, 12, 15 (chân strapping, làm ESP32 không boot được).

---

## B0. Chuẩn bị

- Đồ: ESP32 DevKit V1 (CH340), đế/breadboard, dây cắm đực-cái, đực-đực, cáp USB **có dây dữ liệu** (cáp chỉ sạc sẽ không nạp được), đồng hồ vạn năng nếu có.
- Máy tính: cài driver **CH340** (xem B1).
- Mở sẵn file này và Serial Monitor.

## B1. Nạp code vào ESP32 trần (chưa cắm module nào)

1. Cắm USB. Mở *Device Manager* → *Ports (COM & LPT)*, phải thấy `USB-SERIAL CH340 (COMx)`.
   Nếu không thấy → cài driver CH340, rút cắm lại.
2. Sửa `firmware/include/secrets.h`: `WIFI_SSID`, `WIFI_PASS` = WiFi thật (file này **không commit**).
   Chưa có WiFi/ThingsBoard cũng không sao: phần của TV1 vẫn chạy ở chế độ Edge (offline).
3. Trong thư mục `firmware`:
   ```powershell
   pio run -t upload
   ```
   ```powershell
   pio device monitor
   ```
4. **Kết quả đúng:** Serial hiện
   ```
   === SmartRoom Mini IoT (IT4735) - Booting ===
   [TV1] hw_edge san sang
   [TV1][SENS] T=... (cứ 2 s một dòng)
   ```
   Lúc này chưa có cảm biến nên `[TV1][WARN] Doc DHT22 that bai` là **bình thường**.

**Lỗi hay gặp:**
- `Failed to connect to ESP32: Timed out... Connecting....` → khi thấy `Connecting...` thì **giữ nút BOOT** trên board 1–2 s rồi thả.
- `could not open port` → đang mở Serial Monitor ở cửa sổ khác, tắt đi rồi nạp lại.
- Serial ra ký tự rác → kiểm tốc độ phải là **115200**.

**Video:** [Cài driver CH340 cho ESP32](https://www.youtube.com/results?search_query=install+CH340+driver+ESP32+windows) ·
[Nạp code ESP32 bằng PlatformIO](https://www.youtube.com/results?search_query=ESP32+PlatformIO+VS+Code+upload+tutorial) ·
[Lỗi Timed out waiting for packet header](https://www.youtube.com/results?search_query=ESP32+failed+to+connect+timed+out+boot+button)

## B2. Nguồn & GND chung

- Cắm ESP32 lên breadboard/đế. Kéo **VIN (5 V)** ra một thanh nguồn, **3V3** ra thanh nguồn còn lại, **GND** ra cả hai thanh.
- Đánh dấu rõ thanh nào là 5 V, thanh nào là 3.3 V (dán băng dính/ghi chú) để không cấp nhầm.
- Nếu có đồng hồ: đo VIN–GND ≈ 4.7–5 V, 3V3–GND ≈ 3.3 V.

**Video:** [Breadboard cơ bản cho người mới](https://www.youtube.com/results?search_query=breadboard+co+ban+cho+nguoi+moi) ·
[Chân nguồn ESP32 VIN 3V3 GND](https://www.youtube.com/results?search_query=ESP32+DevKit+V1+pinout+VIN+3V3)

## B3. LCD 1602 I2C

1. Nối theo bảng: VCC → VIN, GND → GND, SDA → 21, SCL → 22.
2. Bật nguồn. **Kết quả đúng:** dòng 1 `T:..C H:..% L:..%`, dòng 2 `D:OFF Q:OFF [OFF]`.
3. Màn hình sáng đèn nhưng **không thấy chữ / chỉ thấy ô vuông** → vặn **biến trở xanh** sau lưng LCD bằng tua vít cho tới khi rõ chữ (lỗi số 1, rất hay gặp).
4. Vặn biến trở rồi vẫn không có chữ → địa chỉ I2C có thể là **0x3F** chứ không phải 0x27.
   Chat: *"B3 cần quét I2C"* — mình tạo project quét địa chỉ riêng (không đụng code nhóm).
   `LCD_I2C_ADDR` nằm trong `config.h` (file khóa cứng) nên nếu phải đổi thì cần báo nhóm.
5. Kinh nghiệm thực tế (2026-12-09): cấp 3.3 V → không có chữ; cắm cột **V** của đế (không có jack DC) → LCD tắt, ESP32 kẹt;
   ký tự rác → reset ESP32 sau khi LCD có điện; chữ mờ dù vặn biến trở → VCC chưa đủ 5 V, chuyển VCC sang chân **5V** của khối nguồn 2×2 cạnh D13.

**Video:** [LCD 1602 I2C với ESP32](https://www.youtube.com/results?search_query=ESP32+LCD+1602+I2C+tutorial) ·
[Chỉnh độ tương phản LCD I2C](https://www.youtube.com/results?search_query=LCD+I2C+no+text+adjust+contrast+potentiometer) ·
[Quét địa chỉ I2C scanner](https://www.youtube.com/results?search_query=ESP32+I2C+scanner+find+address)

## B4. DHT22

1. Module 3 chân: VCC (+) → **3V3**, GND (−) → GND, OUT/DATA → **4**.
   Nhìn kỹ chữ in trên module, mỗi hãng xếp chân khác nhau.
2. **Kết quả đúng:** Serial `T=29.x C H=6x %` (nhiệt độ phòng), không còn dòng `WARN`; LCD hiện nhiệt độ.
3. Kiểm thêm: hà hơi/nắm tay quanh cảm biến → H và T tăng sau vài giây.

**Lỗi hay gặp:** vẫn `WARN Doc DHT22 that bai` → nối sai chân DATA hoặc lỏng dây; đo lại chân VCC có 3.3 V không.

**Video:** [DHT22 với ESP32](https://www.youtube.com/results?search_query=ESP32+DHT22+module+tutorial)

## B5. LDR (quang trở module 4 chân)

1. VCC → **3V3** (không dùng 5 V vì AO đi thẳng vào ADC tối đa 3.3 V), GND → GND, **AO → 34**. Chân **DO để trống**.
2. **Kết quả đúng:** Serial `L=..% (raw ....)`:
   - Che tay kín → `L` **giảm** (gần 0–20 %).
   - Rọi đèn pin điện thoại → `L` **tăng** (gần 80–100 %).
3. Nếu chiều bị **ngược** (che tay mà L tăng) → chat *"B5 LDR ngược chiều"*, đổi 1 hằng số trong `sensors.cpp`.

**Video:** [Module quang trở LDR AO DO với ESP32](https://www.youtube.com/results?search_query=ESP32+LDR+module+analog+AO+DO)

## B6. PIR HC-SR501

1. VCC → **VIN (5 V)** (PIR cần ≥ 4.5 V), GND → GND, OUT → **27**.
2. Chỉnh trên module (nhìn từ mặt có 2 biến trở, mắt cảm biến quay xuống):
   - Biến trở **Time (Tx)**: vặn **ngược chiều kim đồng hồ hết cỡ** → giữ tín hiệu ngắn nhất (~3 s).
   - Biến trở **Sensitivity (Sx)**: để giữa.
   - Jumper chế độ: đặt **H (repeat trigger)** nếu có.
3. Sau khi cấp điện **đợi 30–60 s** cho PIR ổn định (giai đoạn này nó báo bừa, là bình thường).
4. **Kết quả đúng:** đứng yên/ra khỏi tầm → `M=0`; vẫy tay → `M=1`.
5. Kiểm luật 1: che LDR cho tối + vẫy tay → LCD `D:ON` (luật 1 không in log Serial, nhìn LCD).

**Lỗi hay gặp:** `M` luôn bằng 1 → chưa đợi đủ thời gian ổn định, hoặc biến trở Time đang vặn quá lớn.

**Video:** [Chỉnh HC-SR501 PIR sensitivity time](https://www.youtube.com/results?search_query=HC-SR501+PIR+sensor+adjust+sensitivity+time+delay) ·
[PIR với ESP32](https://www.youtube.com/results?search_query=ESP32+PIR+HC-SR501+tutorial)

## B7. 2 nút bấm

1. Nút 4 chân trên breadboard: đặt **vắt ngang rãnh giữa**, dùng 2 chân **chéo nhau** (chắc chắn là 2 phía của công tắc).
   - Nút 1: một chân → **32**, chân chéo → GND.
   - Nút 2: một chân → **33**, chân chéo → GND.
2. **Kết quả đúng:**
   - Bấm nút 1 → `[TV1][BTN1] Den -> ON`, LCD `D:ON`.
   - Bấm ngắn nút 2 → `[TV1][BTN2] Quat -> ON`, LCD `Q:ON`.
   - Giữ nút 2 ≥ 2 s → `[TV1][BTN2] Giu 2s -> Tat coi`.

**Lỗi hay gặp:** bấm không ăn hoặc bị ăn liên tục → nối 2 chân cùng một phía (luôn thông). Xoay nút 90°.

**Video:** [Nút nhấn 4 chân trên breadboard](https://www.youtube.com/results?search_query=4+pin+push+button+breadboard+how+it+works) ·
[ESP32 INPUT_PULLUP button](https://www.youtube.com/results?search_query=ESP32+push+button+INPUT_PULLUP)

## B8. Relay 2 kênh + LED (Đèn, Quạt)

> **Kinh nghiệm thực tế (2026-12-10):** (1) dây phải luồn vào **lỗ mặt bên** cầu đấu vít rồi vặn chặt, không cắm vào lỗ trên đầu vít;
> (2) nhớ cấp **5 V vào thanh nguồn breadboard**; (3) LCD nhấp nháy `SmartRoom Mini` + Serial `Brownout detector was triggered` → nguồn USB yếu: đổi cổng USB hoặc cấp 5 V riêng;
> (4) relay tách mà LED không sáng → thử LED ở hàng +, không sáng thì thay LED.

1. Relay: VCC → **VIN (5 V)**, GND → GND, IN1 → **26**, IN2 → **25**. Jumper chọn mức kích đặt **H**.
   (Nếu module có thêm jumper `JD-VCC`/`VCC`, giữ nguyên jumper nối 2 chân đó.)
2. LED: **26** → trở 200 Ω → chân **dài** LED xanh lá; chân **ngắn** → GND. Tương tự **25** → trở → LED đỏ → GND.
3. Phía tải của relay (COM/NO/NC) **chưa cần nối gì**; chỉ cần nghe tiếng "tách" và thấy đèn báo trên relay là đủ.
   **Không nối điện 220 V.**
4. **Kết quả đúng:** bấm nút 1 → relay 1 kêu tách + LED xanh lá sáng; bấm nút 2 → relay 2 + LED đỏ.

**Lỗi hay gặp:**
- Relay **ngược** (lúc khởi động đã đóng, bấm thì nhả) → jumper đang ở L, chuyển sang **H**.
- Đèn báo relay sáng nhưng không nghe tách → VCC relay đang cấp 3.3 V, chuyển sang VIN 5 V.
- ESP32 tự khởi động lại khi relay đóng → nguồn USB yếu; thử cổng USB khác/cáp ngắn hơn, báo ngay trong chat.

**Video:** [Relay module 2 kênh với ESP32](https://www.youtube.com/results?search_query=ESP32+2+channel+relay+module+tutorial) ·
[Jumper H L trên relay module](https://www.youtube.com/results?search_query=relay+module+high+low+level+trigger+jumper) ·
[LED với điện trở trên breadboard](https://www.youtube.com/results?search_query=LED+resistor+breadboard+long+leg+anode)

## B9. Còi (kích mức THẤP)

1. Module còi 3 chân: VCC → **3V3**, GND → GND, I/O → **18**.
   (Nếu còi chỉ có 2 chân, **đừng tự nối** — chat *"B9 còi 2 chân"* để mình chỉ cách nối an toàn.)
2. **Kết quả đúng:** lúc khởi động còi **im**. Kiểm bằng luật 4: hơ máy sấy/nắm tay giữ DHT22 cho tới khi `T > 38 °C`
   → `[TV1][LUAT4] Qua nhiet ...`, còi kêu + quạt bật. Giữ nút 2 trong 2 s → còi tắt.
3. Nếu còi **kêu ngay khi vừa cấp điện** → chat *"B9 còi kêu liên tục"*: có thể module của bạn kích mức cao.

**Video:** [Active buzzer module low level trigger](https://www.youtube.com/results?search_query=active+buzzer+module+low+level+trigger+ESP32)

## B10. Chạy lại TC0–TC6 trên mạch thật

- Làm đúng kịch bản trong [firmware/wokwi/KICH_BAN_TEST.md](../../wokwi/KICH_BAN_TEST.md), chỉ khác là thao tác bằng tay thật
  (che tay/đèn pin cho LDR, vẫy tay cho PIR, hơ nóng DHT22 cho luật 2 và 4).
- Mỗi TC chụp **1 ảnh mạch** (thấy LCD + LED) + **1 ảnh Serial**, lưu vào `screenshots/` với tiền tố `real_` (ví dụ `real_06_luat1_phong_toi.jpg`).
- Chat *"B10 xong TC…"* kèm ảnh để mình kiểm và ghi vào WORKLOG.

---

## Mẫu ghi nhanh sau mỗi bước (dán vào chat)

```
Bước: B_
Kết quả: OK / Lỗi
Serial (5–10 dòng cuối):
...
Ảnh: (nếu có)
Ghi chú: (đã thử gì)
```
