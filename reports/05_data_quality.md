# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.5` sinh lúc `2026-12-13T05:16:21Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261213T051429Z_eb0fe9d3`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `bbee6788314ac6742fab61c1eead22f6b4dad986fb3b6b784057cb56f380f6af` |
| `decision.json` | `e0073fb408f150e1a93ba95ba54f3a8151d89dcec0115aa34bd236973d8f1b04` |
| `financials.json` | `a29df02cfe0c95da0186d9930cb49594c4cbe1d7143d7fd7816c44e2ea9e8d18` |
| `investor.json` | `a3cb92b3fc0cccf2dec02496e5d292dcb7703fc43d1f1bb0ec627ba5f6a2d400` |
| `methodology.json` | `c3067eb5819f9150f40aa8ebb9b811ca25433b75b02d902485041f07b4c7359d` |
| `ml_models.json` | `4f927e08725fe21a9323761f9a2291b1e57011991c25dea15461a5ef89bace5c` |
| `overview.json` | `e6c93a69f65064bb1a890a03a3d60d782c0f3591eea0f3268aaa6909a90bb910` |
| `prices/GOOGL.json` | `6ab55987810ee48f9b30c5117d77389c7d317bab41e5adfeaee39f9e857c6784` |
| `prices/MSFT.json` | `746b1702c9486fbe0cef96834b87159a21e67cc42958ae801f8d20ad6caf0c06` |
| `prices/QQQ.json` | `0c1b7b979b07dc9c32ee6a925a34ffc8d194f7132389d0bdca1d7c258da841bc` |
| `prices/SPY.json` | `da7dd7774d789570c6622ebb7a3911b2e2e3e41aba73576d4b527b5b130e9623` |
| `tests.json` | `48ca750d686dc17749e5d56b8f915836824edcfc2558bae9e0c5fbefa5b8d3d7` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0455 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
