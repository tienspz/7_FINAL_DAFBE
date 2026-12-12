# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.3` sinh lúc `2026-12-12T06:37:02Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261212T063457Z_f669194d`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `6e3addab94d071988cc17184625435f2f488a9f516fe057d1cdb3d8a6d2817ec` |
| `decision.json` | `a720b57c3e4989f1025c366cc1241bdbfb47920ce3a92919123e546bef398df9` |
| `financials.json` | `4cf975d9e3c714281aa8aa8b030dfa44ad0731d25bfda4fda6ba282cee755144` |
| `investor.json` | `49774df85d76517db5c8977996e9d82b71a89cc3ec34e63ecc6e938cd616f5ff` |
| `methodology.json` | `240fbebd878885ce3bd8cf71ee8bae5d5ba4855242f510ea8a14ddbbe975d271` |
| `ml_models.json` | `821545824ce31e21ea61f9ecf084d8a091eabbf794dffe86ad5e071479558b96` |
| `overview.json` | `4c6112099b3cf357eb2b1555cabc6e6c524eb6ecb15d88eca1b306bfcb0a9d01` |
| `prices/GOOGL.json` | `3451a48cbd860312dfc1ae58a6726120716d9d50a312a067586a39abdaa3322d` |
| `prices/MSFT.json` | `25dd5991c1c7bf73870f0503b276c0fa78bfaa1669175296e248179057a4a7ef` |
| `prices/QQQ.json` | `42f438227d159944eb3a1b59cadc6e4b4797bd313af4ee6099909a990d3b9b78` |
| `prices/SPY.json` | `815d30eb7fe9a4056aa550c0c8b0da0a332b77961868e6ae5be589a0058fd52c` |
| `tests.json` | `543dbd0ad2535f980498d2a735f1c2d5f779f26d06804f4277237d7626c4aa94` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0459 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
