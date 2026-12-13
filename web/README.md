# SmartRoom Mini Dashboard

Dashboard dùng React/Vite, shadcn/ui và kết nối REST/WebSocket của ThingsBoard CE. Dashboard truy cập thiết bị `SmartRoom_Node01` theo tên chính xác trong phạm vi tài khoản đang đăng nhập.

## Chạy web cục bộ

Từ thư mục `web/`, dùng Node.js 22.12 trở lên và npm.

```powershell
npm ci
npm run dev
```

Mở địa chỉ Vite in ra và đăng nhập bằng tài khoản ThingsBoard của nhóm. Vite chuyển tiếp `/api` đến `http://localhost:8080` theo cấu hình dự án. Với máy chủ nhóm, đặt `$env:TB_URL = 'https://<địa-chỉ-ThingsBoard>'` trước khi chạy. JWT của ứng dụng cục bộ nằm trong bộ nhớ đến lúc đăng xuất hoặc tải lại trang.

```powershell
npm run build
npm run test
npm run preview
```

Khi triển khai riêng thư mục `dist/`, máy chủ phục vụ giao diện cần chuyển tiếp `/api` cùng nguồn đến ThingsBoard và hỗ trợ nâng cấp kết nối WebSocket tại `/api/ws`. Có thể dùng luồng import dưới đây để triển khai trực tiếp trong ThingsBoard.

## Import và tạo lại JSON

Đăng nhập ThingsBoard với quyền Tenant Admin, mở **Dashboards → Add dashboard → Import dashboard**, rồi chọn [smartroom_main_dashboard.json](dashboards/smartroom_main_dashboard.json). Tạo hoặc cấp quyền cho thiết bị `SmartRoom_Node01` theo quy trình bàn giao của nhóm. Dashboard tự tra thiết bị theo tên và sử dụng phiên đăng nhập ThingsBoard hiện tại.

JSON chứa giao diện shadcn đã đóng gói trong HTML Card hệ thống. Nội dung iframe chạy JavaScript cùng nguồn và đọc JWT do giao diện ThingsBoard lưu. Khi cấu hình máy chủ dùng CSP tùy chỉnh, cấu hình đó cần cho phép HTML Card chạy nội dung iframe và mã inline đi kèm.

Tạo lại file sau khi sửa mã frontend bằng `npm run export:dashboard`. Lệnh đóng gói JS/CSS vào đúng cấu hình Dashboard ThingsBoard. File JSON không chứa tài khoản, JWT, UUID thiết bị hay URL máy chủ.

## Quy tắc hiển thị

Chỉ thêm chữ giúp người dùng hiểu dữ liệu, thực hiện thao tác hoặc biết kết quả. Khi tiêu đề thẻ đã đủ rõ, dùng riêng tiêu đề. Mô tả tích hợp ThingsBoard, ESP32 và Shared Attributes thuộc tài liệu kỹ thuật.

- Các trục, thời điểm đo và cảnh báo dùng `Asia/Ho_Chi_Minh` (UTC+7). API lấy tối đa 100 điểm mới nhất mỗi khóa trong khoảng được chọn.
- WebSocket `/api/ws` xác thực bằng JWT và nhận số đo, Client Attributes và Server Attributes của thiết bị. Giao diện tự kết nối lại, dùng REST trong lúc chờ kết nối, ghép mẫu theo thời điểm đo và giữ tối đa 100 điểm mỗi khóa. Lệnh điều khiển, lưu ngưỡng và thao tác cảnh báo dùng REST.
- Công tắc phản ánh Client Attributes. Sau RPC hai chiều, dashboard đọc lại các thuộc tính trước khi báo xác nhận trạng thái.
- `active` và `lastActivityTime` lấy từ Server Attributes. ThingsBoard của nhóm cần có cấu hình inactivity 20 giây.
- Ngưỡng nhiệt nhận số trong dải đo của dự án, ngưỡng tắt quạt thấp hơn ngưỡng bật, ánh sáng là số nguyên 0–100% và timeout là số nguyên không âm trong giới hạn chuyển đổi mili giây của ESP32. Thông báo lưu thành công xác nhận giá trị trên ThingsBoard. Rule Chain của nhóm quyết định ngưỡng Alarm phía máy chủ.

## Nghiệm thu tích hợp

Đã kiểm tra trên ThingsBoard CE 4.2.1.1 lấy từ image `thingsboard/tb-postgres:latest` của dự án, với thiết bị MQTT mô phỏng và cảnh báo được tạo qua REST API.

- Import và export lại JSON qua giao diện ThingsBoard. Widget shadcn, múi giờ UTC+7 và giới hạn 100 điểm vẫn có trong bản export.
- Tenant Admin dùng được Dashboard nhúng để gửi RPC, lưu ngưỡng và Ack/Clear. Thiết bị mô phỏng nhận ngưỡng mới qua MQTT và gửi lại Client Attributes sau RPC.
- Customer sở hữu thiết bị mở được Dashboard được gán và điều khiển quạt. Customer khác nhận HTTP 403 khi đọc thuộc tính của thiết bị.
- Dashboard web đăng nhập qua proxy Vite và chuyển Online → Offline theo Server Attributes. Lần thử ghi nhận Offline sau khoảng 22 giây với ngưỡng inactivity 20 giây.
- Dashboard nhúng và bản web qua Vite đều nhận số đo và Client Attributes qua WebSocket khi thiết bị mô phỏng phát MQTT. Bản web tự đăng ký lại sau khi ngắt socket, rồi tiếp tục nhận cập nhật.

Trên môi trường nhóm, cần xác nhận lại quyền của hai tài khoản Customer, mạch ESP32 hoặc Wokwi, Device Profile và Rule Chain của TV3.
