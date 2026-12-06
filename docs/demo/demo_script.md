# Kịch bản Thuyết trình & Demo 10 Phút (Chia đều 4 Thành viên)

1. **TV 4 (0:00 – 2:30 | Bài toán, FR/NFR & Các chế độ tự động):** Giới thiệu vấn đề SmartRoom Mini, bảng 4 chế độ tự động (Hysteresis Quạt, PIR+LDR, Away, Quá nhiệt) và mở sẵn Dashboard Web.
2. **TV 3 (2:30 – 5:00 | Kiến trúc, Bảo mật, Kiểm thử & Kinh tế):** Trình bày sơ đồ 4 lớp, Wireshark trước/sau TLS 8883, chạy nhanh Postman (`401/403`), kết quả 4 kịch bản bất lợi & bài toán kinh tế 2 kịch bản.
3. **TV 1 (5:00 – 7:30 | Phần cứng & Demo Tự động / Cục bộ):** Trình bày sơ đồ Pinout 5V DC an toàn → Demo trực tiếp: che LDR + vẫy tay trước PIR tự bật Đèn; bấm nút vật lý thấy Web đồng bộ ngược lại ngay.
4. **TV 2 (7:30 – 10:00 | Luồng dữ liệu & Demo Mất mạng – Gửi bù):** Giải thích luồng MQTTS TLS & LittleFS → Bật `Away Mode` kích PIR kêu còi + hiện Alarm đỏ → **Ngắt Wi-Fi** chứng minh nút bấm cục bộ vẫn chạy (<0,2s), LCD hiện `OFFLINE`, rồi bật lại Wi-Fi cho thấy dữ liệu được gửi bù liền mạch trên biểu đồ.

**Dự phòng sự cố phòng học:**
- Luôn bật sẵn **Hotspot 4G điện thoại** (đã khai báo ở `BACKUP_SSID` trong `secrets.h`).
- Lưu sẵn **Video demo 3 phút không cắt ghép** trong thư mục này trước khi lên lớp.
