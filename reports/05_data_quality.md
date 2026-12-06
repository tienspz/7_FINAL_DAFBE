# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.8` sinh lúc `2026-12-06T05:54:55Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T055247Z_b35de1a9`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `8517bb755fe37f3fb1db41e45b9ac87049422a19e4afd29f9e0a1c9fb289e58f` |
| `decision.json` | `c39f93e4190343b9da78af5e6baabe95c3cdc8fffac6934b97109a58c5b12811` |
| `financials.json` | `0c309f68768c9004c9acd5b0129a88796a1a3d5841772a888c4ef8af3b128496` |
| `investor.json` | `67ff9461325b0fed3dc3d7d93ad9cfde332e89271e75fe0c27a954843cd058ad` |
| `methodology.json` | `f8997462163961d65a156123c9894f7703638ee1dc3447ca8d6dbf4899d8e1c9` |
| `ml_models.json` | `6e048d7e6503a58f6ca905a1d26a79591c06b5be6dff0035ecf7b53b87b8d8f4` |
| `overview.json` | `a797f1da0dc8f068882973fb3946f7292ec201ede4bf2c5fb08327e75d9533de` |
| `prices/GOOGL.json` | `9f0f9b49e7d70eb02f99a4df4ccb190eba69869a8c0826e21dfb7dbdf254c92a` |
| `prices/MSFT.json` | `9d57dc3d099d009630fe853635e81db1e5d39078ab4740ab1cab7f6467fddaba` |
| `prices/QQQ.json` | `dfd6f01da16074e48e4bef863bacd25f5a51f701cde76eeb91b4c46302443dd5` |
| `prices/SPY.json` | `c061920152ee8759b9b55b5c40a364311fb059cc4b41c04dba8a8e7a20d0eef2` |
| `tests.json` | `52a954154b9150c7cebb611249957cf99f7a38a67634497701ce42a95ddf3062` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
