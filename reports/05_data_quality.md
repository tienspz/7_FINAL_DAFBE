# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.9` sinh lúc `2026-12-14T04:27:02Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261214T042450Z_0461b98b`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `910ee8d337d1641dc889d9c8ce955f126ac9887870f73af38016289ffe6c78c2` |
| `decision.json` | `1395e3e76eb724e52f7e843799128a820db1df3e4a6d4c3f6fffc59ec1c7c9da` |
| `financials.json` | `387b565ae79854b7cb4e1dfaa08ad4358cc0f52e1d419b748fd8f569047c50a1` |
| `investor.json` | `5a68a1458ceaca99468474839573be26ecf850a692212d1fee51e04e8ca281e7` |
| `methodology.json` | `2afddc72d0d89ed1480b2b9574b786b0ec542d042061624590e2b2643ce17dfa` |
| `ml_models.json` | `39d2b529402cbedadb4e64629d88fa284284253a48ba8ebc6c24db90670f20fe` |
| `overview.json` | `97f80336513d11d7377d79f96c4e3144988e95eded2e350e73e5e2b79e75c953` |
| `prices/GOOGL.json` | `5769117648b604574bd8cd9cb18eb9ff3c9f4fa07ed7508b7f04bcbce3ed21af` |
| `prices/MSFT.json` | `b1a7e443f5b391fb726af40b4fe6880ee4748e679667559d688dbe98f789c1ae` |
| `prices/QQQ.json` | `dc465339dc83eeb108cecc3acea6fae05c55477f10f1d394778c473a5c3346d7` |
| `prices/SPY.json` | `4b1bd8b84760563314588efd45562168999c1d9e8cc7bd4dd4a4edd948d40cdf` |
| `tests.json` | `603de77927f4550f03b037626153a7c89a10774624d1e2ddd873548458da2e58` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0459 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
