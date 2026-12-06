# ĐỀ XUẤT DỰ ÁN MÔN HỌC IT4735 – IOT VÀ ỨNG DỤNG

**Tên đề tài:** **SmartRoom Mini** — Hệ thống Giám sát Môi trường, Điều khiển Chiếu sáng – Quạt & Cảnh báo An ninh Phòng thông minh (IoT Smart Home)  
**Học phần:** IT4735 – IoT và Ứng dụng (SoICT – HUST)  
**Thời gian thực hiện:** 01 tuần (07 ngày)  
**Quy mô nhóm:** 04 thành viên  

---

## 1. Thông tin chung & Bối cảnh bài toán

### 1.1. Danh sách thành viên dự kiến

| STT | Họ và tên | MSSV | Vai trò chính (theo lớp kiến trúc) |
| :-: | :--- | :--- | :--- |
| 1 | Thành viên 1 *(điền tên)* | *(MSSV)* | Phụ trách Thiết bị & Firmware (ESP32, cảm biến, cơ cấu chấp hành, logic biên) |
| 2 | Thành viên 2 *(điền tên)* | *(MSSV)* | Phụ trách Nền tảng IoT Cloud, Dữ liệu & API (Docker, ThingsBoard CE, Rule Chain, Postman) |
| 3 | Thành viên 3 *(điền tên)* | *(MSSV)* | Phụ trách Giao diện Giám sát (Dashboard), Trải nghiệm điều khiển & Kịch bản Demo |
| 4 | Thành viên 4 *(điền tên)* | *(MSSV)* | Điều phối (PM), Bảo mật (TLS/Checklist), Kiểm thử bất lợi, Phân tích Kinh tế & Báo cáo |

### 1.2. Mô tả bài toán & Đối tượng người dùng
- **Vấn đề thực tế:** Trong các căn hộ nhỏ, phòng trọ sinh viên hoặc phòng làm việc tại nhà, người dùng thường quên tắt đèn/quạt khi ra khỏi phòng gây lãng phí điện, khó nắm bắt tình trạng nhiệt độ – độ ẩm bất thường trong phòng khi vắng nhà, và thiếu cảnh báo kịp thời khi có chuyển động xâm nhập bất thường lúc đi vắng. Các giải pháp nhà thông minh thương mại thường đắt đỏ, phụ thuộc vào đám mây hãng (mất mạng là mất điều khiển) và tiềm ẩn rủi ro rò rỉ dữ liệu sinh hoạt cá nhân.
- **Đối tượng người dùng:** Chủ hộ/sinh viên ở trọ (vai trò **Người dùng cuối / Customer** — xem số liệu, bật/tắt thiết bị, bật/tắt chế độ vắng nhà, nhận cảnh báo) và Quản trị viên hệ thống (vai trò **Tenant Admin** — cấu hình thiết bị, ngưỡng cảnh báo, kiểm tra trạng thái hệ thống).
- **Phạm vi tinh gọn cho 01 tuần:**
  - **Đại lượng đo (3 cảm biến):** Nhiệt độ & độ ẩm không khí (`DHT22`), chuyển động người (`PIR HC-SR501`), cường độ ánh sáng (`Quang trở LDR`).
  - **Cơ cấu chấp hành (3 tải 5V an toàn):** Đèn phòng (LED + Relay 5V kênh 1), Quạt làm mát (LED/Quạt mini 5V + Relay 5V kênh 2), Còi cảnh báo (Active Buzzer 5V) và Màn hình hiển thị tại chỗ (`LCD 16x2 I2C`) + 2 nút bấm vật lý.
  - **Kênh điều khiển & cảnh báo:** Bảng điều khiển Web thời gian thực (**ThingsBoard Dashboard**), cảnh báo hiển thị tức thời kèm còi tại chỗ; **hoạt động độc lập tại chỗ khi mất Internet**.
  - **Ưu điểm triển khai siêu tốc:** Tái sử dụng trực tiếp nền tảng mạch và mã nguồn **ESP32 + DHT22 + PIR + LED + LCD I2C** từ bài thực hành **Lab 4 & Lab 5**, hỗ trợ chạy đồng thời trên **mạch ESP32 thật** hoặc **mô phỏng Wokwi** (triệt tiêu rủi ro chậm giao linh kiện trong tuần). Toàn bộ tải dùng mức **5V DC**, không đấu nối trực tiếp điện lưới 220V AC nhằm bảo đảm an toàn điện tuyệt đối (theo lưu ý Mục 5.3.2, Chương 5).

---

## 2. Yêu cầu Chức năng & Yêu cầu Phi chức năng

### 2.1. Bảng Yêu cầu Chức năng (Functional Requirements)

| Mã | Tên chức năng | Mô tả chi tiết | Cách kiểm chứng nghiệm thu |
| :---: | :--- | :--- | :--- |
| **FR-01** | Thu thập & hiển thị dữ liệu môi trường | Đọc nhiệt độ (°C), độ ẩm (%RH), độ sáng (%) và trạng thái chuyển động (0/1) chu kỳ 5 giây/lần; hiển thị đồng thời trên LCD 16x2 và Dashboard Web. | So sánh số liệu trên LCD và biểu đồ Dashboard trong 5 phút liên tục; sai lệch đồng bộ thời gian ≤ 5 giây. |
| **FR-02** | Điều khiển 2 chiều từ xa có xác nhận trạng thái | Người dùng bật/tắt Đèn, Quạt và chế độ An ninh (`Away Mode`) trên Dashboard; ESP32 thực thi và gửi ngược trạng thái thực tế (`reported state`) về server. | Bấm nút trên Dashboard → LED/Relay đổi trạng thái và biểu tượng trên Web chỉ đổi màu sau khi nhận gói phản hồi từ ESP32. |
| **FR-03** | Tự động hóa theo ngữ cảnh & ngưỡng | Khi chế độ Tự động bật: (a) có người (`PIR=1`) và trời tối (`LDR < ngưỡng`) → tự bật Đèn, tự tắt sau 60 giây không có người; (b) nhiệt độ > 32°C → tự bật Quạt. | Kích hoạt cảm biến PIR + che cảm biến LDR / tăng nhiệt độ vượt 32°C → Đèn/Quạt tự bật đúng quy tắc. |
| **FR-04** | Cảnh báo an ninh & quá nhiệt đa mức | (a) Khi bật `Away Mode` mà `PIR=1` → kích hoạt còi Buzzer tại chỗ + tạo Alarm mức `CRITICAL` trên Dashboard; (b) Nhiệt độ > 38°C → tạo Alarm mức `MAJOR`; tự xóa/xác nhận cảnh báo (`Clear/Ack`) khi an toàn. | Bật `Away Mode`, tạo chuyển động trước PIR → còi kêu và bảng Alarm xuất hiện bản ghi mới kèm thời điểm. |
| **FR-05** | Điều khiển cục bộ khi mất Internet (Edge Mode) | Khi mất kết nối Wi-Fi/Server, người dùng vẫn bật/tắt Đèn và Quạt bằng 2 nút bấm vật lý, quy tắc PIR/nhiệt độ vẫn chạy trên ESP32 và LCD báo trạng thái `OFFLINE`. | Ngắt Wi-Fi/dừng container server → nhấn nút vật lý và kích PIR → Đèn/Quạt vẫn phản hồi tức thì (< 0,2 giây). |
| **FR-06** | Lưu đệm cục bộ & gửi bù (Store-and-Forward) | Khi mất kết nối MQTT, ESP32 lưu các bản tin đo kèm mốc thời gian UTC vào bộ đệm vòng `LittleFS` và tự động gửi bù theo thứ tự khi có mạng lại. | Ngắt mạng 2 phút rồi khôi phục → kiểm tra biểu đồ lịch sử trên ThingsBoard có đầy đủ các điểm dữ liệu trong khoảng mất mạng. |
| **FR-07** | Tra cứu lịch sử & xuất dữ liệu | Xem biểu đồ biến thiên nhiệt độ, độ ẩm, ánh sáng theo khung thời gian (1 giờ / 24 giờ / 7 ngày) và gọi REST API có xác thực JWT để truy xuất dữ liệu. | Chạy bộ test Postman lấy chuỗi thời gian (có `startTs`, `endTs`, `limit`) trả về HTTP 200 kèm JSON đúng định dạng. |

### 2.2. Bảng Yêu cầu Phi chức năng (Non-Functional Requirements)

> Tất cả các yêu cầu dưới đây đều có **chỉ tiêu định lượng đo được** và **phương pháp kiểm chứng rõ ràng** (đáp ứng yêu cầu Chương 5, Mục 5.2.1 & 5.3.2).

| Mã | Nhóm NFR | Yêu cầu định lượng | Phương pháp kiểm chứng |
| :---: | :--- | :--- | :--- |
| **NFR-01** | Độ trễ điều khiển | Độ trễ từ lúc nhấn nút trên Dashboard đến khi LED/Relay trên ESP32 đổi trạng thái **≤ 2 giây** (mục tiêu mạng LAN/Wi-Fi nội bộ: ≤ 500 ms). | Đo bằng đồng hồ bấm giờ / so sánh timestamp gửi lệnh RPC trên server và log nhận lệnh trên Serial Monitor ESP32 (trung bình 10 lần). |
| **NFR-02** | Hoạt động cục bộ khi mất mạng | **100%** chức năng điều khiển nút bấm vật lý và tự động hóa tại chỗ (PIR, quá nhiệt) vẫn hoạt động trong **≤ 0,5 giây** khi mất kết nối Internet/Server. | Ngắt router/tắt dịch vụ backend và thực hiện 5 phép thử bật/tắt nút bấm + kích hoạt cảm biến. |
| **NFR-03** | Khả năng lưu trữ & truy vấn | Hệ thống lưu trữ dữ liệu chuỗi thời gian tối thiểu **30 ngày**; truy vấn dữ liệu 24 giờ qua REST API phản hồi **≤ 1,5 giây** và có giới hạn số điểm trả về (`limit`). | Kiểm tra cấu hình TTL lưu trữ trên PostgreSQL/ThingsBoard và đo thời gian phản hồi bằng Postman. |
| **NFR-04** | Độ tin cậy & chống mất dữ liệu | Tỷ lệ bản tin nhận đủ trong đợt chạy thử liên tục ≥ 24 giờ đạt **≥ 98%**; bộ đệm `LittleFS` giữ tối thiểu **100 bản tin** (≈ 8 phút mất mạng ở chu kỳ 5s) không tràn RAM, không treo thiết bị. | Chạy hệ thống liên tục 24–72 giờ (Ngày 4 → Ngày 6), thống kê log bản tin thực nhận so với số bản tin kỳ vọng và kiểm thử ngắt mạng. |
| **NFR-05** | Bảo mật kênh truyền & xác thực | **100%** kết nối MQTT sử dụng TLS (**MQTTS cổng 8883** có xác minh chứng chỉ CA, không dùng `setInsecure()`); **100%** lệnh điều khiển yêu cầu đăng nhập JWT; không có bí mật nào bị commit vào Git. | Bắt gói tin bằng Wireshark trước/sau TLS (chứng minh payload bị mã hóa); kiểm tra lịch sử Git và gọi API không có JWT phải trả về HTTP `401`. |
| **NFR-06** | Chuẩn hóa thời gian | Mọi bản tin telemetry và log đều gắn nhãn thời gian **UTC** (Unix ms) đồng bộ qua **NTP** trên ESP32 (sai số ≤ 1 giây); giao diện Web tự đổi sang múi giờ **UTC+7**. | Kiểm tra payload JSON trên server so với đồng hồ UTC và kiểm tra hiển thị trên Dashboard ở UTC+7. |
| **NFR-07** | Khả năng triển khai lặp lại | Toàn bộ hạ tầng phía máy chủ khởi chạy lại từ đầu bằng **01 lệnh `docker compose up -d`** trong **≤ 3 phút**. | Chạy thử trên máy tính sạch của một thành viên khác theo đúng hướng dẫn trong `README.md`. |

---

## 3. Kiến trúc Tổng thể 4 Lớp & Luồng Dữ liệu

### 3.1. Sơ đồ Kiến trúc 4 Lớp

Sơ đồ dưới đây thể hiện rõ 4 lớp kiến trúc IoT (Chương 1 & Chương 5), giao thức từng chặng, cơ chế hoạt động tại biên khi mất mạng, và phân biệt phần **Nhóm tự phát triển** với **Thành phần mã nguồn mở/bên thứ ba**.

```mermaid
flowchart TB
    subgraph L1["LỚP 1: CẢM NHẬN & THIẾT BỊ BIÊN (Nhóm tự thiết kế & lập trình Firmware)"]
        direction LR
        SENS["Cảm biến<br/>• DHT22 (Nhiệt/Ẩm)<br/>• PIR HC-SR501 (Chuyển động)<br/>• LDR (Ánh sáng)<br/>• 2 Nút bấm vật lý"]
        MCU["ESP32 DevKit V1<br/>• Vòng lặp non-blocking millis()<br/>• Edge Logic cục bộ khi mất mạng<br/>• Đồng bộ NTP (UTC)<br/>• Bộ đệm LittleFS (Store & Forward)"]
        ACT["Cơ cấu chấp hành (5V DC)<br/>• Relay 1 / LED Đèn<br/>• Relay 2 / LED Quạt<br/>• Còi Buzzer 5V<br/>• LCD 16x2 I2C"]
        SENS -->|"GPIO / ADC1"| MCU
        MCU -->|"GPIO / I2C"| ACT
    end

    subgraph L2["LỚP 2: MẠNG & TRUYỀN TẢI (Hạ tầng có sẵn)"]
        ROUTER["Wi-Fi Router (IEEE 802.11n 2.4GHz)<br/>LAN nội bộ / Internet"]
    end

    subgraph L3["LỚP 3: TRUNG GIAN & DỮ LIỆU (Docker Compose — ThingsBoard CE mã nguồn mở + Nhóm cấu hình)"]
        direction LR
        BROKER["MQTTS Broker (Cổng 8883)<br/>Xác thực Device Access Token<br/>Mã hóa TLS + Chứng chỉ CA"]
        RULE["Rule Engine (Nhóm thiết kế)<br/>• Lọc & kiểm tra định dạng<br/>• Tạo/Xóa Alarm quá nhiệt & xâm nhập<br/>• Chuyển tiếp RPC 2 chiều"]
        DB["PostgreSQL / TimescaleDB<br/>Lưu Time-series ≥ 30 ngày<br/>Attributes & Alarms"]
        API["REST API (HTTPS/HTTP) &<br/>WebSocket Server<br/>Xác thực JWT + Phân quyền Customer"]
        BROKER --> RULE
        RULE --> DB
        DB --> API
        API -.->|"Lệnh RPC"| BROKER
    end

    subgraph L4["LỚP 4: ỨNG DỤNG NGƯỜI DÙNG (Nhóm thiết kế Dashboard & Bộ test)"]
        direction LR
        DASH["Web Dashboard (ThingsBoard UI)<br/>• Biểu đồ thời gian thực (UTC+7)<br/>• Nút bật/tắt Đèn, Quạt, Away Mode<br/>• Bảng cảnh báo & trạng thái Online/Offline"]
        POSTMAN["Postman Test Suite<br/>Kiểm thử REST API, JWT,<br/>cô lập dữ liệu Customer"]
    end

    MCU <-->|"Wi-Fi 2.4GHz<br/>MQTTS (TLS 8883) / JSON (QoS 1)"| ROUTER
    ROUTER <-->|"TCP/IP (MQTTS 8883)"| BROKER
    API <-->|"WebSocket / HTTPS (JWT)"| DASH
    API <-->|"REST API (JWT)"| POSTMAN
```

### 3.2. Phân định Phần Nhóm Tự làm vs. Bên Thứ ba
- **Nhóm tự xây dựng:** Sơ đồ mạch & bảng chân phần cứng; toàn bộ Firmware ESP32 (đọc cảm biến non-blocking, logic tự động hóa tại biên, nút bấm cục bộ, đồng bộ NTP, xác minh chứng chỉ CA TLS, bộ đệm `LittleFS`, cơ chế phản hồi trạng thái thật); tệp cấu hình `docker-compose.yml` & chứng chỉ TLS tự ký (CA riêng); thiết kế Entity/Device, Rule Chain cảnh báo, Dashboard giao diện người dùng; bộ kiểm thử Postman + kịch bản giả lập 4 tình huống bất lợi.
- **Thành phần bên thứ ba / mã nguồn mở sử dụng lại:** Nền tảng **ThingsBoard Community Edition (Docker)** (broker MQTT, lưu trữ PostgreSQL, khung Rule Engine & giao diện Dashboard), thư viện Arduino `WiFiClientSecure`, `PubSubClient`, `ArduinoJson`, `DHT`, `LiquidCrystal_I2C`.

### 3.3. Luồng đồng bộ trạng thái thật (Tránh lỗi hiển thị sai trạng thái)
Để khắc phục lỗi kinh điển của Smart Home (Chương 5, Mục 5.3.2 — nút bấm trên Web đổi màu nhưng thiết bị chưa bật), luồng điều khiển tuân theo mô hình **Command → Execute → Report State**:
1. Người dùng nhấn nút bật Đèn trên Dashboard → ThingsBoard gửi lệnh RPC qua topic `v1/devices/me/rpc/request/$requestId` với payload `{"method":"setLight","params":true}`.
2. ESP32 nhận lệnh, điều khiển chân `GPIO 26`, cập nhật màn hình LCD, sau đó gửi phản hồi vào `v1/devices/me/rpc/response/$requestId` **và** cập nhật thuộc tính thiết bị (`v1/devices/me/attributes`) kèm `{"lightState": true, "source": "remote"}`.
3. Dashboard chỉ hiển thị trạng thái Đèn dựa trên `client attributes` mới nhất mà ESP32 báo cáo về (tương tự khi người dùng bấm nút vật lý tại phòng, ESP32 cũng gửi `{"lightState": false, "source": "local_button"}` để giao diện Web đồng bộ tức thì).

---

## 4. Lựa chọn Công nghệ, Lập luận & Quy ước Dữ liệu

### 4.1. Lựa chọn Phần cứng & Cảm biến (theo 5 tiêu chí Chương 2, Mục 2.1.3)

| Tiêu chí | ESP32 DevKit V1 | DHT22 (AM2302) | PIR HC-SR501 | Quang trở LDR Module |
| :--- | :--- | :--- | :--- | :--- |
| **Độ bền (Durability)** | Ổn định trong môi trường trong nhà 0–50°C | Tốt trong nhà, vỏ nhựa bảo vệ tốt hơn DHT11 | Ít hao mòn, không bộ phận cơ học | Bền bỉ, hoạt động ổn định trong phòng |
| **Độ chính xác (Accuracy)** | ADC 12-bit, clock ổn định | ±0,5°C, ±2–5% RH (tốt hơn nhiều so với DHT11 ±2°C) | Phát hiện chuyển động người 3–7 m, góc ~110° | Đủ phân biệt ngưỡng sáng/tối tương đối (0–100%) |
| **Đa dụng (Versatility)** | Tích hợp Wi-Fi/BLE, nhiều GPIO/I2C/ADC1, chạy được trên Wokwi | 1 dây dữ liệu, đo đồng thời 2 thông số | Chỉnh được độ nhạy & thời gian giữ bằng biến trở | Có cả ngõ ra tương tự (AO) và số (DO) |
| **Tiêu thụ năng lượng** | ~80–160 mA khi phát Wi-Fi (phù hợp nguồn lưới 5V trong nhà) | ~1,5 mA khi đo (rất thấp) | Chế độ chờ < 0,1 mA | < 5 mA |
| **Chi phí (Cost)** | ~115.000 đ | ~65.000 đ (loại bỏ SHT31 ~150k để tối ưu chi phí) | ~25.000 đ | ~15.000 đ (loại bỏ BH1750 do không cần đo Lux tuyệt đối) |

> **Phương án thay thế đã cân nhắc và loại bỏ:**
> - *Arduino Uno + ESP8266:* Loại vì cấu hình 2 chip rườm rà, bộ nhớ RAM nhỏ không đủ chạy TLS (MQTTS) và bộ đệm `LittleFS`.
> - *DHT11:* Loại vì sai số lớn (±2°C), dải đo hẹp và độ phân giải kém hơn DHT22 trong khi chênh giá không đáng kể.

### 4.2. Bảng Phân chân Phần cứng ESP32 (Pinout) & Lưu ý Kỹ thuật

| Linh kiện | Chân linh kiện | Chân ESP32 DevKit V1 | Chế độ / Giao tiếp | Ghi chú kỹ thuật quan trọng |
| :--- | :---: | :---: | :--- | :--- |
| **DHT22** | DATA | `GPIO 4` | Digital I/O | Tránh strapping pins (`GPIO 0, 2, 12, 15`) để không lỗi khởi động. |
| **PIR HC-SR501** | OUT | `GPIO 27` | Digital Input | Tín hiệu mức cao 3,3V tương thích trực tiếp ESP32. |
| **LDR Module** | AO | `GPIO 34` | Analog (`ADC1_CH6`) | **Bắt buộc dùng ADC1** (tuyệt đối không dùng ADC2 vì ADC2 xung đột phần cứng khi bật Wi-Fi). |
| **LCD 16x2 I2C** | SDA / SCL | `GPIO 21` / `GPIO 22` | I2C mặc định | Địa chỉ I2C thường là `0x27` hoặc `0x3F`; cấp nguồn 5V từ chân `VIN`. |
| **Relay 1 / LED Đèn** | IN1 | `GPIO 26` | Digital Output | Mô phỏng tải 5V DC (không nối lưới 220V). |
| **Relay 2 / LED Quạt** | IN2 | `GPIO 25` | Digital Output | Mô phỏng quạt làm mát 5V DC. |
| **Buzzer 5V** | I/O | `GPIO 18` | Digital Output | Không dùng `GPIO 14/15` để tránh tiếng kêu bíp ngoài ý muốn khi boot. |
| **Nút bấm 1 (Đèn)** | Chân 1 | `GPIO 32` | `INPUT_PULLUP` | Dùng `GPIO 32/33` vì có sẵn điện trở kéo lên nội (khác `GPIO 34–39`). |
| **Nút bấm 2 (Quạt/Tắt còi)** | Chân 1 | `GPIO 33` | `INPUT_PULLUP` | Bấm ngắn: đảo trạng thái Quạt; bấm giữ 2s: tắt còi cảnh báo cục bộ. |

### 4.3. Lựa chọn Chuẩn Truyền thông (theo 6 câu hỏi sàng lọc Chương 2, Mục 2.2.11)

| Câu hỏi sàng lọc | Phân tích bài toán SmartRoom Mini | Quyết định |
| :--- | :--- | :--- |
| 1. Nguồn điện? | Cắm nguồn 5V từ ổ điện trong phòng (nguồn lưới liên tục) | Không bị ràng buộc siêu tiết kiệm pin như nút ngoài trời |
| 2. Khoảng cách? | Trong phòng / căn hộ (5–20 m đến Router) | Tầm ngắn trong nhà |
| 3. Lưu lượng & tần suất? | ~150 byte/gói, mỗi 5 giây + lệnh điều khiển tức thời | Lưu lượng nhỏ nhưng cần độ trễ thấp |
| 4. Điều khiển 2 chiều? | **Có**, cần độ trễ phản hồi **≤ 2 giây** | Loại các chuẩn downlink chậm (LoRaWAN Class A) |
| 5. Hạ tầng có sẵn? | Mọi gia đình/phòng trọ đều có sẵn Router Wi-Fi | Tận dụng ngay, không tốn chi phí Gateway riêng |
| 6. Số lượng thiết bị? | 1–5 nút ESP32 trong căn hộ | Router Wi-Fi gia đình đáp ứng thoải mái |

- **Lựa chọn cuối cùng:** **Wi-Fi (IEEE 802.11n 2.4GHz)** tích hợp sẵn trên ESP32.
- **Phương án thay thế & lý do loại bỏ:**
  - *Zigbee / Thread + Matter:* Rất tốt cho nhà lớn 30–100 nút dùng pin, nhưng cần thêm Coordinator/Border Router riêng và thời gian cấu hình vượt khung 1 tuần.
  - *LoRaWAN / NB-IoT:* Phạm vi hàng km không cần thiết trong nhà, độ trễ đường xuống lớn, tốn cước SIM (NB-IoT) hoặc Gateway đắt tiền. *(Không xét 2G/GSM vì đã có lộ trình tắt sóng hoàn toàn tại Việt Nam vào 09/2026).*

### 4.4. Lựa chọn Giao thức Ứng dụng & Nền tảng Cloud

- **Giao thức Thiết bị ↔ Server:** Chọn **MQTT qua TLS (MQTTS cổng 8883)**, `QoS 1` cho lệnh RPC/cảnh báo và dữ liệu gửi bù, kết hợp cơ chế **LWT / Inactivity Timeout** để phát hiện thiết bị ngoại tuyến.
  - *Loại bỏ HTTP polling* vì tiêu đề lớn và muốn nhận lệnh từ server trong ≤ 2 giây phải liên tục gọi polling gây tốn tài nguyên.
  - *Loại bỏ CoAP* vì cấu hình NAT/UDP và bảo mật DTLS phức tạp hơn trong khung thời gian 1 tuần và không có sẵn broker phân phối pub/sub linh hoạt như MQTT.
- **Nền tảng IoT Cloud / Backend:** Chọn **ThingsBoard Community Edition (tự triển khai bằng Docker Compose)** — nền tảng thực hành chính thức trong Chương 3 (Mục 3.4.3).
  - *Lý do chọn:* Triển khai trọn bộ (MQTT Broker, PostgreSQL/TimescaleDB, Rule Engine, RPC 2 chiều, Dashboard kéo thả WebSocket, REST API + JWT + phân quyền Customer) chỉ trong 10 phút, mã nguồn mở, **không khóa cứng nhà cung cấp (vendor lock-in)**, không cần thẻ tín dụng quốc tế, giúp nhóm 4 người hoàn thành chắc chắn trong 1 tuần.
  - *Phương án bị loại bỏ:* (1) Tự viết toàn bộ Backend Node.js/FastAPI + React + Biểu đồ + Auth từ đầu (rủi ro trễ hạn cao trong 7 ngày, dễ hổng bảo mật); (2) AWS IoT Core / Azure IoT Hub (cần thẻ thanh toán quốc tế, cấu hình phức tạp); (3) ThingSpeak (giới hạn tần suất 15 giây/lần, thiếu RPC 2 chiều chuẩn và Rule Engine). *(Không xét Google Cloud IoT Core / IBM Watson IoT vì đã ngừng cung cấp).*

### 4.5. Quy ước Dữ liệu & Lưu đệm Cục bộ (Chương 2 Mục 2.4 & Chương 3 Mục 3.2.11)
- **Định dạng bản tin:** **JSON** (dễ đọc, dễ gỡ lỗi bằng MQTTX/Wireshark, phù hợp băng thông Wi-Fi; loại bỏ CBOR/Protobuf vì không cần nén cực hạn).
- **Đơn vị đo cố định trong tài liệu (không lặp trong payload):** Nhiệt độ (`°C`), Độ ẩm (`%RH`), Ánh sáng (`%`, quy đổi 0–100 từ ADC1), Chuyển động (`0/1`).
- **Chuẩn thời gian:** UTC dạng Unix Epoch milliseconds (`ts`), đồng bộ NTP (`pool.ntp.org`) ngay khi ESP32 kết nối Wi-Fi (bắt buộc cho cả xác minh chứng chỉ TLS lẫn gửi bù dữ liệu lịch sử).
- **Cấu trúc Topic & Payload (chuẩn ThingsBoard MQTT API + gắn phiên bản lược đồ `"v": 1`):**
  - *Telemetry gửi lên* (`v1/devices/me/telemetry`):
    ```json
    {
      "ts": 1775372400000,
      "values": {
        "v": 1,
        "temp": 29.4,
        "hum": 64.2,
        "light_pct": 35,
        "motion": 1
      }
    }
    ```
  - *Thuộc tính trạng thái thiết bị báo cáo* (`v1/devices/me/attributes`):
    ```json
    {
      "v": 1,
      "fw_ver": "1.0.0",
      "light_on": true,
      "fan_on": false,
      "away_mode": false,
      "auto_mode": true,
      "offline_buffered": 0
    }
    ```
  - *Lệnh điều khiển 2 chiều (RPC)*: Nhận tại `v1/devices/me/rpc/request/+`, phản hồi về `v1/devices/me/rpc/response/$requestId`.
- **Chính sách bộ đệm cục bộ (`LittleFS` Ring Buffer):** Dung lượng tối đa 100 bản tin JSON có sẵn `ts` (UTC). Khi đầy, áp dụng chính sách **giữ bản tin mới nhất** (ưu tiên trạng thái nhà hiện tại). Khi kết nối lại, ESP32 dùng chiến lược **exponential backoff** (2s → 4s → 8s → tối đa 30s) để tránh dội tải lên server rồi xả dần hàng đợi.

---

## 5. Thiết kế Bảo mật & Tuân thủ Pháp luật (Chương 4)

### 5.1. Các biện pháp bảo mật triển khai thực tế trong 1 tuần
1. **Đổi toàn bộ mật khẩu mặc định:** Đổi mật khẩu tài khoản `sysadmin`, `tenant`, `customer` trên ThingsBoard ngay khi khởi tạo và **chụp ảnh màn hình làm minh chứng** đưa vào báo cáo.
2. **Định danh riêng cho từng thiết bị:** Mỗi nút ESP32 dùng `Access Token` ngẫu nhiên riêng biệt (không dùng chung tài khoản).
3. **Mã hóa kênh truyền MQTTS (cổng 8883):** Tạo chứng chỉ CA riêng (OpenSSL), cấu hình TLS cho ThingsBoard/Broker và nhúng chứng chỉ `root_ca.pem` vào `WiFiClientSecure` trên ESP32 (**tuyệt đối không dùng `setInsecure()`**). Chụp gói tin **Wireshark trước và sau khi bật TLS** để chứng minh payload đã được mã hóa.
4. **Quản lý bí mật an toàn trên Git:** Không lưu mật khẩu Wi-Fi, Access Token, JWT hay khóa riêng trong mã nguồn; đưa `.env` và `firmware/include/secrets.h` vào `.gitignore`, chỉ commit tệp mẫu `.env.example` và `secrets.h.example`.
5. **Phân quyền & cô lập dữ liệu (RBAC):** Tạo tài khoản **Customer** riêng cho người dùng phòng SmartRoom; kiểm thử bằng Postman chứng minh người dùng không đăng nhập nhận HTTP `401` và Customer khác không truy cập được dữ liệu thiết bị của phòng này (`403`).
6. **Chính sách lưu giữ & tuân thủ pháp luật Việt Nam:** Dữ liệu cảm biến PIR (biết khi nào có người ở nhà) gắn với hộ gia đình được xếp vào **dữ liệu cá nhân nhạy cảm về sinh hoạt** theo **Luật Bảo vệ dữ liệu cá nhân 2025** và bảo đảm an toàn hệ thống theo **Luật An ninh mạng 116/2025/QH15**. Hệ thống áp dụng: (a) thu thập tối thiểu (không ghi hình/ghi âm), (b) giới hạn thời gian lưu 30–90 ngày, (c) cho phép chủ nhà xuất/xóa dữ liệu lịch sử thiết bị.

### 5.2. Đối chiếu nhanh OWASP IoT Top 10 & Danh mục 12 mục kiểm tra trước bàn giao (Mục 4.5.5)

| STT | Hạng mục kiểm tra trước bàn giao (Chương 4) | Biện pháp áp dụng trong SmartRoom Mini | Minh chứng kiểm tra |
| :-: | :--- | :--- | :--- |
| 1 | Đổi mật khẩu mặc định (OWASP I1) | Đổi mật khẩu `sysadmin`, `tenant`, `customer` | Ảnh chụp log đổi mật khẩu |
| 2 | Định danh duy nhất mỗi thiết bị (I1/I7) | Device Access Token riêng per-node | Cấu hình Device trong ThingsBoard |
| 3 | Mã hóa dữ liệu đường truyền (I7) | MQTTS 8883 xác minh CA, HTTPS cho Web | Ảnh chụp Wireshark trước/sau TLS |
| 4 | Không lộ bí mật trong mã nguồn (I1/I6) | Dùng `.env` & `secrets.h` trong `.gitignore` | Kết quả rà soát `git log` |
| 5 | Xác thực & phân quyền API (I3/I9) | JWT + phân quyền Tenant/Customer | Bộ test Postman 401/403 |
| 6 | Tắt cổng/dịch vụ thừa (I2) | Chỉ mở các cổng cần thiết trong `docker-compose.yml` | Kiểm tra tệp Compose & `netstat` |
| 7 | Kiểm tra dữ liệu đầu vào (I3) | Validate kiểu dữ liệu & giới hạn ngưỡng trong Firmware & Rule Chain | Kịch bản test payload rác |
| 8 | Quản lý danh mục tài sản (I9) | Bảng danh mục thiết bị, firmware, dịch vụ, cổng | Mục tài liệu bàn giao |
| 9 | Chính sách cập nhật & phiên bản (I4) | Gắn trường `fw_ver`, hỗ trợ quy trình nạp bản vá có kiểm tra | `fw_ver` hiển thị trên Dashboard |
| 10 | Bảo vệ thiết bị vật lý (I10) | Đóng hộp che chân nạp, tải 5V DC an toàn | Ảnh thực tế / mô hình |
| 11 | Chính sách lưu giữ & xóa dữ liệu (I6) | Lưu 30–90 ngày, quy trình xóa dữ liệu khi ngưng dùng | Tài liệu chính sách dữ liệu |
| 12 | Nhật ký sự cố & kiểm thử bất lợi | Log kết nối, cảnh báo ngoại tuyến, bảng nhật ký lỗi | File log vận hành 24–72h |

---

## 6. Danh mục Vật tư (BOM), Bài toán Kinh tế & Phân tích Độ nhạy (Chương 1, Mục 1.6)

### 6.1. Bảng Dự toán Vật tư (BOM) — 01 Nút SmartRoom Mini

> *Nguồn khảo sát đơn giá: Tham khảo giá bán lẻ công khai tại các cửa hàng linh kiện điện tử Việt Nam (NshopVN, HShop, Shopee Mall linh kiện điện tử), khảo sát tháng 04/2026 (không sao chép giá minh họa từ slide bài giảng). Trong tuần làm đồ án, nhóm có thể chạy miễn phí trên mô phỏng **Wokwi** trước khi nạp mạch thật.*

| STT | Tên linh kiện | Thông số chính | SL | Đơn giá (VNĐ) | Thành tiền (VNĐ) |
| :-: | :--- | :--- | :-: | ---: | ---: |
| 1 | Kit ESP32 DevKit V1 | 30 chân, Wi-Fi 2.4GHz, BLE, 4MB Flash | 1 | 115.000 | 115.000 |
| 2 | Module cảm biến DHT22 (AM2302) | -40~80°C (±0,5°C), 0~100% RH | 1 | 65.000 | 65.000 |
| 3 | Cảm biến chuyển động PIR HC-SR501 | Tầm phát hiện 3–7 m, ngõ ra 3,3V | 1 | 25.000 | 25.000 |
| 4 | Module cảm biến ánh sáng LDR | Có ngõ ra tương tự AO & số DO | 1 | 15.000 | 15.000 |
| 5 | Màn hình LCD 16x2 kèm mạch I2C | Giao tiếp I2C 4 dây, nền xanh | 1 | 55.000 | 55.000 |
| 6 | Module Relay 2 kênh 5V (cách ly quang) | Đóng cắt tải mô phỏng 5V DC | 1 | 28.000 | 28.000 |
| 7 | Còi Active Buzzer 5V | Kích mức logic 3,3V–5V | 1 | 8.000 | 8.000 |
| 8 | Gói LED 5mm, điện trở 220Ω, 2 nút bấm | Mô phỏng Đèn/Quạt + nút điều khiển cục bộ | 1 | 15.000 | 15.000 |
| 9 | Breadboard 830 lỗ, dây Jumper, nguồn USB 5V 2A, hộp nhựa | Phụ kiện đấu nối và cấp nguồn an toàn | 1 | 114.000 | 114.000 |
| | **Tổng chi phí phần cứng (BOM)** | | | | **440.000** |

### 6.2. Phân tích CapEx, OpEx, TCO 5 năm & Độ nhạy 2 Kịch bản

- **Chi phí đầu tư ban đầu (CapEx):** Phần cứng BOM (440.000 đ) + Vật tư phụ & công lắp đặt quy đổi (60.000 đ) = **500.000 VNĐ**.
- **Chi phí vận hành hằng năm (OpEx)** *(triển khai thực tế tại hộ gia đình, tự host ThingsBoard trên mini-PC/thiết bị LAN sẵn có)*:
  - Điện năng nút ESP32 + cảm biến (~1,5 W chạy 24/7 ≈ 13,1 kWh/năm × 3.000 đ/kWh giá điện bậc 4 EVN): **40.000 VNĐ/năm**.
  - Phân bổ điện/tài nguyên host dịch vụ LAN (tận dụng Internet gia đình sẵn có, 0 đ phí cloud ngoài): **100.000 VNĐ/năm**.
  - Dự phòng bảo trì, thay thế linh kiện hao mòn (~10% giá phần cứng/năm): **45.000 VNĐ/năm**.
  - **Tổng OpEx/năm = 185.000 VNĐ/năm**.
- **Tổng chi phí sở hữu 5 năm (TCO 5 năm):**
  $$\text{TCO}_{5\text{ năm}} = 500.000 + 5 \times 185.000 = \mathbf{1.425.000\text{ VNĐ}}$$
- **Lượng hóa lợi ích kỳ vọng (cơ sở tính toán minh bạch):** Khi kết nối thực tế điều khiển/nhắc tắt cho 01 phòng có 01 đèn LED 20W, 01 quạt 50W và cảnh báo tối ưu điều hòa 1000W (9000 BTU):
  - Tự tắt đèn + quạt khi không có người (trung bình giảm 2 giờ lãng phí/ngày): $0{,}07\text{ kW} \times 2\text{ h} \times 365 = 51{,}1\text{ kWh/năm}$.
  - Nhắc tắt / tối ưu điều hòa theo nhiệt độ và sự hiện diện (giảm 0,5 giờ/ngày trong 200 ngày nóng): $1{,}0\text{ kW} \times 0{,}5\text{ h} \times 200 = 100{,}0\text{ kWh/năm}$.
  - Tổng điện tiết kiệm (Kịch bản cơ sở): **151,1 kWh/năm** × 3.000 đ/kWh ≈ **453.000 VNĐ/năm**.

| Chỉ tiêu phân tích | Kịch bản Cơ sở (Base Case) | Kịch bản Thận trọng (Conservative Case) |
| :--- | :---: | :---: |
| **Giả định** | Đạt 100% mức tiết kiệm (151,1 kWh/năm); OpEx đúng dự toán | Chỉ đạt 60% mức tiết kiệm (90 kWh/năm); OpEx tăng +20% |
| **CapEx (VNĐ)** | 500.000 | 500.000 |
| **OpEx / năm (VNĐ)** | 185.000 | 222.000 |
| **Lợi ích tiết kiệm điện / năm (VNĐ)** | 453.000 | 270.000 |
| **Lợi ích ròng / năm (VNĐ)** | **+268.000** | **+48.000** |
| **Thời gian hoàn vốn (Payback)** | **~1,9 năm** *(nhanh hơn tuổi thọ 5 năm)* | **~10,4 năm** *(lâu hơn tuổi thọ 5 năm)* |
| **Đánh giá khả thi** | **Khả thi tài chính** (lãi ròng 5 năm ~840.000 đ) | Không hoàn vốn nếu chỉ tính tiền điện 1 phòng; giá trị chính là tiện nghi/an ninh. **Giải pháp cải thiện:** dùng chung 1 server LAN cho 3–4 phòng để chia nhỏ OpEx cố định. |

---

## 7. Kế hoạch Kiểm thử, Vận hành thử & Kịch bản Demo 10 phút

### 7.1. Kiểm thử 3 mức & 4 Kịch bản Bất lợi bắt buộc (Chương 3 Mục 3.5 & Chương 5 Mục 5.2.8)
1. **Kiểm thử thành phần (Unit):** Đo từng cảm biến DHT22, PIR, LDR, LCD, nút bấm, Relay trên ESP32; kiểm thử riêng từng Rule Node trên ThingsBoard.
2. **Kiểm thử tích hợp (Integration):** Luồng khép kín `ESP32 → MQTTS 8883 → ThingsBoard → Dashboard → RPC ngược lại ESP32`; chạy bộ **Postman Collection** (đăng nhập JWT, lấy telemetry có `startTs/endTs/limit`, gửi RPC, kiểm tra `401/403`).
3. **Kiểm thử 4 kịch bản bất lợi bắt buộc:**
   - **Kịch bản 1 (Mất mạng & gửi bù):** Ngắt Wi-Fi 2 phút → xác nhận nút bấm vật lý & PIR vẫn chạy cục bộ, LCD báo `OFFLINE` → bật lại Wi-Fi → xác nhận dữ liệu trong `LittleFS` được đẩy bù đầy đủ lên biểu đồ.
   - **Kịch bản 2 (Tắt/bật lại Server):** Chạy `docker compose restart` → xác nhận ESP32 tự kết nối lại bằng *exponential backoff* mà không cần bấm Reset, dữ liệu lịch sử trong PostgreSQL không bị mất.
   - **Kịch bản 3 (Gửi bản tin lỗi định dạng):** Dùng MQTTX gửi JSON sai cú pháp (`{temp: "abc"}`) hoặc giá trị vô lý (`temp: 999`) → xác nhận Rule Chain lọc bỏ an toàn, không làm sập dịch vụ hay làm méo biểu đồ.
   - **Kịch bản 4 (Tải đột biến — Burst Load):** Chạy script Python giả lập 10 thiết bị gửi đồng thời 200 bản tin/phút trong 2 phút → xác nhận server ổn định, không rớt kết nối thiết bị thật.

### 7.2. Thích ứng Vận hành thử cho Khung thời gian 01 Tuần
- Theo chuẩn Chương 5 (Bước 10), hệ thống cần giai đoạn chạy thử liên tục để đo **3 chỉ tiêu độ tin cậy**: (1) Tỷ lệ bản tin nhận đủ, (2) Thời gian chạy liên tục dài nhất không cần can thiệp, (3) Số lần phải can thiệp thủ công.
- Do tổng thời gian đồ án chỉ có **07 ngày**, nhóm sẽ **dựng xong luồng đầu cuối (Thin Slice) ngay cuối Ngày 2** và **cho chạy thử liên tục 24–72 giờ từ chiều Ngày 4 đến sáng Ngày 7** (bằng ESP32 thật hoặc bản mô phỏng ổn định), xuất bảng log thống kê 3 chỉ tiêu trên đưa thẳng vào báo cáo.

### 7.3. Phương án Dự phòng Demo (Backup Plan)
- Chuẩn bị **01 điện thoại phát Wi-Fi Hotspot dự phòng** (đã cấu hình sẵn SSID/Pass dự phòng trong `secrets.h`) phòng trường hợp Wi-Fi phòng học chặn cổng `8883`.
- Quay sẵn **01 video demo 3 phút không cắt ghép** (tối Ngày 6) ghi rõ đầy đủ: dữ liệu trực tiếp, điều khiển 2 chiều, ngắt mạng vẫn điều khiển được bằng nút bấm và gửi bù dữ liệu.

---

## 8. Sổ Quản lý Rủi ro (Risk Register — Mục 5.6.4)

| STT | Rủi ro | Xác suất | Ảnh hưởng | Biện pháp phòng ngừa & Phương án dự phòng |
| :-: | :--- | :---: | :---: | :--- |
| 1 | Linh kiện giao chậm hoặc hỏng cảm biến trong 1 tuần | Trung bình | Cao | Lập trình và test trước trên **Wokwi** (tái sử dụng Lab 4 & 5); nếu phần cứng gặp sự cố vẫn có bản mô phỏng chạy thật kết nối ThingsBoard để chấm điểm. |
| 2 | Lỗi cấu hình chứng chỉ TLS (`MQTTS 8883`) trên ESP32 | Cao | Cao | Làm sớm ở Ngày 3; đồng bộ NTP trước khi bắt tay TLS; dùng CA tự ký chuẩn hóa thời hạn, test trước bằng công cụ `mosquitto_pub`/MQTTX trước khi nạp ESP32. |
| 3 | Mạng Wi-Fi trường học chặn cổng MQTT `8883` khi demo | Cao | Cao | Chuẩn bị sẵn mạng **4G Hotspot điện thoại** + chạy Docker ThingsBoard ngay trên laptop demo (mạng LAN cục bộ) + video demo dự phòng. |
| 4 | Hết thời gian tích hợp ở ngày cuối do 4 người làm lệch chuẩn dữ liệu | Trung bình | Cao | Chốt cứng hợp đồng JSON/Topic/RPC ngay **tối Ngày 1**; tích hợp luồng dọc đơn giản ngay **Ngày 2** thay vì đợi đến Ngày 6 mới ghép. |
| 5 | Xung đột phần cứng ESP32 (ADC2 bị khóa khi bật Wi-Fi, tràn RAM khi lưu đệm) | Trung bình | Trung bình | Khóa cứng bảng Pinout ngay Ngày 1 (LDR nối `GPIO 34 / ADC1`), giới hạn bộ đệm `LittleFS` tối đa 100 bản tin, dùng vòng lặp `millis()` không `delay()`. |
| 6 | Lộ mật khẩu Wi-Fi / Access Token khi đẩy mã nguồn lên GitHub | Thấp | Trung bình | Tạo `.gitignore`, `.env.example`, `secrets.h.example` ngay khi khởi tạo repo; Thành viên 4 rà soát mọi Pull Request trước khi merge. |

---

## 9. Bản Phân công Công việc Nhóm 4 Thành viên & Lộ trình 7 Ngày

### 9.1. Cấu trúc Kho Mã nguồn Chung (Git Repository — Mục 5.6.2)

```text
smartroom-mini-iot/
├── firmware/                  # Mã nguồn ESP32 (PlatformIO / Arduino) + sơ đồ Wokwi
│   ├── src/main.cpp
│   ├── include/secrets.h.example
│   └── wokwi/diagram.json
├── backend/                   # Cấu hình ThingsBoard, chứng chỉ CA mẫu, Rule Chains & script test
│   ├── docker-compose.yml
│   ├── certs/                 # Script tạo CA & server cert (không commit khóa riêng thật)
│   ├── rule-chains/           # File JSON export Rule Chain
│   └── tests/                 # Postman Collection & script giả lập 4 kịch bản bất lợi
├── web/                       # File JSON export ThingsBoard Dashboard + ảnh minh họa UI
├── docs/                      # Đề cương, bảng Pinout, ảnh Wireshark, log chạy thử, slide thuyết trình
├── .env.example               # Mẫu biến môi trường
├── .gitignore                 # Bỏ qua .env, secrets.h, *.key
└── README.md                  # Hướng dẫn dựng hệ thống bằng 1 lệnh docker compose
```

### 9.2. Bảng Phân công Trách nhiệm 4 Thành viên (Ít phụ thuộc chéo, dễ chấm đóng góp Git)

| Thành viên | Lớp phụ trách | Sản phẩm bàn giao (Deliverables) | Mục báo cáo & Slide phụ trách |
| :--- | :--- | :--- | :--- |
| **TV 1 (Hardware & Firmware)** | Lớp 1 – Thiết bị & Biên | Mạch thật/Wokwi, bảng Pinout, Firmware ESP32 hoàn chỉnh (DHT22/PIR/LDR/LCD/Relay/Buzzer/Button, NTP UTC, MQTTS TLS, Edge Mode, LittleFS buffer). | Kiến trúc thiết bị, chọn cảm biến 5 tiêu chí, Pinout & demo trực tiếp phần cứng. |
| **TV 2 (Backend & Cloud)** | Lớp 3 – Trung gian & Dữ liệu | `docker-compose.yml`, chứng chỉ TLS cho MQTTS, cấu hình Asset/Device/Customer, Rule Chain (cảnh báo quá nhiệt/xâm nhập + lọc lỗi), Postman Collection (JWT + API). | Kiến trúc hệ thống 4 lớp, chọn Wi-Fi/MQTT/ThingsBoard, quy ước JSON & demo Postman. |
| **TV 3 (Dashboard & UX)** | Lớp 4 – Ứng dụng & Demo | ThingsBoard Dashboard hoàn chỉnh (biểu đồ UTC+7, nút điều khiển 2 chiều có phản hồi trạng thái thật, bảng Alarm, đèn Online/Offline), kịch bản demo & video dự phòng. | Yêu cầu chức năng/phi chức năng, giao diện người dùng & điều phối màn demo trực tiếp. |
| **TV 4 (PM, Security, QA & Report)** | Điều phối, Bảo mật & Kiểm thử | Khởi tạo Git + duyệt PR, đổi mật khẩu mặc định + ảnh Wireshark TLS, kịch bản test 4 tình huống bất lợi + log chạy thử 24–72h, bài toán kinh tế, tổng hợp báo cáo & slide. | Bảo mật (OWASP/12 mục/Pháp luật), Kinh tế 2 kịch bản, Kết quả kiểm thử & Sổ rủi ro. |

### 9.3. Lộ trình Chi tiết 07 Ngày (1 Tuần)

> **Quy tắc phối hợp:** Họp ngắn **15 phút vào 21h00 mỗi tối** để đối chiếu tiến độ và đẩy code lên nhánh riêng (Pull Request vào `main`).

| Ngày | Mục tiêu chung | Thành viên 1 (Firmware) | Thành viên 2 (Backend/Cloud) | Thành viên 3 (Dashboard/UX) | Thành viên 4 (PM/QA/Security) |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **Ngày 1** | **Thiết kế & Khởi tạo** | Chốt Pinout, dựng mạch Wokwi (tái dùng Lab 4/5) + test đọc DHT22, PIR, LDR, LCD. | Viết `docker-compose.yml`, chạy thành công ThingsBoard CE trên máy local. | Phác thảo bố cục Dashboard (widget nào, trạng thái nào) và kịch bản sử dụng. | Tạo Git repo + `.gitignore` + `README.md`; chốt hợp đồng JSON/Topic/RPC; viết phần Bài toán & NFR. |
| **Ngày 2** | **Mốc tích hợp 1 (Thin Slice)** | Kết nối Wi-Fi + NTP + MQTT gửi telemetry JSON lên ThingsBoard (chưa cần TLS). | Tạo Device, cấp Access Token, kiểm tra nhận được telemetry vào DB; đổi mật khẩu mặc định (chụp ảnh). | Tạo Dashboard cơ bản hiển thị số liệu nhiệt/ẩm/ánh sáng/chuyển động theo thời gian thực. | Kiểm tra luồng dọc đầu tiên hoạt động; viết phân tích Kinh tế (BOM, CapEx/OpEx/TCO, 2 kịch bản). |
| **Ngày 3** | **Tính năng chính & Bảo mật TLS** | Lập trình điều khiển 2 chiều RPC (Đèn, Quạt, Away Mode) + phản hồi trạng thái thật + 2 nút bấm vật lý. | Tạo chứng chỉ CA, bật **MQTTS 8883**; xây Rule Chain lọc payload sai & tạo/xóa Alarm. | Thêm công tắc RPC (đọc trạng thái từ `attributes`), bảng Alarm, biểu đồ lịch sử có `limit`. | Chụp gói tin **Wireshark trước TLS**; viết bộ script Python giả lập tải & payload lỗi; soạn mục Bảo mật. |
| **Ngày 4** | **Mốc tích hợp 2 (Edge Mode + TLS)** | Bật `WiFiClientSecure` xác minh CA (không `setInsecure()`); hoàn thiện Edge Mode khi mất mạng + bộ đệm `LittleFS`. | Tạo tài khoản `Customer` phân quyền; hoàn thiện **Postman Collection** (JWT, telemetry, RPC, test 401/403). | Tinh chỉnh giao diện Dashboard (UTC+7, thẻ trạng thái Online/Offline), kiểm tra đồng bộ nút bấm vật lý. | Chụp **Wireshark sau TLS**; bắt đầu **đợt chạy thử ổn định liên tục** từ tối Ngày 4; review PR. |
| **Ngày 5** | **Kiểm thử 4 kịch bản bất lợi** | Phối hợp test mất mạng + gửi bù `LittleFS`; sửa lỗi phần cứng/firmware nếu phát sinh. | Phối hợp test restart Docker + lọc JSON lỗi + tải đột biến; export file JSON Rule Chain vào Git. | Export file JSON Dashboard vào Git; kiểm tra toàn bộ yêu cầu FR/NFR trên giao diện. | Chạy đủ **4 kịch bản kiểm thử bất lợi**, ghi lại bảng kết quả & nhật ký lỗi (Error Log). |
| **Ngày 6** | **Mốc tích hợp 3 (Đóng băng code & Hồ sơ)** | Nạp bản ổn định cuối (`fw_ver: 1.0.0`), đóng hộp/dọn gọn mạch thật (nếu làm mạch thật). | Kiểm tra lại `docker compose up -d` trên máy TV 3/TV 4 (nghiệm thu NFR-07); hoàn thiện `README.md`. | Quay **video demo dự phòng 3 phút**; làm slide phần Demo & Giao diện. | Tổng hợp log vận hành 24–48h (3 chỉ tiêu độ tin cậy); hoàn thành **Checklist 12 mục bảo mật** & ghép báo cáo cuối. |
| **Ngày 7** | **Hoàn thiện Slide & Chạy thử thuyết trình** | Tập trình bày phần Thiết bị & chuẩn bị mạch/Wokwi + dây nguồn. | Tập trình bày phần Kiến trúc & chạy sẵn Postman trên laptop. | Tập điều khiển màn Demo trực tiếp (kết hợp Hotspot dự phòng). | Chốt slide 10 phút, rà soát lại toàn bộ thang điểm Rubric & dẫn buổi chạy thử 2 lượt cả nhóm. |

---

## 10. Gợi ý Bố cục Slide Thuyết trình 10 Phút (Bám sát Thang điểm 100)

Để dễ trình bày, chia đều **2,5 phút / thành viên** theo đúng mạch đánh giá của môn học:

1. **Slide 1–3 (TV 3 — 2 phút | Bài toán & Yêu cầu — 10%):** Giới thiệu vấn đề SmartRoom Mini, người dùng mục tiêu, bảng tóm tắt FR & NFR có con số đo được (nhấn mạnh độ trễ ≤ 2s và điều khiển cục bộ khi mất mạng).
2. **Slide 4–6 (TV 2 — 2,5 phút | Phân tích & Thiết kế — 25%):** Sơ đồ kiến trúc 4 lớp, lập luận chọn Wi-Fi / MQTTS / ThingsBoard CE kèm **lý do loại bỏ phương án khác**, quy ước JSON + UTC + đồng bộ trạng thái thật.
3. **Slide 7–9 (TV 1 & TV 3 — 3 phút | Triển khai & Demo trực tiếp — 35%):** Bảng Pinout & mạch thực tế/Wokwi → **Demo trực tiếp 3 tình huống ăn điểm**: (1) Bật/tắt từ Web & bấm nút vật lý đồng bộ ngược lại, (2) Kích hoạt `Away Mode` + PIR kêu còi & lên Alarm, (3) Ngắt mạng chứng minh nút bấm cục bộ vẫn chạy và gửi bù dữ liệu khi có mạng lại.
4. **Slide 10–12 (TV 4 — 2,5 phút | Bảo mật, Kiểm thử, Kinh tế & Làm việc nhóm — 30%):** Minh chứng Wireshark trước/sau TLS + đổi mật khẩu + 12 mục kiểm tra; kết quả 4 kịch bản bất lợi & log chạy thử; bảng CapEx/OpEx/TCO 5 năm & 2 kịch bản độ nhạy; phân công 4 thành viên & lịch sử commit Git.
