# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-10` · artifact `v20261210.1` sinh lúc `2026-12-11T06:39:19Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261211T063722Z_e35ca463`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.056 |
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
| `ai_analysis.json` | `a26b69e67e588d24c014840d9726680c65e836d41a182ddc59364ec4f487e242` |
| `decision.json` | `7a230c9980b59e38ae56f5975676b81b1ba42570a40d74e6a5834881cc6053ef` |
| `financials.json` | `d93eee83be026a4ce2c8f111b56724879d7408151abc12ecacb8b38e3b8a65c5` |
| `investor.json` | `bc5b2101fde5024f7d04175fc1da7a0b0d9ec2acb0876062b03692fd73d15460` |
| `methodology.json` | `2a355493de69521eb8cf212ba5fbb7255e823065ab5fb0c846376c9a677bb69e` |
| `ml_models.json` | `d2d520f08c8d0c9a4ecb5cf24d72fed7baa4a3aee1093af245572976526b8fad` |
| `overview.json` | `6569e4918f9d08a42d8941a25ec29c8a5cf9714da9661921dc7538d4366dce94` |
| `prices/GOOGL.json` | `fd7311572bab4c7deb2aebb54cdf3069460a1bb776be54866b69d8ef5fb380d7` |
| `prices/MSFT.json` | `bd35ab35b47ec63c7addf402c885c8813f6a440901925c5545d23edfea0992bc` |
| `prices/QQQ.json` | `89102f03bc217b18aa5e9abdc74af3a62dc0e4b20bc8f2abe921f56639963b28` |
| `prices/SPY.json` | `7800656cebd2c91964910d8f22bc71ced6b355af453fbb64470cf298087aacb6` |
| `tests.json` | `97efd7b4255c46190090cf3ffbf91f8d33aebb5d4824cdf72ef6cbc9b4994a6d` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0093 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
