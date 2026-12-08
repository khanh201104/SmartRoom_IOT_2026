# Phân tích Kinh tế & Độ nhạy 2 Kịch bản (Chương 1, Mục 1.6)

> *Đối chiếu 100% với Mục 6 tài liệu Đề xuất dự án ([De_Xuat_Du_An_SmartHome_IT4735.md](../proposal/De_Xuat_Du_An_SmartHome_IT4735.md)).*

## 1. Bảng Dự toán Vật tư (BOM) — 01 Nút SmartRoom Mini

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

---

## 2. Chi phí CapEx, OpEx, TCO 5 năm & Cơ sở Lợi ích

- **CapEx:** Phần cứng BOM (`440.000 đ`) + Vật tư phụ & công lắp đặt quy đổi (`60.000 đ`) = **500.000 VNĐ**.
- **OpEx hằng năm** *(tự host ThingsBoard CE trên mini-PC/thiết bị LAN sẵn có, 0 đ phí cloud ngoài)*:
  - Điện năng nút ESP32 + cảm biến (~1,5 W chạy 24/7 ≈ 13,1 kWh/năm × 3.000 đ/kWh): **40.000 VNĐ/năm**.
  - Phân bổ điện/tài nguyên host dịch vụ LAN: **100.000 VNĐ/năm**.
  - Dự phòng bảo trì, thay thế linh kiện (~10% phần cứng/năm): **45.000 VNĐ/năm**.
  - **Tổng OpEx/năm = 185.000 VNĐ/năm**.
- **TCO 5 năm:** `500.000 + 5 × 185.000 = 1.425.000 VNĐ`.
- **Lượng hóa tiết kiệm điện (Kịch bản Cơ sở — phòng có đèn 20W, quạt 50W & cảnh báo tối ưu điều hòa 1000W):**
  - Tự tắt đèn + quạt khi không có người (giảm 2h/ngày): `0,07 kW × 2h × 365 = 51,1 kWh/năm`.
  - Nhắc tắt/tối ưu điều hòa theo nhiệt độ & hiện diện (giảm 0,5h/ngày × 200 ngày nóng): `1,0 kW × 0,5h × 200 = 100,0 kWh/năm`.
  - Tổng tiết kiệm: **151,1 kWh/năm × 3.000 đ/kWh ≈ 453.000 VNĐ/năm**.

---

## 3. Phân tích Độ nhạy 2 Kịch bản

| Chỉ tiêu | Kịch bản Cơ sở (Base Case) | Kịch bản Thận trọng (Conservative Case) |
| :--- | :---: | :---: |
| **Giả định** | Đạt 100% mức tiết kiệm (**151,1 kWh/năm**); OpEx đúng dự toán | Chỉ đạt 60% mức tiết kiệm (**90 kWh/năm**); OpEx tăng **+20%** |
| **CapEx (VNĐ)** | 500.000 | 500.000 |
| **OpEx / năm (VNĐ)** | 185.000 | 222.000 |
| **Tiết kiệm điện / năm (VNĐ)** | 453.000 | 270.000 |
| **Lợi ích ròng / năm (VNĐ)** | **+268.000 đ** | **+48.000 đ** |
| **Thời gian hoàn vốn (Payback)** | **~1,9 năm** *(< tuổi thọ 5 năm)* | **~10,4 năm** *(> tuổi thọ 5 năm)* |
| **Đánh giá khả thi** | **Khả thi tài chính** (lãi ròng 5 năm ~840.000 đ) | Không hoàn vốn nếu chỉ tính tiền điện 1 phòng; giá trị chính là tiện nghi & an ninh. **Giải pháp cải thiện:** dùng chung 1 server LAN cho **3–4 phòng** để chia nhỏ OpEx cố định. |
