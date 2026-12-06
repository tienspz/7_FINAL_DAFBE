# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.11` sinh lúc `2026-12-06T07:09:36Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T065811Z_09c410d0`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.040 |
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
| `ai_analysis.json` | `44f3b791283bc4f808003ef491f5cfb6d3396e756750f253eb2e0b7412e9e989` |
| `decision.json` | `070ae71f115e915455b4e06a93a9bfda502793ab914ae1e2b9c6d24eec18204e` |
| `financials.json` | `75a941aa6e0e0907689148011bd5199f8d41f8421f93e6b4605f6a79f13d32c1` |
| `investor.json` | `4c0144922f3b18e32f3eaa65646b82f993dfcd18b36ca928afbd349670daa373` |
| `methodology.json` | `076350329f79ea3fb9c6754536e2886c8aa1578c54ceb48e062aafd76d06584d` |
| `ml_models.json` | `c2995996cccaf9eabd77825763954e94277c46f2fd91d974f3151b4b61446bd9` |
| `overview.json` | `e58198875bce0b59f033952169efcd47d6bc216a063b566d77499d9724f03e0d` |
| `prices/GOOGL.json` | `7ea24bf8fd1af99386f92e670e46bda2800426f06d90c9ecab9df938f4fbfb2f` |
| `prices/MSFT.json` | `3682b63201e5078ac00cd3a3cb7be9ef2cedc4616a0e92e357323803e4682a80` |
| `prices/QQQ.json` | `cff345093b263a3d4cc43f9b50d530c30176a1d10b3702d89cfd88162afe44c4` |
| `prices/SPY.json` | `b0ac9a0cd191d2e60eff419cf85c1a48a48f9f6681bc43e8bb843c3b639f5c63` |
| `tests.json` | `d76d3ba1daa8303a89b0ef23114a18454ef1a40c8927ee98108001a55b1056d2` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
