# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.2` sinh lúc `2026-12-12T05:55:39Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261212T055338Z_bd4fadb3`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `b43195fb42f49a1097069eb11fc9c60e818314fef4286d4d92cb67627b013b0d` |
| `decision.json` | `a03f5258771601828ef5e674899b26353962192f12f71d6b2ce56759e8156477` |
| `financials.json` | `ea45cc4d01870388c2263f26c36a128f742689bf7471395ec05d1515b8e072aa` |
| `investor.json` | `df2e08e7a9f8a202f3e9e0eeac89683c50e068662d1581164b1af17b5320b13d` |
| `methodology.json` | `77f49f6042815754712a7bde4ceb199aaece96b48f1562eaecff0838524a4963` |
| `ml_models.json` | `03b10a03eb33c9dd5c7896ed851bd1f3e09c6e7ee1fd166d6a09903bf3a0c932` |
| `overview.json` | `63d07bea587d02806159803bbbdee06d43774d4719448ae6438be710cf21a41a` |
| `prices/GOOGL.json` | `3a9fb3fa32fb7f64ff42c6f1d5340a94765e762ccf048d671aa63133f694e38d` |
| `prices/MSFT.json` | `ed4c312ec2bba75a94b2255297ced7d0fc4a39484e8b418a621f9a71c5e3668b` |
| `prices/QQQ.json` | `794fa4b8979c025d7fb567842d42d2edf871ae7e1153363e7932742be7b80482` |
| `prices/SPY.json` | `087e5ab3cce32d3e9de6abbed4b80bd3d63bf5c0595cedccc395f84266168069` |
| `tests.json` | `6a33b947e00eb81cc0e1e34ead7fcdf7be231ce8a1b92dca154900255b89f0a6` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0459 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
