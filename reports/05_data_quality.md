# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-09` · artifact `v20261209.2` sinh lúc `2026-12-10T10:30:46Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261210T102833Z_b638c923`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.052 |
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
| `ai_analysis.json` | `1e940664acfc01552eeb300eeda63587c92792183c557aa5761e148aca96815f` |
| `decision.json` | `192bfcb014996ec7bd97d1e2748e4d5b103767cf0090556e847f21ca841a0501` |
| `financials.json` | `329d444cd902b0dc1eb3857e7cbc3e525c4ce23e253563e4f9aa9628d349abf8` |
| `investor.json` | `5d0d0a405d9a84ca13064f3c501e6a01b763c3194145ae252568f3c9f69c0220` |
| `methodology.json` | `eae9e143f92c6e8ec8e639f998b8646a69ac4adb5ab043f20c3d02c7c47a0f39` |
| `ml_models.json` | `b06dc7fb9e67d7a7020f59c95e7384a67e5957dc4e028020590f272c3f72552c` |
| `overview.json` | `64c5cc343b6e8250f8d15313c6d04c693dd6ce9e63336f41b4cc95bd562bb009` |
| `prices/GOOGL.json` | `5c95dad07d56be40863165ff9814452e89362c1417f3d5771362a6b4a16c18f5` |
| `prices/MSFT.json` | `54954a4efaf57926e4d6b62f712289afd7991029eac650d7e21fefb501ac9715` |
| `prices/QQQ.json` | `e8d45baa760f3069961024ad18741ac3f833547be6ef45ef91478eadddc3f52d` |
| `prices/SPY.json` | `62c0b945813cac727d71bc1723734e515c53d2a5f7d15e3d83997822bdad7436` |
| `tests.json` | `c5d206907d72ca27604d03286eb42fa72babc8bccffa7dbd060a8e3d2e9fca30` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0430 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
