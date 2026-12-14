# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.10` sinh lúc `2026-12-14T10:03:28Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261214T100122Z_e67f825e`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `4b1c486059fd39c839d5f0330dc48285dfbd711c5f6ddd7d5d328a57d6012eca` |
| `decision.json` | `01d180c17821df8e733ac3fa108aebadfa2bc85edd4c9f42ad54fb92995cccac` |
| `financials.json` | `71889e099cfb6ac3b2de04bd293e399880fc589601e6b5e0b8191cfb1782f3e7` |
| `investor.json` | `426a37ae556afa5a00220371166518e699db2bf62b623284a391b1d6bedaabf7` |
| `methodology.json` | `51560631d9bd7ca0f8e3c47dad9771da8b138d83e6dcf59c459eeb065f0dbfe3` |
| `ml_models.json` | `df88404add59fa2b1d61e94b5602af8345a433ce082346d6f0e446a030b648f8` |
| `overview.json` | `10d4c67b65384a4b4783cab60724ee36b2f2fe777a6ad0485fd13010b903cce2` |
| `prices/GOOGL.json` | `f2bbbcf078df58f1c5f5f4fd68a2e0fd52c03674b7ae0b5be6ad20bd87af258b` |
| `prices/MSFT.json` | `528f160a6fd5da40ada8e1e5a35cb0e2940edd06a1d451a0ef54265915bdaaff` |
| `prices/QQQ.json` | `8724155f1f6b93ac57f7d6bd955769781386b5b12ba75680bb58f52a36d5a6dc` |
| `prices/SPY.json` | `a643fd5286687602e3bb511df493684bddc65813267aa9304e064652fa790463` |
| `tests.json` | `141477ccbc5f88d2a17ebe5fe0ce91ef18640361d26ce249215fed0edc6dc41c` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0455 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
