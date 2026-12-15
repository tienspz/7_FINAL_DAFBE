# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-15` · artifact `v20261215.1` sinh lúc `2026-12-15T16:06:20Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261215T160348Z_10cdc625`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.068 |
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
| `ai_analysis.json` | `2f3a1d9ab6d2f78f2d58b394e9b04a140e309c06266f7964c4653d30ed3d0797` |
| `decision.json` | `ac2805e9f9e661134cb836c7a9ebcba9fa518d18bf26be4befe212a9f032daea` |
| `financials.json` | `89b9dff0c1fdad5f3270ef7b49c3638eee2d22003f78008066720b33b1bf1019` |
| `investor.json` | `63dd1ba5997c708ef09dc74bd33dcfaf0eb896c4af14abbf29237d9e5f04aa0d` |
| `methodology.json` | `ad6d3f3bb76a104652095efdc03f63d2cb783985bce832fa49f5eb9a89ebc903` |
| `ml_models.json` | `fe803b3d99dfaaa0a67a6ca2f74dfa6513edd11e10499b3325b594ef0c4d93b2` |
| `overview.json` | `d7c3070ad4f3f15d86bfffdde03174d1b64f953da57636f623ef33da13e06ec5` |
| `prices/GOOGL.json` | `ad0033de97cbd4a3a874785fce3164b76145810e1f4f6f2841c3259f3cfd07c0` |
| `prices/MSFT.json` | `8628020a519d96a264de9f88430711aa19ae84565c5b3a2aadb02d5eb64500e2` |
| `prices/QQQ.json` | `027ded077fb281bfee22c00b40838c1eb0b478c8188f4d7a26f28cff45c08e66` |
| `prices/SPY.json` | `f3fe47c12fda61e81481e2c7887187f70b6d66d08ac60a24a0ee34646e89973f` |
| `tests.json` | `47c2a30888fc7fb052183452a001fe9806b27cac7d21d0aefb851be78bf35df1` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0473 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
