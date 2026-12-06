# AICOR — Báo cáo Gate 1–5 (ML insights trên snapshot mới)

Ngày chạy: 2026-11-29 (UTC). Người thực hiện: agent, trên máy local `D:\7_FINAL`.
Mọi số liệu dưới đây lấy từ artifact đã sinh trong repo, không phải ước lượng.

## Cập nhật 2026-12-05 — event study + hardening

Phần dưới giữ nguyên như bằng chứng lịch sử của lần chạy 2026-11-29. Trạng thái hiện tại đã khác:

- Artifact ML lên **schema 2.3**, snapshot **v20261204.3**; vẫn đúng 4 model card, điểm publish vẫn là
  `growth_persistence`.
- Thêm event study AI 18 sự kiện: CAR `[-1,+1]` trung bình **+1,53%**, CI 95% **[-0,45%; +3,47%]**,
  placebo p = **0,004**, Holm = **0,012**; tập không chồng lấn 13/18, p = 0,007.
- Kiểm tra độ nhạy: dời sự kiện một phiên cho CAR **−0,46%**, p = **0,796** ⇒ kết quả **không robust**
  với quy ước ngày. Benchmark QQQ: +0,99%, p = 0,019.
- `ml_models_contract` trong acceptance check nay kiểm tra event study, CI, sensitivity, QQQ và hash
  SPY/QQQ; `manifest.row_counts` có `ml_event_study_events=18`.
- Test hiện tại: **295 passed, 2 skipped** (gồm 12 test event study); frontend typecheck/build/test và
  Playwright `/ml` đã chạy lại sau thay đổi.
- Tài liệu chi tiết: `docs/ml/README.md` mục 2.5 và 7; gap vận hành: `web/GAPS.md` mục 4.
- Cập nhật 2026-12-06: bộ số liệu dùng cho báo cáo mang nhãn khoá **`course-v20261204.7`** (schema 2.3, vẫn 18 sự kiện);
  các số event study ở trên không đổi so với `v20261204.3`. Chạy lại `python -m pytest -q` trên máy
  local: **295 passed, 2 skipped** (144,64 s).

## 0. Hiện trạng repository (đã xác minh)

`git merge-base` giữa `main` local và `origin/main` trả về rỗng ⇒ **hai lịch sử không có tổ tiên chung**.
Đây là lý do không thể merge thẳng:

| Nhánh | Nội dung | Snapshot | UI |
|---|---|---|---|
| `main` (local, 6d66d09) | đầy đủ ML: `pipeline/ml/`, `web/src/pages/ML`, 18 CSV `DataProcessedView/ml_models__*`, `ml_models.json`, brush/crosshair | v20261106.9 (08/11) | đã class hoá (19 `style={{`) |
| `origin/main` (9544f7b) | bot hourly + dữ liệu mới nhất, **không có ML** (0 file `pipeline/ml`) | v20261127.5 (29/11) | cũ (495 `style={{`) |
| `sync/ui-styles-origin` | nhánh trung gian cũ, 5 ahead / 70 behind | v20261127.4 | trung gian |

Quyết định: dựng `feat/ml-insights` **từ `origin/main`** (giữ lịch sử bot, fast-forward được), rồi
port nội dung cần thiết sang. Không merge, không ghi đè snapshot mới bằng dữ liệu cũ.

## 1. Gate 1 — Kiểm kê và quyết định giữ/bỏ

| Module / chức năng | Người dùng cần gì | Trạng thái & bằng chứng | Quyết định | Lý do |
|---|---|---|---|---|
| Overview (KPI, giá chuẩn hoá, so sánh kinh doanh) | tóm tắt nhanh 2 công ty | e2e `overview-and-shell` pass | Giữ | FR-37..39 |
| Investor (calculator, ROI, benchmark, kịch bản) | lợi suất thực tế | e2e `all-pages` pass | Giữ | FR-01..15 |
| Financials (6 chỉ số, segment, bảng) | hiệu quả kinh doanh | e2e + quarter brush pass | Giữ | FR-16..23 |
| AI (heatmap trễ, timeline 18 sự kiện) | liên hệ đầu tư AI ↔ kết quả | e2e pass | Giữ + chèn khối insight ML | FR-24..30 |
| Decision | trạng thái có giải thích | e2e pass, không bịa FR-33 | Giữ | FR-31..36 |
| Methodology | công thức, nguồn, checksum | e2e pass | Giữ | FR-61..65 |
| ML page (`/ml`) | chi tiết mô hình, hệ số, giới hạn | typecheck + e2e `ml.spec` pass | Giữ như **trang kỹ thuật**, không thêm vào nav sản phẩm | SPEC không yêu cầu tab ML; insight đã đưa vào trang AI |
| DevKit (`/__kit`) | kit nội bộ | e2e `resilience` load pass | Giữ nội bộ, không vào nav | công cụ phát triển |
| `web/vercel.json` | deep link SPA + cache header | có ở `main`, **thiếu ở `origin/main`** | Port sang | thiếu rewrites ⇒ deep link 404 trên Vercel |
| `pipeline/ml/*`, `scripts/rebuild_ml.py`, `tests/test_ml.py` | mô hình có kiểm chứng | 18 CSV + test | Port sang | Gate 2–3 |
| `web/src/styles/*` bản class hoá | UI không inline | 19 `style={{` ở `main` vs 495 ở `origin` | Port `web/src` | giữ kết quả refactor trước |

## 2. Gate 2 — Pipeline ML và đánh giá ngoài mẫu

Artifact sinh lại bằng `python -m scripts.rebuild_ml` **trên snapshot v20261127.5** (manifest
`run_20261129T053307Z_fa21ab88`), có kiểm tra `web/public/data/manifest.json` khớp
`data/verified/manifest.json`.

| Mô hình | Phương pháp | Kết quả đo được | Kết luận công bố |
|---|---|---|---|
| Dự báo doanh thu quý tới | rolling-origin expanding window, gap 1 quý, target YoY log growth; Ridge/Lasso + 4 baseline naive | challenger `ridge_alpha_10`, skill so baseline tốt nhất **−0.3021**, 12 điểm kiểm định | **Không vượt baseline** ⇒ điểm publish dùng `growth_persistence`, ML chỉ là challenger (đúng `verdict=did_not_beat_baselines`) |
| Đầu tư quý trước → tăng trưởng quý sau | cùng protocol, so persistence + mean growth | 28 quan sát, hệ số có CI bootstrap theo quý và sign-stability | Chỉ đọc hướng liên hệ, không nhân quả |
| Ngày bất thường | Isolation Forest (return, intraday range, volume change, volatility 5d) + baseline top-5% \|return\| | 75/1500 phiên mỗi mã; 5/18 sự kiện AI rơi vào cửa sổ bất thường, lift 2.45, p = 0.0442; baseline đơn giản đạt 6/18 | Có làm giàu thống kê nhưng **không vượt baseline**; chỉ là bối cảnh |
| Segment clustering | K-means trên growth/share/log(value) đã chuẩn hoá, chỉ segment `comparable` | 81 quan sát, k = 3, silhouette 0.564, bootstrap ARI 0.845 (p05 0.428) | Mô tả, không ghép tên segment khác nghĩa |

Kiểm tra tất định: rebuild hai lần cho file **byte-identical**; `python -m scripts.rebuild_ml --check`
trả `ML artifact is current: v20261127.5`.

## 3. Gate 3 — Artifact, manifest, checksum, test

- `ml_models.json` gắn: `snapshot_version`, `data_as_of`, `generated_at`, `status=experimental`,
  `inputs.sha256` cho 4 dataset đầu vào, `environment` (python/scikit-learn/numpy/pandas + 3 seed),
  `protocol`, `baselines`, `limitations`, `warnings`.
- `scripts/rebuild_ml.py` cập nhật `checksums["ml_models.json"]` trong cả `web/public/data/manifest.json`
  và `data/verified/manifest.json` ⇒ frontend và acceptance dùng cùng một hash.
- `scripts/acceptance_check.py` thêm `ml_models.json` vào contract và check `ml_models_contract`
  (hash đầu vào, khoảng dự báo, event overlap, cụm, model cards). Ngưỡng quý mục tiêu nay **tính từ
  `origin_quarter`** thay vì hard-code `2026-Q4` — đây là lỗi sẽ làm bot fail khi sang quý mới.
- `pytest`: **213 passed, 2 skipped** (gồm `tests/test_ml.py`).

## 4. Gate 4 — Dashboard

- Trang AI có thêm khối “Tín hiệu từ mô hình thử nghiệm”: dự báo quý tới + khoảng, số ngày bất thường,
  lift/p của event overlap, k/silhouette/ARI của cụm, kèm cảnh báo mẫu nhỏ và link `/ml`.
- `/ml` giữ vai trò trang kỹ thuật (hệ số, fold, baseline, model cards), **không nằm trong nav**.
- `npm run typecheck` PASS, `npm run build` PASS, `npx playwright test` **53 passed, 1 skipped**
  (Desktop + Mobile, gồm `ml.spec.ts` và `brush-sync.spec.ts`).
- Sửa test giòn: `resilience.spec.ts` từng hard-code `+7,6%`; nay tính kỳ vọng từ chính
  `/data/overview.json` nên snapshot mới không làm fail oan.

## 5. Gate 5 — Automation và giới hạn

Số liệu thật từ GitHub Actions API (`tienspz/7_FINAL_DAFBE`):

- Run gần nhất (push, 2026-11-29T05:31:53Z → 05:35:21Z): **≈3,5 phút**, toàn bộ 11 step success.
- 10 run `schedule` gần nhất: 25/11 22:29, 26/11 04:59, 26/11 15:10, 26/11 23:50, 27/11 08:24,
  27/11 18:56, 28/11 01:56 (**failure**), 28/11 10:22, 28/11 18:54, 29/11 00:35.
  Khoảng cách thực tế **5,5–10 giờ**, không phải mỗi giờ.
- Run fail 46095628403: step 8 “Acceptance check” fail sau 3 lần thử; log không được lưu nên không
  chẩn đoán được.

Rework đã áp dụng:

1. `hourly-crawl.yml`: bước acceptance dùng `set -o pipefail` + `tee acceptance.log`; khi fail ghi
   60 dòng cuối vào `$GITHUB_STEP_SUMMARY` và upload artifact `aicor-acceptance-log-*`. Lần fail sau
   sẽ đọc được đúng contract nào hỏng.
2. `ci.yml`: thêm job `web` (npm ci → typecheck → vitest → build). Trước đây CI chỉ chạy Python nên
   lỗi frontend không bị chặn.
3. `scripts/acceptance_check.py`: bỏ hard-code quý mục tiêu (sẽ fail đúng vào 2027-Q1).
4. Port `web/vercel.json` để deep link và cache header `/data/*` hoạt động trên Vercel.

Bottleneck còn lại (chưa xử lý được trong repo):

- **GitHub cron bị trễ**: lịch `17 * * * *` nhưng thực tế 5,5–10 giờ/lần. Không có cách nào bắt GitHub
  chạy đúng giờ; giảm thiểu bằng Vercel Cron → `/api/health` → `workflow_dispatch` (DP-05) — chưa có
  function/secret trong phạm vi hiện tại.
- **Độ trễ end-to-end** = cron delay (5,5–10h) + crawl 3,5 phút + commit + Vercel build (vài phút).
  Không phải realtime tick-by-tick.
- **Tiingo**: nếu không có `TIINGO_API_KEY` thì adjusted close được ghi `unverified`, không xác thực.
  Lần chạy local này không có token ⇒ **chưa xác minh adjusted close**.
- **Acceptance local**: `scripts.acceptance_check` trả exit 2 vì thiếu `SEC_USER_AGENT`, nên các check
  live SEC/Yahoo chỉ chạy được trên CI (nơi secret đã cấu hình).
- **Vercel deploy**: `https://7-final-dafbe.vercel.app` (homepage của repo) trả
  `404 DEPLOYMENT_NOT_FOUND`; không có `vercel` CLI/token và không có `VERCEL_*` trong môi trường ⇒
  **chưa thể deploy**, và bản đang công bố trước đó cũng không còn phục vụ.

## 6. Xác minh end-to-end sau khi push (2026-11-29)

| Bước | Bằng chứng thật | Kết quả |
|---|---|---|
| Commit lên main | `9544f7b..1afa4ee`, sau đó `..a46434e` | OK |
| CI (gồm job `web` mới) | run 46237312909 trên `a46434e` | **success**: npm ci → typecheck → vitest → build |
| Lần đầu sau push | run 46236945904 (CI) và 46236945867 (crawl) | **failure**: `Run unit tests` — thiếu `scikit-learn` trong `requirements.txt` |
| Sửa gốc | thêm `scikit-learn==1.8.0` + test guard | CI xanh, crawl chạy tiếp |
| Bot crawl | run 46237312895, 07:17:29Z → 07:29:54Z | **success**, ≈12,4 phút (vẫn dưới ngưỡng 30 phút của NFR-03) |
| Bot commit dữ liệu | `ef37b64 chore(data): refresh snapshot v20261127.6` | `ml_models.json` + 18 CSV ML có trên `origin/main`; manifest `ml_forecasts=2`, `ml_anomaly_days=150`, có checksum `ml_models.json` |
| Backend/static API phục vụ version mới | `web/public/data/*` trên `main` | OK (Vercel không phục vụ được — xem dưới) |
| Vercel deployment | `https://7-final-dafbe.vercel.app` | **404 DEPLOYMENT_NOT_FOUND** |
| Browser sync hiển thị version mới | không kiểm chứng được vì không có deployment sống | **chưa xác minh** |

Bài học vận hành: ML code được port nhưng thiếu khai báo dependency đã làm **cả** CI và crawl fail
ngay lần push đầu; chỉ lộ ra ở runner sạch. Test `test_ml_runtime_dependencies_are_declared` giờ chặn
đúng lớp lỗi này. Tỉ lệ cron thực tế 5,5–10 giờ/lần vẫn là giới hạn của GitHub, không phải của code.

## 7. Hai lỗi artifact phát hiện khi đối chiếu bản bot tạo (v20261127.9)

1. `rebuild_ml --check` so cả `environment.python` (local 3.14.7 vs CI 3.14.10) nên báo "stale" sai
   trên mọi máy khác. Nay check bỏ qua trường runtime và so phần mô hình còn lại.
2. `checksums["ml_models.json"]` được băm từ chuỗi serialize khác với chuỗi thực sự ghi ra file, nên
   hash trong manifest **không khớp byte** của artifact. Nay `refresh_snapshot` serialize một lần bằng
   `json_safe`, ghi đúng chuỗi đó và băm chính nó; `--check` xác minh cả nội dung lẫn checksum của file.
