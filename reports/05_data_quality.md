# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.14` sinh lúc `2026-12-06T21:19:34Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T211732Z_95abfd42`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `abcd743be80f841f2721b95e589ce0a85827d7e03318ea43a666f1d5ea6d5691` |
| `decision.json` | `c109a579259b098ef68deff8598a835e8367a9819fbdeb310ec6ee2da3cb09d7` |
| `financials.json` | `e3af76f7288a3604c99fefcb449e3037e61256745ab2d037609f443499247c49` |
| `investor.json` | `dece3263fe5c4c26566d8303d2368264550514d7e2a0d001a3fc3fcaa106dbfe` |
| `methodology.json` | `8b7fbb81ee79d417e2340203feffd6d1fbd8196bc340f7d46672335140fc486d` |
| `ml_models.json` | `57294c7731f2d8dc0b4c12311a1854fa4b7098cf7c4954a0215ab47152794b55` |
| `overview.json` | `b870777b2ff30c37ee9549f3df4e18bb61c5afe32e415d59e9165ef814d17528` |
| `prices/GOOGL.json` | `67e973223c60ad7e6a71ee32c2659935fc26897af4a24db64c0eb7c4d9ab5257` |
| `prices/MSFT.json` | `c0fa6289e6c92c959460f90329cdd7f37d86dfca722cf9375bae8e84a22193b1` |
| `prices/QQQ.json` | `eb8cc9e96d71f725919b7dd985899fb6b3d6fc7e56ef5a7aefcf7831210f0af2` |
| `prices/SPY.json` | `6f0d41d14cadaa77544627d23a9e450f3d728f9ffad549c44c7d000d633985aa` |
| `tests.json` | `6e0c99888090ff5972435346fb764eed7babc4afd1daa7440b5884a293a8fd8b` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
