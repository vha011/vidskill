# Hướng dẫn sử dụng Vidskill Studio (Windows)

> Cập nhật 2026-12-02 · Trạng thái: Phase 3B (bản dev, chạy trên máy của chủ dự án)

## 1. Dùng app trên Windows

1. Mở app Vidskill Studio. Màn hình chính gồm: vòng chọn preset (kiểu video),
   khung chat ở giữa, danh sách video đã làm, và 2 nút trên header:
   **Thin Server** và **Kết nối Muse**.
2. **Tạo video:** chọn preset -> gõ chủ đề vào khung chat (có thể kèm giọng đọc,
   thời lượng; app tự tách trường) -> app soạn kịch bản (AI qua Antigravity SDK
   nếu đã cấu hình, xem mục 2) -> dựng dự án -> chạy lần lượt các bước:
   sinh giọng (VieNeu) -> trộn nhạc -> tải ảnh/bản đồ -> ghép card -> render ->
   đóng gói. Video xong tự hiện trong danh sách (app theo dõi thư mục output).
3. **Sửa video:** mở video đã có -> gõ yêu cầu sửa vào chat -> app hiện các dòng
   thay đổi (diff do code tự sinh, không hiện văn bản thô của AI) -> chạy lại
   pipeline từ bước giọng đọc -> ra bản mới.
4. **Clone giọng:** vào Voice Studio -> chọn file mẫu 20-60 giây (hoặc kéo thả)
   -> Clone -> nghe thử -> dùng giọng đó cho video sau.
5. **Kết nối Muse (sinh clip AI bằng tài khoản Muse của khách):** bấm
   **Kết nối Muse** -> app tự mở/ khởi động muse2api local (127.0.0.1:18610)
   -> đăng nhập Muse trong cửa sổ hiện ra -> Nhập cookie. Lưu ý: tài khoản
   Muse phải còn dùng được (pool hiện có tài khoản hết hiệu lực sẽ không sinh
   được clip).

## 2. Kết nối Thin Server — và cách biết app đã nối thật

- Bấm **Thin Server** trên header: **Địa chỉ server** đã fix sẵn trong app là
  `https://motion.aimain.io.vn` (domain của chủ dự án, chốt 2026-12-02) -> chỉ
  cần nhập **Activation key** -> bấm **Kích hoạt**. App gọi `POST /api/v1/auth/activate`,
  nhận access token + session key (chỉ giữ trong RAM, tắt app là mất).
- Dấu hiệu đã nối thật: kích hoạt báo thành công; danh sách preset nạp từ server
  (không phải preset cứng trong app); khi tạo video, log pipeline ghi bước cards
  **compile trên server**; đổi key sai sẽ bị server trả 401 ngay.
- Tự kiểm tra ngoài app: mở `<địa chỉ server>/healthz` trên trình duyệt,
  thấy `{"ok":true}` là server sống.
- Trạng thái hiện tại (2026-12-02): bản test trên Instabox
  `https://8642-agrdfc6wz4g2xvikbaqh2u5htq.instabox.tech` — healthz/openapi OK
  nhưng **activate bằng key đúng đang treo phía server** (sự cố đã ghi BACKLOG,
  cần restart uvicorn trên sandbox). Chạy server local `127.0.0.1:8642` thì
  bộ test pytest 8/8 pass. Chưa chốt VPS thường trực.

## 3. Nếu user tìm cách hack server để lấy SKILL.md thì sao?

Thiết kế chống lấy skill gồm 5 lớp (plan v2 mục 3):

1. **Skill không nằm trong app.** App cài trên máy khách không chứa SKILL.md.
   Mỗi lần tạo video, app xin server cấp skill của đúng 1 preset qua
   `/api/v1/skill` (có giới hạn quota/ngày theo license).
2. **Mã hoá + chỉ ở trong RAM.** Skill được mã hoá AES-256-GCM bằng session key,
   app giải mã trong RAM (biến tự xoá sau khi dùng), truyền cho tiến trình AI
   qua stdin — **không bao giờ ghi ra đĩa**, giao diện không hiện văn bản skill
   hay văn bản thô của AI (chat chỉ hiện diff do code tự sinh).
3. **Compile nằm ở server.** Bước ghép card gọi `/api/v1/compile` trên server,
   template và thư viện card không rời server; máy khách chỉ nhận HTML đã
   compile cho đúng 1 video.
4. **Watermark truy vết.** Mỗi bản skill cấp ra được gắn watermark vô hình
   (ký tự zero-width) theo license — skill bị rò rỉ thì truy được từ license nào.
5. **Khoá theo license + thu hồi được.** Activation key ký Ed25519, gắn HWID
   máy; server từ chối key hết hạn/bị thu hồi; quota ngày chặn việc vét
   hàng loạt (dù có key thật cũng chỉ lấy được từng preset, có giới hạn).

Đã có ở Phase 3B: lớp 1, 2 (mã hoá RAM, stdin, không ghi đĩa), 3, watermark +
quota phía server. **Còn chờ Phase 5:** certificate pinning theo domain thật,
cứng hoá bản release (đóng gói Nuitka, tắt DevTools), và cơ chế license ở mục 4.
Nói thẳng rủi ro còn lại: người có license hợp lệ + đủ trình độ vẫn có thể chặn
bắt phiên làm việc của chính họ — khi đó họ cũng chỉ lấy được tối đa số skill
bằng quota ngày của 1 license, và watermark + thu hồi key là lớp xử lý hậu quả.

## 4. Vì sao app chưa đòi license?

Đúng là chưa có — **cố ý theo plan**: cơ chế license (Phase 5) làm **cuối cùng**,
chỉ sau khi Phase 1-4 nghiệm thu đạt. Bản dev hiện tại đặt
`DEV_BYPASS_LICENSE = true` nên app mở thẳng, không hỏi license.
(Ô Activation key trong modal Thin Server là key để app nói chuyện với server,
không phải license của app.)

Khi Phase 5 làm xong, lần mở app đầu tiên sẽ hiện **LicenseModal**: app hiện
**Mã máy** (từ HWID) -> chủ dự án dùng CLI keygen ký Activation Key cho mã máy
đó -> khách dán key vào app -> app kiểm chữ ký Ed25519 + HWID ngay trên máy,
sai máy là không mở được tính năng chính.
