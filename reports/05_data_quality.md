# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.13` sinh lúc `2026-12-06T07:48:14Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T073713Z_9553aa0f`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `f37496e16c8b411cffe4086820ff0e1fc5fe6c655ca1116cebc54917335ceed9` |
| `decision.json` | `0678b219e26d321e9b601e5aab7e520cbf9e9764197c2288384de4a8f450305c` |
| `financials.json` | `dfde5ad46c8167fbbe6f11b3b827c85e49a5cc41bd03f9fc2caf40aee9871e37` |
| `investor.json` | `66e427ff141b639824d228ca387a4acb55b2954c4019b5424b7e7f84149abfca` |
| `methodology.json` | `0b4ab17412930ebe7b6df2fdecb3e63f7ebc16d9630da5b67a85d0967ca042cc` |
| `ml_models.json` | `da5fb0f33882d2bd0fb528946b3d92509525d224ae8c019d3acffed4e73ae3e5` |
| `overview.json` | `d6e18b0521a14cd77c302363481cc3526b8e57d10ec9f6ad333d09ac3054b477` |
| `prices/GOOGL.json` | `a4beeb02508a6ea7ab12dabece3194511a42ced4807b7c0deea3c435615cbb6b` |
| `prices/MSFT.json` | `b1d5f8ca09fa682eacf06a84fe5696edbf776a0086d123e286fa208cc2be7f0f` |
| `prices/QQQ.json` | `6fba6981eb860f8a4e581f334633836234c9622bbb181ff13dfbd8048196609b` |
| `prices/SPY.json` | `70d3423eda28ecf9c40db9c0138b47c4f96e2494226d739dda3eb687d503554b` |
| `tests.json` | `ae9bd59cb7410b546bf197941843ded3f8bac42adb2c651f717f75151aa4fefa` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
