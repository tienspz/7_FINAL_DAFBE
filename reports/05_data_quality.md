# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.6` sinh lúc `2026-12-13T05:26:33Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261213T052426Z_6329aac0`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `955c0624cb2d9fdaf69ad58230b3d8b6ec56ccf20cf0f958c57f3b18acf16035` |
| `decision.json` | `2cbc8ccccfb7f318818b3df09468810b550d53432d8f2b191f6a06f1bdece266` |
| `financials.json` | `2744812de8899348eddd1a5e07a8267895773f71e00fdd6e09dc83a9729dec4c` |
| `investor.json` | `cb272428e39bb3a7e32d77137180bd5626fc3cabfa392eb7ae993ac3961341a5` |
| `methodology.json` | `0489067bc2f49db6a59f9faee6beae93597f3c08bb6ac081f594462ca6166505` |
| `ml_models.json` | `5f58867d2721a1d56e0770e115bef7a7ba6d10eb662ac400257f39030436d4ad` |
| `overview.json` | `74304db8ef9f30c5e894f2edf1b72d029eb9610b3942c2b275aba14174b65838` |
| `prices/GOOGL.json` | `180c14a42f81cbdadeda0e0cd72eae99ad15481b5bb75a4e1af53b9d8e785ab0` |
| `prices/MSFT.json` | `5a598d9afb17f149fc48d279b6d481c78954eda36fde31ed9567b84b5deeb23e` |
| `prices/QQQ.json` | `1f05d12e0a9c86303d48ae4fb13d926df6b23745a1db5c884a45a36e06f96fa0` |
| `prices/SPY.json` | `82902bd4808314cbdfbad36f9bdb27afec0c39e120458a2b68398446e7706081` |
| `tests.json` | `c5b242bb27763d4566f06370fa5a0075c79215a04bc64ff2e792462c16cae84f` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0455 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
