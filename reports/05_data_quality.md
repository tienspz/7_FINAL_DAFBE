# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-16` · artifact `v20261216.3` sinh lúc `2026-12-17T02:32:37Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261217T023003Z_7d997fb3`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.072 |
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
| `ai_analysis.json` | `40ac25b9f7c6fe6b1094baeb15fe0661a005be6031bcdf4735868d349234c0c5` |
| `decision.json` | `bad0af1d47998234884e7ca744c33ba7643d80c325f379bc32a4e42be99de73c` |
| `financials.json` | `ebad3b38e0591a7ef495545ec19248c34674ac1f2033fe106c4dc3389e397855` |
| `investor.json` | `bf0e59e421c7a7aaaf4a71222a839397b50870cee01f6b2d96768ebd4ad3d683` |
| `methodology.json` | `06986d89c9470dbcd958b8b224ac263be8120c067483cdd60b5395e2d4b89534` |
| `ml_models.json` | `90bbd86b2cfac835e7923d0d2194a9e433cec18d9ae2a456898db5f783d7dc76` |
| `overview.json` | `28f27bf4e5faefe8be6d136d49f755634ae4d1ae77b32267083138e71d6aecb2` |
| `prices/GOOGL.json` | `2e1a84a962b81d47e12a01d72ee11668b9f8b406cd7d8b809af9eb63c0a275cb` |
| `prices/MSFT.json` | `84e0ba46ffe2fbb128918ad458d517784755866deea8dfc29c628bfd2e5a948f` |
| `prices/QQQ.json` | `1faa067ca9b27e2c1e72a018aa3a7118e15dd2fd63a7a447797c0d4f4e8da3cf` |
| `prices/SPY.json` | `77e214988cf91907d51f5a20c606c1b60810fadd6d159c85e97acdcfa04a1e99` |
| `tests.json` | `aba969270acac4df0576343573aa24eea9daf48bdc4803c92cdc461e761918c1` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0471 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
