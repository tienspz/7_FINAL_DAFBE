# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-08` · artifact `v20261208.1` sinh lúc `2026-12-09T00:20:32Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261209T000713Z_9ecdc3f7`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `c4216816db3419d90cb20d62cd5bcb39de55b3549cb5e481cb4bb53b8f8c936b` |
| `decision.json` | `31cdfaa9087f5c0323171d499dccc3b4a65cd580e8380616856b5b9a16cb2432` |
| `financials.json` | `f8d927402986f0bf49455cc35b9f127e69fb83932cc319050c0c0be28057b005` |
| `investor.json` | `daa5f30044ecb5f4297c59810286d132caf3422d167fc8121790e180fe1da7cd` |
| `methodology.json` | `c1174d1eafc1e9ccebf601419f6431f5a870c79df1d5592af4fd272b2b4e733f` |
| `ml_models.json` | `a50a7a5271eca8f52be852478d56ae222e36679cf36f5bf83cfa2215fe3cdd0d` |
| `overview.json` | `819464b4c8fc8d87ed8427d650da4322129333e24ac2756a20626cd897184b58` |
| `prices/GOOGL.json` | `882efb6cfd19b7e78c373e4e7764d06956d3a4275aa5805a8a09139a1b1e99e6` |
| `prices/MSFT.json` | `0dda9d95c7762b70703b3961c3a8a57e14b7f28cdf4c1d9763bca5b8acd11516` |
| `prices/QQQ.json` | `334cf95468190002a12315f413fb00caa169054d9a2672562d78126032630b38` |
| `prices/SPY.json` | `ba37c14933d65ac77e05d5b5b408f2b6385c9bc3cd6784dc067bc56c680dc176` |
| `tests.json` | `6ec919417d98b850586ab2cbc5c5088033c093291928beb407b2a263707d01ab` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0121 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
