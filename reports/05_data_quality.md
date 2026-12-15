# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-14` · artifact `v20261214.1` sinh lúc `2026-12-15T05:49:52Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261215T054521Z_50f2b29e`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.064 |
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
| `ai_analysis.json` | `761f5c989eca50f606e9b421473683ea6010b7cb8ebdb077fe2e8c2eccca7724` |
| `decision.json` | `7b5bbd1fe0821c02421844bbce1f5976d21d78b0a5cba647bb0e20808033459a` |
| `financials.json` | `ebac46235db71c595e90c812db1828e1f7cbbf2a72cc3a1f70726288ed314d5e` |
| `investor.json` | `4dce51b4ce07d59e20110c84c2bb158efd68993ae1f30c298b3f7dee87e1af39` |
| `methodology.json` | `efb9b4c48a63f08d7b3cd6dcaa33674cf19cfbeb044e60835b3fbd7d358687a5` |
| `ml_models.json` | `fe652c61f836bcadfdcfaa4ad732414235d345b66f9dce82a7ea87d6e0d8878f` |
| `overview.json` | `ccfeba060ac45a5353481183b0b4ce654bbb606468aafe52c850ac49f23cfa5e` |
| `prices/GOOGL.json` | `d848d7517857d31c8a610b9944d892c9c872989b414d754bfa5c4e403120f038` |
| `prices/MSFT.json` | `4077ee707378b0f241729b8343d689d66b2246b54eda31ce92c4c30ff9973282` |
| `prices/QQQ.json` | `2cee13908c6cdc301400f988bddfec4d176e5738ebefd94b1ef584b92addba6d` |
| `prices/SPY.json` | `8f8f8ecc866af8d51a1b1d64a65dae8be88ef88003361da255456881ee43dc20` |
| `tests.json` | `f4c18ffbc96d04790ef37f20f94f71eab6ca7d4dd9dd9c89168807a65d4f24c2` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0109 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
