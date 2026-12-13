# Hướng dẫn chạy mạch thật — SmartRoom Mini (TV1)

Tổng hợp lệnh dùng hằng ngày: nạp code, đọc log, điền WiFi, các bước tích hợp đến khi xong.
Lắp mạch từng module xem [HUONG_DAN_LAP_MACH.md](HUONG_DAN_LAP_MACH.md); tiến độ xem [TV1_WORKLOG.md](TV1_WORKLOG.md).
Test trên mạch thật (cắm gì, thêm file gì, kịch bản offline/online + điện thoại): [HUONG_DAN_TEST_MACH_THAT.md](HUONG_DAN_TEST_MACH_THAT.md).

Mọi lệnh chạy trong **PowerShell**, tại thư mục `firmware` của repo:

```powershell
cd D:\Study\HUST\IOT\BTL\SmartRoom_IOT_2026\firmware
```

---

## 1. Lệnh hằng ngày

| Việc | Lệnh |
|---|---|
| Xem ESP32 đang ở cổng COM nào | `Get-PnpDevice -PresentOnly \| Where-Object FriendlyName -match 'CH340'` |
| Chỉ biên dịch (kiểm lỗi code) | `pio run` |
| Biên dịch + nạp code | `pio run -t upload` (thêm `--upload-port COM6` nếu có nhiều cổng) |
| Đọc log Serial | `pio device monitor --baud 115200` (thêm `--port COM6` nếu cần) |
| Thoát đọc log | `Ctrl + C` |
| Xem log từ đầu | đang mở monitor thì bấm nút **EN** trên ESP32 |

Cổng COM đổi theo cổng USB của laptop (đã gặp COM5 và COM6) — chạy lệnh dòng 1 nếu không chắc.

**Thứ tự chuẩn mỗi lần sửa code / sửa `secrets.h`:**

```powershell
pio run -t upload
```
```powershell
pio device monitor --baud 115200
```

Phải **tắt monitor (`Ctrl + C`) trước khi nạp code**, vì một cổng COM chỉ một chương trình dùng được.

---

## 2. Đọc log Serial — dòng nào nghĩa là gì

| Dòng log | Ý nghĩa |
|---|---|
| `=== SmartRoom Mini IoT (IT4735) - Booting ===` | ESP32 vừa khởi động |
| `[TV1] hw_edge san sang` | Phần TV1 (cảm biến, LCD, relay, nút) đã khởi tạo xong |
| `[TV1][SENS] T=28.6C H=55% L=40% (raw 2440) M=0` | Mỗi 2 s: nhiệt độ, độ ẩm, % ánh sáng (raw ADC), chuyển động PIR |
| `[TV1][WARN] Doc DHT22 that bai` | DHT22 lỏng dây / mất nguồn |
| `[TV1][BTN1] Den -> ON` | Bấm nút 1 |
| `[TV1][BTN2] Quat -> ON` | Bấm ngắn nút 2 |
| `[TV1][BTN2] Giu 2s -> Tat coi` | Giữ nút 2 ≥ 2 s |
| `[TV1][LUAT4] Qua nhiet ...` / `Het qua nhiet` | Luật 4 bật / hết (luật 1–3 không in log, nhìn LCD/LED) |
| `[TV2][WIFI] Dang ket noi toi ...` | Phần mạng (Đạt) đang vào WiFi |
| `[TV2][BUF] Mat mang -> luu dem LittleFS (n/100)` | Chưa có mạng/server → lưu tạm, có mạng sẽ gửi bù (đúng thiết kế; chỉ lưu khi đã có giờ NTP) |
| `[TV2][MQTTS] Ket noi TLS thanh cong ...` | Đã vào ThingsBoard qua cổng 8883, LCD chuyển `ONL` |
| `[TV2][RPC] setLight(true) -> da ap dung xuong phan cung` | Lệnh từ Web/điện thoại đã đổi GPIO |
| `E BOD: Brownout detector was triggered` | **Sụt nguồn** → ESP32 tự reset. Đổi cổng USB hoặc cấp 5 V riêng cho relay/PIR |

LCD dòng 2: `D:` đèn, `Q:` quạt, cuối dòng `ONL` = đã kết nối ThingsBoard, `OFF` = chạy offline (Edge Mode).

---

## 3. Lỗi hay gặp khi nạp / đọc log

| Lỗi | Cách sửa |
|---|---|
| `could not open port` / `Access is denied` | Đang mở monitor ở cửa sổ khác → `Ctrl + C` cửa sổ đó |
| `The system cannot find the file specified` (COMx) | Sai cổng COM hoặc USB đã rút / bị laptop ngắt → xem lại cổng (mục 1) |
| `Failed to connect to ESP32: Timed out... Connecting....` | Khi thấy `Connecting....` thì giữ nút **BOOT** 1–2 s rồi thả |
| Laptop mất CH340 ngay khi cắm mạch | Có thể chập 5 V–GND → rút USB, kiểm dây mới cắm |
| LCD nhấp nháy `SmartRoom Mini` liên tục | Brownout (mục 2) |

---

## 4. Điền WiFi & ThingsBoard

File `firmware/include/secrets.h` — **không commit** (đã nằm trong `.gitignore`). Tự mở và gõ, không dán mật khẩu vào chat.

```c
#define WIFI_SSID       "..."   // WiFi chinh, bat buoc 2.4 GHz
#define WIFI_PASS       "..."
#define BACKUP_SSID     "..."   // du phong, vd hotspot dien thoai
#define BACKUP_PASS     "..."
#define TB_HOST         "..."   // IP may chay Docker ThingsBoard (TV3 cung cap)
#define TB_ACCESS_TOKEN "..."   // Access Token thiet bi SmartRoom_Node01 (TV3 cung cap)
```

File `firmware/include/ca_cert.h`: dán nội dung `ca.crt` do TV3 gửi (giữ đúng định dạng như `ca_cert.h.example`). Cũng **không commit**.

Sửa xong **phải nạp lại code** (mục 1) — WiFi/token được biên dịch vào firmware.

| Đã điền | Kết quả mong đợi |
|---|---|
| Chỉ WiFi | Hết dòng `Dang ket noi toi Ten_WiFi_Chinh`, có IP; LCD vẫn `OFF` (chưa có server) |
| WiFi + `TB_HOST` + token + `ca_cert.h`, ThingsBoard đang chạy, **cùng mạng** | Kết nối MQTTS 8883 thành công, hết dòng đệm LittleFS, LCD `ONL` |

---

## 5. Các bước tích hợp đến khi xong

Đánh dấu `[x]` khi xong; chi tiết và hạn ở mục "Việc còn lại" đầu [TV1_WORKLOG.md](TV1_WORKLOG.md).

- [ ] **I1. Nguồn 5 V riêng** cho relay + PIR (adapter jack DC của đế / củ sạc), GND chung. Làm trước để không brownout khi WiFi chạy.
- [ ] **I2. WiFi:** điền `WIFI_SSID/PASS` → nạp → log có IP.
- [ ] **I3. ThingsBoard:** nhận `TB_HOST`, token, `ca.crt` từ TV3 → điền → nạp → LCD `ONL`.
- [ ] **I4. Telemetry:** trên ThingsBoard, thiết bị `SmartRoom_Node01` → *Latest telemetry* thấy `temp, hum, light_pct, motion` cập nhật ~5 s.
- [ ] **I5. Mạch → Web:** bấm nút 1/2 → Web đổi trạng thái đèn/quạt ngay, `source = local_button`.
- [ ] **I6. Web → mạch (RPC):** bấm Đèn/Quạt trên Web → relay tách, LED đổi, `source = remote`; thử `silenceBuzzer`, `setAutoMode`.
- [ ] **I7. Luật 3 chống trộm (TC7):** Web bật Away Mode + vẫy tay trước PIR → còi kêu, Web có Alarm `CRITICAL`.
- [ ] **I8. Luật 4 qua Web:** hạ `temp_alarm` trên Web (vd 30) → nắm DHT22 → còi + quạt, Alarm `MAJOR`; trả ngưỡng về 38.
- [ ] **I9. Mất mạng:** tắt WiFi → LCD `OFF`, luật vẫn chạy, log `Da luu dem LittleFS` → bật lại WiFi → LCD `ONL`, dữ liệu gửi bù.
- [ ] **I10. Chạy liên tục 24–72 h** (bắt đầu muộn nhất 14/12): nguồn riêng, laptop không ngủ (hoặc cấp nguồn ESP32 bằng củ sạc), báo TV3 giờ bắt đầu để chạy `reliability_summary.py`.

Mỗi bước: chụp ảnh (Serial + Web/mạch) vào `firmware/wokwi/screenshots/real_*`, ghi kết quả vào WORKLOG.
