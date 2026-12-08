# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-07` · artifact `v20261207.2` sinh lúc `2026-12-08T07:47:57Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261208T074548Z_17c7fcfe`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.044 |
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
| `ai_analysis.json` | `a8801717aaa8110ae99a5f3239b00b072e221db02a01de7d89db5322f57e27db` |
| `decision.json` | `8d0f6c3ead72cf7cf85e327a87b2d8f4657b1cd858bfb810566a1dc08a5d0414` |
| `financials.json` | `88f0daec26073697b64b95d7e8d46999c31e1ed427d0ac10ab15db0bc01619f2` |
| `investor.json` | `89aca2a3bbc43570e6d02a80df9f2d5d52d0b4a5ce1fb8149064c36829b84be1` |
| `methodology.json` | `7052a3fc73e2972fc8ebab4343d37e2fcaed9ac0aead27b1c34532aa20125855` |
| `ml_models.json` | `544cb33131bf959599b349f5acf481a052cb2602f26ba1fbed8f4e385aae52e9` |
| `overview.json` | `175eeeda6023cfe57e9e9e9f2037794774444623370a5449c4dd763cf81ab783` |
| `prices/GOOGL.json` | `1db4f565bade6f61e5e4fd95de07c285000d8fab5bee89f216d40d944c2b5b5c` |
| `prices/MSFT.json` | `79fed60289e0016e25e204915b770ac22eb72f6e1d604c0198f6d97e036509a9` |
| `prices/QQQ.json` | `98ec79de75cf136f3ccd3439b7fb7ae2548ba1475ec5319b13b4de4e3f1ca9a3` |
| `prices/SPY.json` | `1418db1415f8399579b45c7754307fb0e7f9a545e97ea0faf3bfdbce815fad3a` |
| `tests.json` | `d14111953a7361ed67379c23fb21149d59c900cae386087c5c8aae4afc2ad700` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0018 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
