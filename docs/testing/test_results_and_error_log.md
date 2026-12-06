# Kết quả Kiểm thử & Nhật ký Lỗi (Error Log — Chương 3 & Chương 5)

## 1. Kết quả 4 Kịch bản Kiểm thử Bất lợi Bắt buộc
| Kịch bản | Mô tả phép thử | Kết quả kỳ vọng | Trạng thái | Ghi chú / Minh chứng |
| :--- | :--- | :--- | :---: | :--- |
| **KB-1: Mất mạng & gửi bù** | Ngắt Wi-Fi 2 phút, bấm nút cục bộ, bật lại Wi-Fi | Nút bấm chạy <0,2s; LCD hiện OFFLINE; có mạng đẩy đủ gói LittleFS | ☐ | |
| **KB-2: Restart Server** | Chạy `docker compose restart` | ESP32 tự nối lại bằng Backoff; dữ liệu cũ không mất | ☐ | |
| **KB-3: Payload lỗi** | Chạy `test_adverse_malformed.py` | Rule Chain lọc bỏ, server ổn định, biểu đồ không bị 999°C | ☐ | |
| **KB-4: Tải đột biến** | Chạy `test_adverse_burst.py` (200 tin/phút) | Server ổn định, thiết bị thật không rớt kết nối | ☐ | |

## 2. Thống kê Chạy thử Liên tục (24–72 giờ)
*(Chạy `python backend/tests/reliability_summary.py ...` rồi dán kết quả vào đây)*

## 3. Nhật ký Lỗi & Bài học Kinh nghiệm (Error Log)
| Ngày | Thành viên | Lỗi gặp phải | Nguyên nhân gốc | Cách khắc phục |
| :--- | :---: | :--- | :--- | :--- |
| Ngày 1 | | *(ghi lại lỗi thực tế gặp trong quá trình làm)* | | |
