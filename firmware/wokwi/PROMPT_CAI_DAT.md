# Prompt cài đặt môi trường build & mô phỏng (dán nguyên khối dưới đây vào AI bên ngoài)

> Copy từ dòng `---BẮT ĐẦU PROMPT---` đến `---HẾT PROMPT---`. Không dán kèm nội dung `secrets.h`, `ca_cert.h`, token ThingsBoard hay mật khẩu Wi-Fi.

---BẮT ĐẦU PROMPT---

Bạn là trợ lý kỹ thuật nhúng ESP32. Hãy hướng dẫn tôi **từng bước, có lệnh cụ thể cho Windows 11 (PowerShell)**, cài môi trường để build và mô phỏng một dự án ESP32 PlatformIO. Sau mỗi bước, nói rõ tôi cần thấy kết quả gì để biết bước đó thành công, và cách xử lý các lỗi hay gặp.

## Bối cảnh máy
- Windows 11, đã có VS Code, Python 3.12 (có `pip`), Git, Google Chrome.
- **Chưa cài PlatformIO** (lệnh `pio` chưa có trong PATH).
- Dự án là repo Git, thư mục làm việc: `SmartRoom_IOT_2026/` (đồ án môn IoT, nhóm 4 người).

## Cấu trúc dự án (phần firmware)
```
firmware/
├── platformio.ini            # env esp32dev, framework arduino, filesystem littlefs
├── include/
│   ├── config.h  state.h  hw_edge.h  net_mqtt.h
│   ├── secrets.h.example     # mẫu: WIFI_SSID/PASS, BACKUP_SSID/PASS, TB_HOST, TB_MQTTS_PORT 8883, TB_ACCESS_TOKEN
│   └── ca_cert.h.example     # mẫu chứng chỉ CA cho MQTTS (TLS)
├── src/
│   ├── main.cpp              # setup(): hw_init + net_init; loop(): hw_loop + net_loop (non-blocking)
│   ├── hw_edge/              # phần của tôi: sensors.cpp actuators.cpp lcd_display.cpp auto_edge.cpp
│   └── net_mqtt/             # phần bạn khác: wifi_ntp.cpp mqtt_tls.cpp json_codec.cpp offline_buffer.cpp
└── wokwi/
    ├── diagram.json          # sơ đồ mạch Wokwi
    └── wokwi.toml            # firmware = "../.pio/build/esp32dev/firmware.bin", elf = "../.pio/build/esp32dev/firmware.elf"
```

`platformio.ini`:
```ini
[env:esp32dev]
platform = espressif32
board = esp32dev
framework = arduino
monitor_speed = 115200
board_build.filesystem = littlefs
lib_deps =
    knolleary/PubSubClient@^2.8
    bblanchon/ArduinoJson@^7.2.0
    adafruit/DHT sensor library@^1.4.6
    adafruit/Adafruit Unified Sensor@^1.1.14
    marcoschwartz/LiquidCrystal_I2C@^1.1.4
```

## Phần cứng (để bạn hiểu mạch, không cần mua thêm)
ESP32 DevKit V1 30 chân (chip nạp CH340, cổng Type-C), DHT22 (GPIO4), PIR HC-SR501 (GPIO27), LDR module chân AO (GPIO34/ADC1), LCD 1602 I2C (SDA 21, SCL 22, địa chỉ 0x27), 2 nút INPUT_PULLUP (GPIO32, 33), relay 2 kênh + LED cho đèn (GPIO26) và quạt (GPIO25), còi chủ động kích mức thấp (GPIO18). Toàn bộ tải 5 V DC.

## Ràng buộc bắt buộc (đừng đề xuất vi phạm)
- **Không sửa** `platformio.ini`, `include/*.h`, `src/main.cpp`, `src/net_mqtt/` (file dùng chung/của bạn khác). Nếu build lỗi do các file đó, chỉ giải thích nguyên nhân để tôi báo nhóm.
- Kết nối server bắt buộc **MQTTS cổng 8883 có kiểm tra chứng chỉ CA** (`setCACert`); **không** đề xuất `setInsecure()` hay hạ xuống MQTT/HTTP thường.
- `secrets.h` và `ca_cert.h` **không được commit** (đã có trong `.gitignore`); chỉ tạo bản local từ file `.example`.
- Wokwi dùng Wi-Fi `"Wokwi-GUEST"`, mật khẩu rỗng, kênh 6.

## Việc tôi cần bạn hướng dẫn
1. **Cài PlatformIO**: so sánh ngắn 2 cách (extension *PlatformIO IDE* trong VS Code, hoặc `pip install platformio` dùng CLI) và khuyên tôi một cách. Cách thêm `pio` vào PATH trên Windows nếu dùng CLI. Lệnh kiểm tra: `pio --version`.
2. **Driver CH340** cho Windows 11 để nạp mạch thật: cách kiểm tra trong Device Manager đã nhận cổng COM chưa.
3. **Chuẩn bị file bí mật local**: copy `secrets.h.example` → `secrets.h`, `ca_cert.h.example` → `ca_cert.h` bằng PowerShell. Giải thích tôi nên điền gì để chỉ cần **build thành công** (chưa cần kết nối server thật).
4. **Build lần đầu**: `cd firmware; pio run`. Giải thích output thành công trông như thế nào (đường dẫn `.pio/build/esp32dev/firmware.bin`, dung lượng RAM/Flash). Liệt kê lỗi build hay gặp với các thư viện trên (ArduinoJson v7, LiquidCrystal_I2C trên ESP32, DHT cần Adafruit Unified Sensor…) và cách xử lý **không sửa file bị khóa**.
5. **Wokwi trong VS Code**: cài extension *Wokwi Simulator*, kích hoạt license miễn phí, và cách chạy khi `wokwi.toml` + `diagram.json` nằm trong `firmware/wokwi/` chứ không ở thư mục gốc workspace (mở thư mục nào, lệnh "Wokwi: Start Simulator"/chọn file cấu hình ra sao). Cách mở Serial Monitor trong Wokwi, cách chỉnh nhiệt độ DHT22, độ sáng photoresistor (lux), bật PIR, bấm nút trong mô phỏng.
6. **Phương án dự phòng chạy trên wokwi.com bằng Chrome** (không dùng extension): cách tạo project ESP32 và đưa code nhiều file `.cpp/.h` + `diagram.json` + thư viện lên đó.
7. **Kết nối mạng trong mô phỏng**: Wokwi (VS Code hoặc web) có kết nối được tới ThingsBoard chạy Docker trên `localhost` của máy tôi qua MQTTS 8883 không? Nếu cần "Wokwi Private Gateway" hay cấu hình `[net]` trong `wokwi.toml` thì nói rõ điều kiện (miễn phí hay trả phí) — nếu không chắc chắn, hãy nói là không chắc và cách tôi tự kiểm tra.
8. **Nạp mạch thật**: `pio run -t upload` và `pio device monitor -b 115200`; xử lý lỗi "Failed to connect to ESP32" (giữ nút BOOT), sai cổng COM.

## Định dạng trả lời mong muốn
- Trả lời bằng tiếng Việt, chia theo đúng 8 mục trên, mỗi mục có: lệnh (khối code PowerShell), kết quả mong đợi, lỗi thường gặp → cách sửa.
- Chỗ nào bạn không chắc (phiên bản, tính năng trả phí của Wokwi…) thì ghi rõ "chưa chắc" và chỉ nguồn chính thức để tôi kiểm tra (docs.platformio.org, docs.wokwi.com).
- Cuối cùng cho tôi một checklist ngắn để báo lại: `pio --version`, kết quả `pio run` (dòng SUCCESS hoặc 20 dòng lỗi đầu tiên), Wokwi đã chạy được chưa, Serial in ra gì.

---HẾT PROMPT---

## Sau khi làm theo, gửi lại cho Claude trong repo
- Output `pio --version` và kết quả `pio run` (dòng `SUCCESS` hoặc khoảng 20 dòng lỗi đầu).
- Wokwi chạy được chưa; ảnh chụp / nội dung Serial (`[TV1][SENS] ...`) và LCD.
