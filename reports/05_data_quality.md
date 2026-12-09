# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-08` · artifact `v20261208.2` sinh lúc `2026-12-09T06:50:59Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261209T064839Z_de8c1a2b`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.048 |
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
| `ai_analysis.json` | `4dde04586c1682f8e6f742cfb8f7c831d4bad82c99c90c9abce54d0710e87304` |
| `decision.json` | `3c6b12fcdd6de179f5390d7e73f3ba572054dffac610f4c76cbfbb1b0602d9e4` |
| `financials.json` | `01add9bcf337fbe24273093c2b6494515d23f57c8e02ac5adf5d53d70ed9320a` |
| `investor.json` | `7e807796092f507c812a4f07d27c6b9205c2c87f312ea1452e9d96129bbaf7fa` |
| `methodology.json` | `149c90d028cb05fd69e985a05638462be2964bb08ef3f5c95f1a0be5d6356749` |
| `ml_models.json` | `92c4e9cd114812ea542da5041d95e3160f0bf6cc497da673a56526ad22e77832` |
| `overview.json` | `00a268f7af8ace9a22be13d776d3d07f7621edc5a02c852beef588341e78a5af` |
| `prices/GOOGL.json` | `fd031acfb996cced5807929ba67d7f01a495b1407c31e9337f252b1e08b05c36` |
| `prices/MSFT.json` | `a221547dfa295e1ab650029a8e67ca34d896a65ccd77c5e8f4bf2737e44a34a2` |
| `prices/QQQ.json` | `c41afd3e3a08a3eb7396891cb1036d49555b6f68d56edc85a237257d4cdea27e` |
| `prices/SPY.json` | `e0532f37053e53029a3db5a17b2bbd9258948a1fe6b0838b8ee40c72f1f7b543` |
| `tests.json` | `af13c25861f7755adcfdb2e431a9b6fe31aed299b3831e666a1206aa322ff845` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0121 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
