# Course project state — AICOR

Nhãn khoá dữ liệu của đồ án: **`course-v20261204.7`** · tag đề xuất: **`course-v20261204.7`** (chưa tạo; cần người dùng xác nhận trước khi `git tag`/push tag).
Artifact hiện tại: **`v20261204.12`** · data as of `2026-12-04` · run `run_20261206T071532Z_56b2f335` · sinh lúc `2026-12-06T07:18:39Z`.
Lịch sử artifact: `v20261204.6` → `.7` → `.8` → `.9` → `.10` → `.11` → `.12`; số liệu ML không đổi qua các lần bot refresh (chỉ lệch chữ số cuối của CI bootstrap).

Ghi vào file này sau **mỗi** iteration, chỉ ghi việc đã verify được.

---

## Iteration log

### Iteration 1 — P0.1 Freeze snapshot ✅
- **Task**: chốt artifact ở `v20261204.6`, ghi checksum, đề xuất tag. _(Bị thay bởi `v20261204.7` — xem Iteration 3; các số liệu bên dưới không đổi.)_
- **Đã làm**: đọc `data/verified/manifest.json` và `web/public/data/ml_models.json`; `sha256sum` cả hai (bảng dưới); đối chiếu checksum nội bộ của manifest; không chạy crawl.
- **Verify**:
  - `sha256sum` (dạng LF đã commit) → `manifest.json` `4ddad037…`, `ml_models.json` `74843d50…`; `web/public/data/manifest.json` trùng khít `data/verified/manifest.json`.
  - Manifest ghi đúng `checksums["ml_models.json"] = sha256:74843d501452…` ⇒ checksum nội bộ khớp file.
  - Cả ba artifact đều `snapshot_version = v20261204.6`, `data_as_of = 2026-12-04`, `generated_at = 2026-12-06T05:19:55Z`.
- **Kết quả**: snapshot đã freeze; số liệu dùng cho báo cáo lấy đúng bộ file này.
- **Tiếp theo**: P0.2.

### Iteration 2 — P0.2 Rà số liệu cũ trong README và docs ✅
- **Task**: tìm số cũ còn sót, cập nhật hoặc gắn nhãn *historical*.
- **Verify**: `grep -rn "v2026\|42/42\|295\|79 test\|6 trang" --include=*.md`; đối chiếu từng con số với artifact hiện tại.
- **Kết quả**: chi tiết ở mục "P0.2 — phát hiện và xử lý" bên dưới.
- **Tiếp theo**: P0.3 (bộ báo cáo tái lập từ artifact).

### Iteration 3 — Re-freeze trên `v20261204.7` ✅
- **Bối cảnh**: trong lúc chờ push, bot `data-crawl` đẩy commit `556d23b` (snapshot `v20261204.7`, run `run_20261206T052914Z_a3056b2b`, `generated_at = 2026-12-06T05:31:36Z`).
- **Đã làm**: fetch + rebase commit tài liệu lên `origin/main`; tính lại `sha256sum`; đối chiếu toàn bộ số liệu ML giữa `.6` và `.7`; đổi nhãn snapshot hiện tại trong 5 file docs sang `.7`.
- **Verify**:
  - `data_as_of` vẫn `2026-12-04`; event study CAR `[-1,+1]` mean 0,015274, CI [-0,004508; 0,034704], next-session −0,004584, QQQ 0,009862; `usable_event_count` 18; anomaly 6/18, `p = 0,011`, lift 2,9471; cluster k=3, silhouette 0,5639, 81 quan sát; forecast publish `growth_persistence` (GOOGL 141.889,617 / MSFT 96.555,961) — **không đổi một số nào**.
  - `trading_days = 1505` cho cả hai mã ⇒ mục §2.3 (`1.505 phiên`) vẫn đúng.
  - `python -m scripts.rebuild_ml --check` → `ML artifact is current: v20261204.7`.
- **Kết quả**: chỉ có snapshot label, run id và checksum thay đổi; nội dung phân tích giữ nguyên.
- **Tiếp theo**: push commit tài liệu, xác nhận CI.

### Iteration 4 — P0.3 bộ báo cáo tái lập + đổi nhãn khoá ✅
- **Task**: chuyển cách ghi trong README/docs sang nhãn khoá cố định `course-v20261204.7` (artifact version chỉ còn trong state file); tạo `reports/` sinh từ artifact.
- **Đã làm**: thêm `scripts/build_reports.py` (`python -m scripts.build_reports`, có `--check`); sinh 16 tệp trong `reports/` (5 báo cáo `.md` + 10 bảng `.csv` + `README.md` index); sửa `README.md`, `docs/ml/README.md`, `docs/upgrade/GATE_REPORT.md`, `docs/agent/course-project-prompt.md` sang nhãn khoá.
- **Verify**:
  - `python -m scripts.build_reports --check` → `Reports are current: 16 files`.
  - Script chặn lệch artifact: manifest verified vs web phải cùng `snapshot_version`, và `ml_models.json` phải thuộc đúng snapshot đó.
  - Đối chiếu tay vài số trong `reports/02_event_study.md` với artifact: CAR `-1,+1` +1,53%, CI [-0,45%; +3,47%], p 0,0040, Holm 0,012; next-session −0,46%, p 0,7962; QQQ +0,99%, p 0,0190 — khớp.
- **Kết quả**: báo cáo report-ready không còn số chép tay; tài liệu không còn phụ thuộc version artifact đang trôi.
- **Tiếp theo**: P0.4 khung `docs/course/REPORT.md`.

### Iteration 5 — P0.4 báo cáo học thuật + chốt CI cho reports ✅
- **Task**: thêm `docs/course/REPORT.md` 8 mục (số đọc từ artifact), và cho CI chặn `reports/` bị lệch khi bot refresh snapshot.
- **Đã làm**: `scripts/build_reports.py` sinh thêm `docs/course/REPORT.md` trong cùng lần chạy với `reports/`; `--check` giờ so cả 16 tệp `reports/` lẫn `docs/course/REPORT.md`; job `python` của `.github/workflows/ci.yml` thêm bước `python -m scripts.build_reports --check` sau bước compile; thông báo của `--check` đổi sang ASCII để console Windows (cp1252) không crash.
- **Verify**:
  - `python -m compileall -q scripts` → OK.
  - `python -m scripts.build_reports` → `Wrote 16 report files ... and docs/course/REPORT.md`.
  - `python -m scripts.build_reports --check` → `Reports are current: 16 report files + docs/course/REPORT.md`, exit 0.
  - `REPORT.md` có đủ 8 mục + bảng GQM + bảng model card; không có placeholder (`TODO`/`TBD`/`{{`).
  - Số trong báo cáo khớp artifact `.8`: CAR +1,53% (CI [-0,45; +3,47], p 0,0040, Holm 0,012), next-session −0,46% p 0,7962, QQQ +0,99% p 0,0190, 13/18; anomaly 6/18 lift 2,9471 p 0,0110, baseline 6/18, McNemar 1,0; cluster k=3 silhouette 0,5639 ARI 0,845 p05 0,4277 trên 81 quan sát; forecast MAE log 0,0209 vs baseline 0,0161; growth MAE 2,36 pp vs 1,71; dự báo GOOGL 141.889,6 [139.098,7; 144.736,5], MSFT 96.556,0 [94.656,8; 98.493,3].
- **Kết quả**: tài liệu học thuật và bộ báo cáo không thể lệch artifact mà không làm đỏ CI.
- **Biến cố**: bot đẩy `v20261204.9` (rồi `.10`) khi commit đang được rebase; `--check` báo stale đúng như thiết kế, nên đã sinh lại `reports/` + `REPORT.md` cho artifact mới nhất. Số ML không đổi (CAR +1,53%, 6/18, k=3, MAE log 0,0209), chỉ metadata/checksum thay đổi.
- **Tiếp theo**: P0.5 demo hardening, P0.6 final verification.

### Iteration 6 — P0.5 demo hardening ✅ (Vercel vẫn BLOCKED)
- **Task**: build production, kiểm `/`, `/ml`, `/methodology` trả 200 trên bản build; ghi blocker Vercel và phương án local.
- **Đã làm**: `cd web && npm run build` (tsc + vite build, `dist/`, 13,87 s); phục vụ chính `dist/` bằng `npx vite preview --port 4173 --strictPort --host 127.0.0.1` (log `logs/preview-p05.log`), rồi curl từng route.
- **Verify**:
  - `/` → 200, `/ml` → 200, `/methodology` → 200 (SPA fallback của `vite preview`; route khai báo ở `web/src/App.tsx`).
  - Bundle có chunk riêng cho `ML` (31,84 kB) và `Methodology` (12,14 kB) — không phải trang rỗng.
- **Kết quả**: bản build production phục vụ được cả ba route. **Blocker Vercel**: run `47613209015` (sha `7bc2491`) fail ở bước `Verify Vercel credentials are configured`, job `deploy` bị skip → repo thiếu secret `VERCEL_TOKEN`, `VERCEL_PROJECT_ID` (và tùy chọn `VERCEL_ORG_ID`); domain cũ vẫn trả `404 DEPLOYMENT_NOT_FOUND`. Chi tiết cách mở khoá ở `web/GAPS.md` §5.
- **Phương án local/static khi bảo vệ**: `cd web && npm run build && npm run preview -- --host 127.0.0.1` (mặc định `http://127.0.0.1:4173`), hoặc `python -m http.server 4173 --directory web/dist`; cả hai phục vụ đúng `dist/` đã kiểm ở trên. Vì domain công khai chưa deploy được, README/không nên hứa URL Vercel — dùng local + video quay màn hình làm phương án dự phòng.
- **Tiếp theo**: P0.6 final verification.

### Iteration 7 — P0.6 final verification ✅ (1 lệnh FAIL do môi trường)
- **Task**: chạy đủ bộ lệnh mục 6 của `docs/agent/course-project-prompt.md`, ghi pass/fail và phân loại lỗi.
- **Kết quả từng lệnh** (máy này, 2026-12-06):

| Lệnh | Kết quả | Phân loại |
| --- | --- | --- |
| `python -m pytest -q` | **PASS** — 295 passed, 2 skipped (114,99 s) | — |
| `python -m scripts.rebuild_ml --check` | **PASS** — `ML artifact is current: v20261204.11` | — |
| `python -m scripts.build_reports --check` | **PASS** — 16 tệp + `docs/course/REPORT.md` | — |
| `python -m scripts.acceptance_check --contracts-only` | **FAIL** — 40/43 pass, 3 fail, `failed_regression=0` | môi trường local |
| `cd web && npm run typecheck` | **PASS** | — |
| `cd web && npm test` | **PASS** — 31 test / 7 file | — |
| `cd web && npm run build` | **PASS** — `dist/` | — |
| `cd web && CI=1 npx playwright test` | **PASS** — 67 passed, 1 skipped (1,2 m) | — |
| `git diff --check` | **PASS** | — |

- **Ba FAIL của acceptance_check** (đều `failed_environment_dependency`, không phải regression):
  1. `adjusted_close_contract` — thiếu `TIINGO_API_KEY` nên 4 dòng adjusted close ở trạng thái *unverified*.
  2. `run_audit_trail` — không có `data/raw/runs/run_20261206T065404Z_c16cf90f` (thư mục gitignored, chỉ có khi crawl local).
  3. `sqlite_handoff` — `data/db/aicor.sqlite` build từ `v20261106.9` (prices 5.964) trong khi manifest v20261204.x có 6.040; `data/db` gitignored.
- **Kết luận**: mọi thứ kiểm được trên máy này đều xanh; phần đỏ là do thiếu input local (API key, archive crawl, sqlite), không do thay đổi mã. CI trên GitHub là nguồn xác nhận độc lập cho pytest + build + e2e.

### Iteration 8 — bot `data-crawl` tự sinh lại báo cáo trong cùng commit ✅
- **Task**: bỏ chuỗi commit đỏ sau mỗi lần bot refresh snapshot — bot phải sinh lại `reports/` + `docs/course/REPORT.md` rồi commit kèm, push và CI xanh.
- **Đã làm**: `scripts/ci_sync_data.py` thêm `regenerate_reports()` chạy `python -m scripts.build_reports` trước khi stage; `commit()` dừng với exit 1 nếu bước sinh báo cáo lỗi (không publish tài liệu cũ); `COMMIT_PATHS` thêm `reports` và `docs/course/REPORT.md`; `data-crawl.yml` thêm `reports/**` + `docs/course/REPORT.md` vào `paths-ignore` của trigger `push`; 3 test mới trong `tests/test_ci_sync_data.py`; `README.md` ghi lại hành vi mới.
- **Verify**:
  - `python -m pytest -q tests/test_ci_sync_data.py` → 8 passed (3 test mới: sinh báo cáo trước khi stage, `reports`/`REPORT.md` nằm trong `COMMIT_PATHS`, sinh báo cáo lỗi thì không commit).
  - `python -c "from scripts import ci_sync_data; ci_sync_data.regenerate_reports()"` → chạy subprocess thật, `Wrote 16 report files ... and docs/course/REPORT.md`, trả `True`.
  - `python -m compileall -q scripts` → OK; `python -c "import yaml..."` parse `data-crawl.yml` OK, `paths-ignore` của trigger `push` có thêm `reports/**` và `docs/course/REPORT.md`.
  - `python -m scripts.build_reports --check` → current; `git diff --check` → sạch.
- **Biến cố (đúng kịch bản cần sửa)**: trong lúc commit, bot đẩy `.12` (`a3b291e`); sau `git pull --rebase --autostash`, `build_reports --check` báo 11 tệp stale, chạy `python -m scripts.build_reports` là xanh lại. Chênh lệch chỉ ở chữ số cuối của CI bootstrap (`-0,004508` → `-0,004507`, `0,034903` → `0,034902`) và checksum/metadata; `rebuild_ml --check` → `ML artifact is current: v20261204.12`.
- **Kết quả**: artifact mới và báo cáo mô tả nó nằm trong một commit, nên job `python` (bước `build_reports --check`) không còn đỏ vì bot refresh.

### Iteration 0 — khởi tạo (2026-12-06)
- Tạo `docs/agent/course-project-prompt.md` + state file này. Baseline verification ghi ở các mục dưới.

---

## Artifact hiện tại — checksums (sha256)

Checksum ghi theo **dạng đã commit (LF)** — cách chuẩn để kiểm trên Windows (CRLF trong working tree làm `sha256sum` file lệch):

| File | sha256 (LF, `git show HEAD:<path> \| sha256sum`) |
| --- | --- |
| `data/verified/manifest.json` | `1b81176409e132f00be63d5f9522f4fe14b05efc91c0f4321041ba527b1a77dc` |
| `web/public/data/manifest.json` | `1b81176409e132f00be63d5f9522f4fe14b05efc91c0f4321041ba527b1a77dc` (giống hệt bản verified) |
| `web/public/data/ml_models.json` | `e2336be61cfbe284af6c8c383db163af1457e392b5c0ca9f14f3953f57fdb3d7` (trùng `checksums["ml_models.json"]` trong manifest) |

Đối chiếu nội bộ: cả 12 entry trong `manifest.checksums` khớp khi hash theo LF (đã kiểm hết, không chỉ `ml_models.json`).

Checksum các lần trước (giá trị ghi nhận lúc đó; các bản này đã bị commit bot ghi đè nên không tái lập được):

| Artifact | manifest | ml_models |
| --- | --- | --- |
| `v20261204.6` | `5d2620d5df42768ae40266876fda790efb68f3d0e40b7af77b67e382c3410710` | `0faf1f9a2353187bd4afab35e15765483ddea56e5dffdec727e53b1615eadf42` |
| `v20261204.7` | `4ddad0370381d814e95880ec640de41a1610917e69b40623dd6d3b9e89298584` | `74843d50145276b59947f3536de4c99ab5049353ac31d5148eea4d9857c85342` |
| `v20261204.8` | `a9c167212648cc10fd25bf9507f745c40e42594daed4f03e7da60c4b2f34309b` | `6e048d7e6503a58f6ca905a1d26a79591c06b5be6dff0035ecf7b53b87b8d8f4` |
| `v20261204.9` | `8a08e15a4598ed19f5fc6993b9e010e0812146b88ffc10c28b0fe712fb919c3a` | `92eaa4a3796abb61d976c7d7f67d1fbd896eb31db2a99476d682d6f7d778e594` |
| `v20261204.10` | `2abef97a23f8dba64c0852d6e742f254a2388591105f3b3f72e6dff5543ef53f` | `3dc472fea47b2a4c7870d717ad40c4f8c454a40c57c7986dd1b44492692ed308` |
| `v20261204.11` | `bd33869ba292717c140b7faea0b527e845bfed913f230427026ffb6b743f2272` | `c2995996cccaf9eabd77825763954e94277c46f2fd91d974f3151b4b61446bd9` |

Kiểm lại bất cứ lúc nào: `git show HEAD:data/verified/manifest.json | sha256sum`,
`git show HEAD:web/public/data/ml_models.json | sha256sum`,
hoặc `python -m scripts.rebuild_ml --check` (kỳ vọng: `ML artifact is current: v20261204.11`).

---

## Facts đã verify trên `v20261204.8`

| Mục | Giá trị | Nguồn |
| --- | --- | --- |
| Artifact / data as of | `v20261204.8` / `2026-12-04` | `data/verified/manifest.json` |
| Generated at | `2026-12-06T05:54:55Z` | manifest |
| Schema ML | `2.3` | `web/public/data/ml_models.json` |
| Model card | `revenue_forecast`, `investment_growth`, `anomaly_detection`, `segment_clustering` | `model_cards[]` |
| Forecast publish | `growth_persistence` (MAE log 0,016073; MAPE 1,59%) | artifact |
| ML status | `experimental` | artifact |
| Row counts | facts 4.677 · filings 48 · prices 6.040 · segments 461 · quarters 38 · AI events 18 · ML forecasts 2 · anomaly days 152 · event-study events 18 | manifest |
| Quality | `missing_metric_cells=0`, `low_metric_cells=34`, `excluded_quarters=16`, `verified_ratio=1.0` | manifest |
| Test suite (local) | **295 passed, 2 skipped** (144,64 s) | `python -m pytest -q` |

---

## P0.2 — phát hiện và xử lý

| File | Số cũ | Xử lý |
| --- | --- | --- |
| `README.md` (mục Nghiệm thu) | `v20261106.5`, `42/42`, `79 kết quả BT`, prices 5.964 | Thêm dòng snapshot hiện tại (`v20261204.7`, run `run_20261206T052914Z_a3056b2b`) và gắn nhãn **bản ghi acceptance lịch sử** cho khối số cũ (gắn với `docs/evidence/acceptance_2026-11-06.json`); không xoá số, không dán nhãn mới cho bằng chứng cũ |
| `docs/ml/README.md` §2.1 | `v20261106.9` | → `v20261204.7` (số MAE/MAPE/coverage/dự báo trong bảng khớp artifact hiện tại) |
| `docs/ml/README.md` §2.3 | `1.486 phiên` | → `1.505 phiên` (`anomalies.companies[*].trading_days = 1505`) |
| `docs/ml/README.md` §2.5, §3 | `v20261204.3` | → `v20261204.7` (CAR +1,53%, p 0,004, CI [-0,45; +3,47], next-session −0,46% p 0,796, QQQ +0,99% p 0,019, 13/18 đều không đổi) |
| `docs/upgrade/GATE_REPORT.md` | khối cập nhật ghi `v20261204.3` | Thêm dòng trạng thái 2026-12-06: snapshot `v20261204.7`, số event study không đổi; `295 passed, 2 skipped` vẫn đúng nên giữ |
| `docs/agent/*` | `v20261204.3`, run cũ | → `v20261204.7`, `run_20261206T052914Z_a3056b2b` |
| `docs/plans/**` | `v20261105.x` … `v20261127.x`, `42/42`, `79 tests` | **Giữ nguyên**: đây là bản ghi kế hoạch có ngày, mỗi câu gắn với run/snapshot cụ thể; sửa số sẽ làm sai bằng chứng lịch sử |
| `docs/evidence/**` | — | Không đụng (ràng buộc bất khả xâm phạm) |

Chưa xử lý (ngoài phạm vi README + docs): `web/GAPS.md` mục 4–6, `web/PROGRESS.md`,
`docs/FRONTEND_BRIEF.md` §8 "6 trang" — các câu này mô tả đúng phạm vi 6 trang của sản phẩm,
không phải số liệu artifact, nên không sửa.

---

## Lỗi môi trường đã biết (không phải regression)

1. `adjusted_close_contract` — thiếu `TIINGO_API_KEY`; 4 dòng adjusted close là `unverified`.
2. `run_audit_trail` — thiếu `data/raw/runs/<run_id>` (gitignored, cần crawl local).
3. `sqlite_handoff` — `data/db/aicor.sqlite` build từ snapshot cũ; cần chạy pipeline local để thay.

---

## Việc còn mở

- ~~P0.3 bộ báo cáo tái lập~~ — xong: `scripts/build_reports.py` + `reports/` (16 tệp, có `--check`).
- ~~P0.4 khung báo cáo học thuật `docs/course/REPORT.md`~~ — xong: 8 mục, sinh tự động, có trong `--check` và CI.
- ~~P0.5 demo hardening~~ — xong: `/`, `/ml`, `/methodology` trả 200 trên `dist/`; **Vercel vẫn blocked** vì thiếu `VERCEL_TOKEN`/`VERCEL_PROJECT_ID` (phương án local: `npm run preview` trên `web/dist`).
- ~~P0.6 final verification~~ — xong: 8/9 lệnh PASS; `acceptance_check --contracts-only` FAIL 3/43 do môi trường local, `failed_regression=0`.
- Tag `course-v20261204.7`: đã đề xuất, **chưa tạo**.
- Còn mở thật sự: cấu hình secret Vercel (cần người dùng) để domain công khai hoạt động; `acceptance_check` chỉ xanh khi chạy trên máy có `TIINGO_API_KEY` + crawl local + sqlite mới.
- Đã đóng: chart "Khoảng dự báo" + chart hệ số hồi quy trên `/ml` ở 390px (commit `af5132a`, `7bc2491`).
