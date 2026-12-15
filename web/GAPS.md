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

## 4. ML thử nghiệm (cập nhật 2026-12-05)

- Dự báo doanh thu: challenger Ridge/Lasso **không vượt** baseline carry-forward YoY (skill −0.3021 trên
  12 điểm rolling-origin). Điểm publish dùng baseline; ML chỉ để so sánh.
- Phát hiện bất thường: Isolation Forest đạt 76/1510 phiên mỗi mã; 6/18 sự kiện AI rơi vào cửa sổ bất
  thường (lift 2.95, p = 0.011) nhưng baseline top-5% |return| cũng đạt 6/18, McNemar p = 1.0 ⇒ không có
  bằng chứng mô hình tốt hơn baseline. UI ghi rõ đây là bối cảnh, không phải quan hệ nhân quả.
- Event study AI (schema 2.3): CAR [-1,+1] trung bình +1.53%, CI 95% [-0.45%; +3.47%], placebo p = 0.004,
  Holm = 0.012; tập không chồng lấn 13/18 sự kiện, p = 0.007. Tuy nhiên dời sự kiện thêm một phiên
  (mô phỏng tin công bố sau giờ đóng cửa) cho CAR −0.46%, p = 0.796 ⇒ kết quả **không robust** với quy ước
  ngày. Benchmark QQQ cho +0.99%, p = 0.019, cùng dấu nhưng nhỏ hơn. Không dùng làm tín hiệu giao dịch.
- Phân cụm segment: chỉ dùng segment `comparable`; k = 3, silhouette 0.564, bootstrap ARI 0.845, có
  segment bị loại vì không đủ điều kiện (k = 4 bị loại do tách một mảng sang nhiều cụm).
- Adjusted close qua Tiingo **chưa xác minh** trong lần chạy này (không có `TIINGO_API_KEY`);
  `scripts.acceptance_check` cần `SEC_USER_AGENT` nên chỉ chạy được trên CI.
- Vercel deployment của bản này **chưa có bằng chứng**: môi trường không có `vercel` CLI/token.
  Cron GitHub chỉ chạy **3,09 lần/ngày** khi lịch là mỗi giờ (median 7,9 giờ, p90 11,5 giờ, max 21 giờ)
  nên workflow nay cam kết 2 slot/ngày (`17 22`, `17 13` UTC); dữ liệu không phải realtime.

## 5. Vercel production — trạng thái live (cập nhật 2026-12-12)

- **URL công khai**: `https://aicor-financial-research.vercel.app/`.
  Project `aicor-financial-research` (team `masala2`) đã nối Git với
  `tienspz/7_FINAL_DAFBE`, **Root Directory = `web`**, Production Branch = `main`,
  Framework = Vite, Build = `npm run build`, Output = `dist`.
- **Đã xác minh live**: `/`, `/ml`, `/data/manifest.json`, `/data/ml_models.json` trả 200;
  manifest live khớp `web/public/data/manifest.json` (snapshot `v20261211.6`,
  `generated_at=2026-12-13T05:26:33Z`); cả **12/12 tệp** dữ liệu công khai khớp checksum SHA-256.
- **Tự động deploy**: Vercel Git integration deploy mỗi push `main` có thay đổi `web/**`.
  `.github/workflows/verify-web.yml` chờ bundle mới xuất hiện trên site, so snapshot live với repo,
  băm toàn bộ 12 tệp dữ liệu theo manifest, rồi smoke-test 4 route — không cần secret.
  `.github/workflows/deploy-web.yml` chỉ còn là
  fallback chạy tay và vẫn fail rõ ràng nếu thiếu `VERCEL_TOKEN` / `VERCEL_PROJECT_ID`.
- **Chế độ tĩnh trên Vercel**: build production đặt `VITE_AICOR_STATIC_ONLY=1`, nên frontend đọc
  thẳng `/data/*.json`, suy ra freshness từ `manifest.json` và **không gọi** `/api/health` hay mở
  SSE — tránh 404/503 trong console. Đã đo: 0 request `/api/*`, 0 console error.
  Cảnh báo “Dữ liệu cũ” trên bản tĩnh dựa vào `data_as_of` với grace 4 ngày, nên cuối tuần
  không báo sai dù crawl không tạo commit mới; backend local vẫn dùng ngưỡng 16 giờ.
- **Còn thiếu để realtime trên Internet**: Vercel chỉ phục vụ file tĩnh. SSE `/api/events` và
  `/api/refresh` cần backend chạy thường trực. Muốn có realtime công khai phải deploy backend
  (Docker/VPS/Fly/Render), bỏ `VITE_AICOR_STATIC_ONLY`, build với
  `VITE_AICOR_API_BASE=https://backend.example.com` và thêm origin đó vào
  `AICOR_ALLOWED_ORIGINS`.
- **Còn thiếu để cron health trên Vercel**: `/api/health` hiện trả 503 vì chưa đặt `CRON_SECRET`.
  Đặt thêm `AICOR_GITHUB_REPOSITORY=tienspz/7_FINAL_DAFBE` và `GITHUB_TOKEN_DISPATCH` (fine-grained
  PAT, Actions: Read and write) trong Vercel → Project → Settings → Environment Variables để cron
  hằng ngày tự dispatch crawl khi snapshot cũ.
- **Lịch sử**: domain cũ `7-final-dafbe.vercel.app` vẫn trả 404; đừng dùng lại URL đó. Domain đúng là
  `aicor-financial-research.vercel.app`.

## 6. Cron dữ liệu không đều — số đo và cách bật trigger dự phòng (cập nhật 2026-12-15)

- **Số đo thật** (GitHub Actions API, 54 run `schedule` từ 2026-11-13 đến 2026-11-30): 3,18 run/ngày
  trong khi workflow khai báo `17 * * * *` (24 run/ngày); gap giữa hai run: min 3,95h, median 8,12h,
  mean 7,69h, max 12,32h; không có gap nào ≤ 1,5h; phút khởi động rải từ 2 đến 59.
- **Nguyên nhân**: `schedule` của GitHub Actions là best-effort, không phải cron thật. Với repo công khai,
  GitHub gộp/bỏ phần lớn mốc giờ khi hệ thống tải cao; run vẫn “đúng lịch” ở nghĩa GitHub tự chọn thời điểm,
  nên không có cách nào trong YAML bắt nó chạy đủ 24 lần/ngày. Workflow không lỗi: 55/60 run success.
- **Đã bổ sung**: `repository_dispatch` (`refresh-snapshot`) trong `data-crawl.yml`, và
  `repository_dispatch` (`check-freshness`) trong `data-watchdog.yml`, cùng `scripts/trigger_refresh.py`
  để một cron bên ngoài yêu cầu kiểm tra/refresh đúng giờ. Watchdog chỉ dispatch crawl khi snapshot cũ hơn
  14 giờ và không có crawl đang chạy/queued, với `force_commit=true` để làm mới cả `generated_at`.
- **Đã kiểm chứng thật**: `python -m scripts.trigger_refresh --reason "..."` → HTTP 204 → run
  `46356970761` success sau 12,5 phút, publish snapshot v20261127.15.
- **Dịch vụ đã chọn**: **cron-job.org** (miễn phí, không cần thẻ, POST + header/body tùy biến, lịch mỗi phút,
  có REST API để cấu hình và lấy lịch sử thực thi). Cấu hình chi tiết: `docs/ops/external-cron.md`.
- **Đã có sẵn trong repo**: `scripts/setup_cron_job.py` tạo/cập nhật job cron-job.org gọi watchdog
  bằng `workflow_dispatch` (ref `main`) và **tự kiểm chứng** bằng cách đặt job vào **một phút duy nhất**
  của giờ, chờ (tối đa 90 giây) một lần thực thi thật (`httpStatus 204`) rồi trả về lịch mỗi giờ; 8 test
  trong `tests/test_setup_cron_job.py`. `scripts/trigger_refresh.py` là đường dự phòng thủ công/cho VPS
  crontab và hỗ trợ `--force-commit`.
- **Sửa rủi ro chồng run**: lịch “mỗi phút” trong lúc verify kích hoạt nhiều run watchdog/crawl, và các run
  này tranh nhau push dữ liệu. Nay verify chỉ dùng một phút của giờ (lặp lại sau 60 phút), cửa sổ chờ 90 giây,
  và watchdog kiểm tra run đang chạy/queued trước khi dispatch, nên tối đa một crawl cho mỗi lần verify.
- **Cảnh báo cron chết im lặng**: `scripts/check_snapshot_age.py` (+ bước đầu tiên của `data-crawl`,
  `--max-age-hours 16`) cảnh báo khi `generated_at` của snapshot đã publish cũ hơn 16 giờ — quá nhịp 15 giờ
  xấu nhất của hai slot/ngày. Watchdog mạnh hơn: khi snapshot cũ hơn **14 giờ** nó tạo/cập nhật issue label
  `snapshot-stale` và tự đóng khi snapshot trẻ lại; 8 test trong `tests/test_check_snapshot_age.py`.
- **Cần bạn cung cấp** (repo không tự tạo được tài khoản dịch vụ hay token):
  1. Tài khoản cron-job.org → Console → **Settings** → **API key**.
  2. GitHub **fine-grained PAT** chỉ cho `tienspz/7_FINAL_DAFBE`, quyền **Actions: Read and write**.
  3. Hai giá trị trên trong file `.env.cron` ở gốc repo (đã gitignore), rồi:
     `set -a; . ./.env.cron; set +a; python -m scripts.setup_cron_job --verify`.
- **Cách kiểm chứng một run thật**: cron-job.org có lần chạy `httpStatus 204` **và** GitHub có run
  `data-watchdog` với `event = workflow_dispatch` (không phải `schedule`) tạo ngay sau đó. Nếu snapshot cũ
  hơn 14 giờ, watchdog dispatch thêm `data-crawl` (`event = workflow_dispatch`) với `force_commit=true`; nếu
  snapshot còn tươi, watchdog không tạo crawl — đó là hành vi đúng.
- **Giới hạn còn lại**: cho đến khi job trên cron-job.org được bật (cần 2 giá trị ở trên), dữ liệu vẫn có
  thể già 12–20 giờ nếu GitHub `schedule` bị bỏ lỡ; watchdog chỉ chạy khi có trigger. Có thể dùng VPS crontab
  chạy `python -m scripts.trigger_refresh --event check-freshness` mỗi giờ thay cho cron-job.org. Nếu workflow
  `data-crawl` không chạy 60 ngày, GitHub tự tắt `schedule`, nên cron ngoài còn giữ repo “hoạt động”.
