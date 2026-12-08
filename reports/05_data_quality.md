# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-07` · artifact `v20261207.1` sinh lúc `2026-12-08T03:02:40Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261208T025959Z_53b6940c`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.044 |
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
| `ai_analysis.json` | `1019ce888d7ee2c106a64ccab25dfd55237268ec8cb5d2991cdf13322bae3996` |
| `decision.json` | `8d7d37a8c4011cb62e97063780d2de17cc454cb32ed4a0c3816dc00dde2b6cb7` |
| `financials.json` | `3a7b6ca13f3a6de1860e9bc45a548c7e50b281476b7e0df860819a3a3f376aee` |
| `investor.json` | `08ffd5fb2475637284a6b06c5f96b711959278247dbcaff08569cc10ff38e30b` |
| `methodology.json` | `053d23d692acf086b984fe88d0642ed8265c7c7f6f8e14d847146d641ffaa755` |
| `ml_models.json` | `6d0d0d53e09c57527c7ad1a980e2958814f956c3be1a862a2f2d4ada136bbb9c` |
| `overview.json` | `ab3588953bc8ed6a5ec78b60eb233740de674c79decb4f1abd486fc37a60e5cc` |
| `prices/GOOGL.json` | `475aee0eb5a8fbaee5560c2d134a4debbcbf104ce19e205aab3e75a3ed48ccbc` |
| `prices/MSFT.json` | `52c53f6ce7130f1876c89edf4c6e0d569e3a68ff033887855c16e28b77783866` |
| `prices/QQQ.json` | `4084f0a07400f31e007fa58dbda9dd0ac76d689a49fe0ec79218881f9ddcc004` |
| `prices/SPY.json` | `32a088c7a4eaa47d249a07a206b6c13871851263ff0302f54fffd9a1b2fe60d6` |
| `tests.json` | `2c4dfafb984acde33e708eacaf7b72a4e4ca9d0d741fe2997be69a3dd3179352` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0018 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
