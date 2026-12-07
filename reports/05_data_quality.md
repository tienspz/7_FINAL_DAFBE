# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.15` sinh lúc `2026-12-07T03:35:36Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261207T033331Z_e93e7aa4`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `415791cee74e5efff5dc02038ed8b72b10506ac4bef42334d09dbaa72dd65c42` |
| `decision.json` | `4c0dbb3040b67db4cb11d3f5a181112b555fe2762f00c3d0e39c243e37cb7b16` |
| `financials.json` | `d725f30985bb97fdd6e43f8d6f619093faf911488f8804e72575b17a914eed98` |
| `investor.json` | `dafea53ae2a8f88127244bc964f9b6cdd532de13aee101d94a634cea797acf4e` |
| `methodology.json` | `afa142e88b2dfae435e46aec6083853062d8205aa6b4178f18ba8ef271972ab1` |
| `ml_models.json` | `32af2d419ca474380cb098994fa570381bc3e99560b78f3ed90f0f1509bda3dd` |
| `overview.json` | `28b42448e431811417de1892b4792bdf0e7145a0dc6091184634c4a1e9027a39` |
| `prices/GOOGL.json` | `db7a494a4ca81283328868f78d1a78d9792de3fed0ce1ad95c4ff5892d054ecb` |
| `prices/MSFT.json` | `8cf9779d8c071db4744351f323b4204feb6ad35a12f3e72dd6245af9ccaf7625` |
| `prices/QQQ.json` | `dbdd4911a507912ad04d29659b52a3780a5a22c2de771158d3ec4dc2793e8eb6` |
| `prices/SPY.json` | `14584ca7432adf0bc08d854430903e4ba4b773657a44cbd4150feaf8a9eb2f16` |
| `tests.json` | `582edb98eb1835508f06e6fd3a1bedfc95d93a6a19509e50719cdf34c2ec2c5d` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
