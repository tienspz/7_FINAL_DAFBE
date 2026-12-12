# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.1` sinh lúc `2026-12-12T05:49:20Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261212T054715Z_1e2ac239`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `4ef07dbdf61c73d39a68c822360b139c3605cd744ccaecc31145b05a06ddefb6` |
| `decision.json` | `2ac6f8223196ae4e2f05da723066c0b4cb7eee1628b0c2f077ac2b73b0aaeb90` |
| `financials.json` | `65e79a5ac42eceb701ece916ac92e9128cbf502cdc4206aac1c9bd4933c3b6c0` |
| `investor.json` | `33ff5f536cc3ecfcd08a04caa890cda6f97a3c0cd23c9714cf211f19785cbff8` |
| `methodology.json` | `4ba17d21a77a15f3b34be7ab31dd069283ef41ab2591826d28e650f96dff366c` |
| `ml_models.json` | `65c30b9cd3ac1c8820106025ca87d620790e8f95a3875a492b0694ae66430e9f` |
| `overview.json` | `13aa953960d43c7bce6ded052b4127fe97ef458097a412f0b55b4d214e92825d` |
| `prices/GOOGL.json` | `7e3037bd83eb02eaf9e847d3fe8f01049f779dc55d76d89195e431da38448352` |
| `prices/MSFT.json` | `360741c813a0112dcfd1d0e3e72a6d3eefe2cbd632a672db3422736cef5fc6fb` |
| `prices/QQQ.json` | `d8943670f8342f6c3b8a0f52a3a7750a31d27d7985f5de6a35c29ddca4160d18` |
| `prices/SPY.json` | `b54d17e6f4bbb2183186082204e80b643779b5bf3ce47736f45109e58d75bf07` |
| `tests.json` | `ac6125113cbbf23519bf98154e2b197663e18c438e6a39a43035065ae645db01` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0455 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
