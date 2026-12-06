# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.9` sinh lúc `2026-12-06T06:15:56Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261206T060313Z_32f6fc45`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `9d99ed8ebdd05843af2c8a2d8185302c760fb8497f7e488da9910e019857789b` |
| `decision.json` | `27f32a0586b5dce4a3a0c199e98090f95d15882705ff8de7d9702ebfda0a8ca2` |
| `financials.json` | `091f6c052aa80f558889236afbd1f00261f938c1a6153a1d9f5b03cc8bf7ea90` |
| `investor.json` | `7011370a28492ca50a0181edda9f61e3f85ef257ca89f44d69bab8c224b57a93` |
| `methodology.json` | `d82be134502d7eae0c25dd5669047b15ed8b806e4ba104eac91d3a574ac7f0a7` |
| `ml_models.json` | `92eaa4a3796abb61d976c7d7f67d1fbd896eb31db2a99476d682d6f7d778e594` |
| `overview.json` | `7e7140224dd049903c93f8b9a23d5e3c36ba7b4772ddb722d533efaf967c4762` |
| `prices/GOOGL.json` | `fed622d73caeee54597e1534add5850073305df25612b40689e7a886a2d200b1` |
| `prices/MSFT.json` | `f8ae987ff8a0573cf3f1f2c2607c982a6afb934d816e30e003791eac2d1fe602` |
| `prices/QQQ.json` | `74abbcb023f3638d62737193c390156e1bb4c2cc758b0460caee764e5bc7788d` |
| `prices/SPY.json` | `a8fd243bdc729e110b39a8bd4ac295b13479cefdddf6e645265fd4441073a239` |
| `tests.json` | `2fa42b0f833ff29c5cbd5e0eb17c07eb0c138be2bee6c0e7a46ebc5c96fc8465` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
