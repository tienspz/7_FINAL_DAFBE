# AICOR Frontend — Báo cáo sai lệch dữ liệu (GAPS.md)

Tài liệu này ghi nhận các trường dữ liệu được đặc tả trong SPEC nhưng pipeline chưa xuất ra frontend, theo đúng quy định tại Điều 2 của `FRONTEND_BRIEF.md`.

## 1. Quyết định (FR-33 & FR-36)
- **Hiện trạng dữ liệu `decision.json`**: Trường `status` hiện chỉ trả về chuỗi ngắn gọn (`"Tích cực"` / `"positive"`).
- **Yêu cầu spec (FR-33)**: Hiển thị lý do và điều kiện kích hoạt trạng thái (ví dụ: các ngưỡng định lượng cụ thể để chuyển đổi giữa Tích cực -> Trung lập -> Cần thận trọng).
- **Xử lý frontend**: Giao diện hiển thị đúng trạng thái gốc `"Tích cực"` kèm badge màu và biểu tượng, không tự suy diễn hoặc bịa đặt logic ngưỡng trong client.

## 2. Ngưỡng phân kỳ chi tiêu vốn & dòng tiền (FR-36)
- **Hiện trạng**: Cấu hình ngưỡng cảnh báo phân kỳ (CapEx tăng nhưng FCF giảm) không được xuất ra frontend dưới dạng biến độc lập.
- **Xử lý frontend**: Hiển thị thẻ cảnh báo nguyên lý phân kỳ định tính và khuyến cáo kiểm tra trực tiếp trên bảng tài chính 19 quý thay vì tự gán số liệu giả định.

## 3. Tương tác biểu đồ và kiểm chứng triển khai
- **Thước quý**: Chọn một quý cập nhật URL và highlight quý tương ứng trong biểu đồ kinh doanh/tài chính và bảng. Kéo brush để chọn khoảng quý và đồng bộ hai chiều với biểu đồ chưa được triển khai.
- **Crosshair**: Đồng bộ crosshair giữa nhiều biểu đồ cùng trang chưa được triển khai.
- **API/SSE thật**: E2E đã xác nhận fallback JSON khi API lỗi và đã mô phỏng event SSE `changed=true`; API/ETag/SSE thật chưa xác minh được vì backend local không trả HTTP response ổn định.
- **Hiệu năng/accessibility**: Build đã giảm chart bundle lớn nhất xuống 249.55 kB minified (82.14 kB gzip); Lighthouse và audit accessibility tự động toàn trang chưa chạy.

## 4. ML thử nghiệm (2026-11-29)

- Dự báo doanh thu: challenger Ridge/Lasso **không vượt** baseline carry-forward YoY (skill −0.3021 trên
  12 điểm rolling-origin). Điểm publish dùng baseline; ML chỉ để so sánh.
- Phát hiện bất thường: Isolation Forest đạt 75/1500 phiên mỗi mã; 5/18 sự kiện AI rơi vào cửa sổ bất
  thường (lift 2.45, p = 0.0442) nhưng baseline top-5% |return| đạt 6/18 ⇒ không có bằng chứng mô hình
  tốt hơn baseline. UI ghi rõ đây là bối cảnh, không phải quan hệ nhân quả.
- Phân cụm segment: chỉ dùng segment `comparable`; k = 3, silhouette 0.564, bootstrap ARI 0.845, có
  segment bị loại vì không đủ điều kiện (k = 4 bị loại do tách một mảng sang nhiều cụm).
- Adjusted close qua Tiingo **chưa xác minh** trong lần chạy này (không có `TIINGO_API_KEY`);
  `scripts.acceptance_check` cần `SEC_USER_AGENT` nên chỉ chạy được trên CI.
- Vercel deployment của bản này **chưa có bằng chứng**: môi trường không có `vercel` CLI/token.
  Cron GitHub trên thực tế chạy 5,5–10 giờ/lần dù lịch là mỗi giờ, nên dữ liệu không phải realtime.

## 5. Vercel production — điều gì đang chặn và cách mở khoá (2026-11-30)

- **Hiện trạng**: `https://7-final-dafbe.vercel.app/` trả `404 DEPLOYMENT_NOT_FOUND`
  ("The deployment could not be found on Vercel").
- **Nguyên nhân đã kiểm tra**: máy này không có `vercel` CLI, không có biến `VERCEL_*`, không có `.vercel/`
  (chưa link project) và repo chỉ có hai workflow `ci.yml` + `hourly-crawl.yml` — không có bước deploy nào.
  Domain đang trỏ tới một deployment/project không còn tồn tại, nên kể cả build đúng cũng không có gì để phục vụ.
- **Đã bổ sung**: `.github/workflows/deploy-web.yml` (deploy `web/` lên production, chỉ cần secret là chạy).
- **Cần người dùng làm** (một lần):
  1. Vercel → Account Settings → **Tokens** → Create Token (scope đúng team chứa site) ⇒ lưu vào secret
     `VERCEL_TOKEN`.
  2. Vercel → Project → Settings → General → copy **Project ID** ⇒ secret `VERCEL_PROJECT_ID`.
  3. Vercel → Team Settings → copy **Team ID** ⇒ secret `VERCEL_ORG_ID` (CLI không tương tác cần giá trị này;
     workflow vẫn chạy nếu thiếu nhưng có thể lỗi thiếu scope).
  4. Chạy `Deploy web to Vercel` bằng `workflow_dispatch` (hoặc push bất kỳ thay đổi nào trong `web/**`).
- **Cách khác không cần token trong repo**: Vercel Dashboard → Add New Project → import
  `tienspz/7_FINAL_DAFBE`, đặt **Root Directory = `web`**, Framework = Vite, Build = `npm run build`,
  Output = `dist`. Git integration sẽ tự deploy mỗi push, kể cả commit dữ liệu của bot.
- **Sau khi deploy, phải xác minh**: `/`, `/ml`, `/data/manifest.json`, `/data/ml_models.json` trả 200;
  `snapshot_version` trên live khớp `web/public/data/manifest.json`; checksum `ml_models.json` khớp; và
  domain cũ phải được gán lại cho project (hoặc cập nhật lại URL trong `README`/repo homepage).
  Workflow đã tự làm bước so khớp này và fail nếu live lệch snapshot trong repo.
