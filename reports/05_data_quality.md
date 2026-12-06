# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.10` sinh lúc `2026-12-06T06:56:00Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T065404Z_c16cf90f`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.040 |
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
| `ai_analysis.json` | `df26627042ee815911b3d139149db75bb70a33f6a9b975cd742884ce232e06ef` |
| `decision.json` | `e8334162406c73042c4a5db7387e126889aefb43e7971c9380f3c9af7e7373df` |
| `financials.json` | `d831a02deb127bd4232a5c469c0d5d3800481bc88fd2ed1b7205378a92c1d06d` |
| `investor.json` | `9d469f492d58c0dd77c75a5daa66f1cf278c74e954ce8c9a6589cd9af0ca4d22` |
| `methodology.json` | `263e2b8353eb6942e5cf02d9af49eb0baa0e2f38c4e167c96aa153e8523c5be5` |
| `ml_models.json` | `3dc472fea47b2a4c7870d717ad40c4f8c454a40c57c7986dd1b44492692ed308` |
| `overview.json` | `89d65795ff335f9d9f1a569e1b7ab3440fc2c5262a7e60e0b78f3cf90c17bb99` |
| `prices/GOOGL.json` | `58b078ed2fd223ce284f42f7c13008b7ea6ad77f66cd8d70baf163dd87658ea5` |
| `prices/MSFT.json` | `31ec5e2387459d5a26059f543288ee2bba5ccf1e821f68bb4fd1666de7699b36` |
| `prices/QQQ.json` | `a4ce4d68d942653be1545370d2dc13d6a8c252df5557714cbfe5871f3af2f223` |
| `prices/SPY.json` | `843fbfc6cb5ad0308ed65c3e84b2061207f83ede09ff639d54b348936788c2cc` |
| `tests.json` | `ad7d86e4702c0c17a729fbc392ccb1704d298df2625fd9814a374037768eccf1` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
