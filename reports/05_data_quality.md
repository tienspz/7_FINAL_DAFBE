# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-16` · artifact `v20261216.2` sinh lúc `2026-12-16T21:47:21Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261216T214505Z_d98691a5`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `6fea2670a8eac7ee9aa401869f632980990ab2471c6721334cdafc598dc9095a` |
| `decision.json` | `62e1959449734e31ab0a87c49301fdf7b962e15e8ecea8dfc579d169346e5457` |
| `financials.json` | `b128edbd21fe5f31c62447215a343325a9204cc4f2ec9fd2074eb82b4b800ac2` |
| `investor.json` | `f44f6b879090392bbb76f70198928be65f76c504a6903f4ca118993ef6898cf6` |
| `methodology.json` | `c1d125fe4b2c8cf0a69462d21cbf5a073dc3462d64e6421412a4378e5bf0f8cc` |
| `ml_models.json` | `f05bc29fdba68e2b0f37425c6e9b468801f27fddf683047bcc98a69076a8cd74` |
| `overview.json` | `d5ff8d47d1da24fa0247b7e63a04c80387134af6dea9e8898f949825b85efef0` |
| `prices/GOOGL.json` | `e4fd3a56fb96dcaf993f18bd74b882febe96b0e77fd16eec1820224591ada1f9` |
| `prices/MSFT.json` | `edfd20969ea30c237f5222979196e9749481a01f24bf1194c877768c01d3c924` |
| `prices/QQQ.json` | `48ae983dc201c11410f2029db6d6bd6f0c9e4346bd9eba1e49e09241b7866c57` |
| `prices/SPY.json` | `5fa52522a2551c26c5f0f0ff34380007f313d41cffd745522473850d27782d09` |
| `tests.json` | `6347d3c86caf3d94f0ee23cf4ab1df1211c01bf151ce7817d395656f403ff97d` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0471 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
