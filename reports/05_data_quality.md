# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-09` · artifact `v20261209.1` sinh lúc `2026-12-10T04:12:44Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261210T041040Z_e66cf5d1`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.052 |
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
| `ai_analysis.json` | `49b70682ab5037a06a2aad5851bdc71189846f99f088389bc7b3463c777b2cf3` |
| `decision.json` | `9ce2a2b61ef2c79cb45b63746fefac5a1c24e8ae7e5bd050d84055865563be3a` |
| `financials.json` | `bffaa28a4ccfaa13329bb82f0a6b8a5d5232ad5d6fd0eaf8293b4fcfbc090de6` |
| `investor.json` | `69b4f9b28a19bdca442bc2f456bb91eb48cc3f281103abcc9add89602c373f17` |
| `methodology.json` | `0f20d2641d8fc7163cbdac99d66c69adddc276e5d61cfaf931bcc641c4da1a0c` |
| `ml_models.json` | `7c7beb29c6b8eaf94842a4548f8643f2fb048e6038d37e7d238acfd1943366b6` |
| `overview.json` | `96fa099734056584f90267972b7e92063a2f104e026aee4ca78676936f6aa603` |
| `prices/GOOGL.json` | `5f5195ebb991c0b8218f842015ed1ddd5c86253088f914760e416ede6b5454cf` |
| `prices/MSFT.json` | `6c985a565d471f03326e1ad26e06bb0b6db66fa4e0b5cb7ee3a325f688cc97e8` |
| `prices/QQQ.json` | `85993f050bc4bfe3dc083afa129e306c4b87e5cc40a21043ccdb44329af16ad9` |
| `prices/SPY.json` | `873283664bcffa9edcb3431488fb3cedea6d830eed2b1d6be91ad7c66c44188e` |
| `tests.json` | `225b69bc7fbb4d59c0347a526244fce8a38a458f9ce81ed43344a529e097344c` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0430 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
