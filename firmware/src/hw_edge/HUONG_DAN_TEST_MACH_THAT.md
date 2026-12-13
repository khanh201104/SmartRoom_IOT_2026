# Hướng dẫn test trên mạch thật — SmartRoom Mini (TV1)

Làm theo thứ tự từ trên xuống: **cắm mạch → thêm file cấu hình → nạp code → test offline → test online + điện thoại**.

- Lệnh nạp code / đọc log chi tiết: [HUONG_DAN_CHAY.md](HUONG_DAN_CHAY.md).
- Lắp từng module: [HUONG_DAN_LAP_MACH.md](HUONG_DAN_LAP_MACH.md).
- Kịch bản đầy đủ TC0–TC11 của TV3: `HUONG_DAN_TEST.md` ở thư mục gốc repo.

Code dùng để test: nhánh `feat/tv1-hw-edge` (đã gộp `dev` ngày 13/12, chứa code của cả 4 người).

---

## 0. Lấy code mới nhất

```powershell
cd D:\Study\HUST\IOT\BTL\SmartRoom_IOT_2026
git checkout feat/tv1-hw-edge
git pull
git fetch origin; git merge origin/dev     # chỉ cần khi nhóm có commit mới trên dev
```

`secrets.h` và `ca_cert.h` không nằm trong Git, nên đổi nhánh hay pull đều không mất.

---

## 1. Cần cắm gì

### 1.1. Đồ cần có trên bàn

| Món | Ghi chú |
|---|---|
| Mạch đã lắp (ESP32 + đế + breadboard) | Đúng bảng chân ở mục 1.2 |
| **Cáp USB data** (không phải cáp chỉ sạc) | Cắm laptop → ESP32; Windows nhận cổng CH340 (thường COM5/COM6) |
| **Nguồn 5 V riêng** cho relay + PIR | Adapter jack DC của đế hoặc củ sạc 5 V ≥ 1 A. **Nối chung GND** với ESP32. Cần cho test có WiFi và bắt buộc khi chạy 24 h |
| Điện thoại | Phát hotspot **2.4 GHz** và mở Web dashboard |
| Laptop chạy ThingsBoard (Docker) | Máy của bạn hoặc của TV3, phải **cùng mạng** với ESP32 |
| Máy sấy tóc (không bắt buộc) | TC4/TC6. Không có thì hạ ngưỡng từ Web (mục 5) |

### 1.2. Kiểm lại dây trước khi cấp điện

| Thiết bị | Chân tín hiệu → ESP32 | Nguồn |
|---|---|---|
| LCD 1602 I2C | SDA → 21, SCL → 22 | VCC → **5 V** (khối 2×2 cạnh D13), không dùng 3.3 V |
| DHT22 | DATA → 4 | 3.3 V |
| LDR 4 chân | **AO** → 34 (DO để trống) | 3.3 V |
| PIR HC-SR501 | OUT → 27 | **5 V** |
| Relay 2 kênh | IN1 → 26 (đèn, LED xanh lá), IN2 → 25 (quạt, LED đỏ) | **5 V**, jumper **H** |
| Còi (kích mức THẤP) | I/O → 18 | 3.3 V |
| Nút 1 (đèn) / Nút 2 (quạt, tắt còi) | 32 / 33, chân còn lại → GND | — |

Tất cả GND nối chung. Cột **V** của hàng S-V-G trên đế chỉ có điện khi cắm jack DC; cột **G** luôn là GND.

### 1.3. Thứ tự cấp điện

1. Cắm nguồn 5 V riêng (nếu có), sau đó cắm USB vào laptop.
2. Lúc khởi động, còi phải **im**. Nếu còi kêu liên tục, kiểm lại dây I/O còi ở chân 18.
3. Chờ PIR ổn định 30–60 s rồi mới test chuyển động.

---

## 2. Cần thêm file gì

Có 2 file ở `firmware/include/`. Cả hai đều **không commit** và **không dán nội dung vào chat**.

| File | Lấy từ đâu | Hiện trạng (13/12) |
|---|---|---|
| `secrets.h` | Tự điền: WiFi + IP và token do TV3 gửi | ❌ Vẫn là giá trị mẫu |
| `ca_cert.h` | Nội dung file `backend/certs/ca.crt` (TV3 tạo) | ❌ Vẫn là bản mẫu (`PASTE_...`) |

Nếu chưa có file thì tạo từ bản mẫu:
```powershell
copy firmware\include\secrets.h.example firmware\include\secrets.h
copy firmware\include\ca_cert.h.example firmware\include\ca_cert.h
```

### 2.1. `secrets.h`

```c
#define WIFI_SSID       "..."   // WiFi chinh, bat buoc 2.4 GHz
#define WIFI_PASS       "..."
#define BACKUP_SSID     "..."   // hotspot dien thoai du phong
#define BACKUP_PASS     "..."
#define TB_HOST         "..."   // IP LAN cua laptop chay Docker ThingsBoard
#define TB_MQTTS_PORT   8883
#define TB_ACCESS_TOKEN "..."   // Access Token cua thiet bi SmartRoom_Node01
```

- Xem IP laptop: `ipconfig`, lấy dòng IPv4 của card Wi-Fi.
- `TB_HOST` phải **trùng IP lúc TV3 tạo chứng chỉ** (`gen_certs.ps1`). Nếu đổi mạng làm IP đổi, phải tạo lại chứng chỉ và dán lại `ca_cert.h`.

### 2.2. `ca_cert.h`

Mở `ca.crt` bằng Notepad, copy toàn bộ từ `-----BEGIN CERTIFICATE-----` đến `-----END CERTIFICATE-----`. Dán thay cho 3 dòng mẫu nằm giữa `R"EOF(` và `)EOF"`.

### 2.3. Cần xin TV3 (hoặc tự làm nếu chạy Docker trên máy mình)

1. Thống nhất **laptop nào chạy ThingsBoard** và **mạng nào dùng chung**. Đề xuất: laptop mang đi demo + hotspot điện thoại 2.4 GHz.
2. Nhận 3 thứ: **IP laptop đó**, **Access Token `SmartRoom_Node01`**, file **`ca.crt`**.
3. Trên laptop chạy Docker: mở Windows Firewall chiều vào cho các cổng **8883** (MQTTS), **8080** (ThingsBoard), **5173** (Web React).

> Sửa `secrets.h` hoặc `ca_cert.h` xong **phải nạp lại code**, vì các giá trị này được biên dịch vào firmware.

---

## 3. Nạp code và mở log

```powershell
cd D:\Study\HUST\IOT\BTL\SmartRoom_IOT_2026\firmware
pio run -t upload            # thay --upload-port COM5 nếu có nhiều cổng
pio device monitor --baud 115200
```

Tắt monitor (`Ctrl + C`) trước mỗi lần nạp. Nếu nạp bị kẹt ở `Connecting....` thì giữ nút **BOOT** 1–2 s.

Log khởi động đúng (khoảng 5 s đầu):
```
=== SmartRoom Mini IoT (IT4735) - Booting ===
[TV1] hw_edge san sang
[TV2][CFG] Nguong khoi dong: fanOn=32.0 fanOff=30.0 alarm=38.0 light=40 timeout=60s
[TV2][BUF] LittleFS san sang, dang co 0 ban tin cho gui bu
[TV2][NET] Task mang da chay tren Core 0
[TV1][SENS] T=..C H=..% L=..% (raw ..) M=0      <- lap lai moi 2 s
```

---

## 4. Test offline — làm được ngay, chưa cần file ở mục 2

Khi `secrets.h` còn mẫu, mạch chạy **Edge Mode**: LCD cuối dòng 2 hiện `OFF`, Serial lặp `[TV2][WIFI] Dang ket noi toi "Ten_WiFi_Chinh"...`, cứ 15 s lại đổi sang `"Hotspot_4G_Du_Phong" (du phong)`. **Đây là bình thường.**

Đánh dấu `[x]` khi đạt. Mỗi mục chụp ảnh hoặc quay video, lưu vào `firmware/wokwi/screenshots/real_*`.

- [ ] **TC0 Khởi động:** còi im, đủ log như mục 3, LCD `T:.. H:.. L:..` / `D:OFF Q:OFF  OFF`.
- [ ] **TC1 Cảm biến:** hà hơi vào DHT22 → `H` tăng; che LDR → `L` < 40 %; soi đèn → `L` tăng; vẫy tay → `M=1`. LCD không chớp.
- [ ] **TC2 Luật 1 – đèn:** che LDR + vẫy tay → LED xanh sáng, relay tách, `D:ON`. Đứng ngoài tầm PIR 60 s → tắt. Phòng sáng + vẫy tay → **không** bật.
- [ ] **TC3 Nút 1 + giữ tay 120 s:** đèn đang tự bật, bấm nút 1 → `[TV1][BTN1] Den -> OFF`. Vẫy tay tiếp trong 120 s → đèn **vẫn tắt**.
- [ ] **TC4 Luật 2 – quạt:** máy sấy làm DHT22 > 32 °C → LED đỏ, `Q:ON`. Nguội về 30–32 °C → **vẫn bật**. < 30 °C → tắt.
- [ ] **TC5 Nút 2 bấm ngắn:** `[TV1][BTN2] Quat -> ON`, bấm lần nữa → `OFF`.
- [ ] **TC6 Luật 4 – quá nhiệt:** > 38 °C → `[TV1][LUAT4] Qua nhiet ...`, quạt + còi bật. Giữ nút 2 ≥ 2 s → `[TV1][BTN2] Giu 2s -> Tat coi`, còi im, quạt vẫn chạy. ≤ 35 °C → `[TV1][LUAT4] Het qua nhiet`.

Khi offline chưa có giờ NTP, log `[TV2][BUF] Chua dong bo NTP -> khong luu dem ban tin nay` là **đúng thiết kế**: bản tin chưa có mốc giờ thật thì không lưu. Muốn kiểm tra lưu đệm LittleFS thì làm TC10 ở mục 5, sau khi đã từng online.

---

## 5. Test online + điện thoại (sau khi có đủ file ở mục 2)

### 5.1. Kết nối thành công trông như thế nào

```
[TV2][WIFI] Da vao "<SSID>" | IP ESP32=192.168.x.x
[TV2][NTP] Da dong bo gio UTC: ...
[TV2][MQTTS] Ket noi <TB_HOST>:8883 ...
[TV2][MQTTS] Ket noi TLS thanh cong sau ... ms (lan 1, da xac minh CA)
```
LCD đổi `OFF` → **`ONL`**.

### 5.2. Mở dashboard trên điện thoại

Điện thoại vào **cùng mạng** với laptop chạy ThingsBoard, rồi chọn 1 trong 2 cách:

| Cách | Làm gì | Mở trên điện thoại |
|---|---|---|
| A. Dashboard trong ThingsBoard (khuyên dùng) | TV3/TV4 import `web/dashboards/smartroom_main_dashboard.json` | `http://<IP-laptop>:8080`, đăng nhập |
| B. Web React của TV4 | Trong `web/`: `npm ci` rồi `npm run dev -- --host` | `http://<IP-laptop>:5173` |

Cách B **phải có `--host`**; thiếu thì Vite chỉ nhận kết nối từ chính laptop. Nếu ThingsBoard ở máy khác, đặt trước `$env:TB_URL = "http://<IP-ThingsBoard>:8080"`.

### 5.3. Kịch bản

- [ ] **TC7 Online:** dashboard báo `Online`, `Firmware 1.0.0`, biểu đồ 4 cảm biến nhảy mỗi 5 s, giờ UTC+7.
- [ ] **TC8 RPC 2 chiều:** bật/tắt Đèn, Quạt trên điện thoại → LED đổi trong ≤ 2 s, Serial `[TV2][RPC] setLight(true) -> da ap dung xuong phan cung`. Bấm nút vật lý → công tắc trên điện thoại tự đổi theo.
- [ ] **TC9a Luật 3 – chống trộm:** bật **Away** → vẫy tay → còi kêu + Alarm `CRITICAL`. Bấm **Tắt còi** trên điện thoại → còi im.
- [ ] **TC9b Ngưỡng từ xa:** nhập `temp_fan_on = 19` → bị từ chối. Nhập `temp_alarm = 32`, `timeout_s = 15` → Serial `[TV2][CFG] Ap dung nguong moi: ...`. Rút điện cắm lại → `Nguong khoi dong` vẫn là giá trị mới. Dùng ngưỡng thấp để test luật 4 (Alarm `MAJOR`) **không cần máy sấy**; test xong trả về 38 / 60.
- [ ] **TC10 Mất mạng:** tắt hotspot 1–2 phút → LCD `OFF`, Web `Offline` sau ~20 s, nút và luật vẫn chạy, Serial `[TV2][BUF] ... -> luu dem LittleFS (n/100)`.
- [ ] **TC11 Có mạng lại:** bật hotspot → tự kết nối lại (chờ 2 → 4 → 8 → 16 → 30 s), LCD `ONL`, `[TV2][BUF] Da gui bu 1 goi, con lai ...` về 0, biểu đồ nối liền đoạn mất mạng.

---

## 6. Lỗi mạng hay gặp

| Log / hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| Lặp mãi `Dang ket noi toi "..."` | Sai SSID/pass hoặc WiFi 5 GHz | Sửa `secrets.h`; hotspot chọn băng 2.4 GHz |
| `Qua 20s chua co gio NTP` | Mạng không ra Internet | Dùng hotspot 4G có Internet |
| `That bai rc=-2` | Sai `TB_HOST`, Docker chưa chạy, firewall chặn 8883, IP khác IP trong chứng chỉ | `docker ps`; mở firewall; kiểm `ipconfig` trùng IP lúc tạo chứng chỉ |
| `TLS: ...certificate...` | `ca_cert.h` không khớp `ca.crt` của server | Dán lại đúng `ca.crt` mới nhất |
| `rc=4` / `rc=5` | Sai Access Token | Copy lại token `SmartRoom_Node01` |
| `Brownout detector was triggered` | Sụt nguồn khi relay đóng hoặc khi WiFi chạy | Cấp 5 V riêng cho relay + PIR, chung GND |
| Điện thoại không mở được trang | Khác mạng, thiếu `--host`, firewall chặn | Cùng hotspot; `npm run dev -- --host`; mở cổng 8080/5173 |

---

## 7. Sau mỗi buổi test

1. Lưu ảnh và video vào `firmware/wokwi/screenshots/real_*` (cắt thanh tab và taskbar).
2. Ghi kết quả ([ĐÃ KIỂM] / lỗi + cách sửa) vào [TV1_WORKLOG.md](TV1_WORKLOG.md).
3. Gửi TV3 các lỗi gặp được để đưa vào `docs/testing/test_results_and_error_log.md`.
