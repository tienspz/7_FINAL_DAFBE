# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.12` sinh lúc `2026-12-06T07:18:39Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T071532Z_56b2f335`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `fb099ddff226bbf3072f3e3fdc3862e03b36cde9786a866318e15d91165cae84` |
| `decision.json` | `799d431f0e88573e85c55c29cb3cbdc1cd24a4a8d20a3c80bbb22eb0db48efa5` |
| `financials.json` | `4c77ae1ff094fbf5c13b17db12147760dee6b6fbccc833dccb19aff2d15b6539` |
| `investor.json` | `47a515194d39e0a68daedc4053bbc06bfb0ad5e21dcbf515693cbdd4152a3533` |
| `methodology.json` | `dd4099e31e110d564566e659d2f06dc69d3caa0d1c8caed1b39ee503203b5d39` |
| `ml_models.json` | `e2336be61cfbe284af6c8c383db163af1457e392b5c0ca9f14f3953f57fdb3d7` |
| `overview.json` | `fd7827757fbcb9944a9fa0edf695e40e8724ea89bd32e4d6950278fe18b655d5` |
| `prices/GOOGL.json` | `d1bceee9d04ecfdb1898431e1489eeb69f609f571056019b803117e6db51556e` |
| `prices/MSFT.json` | `10730916c2a8ef3dfb08f7549a2624d9593c4a424b15ab2ace8b7f509bd14c4c` |
| `prices/QQQ.json` | `19152715c4814cd3d4d03ffda669ad05b0604b6e9e16c9f1351233bb8a5c256c` |
| `prices/SPY.json` | `14d4e8f44e41dd39eeae1c3c2607c2029dd733868b7444c7a7ce141d8d146df6` |
| `tests.json` | `0f60372762ff9cf839fb41d40bf9d132455b2005a117615e56d26ba1df556a03` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
