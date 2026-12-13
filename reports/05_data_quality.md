# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.8` sinh lúc `2026-12-13T17:46:24Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261213T174425Z_31cd0569`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.060 |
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
| `ai_analysis.json` | `8c8390be0864a55f1e31884a3013d06e21484da938a0f147cd21399c7578c950` |
| `decision.json` | `c90a10373a33d870028fb4e9255e1fe0368ef82d70488058c38d9b7f45dc6354` |
| `financials.json` | `36ab75a8a3b92a9d6eef4ddbfe4e8f389fbcdcc58ad54adb99631aa7092e37be` |
| `investor.json` | `78c97ef2d82487f349adeda8bf48725539a37e1dcc9da4024e9b33c0caf25066` |
| `methodology.json` | `2446e98e3534644b5cc522b52a7f3514371bcbe0aded8a6cf885b3f5c05f6c24` |
| `ml_models.json` | `5a08e4ccdd65dc897d0ff0eab886d2859ca75c73bebfadc282aa524346b505a5` |
| `overview.json` | `354b174f5e8f885da1637e94d96f480e753661dd5486d2bdda3edea3e1be0da9` |
| `prices/GOOGL.json` | `6c00fb3b9eccae06a5c2d812ef6861b7ee3d8d91f42c9a639143d03454ada010` |
| `prices/MSFT.json` | `2010918ca9ea79927e439bd736811979eaa11feadb7dbceaea866027b12435e2` |
| `prices/QQQ.json` | `a7a12e2f41e47a5303c61d49026738c83b235c2e1001105523fff5a7b0c5ccd5` |
| `prices/SPY.json` | `8e04fba300a3d254b96b4e7a17a9d4184095abc9f30167055021edb95af01e13` |
| `tests.json` | `72fe3f0b2efacaee6b0baf15c3bb063870eb72f96d9b0ee11b78d3570074e079` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0459 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
