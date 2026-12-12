# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.4` sinh lúc `2026-12-12T11:55:04Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261212T115309Z_8a6a67c8`; quý mới nhất `2026-Q3`.

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._

## 1. Số dòng theo bảng

| Bảng | Số dòng |
| --- | --- |
| `ai_events` | 18 |
| `facts` | 4.677 |
| `filings` | 48 |
| `financial_quarters` | 38 |
| `ml_anomaly_days` | 152 |
| `ml_event_study_events` | 18 |
| `ml_forecasts` | 2 |
| `prices` | 6.060 |
| `segments` | 461 |

## 2. Tóm tắt chất lượng

| Chỉ số | Giá trị |
| --- | --- |
| Công ty | MSFT, GOOGL |
| Quý kỳ vọng / công ty | 19 |
| Quý kỳ vọng tổng | 38 |
| Quý hiện có | 38 |
| Ô metric thiếu | 0 |
| Ô metric giá trị thấp | 34 |
| Quý bị loại | 16 |
| Tỷ lệ verified | 100,0% |

## 3. Kiểm tra liên kết nguồn

| Trạng thái link | Số link |
| --- | --- |
| `total` | 2.351 |
| `ok` | 2.351 |
| `broken` | 0 |
| `blocked` | 0 |
| `soft404` | 0 |
| `low` | 0 |
| `pending` | 0 |

## 4. Phiên bản nguồn

| Thành phần | Phiên bản |
| --- | --- |
| `yfinance` | `1.7.0` |
| `pandas` | `3.0.3` |
| `python` | `3.14.10` |

## 5. Checksum artifact

Hash dạng LF (bản đã commit); trên Windows working tree dùng CRLF nên `sha256sum` file sẽ khác — kiểm bằng `git show HEAD:<path> | sha256sum`.

| Tệp | sha256 |
| --- | --- |
| `ai_analysis.json` | `57fe4139ad4aa89998f24cd0eb574068448c697c4274d67813d1c6ef321da524` |
| `decision.json` | `738c0ea1130b3edeb0453e18f5ae28d9be6ff3c47ccbf05d0bead773c808a566` |
| `financials.json` | `724e734c254e287837e1d2205452096a7c0b9b81f4b9d63f2d10c9530834f661` |
| `investor.json` | `497ab0529ca5db261582c748c21c2e2d862047c803462c159524391b0c5ec64a` |
| `methodology.json` | `09fc072ef3cdc0c294bdaa96a365a26d2546415a8c158d6c25201a853554fd67` |
| `ml_models.json` | `460d1cb84a50a92f65a3fe2843aad5cb067ee3762b3f525710c4b203c086c40d` |
| `overview.json` | `58115400bcb3d746b9db8af2e64b037e3b963ffd2dbd0591052b1c0640792c06` |
| `prices/GOOGL.json` | `ed3421531542f7a47ef063bc1bd8d069020340c47edc2b5a3506c350ddab173f` |
| `prices/MSFT.json` | `6f6251c8d40e12c58c8a81c43d4d0030c9f27384754f649f360ed7eaf772bcc5` |
| `prices/QQQ.json` | `bfb7ad3293aa1a1e74462f15a22fbf2caa73f76f986248ce08e6c9dfe9432c3f` |
| `prices/SPY.json` | `bf679646a312cb93416eb95eacb1bc4e25e454567b68cc14e6a9b26a3ca9d437` |
| `tests.json` | `1243cf702b0d2e248404b8aedd568626d25be06dccb85e9fa92deb9b7061d334` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0455 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
