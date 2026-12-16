# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-16` · artifact `v20261216.1` sinh lúc `2026-12-16T19:09:00Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261216T185550Z_25eff6ce`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `1a521f5d30b788f4bf12919c5cd49e4fe82b94e8b5b3279d23ce8219d38512b2` |
| `decision.json` | `8ea51a013af4abb54a2c9aec12f441898fc625a2c5ed993793b5479d6dfd6e84` |
| `financials.json` | `f7521d13013adeece1639b81b83d5119456e1cea681ba5be91631a7189164af8` |
| `investor.json` | `8afd20dd13377a7ce56d746f1c047e9b1205fb7495b1c15c1b337b43d5fb4cd0` |
| `methodology.json` | `a736278a72eadec409a514fe60fb36b90d85519bbdbe4f7e8cdce2f69637f43d` |
| `ml_models.json` | `5664b0daa083ccaeb24851346993cff7daeff31312434a84b53a0b699a221911` |
| `overview.json` | `174a51afed269fc1089668842d28dc2b3c73e219c9db786971f34d9c2316cacb` |
| `prices/GOOGL.json` | `c16cd496b3273d06c35ea7894a28e762727a3efba12340b0b274120a48c48243` |
| `prices/MSFT.json` | `3a72a07b0378e1f99d0a07d1b75b13d93351e109b007098b85dfd014f787bbeb` |
| `prices/QQQ.json` | `732c14efdaea70c38e3aaa0384447f486ef72f34d850c325b335685a3f2b58e3` |
| `prices/SPY.json` | `e440411edd545be5c624e13d2cc39c3a77d1e3bebf00b15e180030f0beb551f0` |
| `tests.json` | `7a65d0fa8acb428ba506fcd59117130d15ed8b66e9282ea304e743b66d51b041` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0465 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
