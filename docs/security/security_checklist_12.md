# Danh mục 12 Mục Kiểm tra Bảo mật Trước Bàn giao (Chương 4, Mục 4.5.5)

- [ ] 1. Đã đổi toàn bộ mật khẩu mặc định ThingsBoard (`sysadmin`, `tenant`, `customer`) — *lưu ảnh vào `evidences/01_change_default_pw.png`*.
- [ ] 2. Mỗi thiết bị có `Access Token` riêng biệt.
- [ ] 3. Đã bật MQTTS cổng `8883` xác minh CA (`setCACert`, **KHÔNG** dùng `setInsecure()`) — *lưu ảnh Wireshark trước/sau TLS*.
- [ ] 4. Không có mật khẩu Wi-Fi, Token, JWT, khóa riêng bị đẩy lên Git (`git log` sạch).
- [ ] 5. API bắt buộc đăng nhập JWT & cô lập Customer — *Postman test `401` & `403` PASS*.
- [ ] 6. Đã đóng các cổng không dùng trong `docker-compose.yml`.
- [ ] 7. Đã lọc payload sai định dạng & ngoài ngưỡng vật lý ở Firmware + Rule Chain.
- [ ] 8. Đã lập bảng danh mục tài sản (thiết bị, phiên bản firmware `fw_ver`, cổng dịch vụ).
- [ ] 9. Có quy trình cập nhật phiên bản firmware (`fw_ver` báo cáo lên Dashboard).
- [ ] 10. Đảm bảo an toàn điện vật lý (chỉ dùng tải mô phỏng 5V DC, không nối lưới 220V).
- [ ] 11. Chính sách lưu giữ 30–90 ngày & tuân thủ **Luật Bảo vệ dữ liệu cá nhân 2025** (dữ liệu chuyển động PIR hộ gia đình).
- [ ] 12. Đã ghi đầy đủ nhật ký sự cố, kết quả 4 kịch bản bất lợi & log chạy thử 24–72h.
