# AICOR — Báo cáo bàn giao

**Ngày:** 13/12/2026 · **Tag bàn giao:** `handover-2026-12-16` · **Snapshot:** `v20261211.6`
(`data_as_of=2026-12-11`, generated `2026-12-13T05:26:33Z`)

---

## 1. Link công khai để kiểm tra

**https://aicor-financial-research.vercel.app/**

Đây là production của project `aicor-financial-research` (team `masala2`), đã nối Git với
`tienspz/7_FINAL_DAFBE`, Root Directory `web`, Production Branch `main`.

Đã kiểm tra ngày 13/12/2026:

| Đường dẫn | Kết quả |
|---|---|
| `/` | 200, render dashboard |
| `/ml` | 200, render trang ML |
| `/data/manifest.json` | 200, `snapshot_version=v20261211.6` |
| `/data/ml_models.json` | 200, checksum khớp manifest |
| 12 tệp `/data/**` | checksum SHA-256 khớp manifest |
| `/api/health` | 503 vì chưa đặt `CRON_SECRET` (xem mục 4) |

Domain cũ `7-final-dafbe.vercel.app` vẫn trả 404; **không dùng URL đó**.

---

## 2. Đã làm trong đợt bàn giao này

### 2.1. Frontend dễ đọc cho người lớn tuổi

- Nền chữ **18px**, line-height **1.65**; bảng, nhãn, metadata và navigation đều tăng 1–2px.
- Nút **Aa** trên topbar đổi ba mức: **Chuẩn → Lớn (×1.12) → Rất lớn (×1.24)**.
  Lựa chọn lưu trong `localStorage.aicor-text-size`, áp dụng trước lần paint đầu tiên.
- Nút và vùng bấm tối thiểu **44×44px**; focus ring dày 3px, offset 3px.
- Trên điện thoại, topbar tự thành **hai hàng** ở cỡ Lớn/Rất lớn để không cắt chữ hay mất bộ lọc.
- Sửa lỗi `overflow-x: hidden` làm hỏng `position: sticky`: đổi sang `overflow-x: clip`.
  Topbar và thước quý bám đúng khi cuộn.
- Tôn trọng `prefers-reduced-motion` và bổ sung `prefers-contrast: more`.

Bằng chứng: `docs/evidence/frontend/` (ảnh local cho 3 cỡ chữ, ảnh mobile, ảnh production,
`metrics.json`, `production-metrics.json`, README). Đo được: `horizontalOverflow=0`,
`consoleErrors=0` ở toàn bộ cấu hình; nút Aa 44×44px trở lên.

### 2.2. Backend realtime & automation

- SSE broker có **queue 64**, tối đa **128 subscriber**, heartbeat 15s.
- Bổ sung quan sát backpressure: `/api/health.events` trả `subscribers`, `queue_capacity`,
  `dropped_total`. Khi hàng đợi đầy, giữ sự kiện mới nhất và đếm số sự kiện bị bỏ.
- Khi hết capacity, `/api/events` trả 503 kèm `Retry-After: 5`.
- **Stress test 13/12:** tab đóng giữ slot tới heartbeat tiếp theo, nên 128 kết nối mở lại
  đồng thời bị 503. Đã thêm dò peer mỗi 0,5s bằng `select`/`MSG_PEEK`: slot được trả sau
  **~510ms**, 128/128 kết nối mới nhận 200. Nâng backlog TCP từ 5 lên 256.
- **Fan-out:** một event tới **128/128** subscriber, publish → subscriber cuối **~41ms**.
- `RefreshRunner.trigger` kiểm tra single-flight trong cùng một lock. Test 8 thread đồng thời:
  đúng **1 × 202** và **7 × 409**. Stress 64 thread: **1 × 202**, **63 × 409**, job cuối `succeeded`.
- Nếu thread refresh không start được, job được đánh dấu `failed` và trả 503 thay vì kẹt
  `running` vĩnh viễn. Nếu không đọc được danh sách GitHub run trước dispatch, refresh dừng với
  `GitHub baseline lookup failed` thay vì có thể nhận nhầm một run cũ đã thành công.
- Scheduler vẫn kiểm tra freshness mỗi 900s, ngưỡng stale 57.600s (16h).
- Workflow crawl đã có 2 lần thử crawl, 3 lần acceptance, concurrency group và retry.
- Thêm `data-watchdog.yml`: mỗi 2 giờ đọc manifest công khai; nếu snapshot cũ hơn 14h và
  không có crawl nào đang chạy/queued thì dispatch `data-crawl.yml`.

Bằng chứng stress: `docs/evidence/backend/` (README + JSON, đo trên Windows với 128 SSE slot,
64 trigger refresh và 400 request health).

### 2.3. Deploy & kiểm chứng tự động

- Vercel Git integration tự deploy mỗi push `main` có thay đổi `web/**`.
- Build production đặt `VITE_AICOR_STATIC_ONLY=1`: dashboard đọc `/data/*.json`, suy freshness từ
  manifest và không gọi `/api/health` hay mở SSE. Đo trên bản build tĩnh: **0 request `/api/*`,
  0 console error**.
- Trên bản tĩnh, cảnh báo “Dữ liệu cũ” dựa vào `data_as_of` với grace **4 ngày**, vì crawl chỉ
  commit khi dữ liệu đổi; cuối tuần không có commit mới nhưng giá thứ Sáu vẫn là dữ liệu mới nhất.
  Backend local vẫn dùng ngưỡng 16 giờ để phát hiện pipeline chết.
- `verify-web.yml` chạy sau push, không cần secret:
  1. chờ CSS bundle mới có selector `.topbar-text-size` trên site thật;
  2. so `snapshot_version` live với `web/public/data/manifest.json`;
  3. tải đủ 12 tệp `/data/**` và đối chiếu SHA-256 với manifest;
  4. smoke-test `/`, `/ml`, `/data/manifest.json`, `/data/ml_models.json`.
- `deploy-web.yml` chỉ còn là fallback chạy tay; thiếu `VERCEL_TOKEN` / `VERCEL_PROJECT_ID`
  thì preflight fail rõ ràng, không báo xanh giả.
- `web/api/health.ts` + Vercel Cron hằng ngày đã có sẵn; cần secret để bật (mục 4).

### 2.4. CI sync dữ liệu

- Khi push bị từ chối và commit được rebase lên snapshot mới hơn, `scripts/ci_sync_data.py`
  regenerate report và amend vào chính commit chưa push, tránh ship báo cáo của snapshot cũ.
- Có test riêng cho nhánh rebase này.

---

## 3. Kiểm thử đã chạy

| Hạng mục | Kết quả |
|---|---|
| `python -m pytest -q` | **310 passed, 2 skipped** |
| `npm run typecheck` | pass |
| `npm test -- --run` | **37 passed** (8 file) |
| `npm run test:e2e` | **67 passed, 1 skipped** (68 test, Chromium desktop + mobile) |
| `npm run build` | pass (Vite 6.4.5) |
| Playwright screenshots | 7 cấu hình local + 4 cấu hình production, 0 console error, 0 overflow ngang |
| Backend SSE/scheduler/runner tests | **69 passed, 1 skipped** (server + runner + broker) |
| Stress backend | 128 SSE slot reconnect ~510ms; fan-out 128/128 ~41ms; 64 trigger → 1 accepted / 63 conflict |
| Remote acceptance (lần trước) | 10/10 source, 43/43 contract |
| Local acceptance | 40/43, 3 lỗi chỉ do môi trường (`TIINGO_API_KEY`, raw archive, SQLite cũ); `failed_regression=0` |

---

## 4. Giới hạn — nói thẳng

1. **Realtime là batch + SSE**, không phải tick-level streaming. Crawl chạy 2 slot/ngày
   (13:17 và 22:17 UTC), có watchdog 2 giờ và trigger dự phòng. SSE chỉ thông báo khi
   snapshot đổi; dữ liệu giá không chảy từng giây.
2. **Vercel chỉ phục vụ file tĩnh.** Site công khai dùng `/data/*.json` và freshness từ
   manifest (`VITE_AICOR_STATIC_ONLY=1`); SSE `/api/events` và `/api/refresh` cần backend
   chạy thường trực. Nhãn cũ trên bản tĩnh dùng `data_as_of` + 4 ngày, không phải đồng hồ
   pipeline 16 giờ của backend. Muốn realtime công khai: deploy backend (Docker/VPS/Fly/Render), bỏ
   `VITE_AICOR_STATIC_ONLY`, đặt `VITE_AICOR_API_BASE=https://backend.example.com`, thêm origin
   vào `AICOR_ALLOWED_ORIGINS`, rồi build lại frontend.
3. **`/api/health` trên Vercel đang 503** vì chưa đặt `CRON_SECRET`. Đặt thêm
   `AICOR_GITHUB_REPOSITORY=tienspz/7_FINAL_DAFBE` và `GITHUB_TOKEN_DISPATCH`
   (fine-grained PAT, Actions: Read and write) để cron tự dispatch khi snapshot cũ.
4. **Không có Deep Learning.** Model đang dùng là scikit-learn: Ridge, Lasso,
   IsolationForest, KMeans. Báo cáo phải gọi đúng là ML cổ điển, không gọi DL.
5. **Snapshot sẽ cũ dần.** Bản bàn giao dùng `v20261211.6` (`data_as_of=2026-12-11`), còn mới
   tại thời điểm 13/12. Trước giờ thuyết trình 16/12 cần chạy `python -m scripts.trigger_refresh`
   hoặc chạy crawl để có dữ liệu mới. Nếu chỉ muốn làm mới manifest mà dữ liệu không đổi, dùng
   `workflow_dispatch` của `data-crawl.yml` với `force_commit=true`.
6. **Local acceptance 40/43** không phải lỗi code; ba contract còn lại cần credential/archive
   chỉ có trên CI. Remote đã 43/43.

---

## 5. Vận hành

### Chạy local

```powershell
# Backend + SSE + scheduler
python -m backend --port 8000

# Frontend (terminal khác)
cd web
npm ci
npm run dev
```

Mở `http://localhost:5173`. Vite proxy `/api` sang `127.0.0.1:8000`.

### Deploy frontend

Push thay đổi trong `web/**` lên `main`. Vercel Git integration tự build và deploy.
Theo dõi bằng workflow **Verify web deployment** trên GitHub Actions.

Fallback thủ công: chạy workflow **Deploy web to Vercel (manual fallback)** sau khi thêm
`VERCEL_TOKEN`, `VERCEL_PROJECT_ID`, `VERCEL_ORG_ID`.

### Crawl dữ liệu

- Tự động: 13:17 và 22:17 UTC mỗi ngày.
- Watchdog: mỗi 2 giờ, dispatch khi snapshot > 14h và không có run nào đang chạy.
- Thủ công: `python -m scripts.trigger_refresh --reason "demo 16/12"`.
- Kiểm tra: `python -m scripts.check_snapshot_age --max-age-hours 16`.

---

## 6. Dàn ý thuyết trình & demo 5 phút (16/12)

### Slide — 3 phút

1. **Bài toán & phạm vi (0:00–0:40):** so sánh MSFT/GOOGL bằng dữ liệu SEC; câu hỏi GQM;
   nêu rõ đây là học máy cổ điển, không phải Deep Learning.
2. **Dữ liệu & phương pháp (0:40–1:30):** crawl 2 slot/ngày, checksum, freshness, 19 quý;
   regression/robustness, event study, anomaly, phân loại cổ điển.
3. **Kết quả & giới hạn (1:30–2:20):** dashboard 7 trang; mô hình không vượt baseline
   carry-forward; nói thẳng realtime là batch + SSE.
4. **Vận hành & bàn giao (2:20–3:00):** Vercel link, CI xanh, watchdog, tag
   `handover-2026-12-16`, bằng chứng trong `docs/evidence/`.

### Demo — 2 phút

1. Mở link công khai, chỉ vào **snapshot + data_as_of** ở góc phải.
2. Bấm **Aa** hai lần để chuyển sang **Rất lớn**; cuộn `/financials` để thấy topbar và
   thước quý bám đúng, chữ và bảng lớn hơn rõ rệt. Bấm về **Chuẩn**.
3. Mở `/ml`: chỉ vào “Dự báo cơ sở”, “ML challenger”, “không được chọn”.
4. Mở `/methodology`: nguồn SEC, checksum, freshness, các test thống kê.
5. Nếu demo realtime: chạy backend local + SSE, mở hai tab, bấm “Tải lại dữ liệu” và chỉ
   trạng thái “Có dữ liệu mới”. Nếu chỉ dùng Vercel tĩnh, nói rõ đây là static fallback.

**Trước giờ demo:** chạy trigger refresh (hoặc `force_commit=true`), kiểm tra link, mở sẵn
2 tab (dashboard + GitHub Actions), và chuẩn bị ảnh chụp trong `docs/evidence/frontend/`
phòng khi mạng yếu.

---

## 7. Việc còn lại trước 16/12

- [ ] Chạy crawl mới nhất và xác nhận `data_as_of=2026-12-15` hoặc `2026-12-16`.
- [ ] Đặt `CRON_SECRET`, `AICOR_GITHUB_REPOSITORY`, `GITHUB_TOKEN_DISPATCH` trên Vercel
      để bật health cron.
- [ ] Nếu cần realtime công khai: deploy backend và build lại với `VITE_AICOR_API_BASE`.
- [ ] Chốt slide + ảnh chụp; tập demo 5 phút.
- [x] Tag bàn giao `handover-2026-12-16` sau khi chốt commit cuối.
