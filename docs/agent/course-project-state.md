# Course project state — AICOR

Snapshot: `v20261204.3` · data as of `2026-12-04` · commit run `run_20261205T062433Z_0cd3e787`

Ghi vào file này sau **mỗi** iteration: chỉ ghi việc đã verify được.

---

## Iteration log

### Iteration 0 — khởi tạo
- Task: tạo state file cho loop Builder/Reviewer (`docs/agent/course-project-prompt.md`).
- Đã làm: thêm `docs/agent/course-project-prompt.md` + `docs/agent/course-project-state.md`.
- Verify:
  - `python -c` đọc `data/verified/manifest.json` → `snapshot_version = v20261204.3`.
  - `python -c` đọc `web/public/data/ml_models.json` → schema `2.3`, 4 card ID đúng.
  - `python -m scripts.acceptance_check --contracts-only` → FAIL, 3 contract, cả 3 là lỗi môi trường local (xem dưới).
- Kết quả: chưa có thay đổi code/artifact; baseline verification đã ghi nhận.
- Tiếp theo: P0.1 (freeze + checksum) rồi P0.2 (audit số cũ).

---

## Backend facts đã verify

| Mục | Giá trị | Nguồn |
| --- | --- | --- |
| Snapshot | `v20261204.3` | `data/verified/manifest.json` |
| Schema ML | `2.3` | `web/public/data/ml_models.json` |
| Model card | `revenue_forecast`, `investment_growth`, `anomaly_detection`, `segment_clustering` | `model_cards[]` |
| Forecast publish | `growth_persistence` | `pipeline/ml/models.py`, `scripts/acceptance_check.py` |
| ML status | `experimental` | `ml_models.json` |

## Lỗi môi trường đã biết (không phải regression)

1. `adjusted_close_contract` — thiếu `TIINGO_API_KEY`; 4 dòng adjusted close là `unverified`.
2. `run_audit_trail` — thiếu `data/raw/runs/run_20261205T062433Z_0cd3e787` (gitignored, cần crawl local).
3. `sqlite_handoff` — `data/db/aicor.sqlite` build từ `v20261106.9`; cần chạy pipeline local để thay.

## Việc còn mở

- P0.1 … P0.6 (xem checklist trong `docs/agent/course-project-prompt.md`).

## Đã đóng

- Chart "Khoảng dự báo" trên `/ml` ở 390px: tên trục y đè legend, nhãn trục x bị cắt
  (`web/src/pages/ML/index.tsx`, `intervalChart` + `forecastChart`). Kiểm lại ở 390×844
  và 1200×900: tên trục y xoay 90° tách khỏi tick label và legend, nhãn quý
  "Q1 2025"…"Q4 2026" không bị cắt, `scrollWidth` 375 < 390.
- Rà các biểu đồ còn lại của `/ml` ở 390px: biểu đồ hệ số hồi quy bị cắt tên trục x
  `pp / 1 độ lệch chuẩn` ở mép phải — đã chuyển về giữa dưới trục. Biểu đồ bất thường
  theo tháng và 3 histogram placebo không có nhãn bị cắt hay đè legend, không sửa.
