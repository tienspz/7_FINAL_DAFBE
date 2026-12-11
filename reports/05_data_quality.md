# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-10` · artifact `v20261210.2` sinh lúc `2026-12-11T11:39:08Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261211T113703Z_94ede851`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.056 |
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
| `ai_analysis.json` | `8800a8a610ab4a99a916fa3fb8dd627f8ef56cefa8f0c27f34fecacdc81160e9` |
| `decision.json` | `7eba79297bc5f33100d9ddd2de718d6831c17e819a1eec581c1d9e0b3bc3777a` |
| `financials.json` | `937686eeb7be528a1a4f6a67b2bea1f094006574193f72f8b1746e52c7d7b2fb` |
| `investor.json` | `82caf237975755d7547285022dfb746296b21519182ad5b9604f9b0328132006` |
| `methodology.json` | `9e871447fe16aebf16db37e8e4538f571738549188510c41eee7969481f9d6b3` |
| `ml_models.json` | `2823e77ac58c4ade819549bed09317838d8cf181052a2b4014007171a437cce2` |
| `overview.json` | `b49b57f00b530b604431c212cb4955478958fa19dff755bb4bbbedc7a0dc97c9` |
| `prices/GOOGL.json` | `3beafb5cf452d8f3586ef1de018ba1ec33a75bb5abd5a05f7ee4e53371f63a42` |
| `prices/MSFT.json` | `8fad1708c1e473f8a6d38dbb9d99c96facf6cce9c51dbf9a18abf0bc74a2c517` |
| `prices/QQQ.json` | `b24596b52671ad739fe23898a34a363d8a3ea4d8980f700bd35558448ac51a89` |
| `prices/SPY.json` | `198c6492aa98559fe61d6125251f5604bb2ef41100d6f96813e4c34f00c93baa` |
| `tests.json` | `bb420b795326010d61a24c61e993fdc43d812c0968f23660d1a26fd3148b32c2` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0093 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
