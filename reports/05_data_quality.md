# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-14` · artifact `v20261214.2` sinh lúc `2026-12-15T06:00:24Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261215T055655Z_d38e89f4`; quý mới nhất `2026-Q3`.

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
| `prices` | 6.064 |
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
| `ai_analysis.json` | `7f5974b18ab39ec12be86cdef6719fe63204482dafc677587fec075b671a20b3` |
| `decision.json` | `dfd9800e49c311d1b290e47a33d73f01fe7b271994bf09a87474d17bdc198a49` |
| `financials.json` | `c8d99046561df7c8c497e37df3b56d5c05b465c7b3dba69bd63e62cc1c7dbf13` |
| `investor.json` | `aee3fd57994f9117f569365e5381adffe230e2d1d73efbf95279588eaa920b29` |
| `methodology.json` | `fcc978cba03ca1b93084a32c36a9653130315350b4267e53022a8e8d67090a15` |
| `ml_models.json` | `bd09939b38673ca0b5f7b4f808b1dd01504d4fd7d5dd14bdbc2f2be66c7aa1d2` |
| `overview.json` | `4f1960686c68fd6bb738133ce10d6120aa2e9f4582f23c2833e025e0716c18e0` |
| `prices/GOOGL.json` | `9e0f46ad19f8863e0117db5d3c0c44abad51b39994eab82eb335411103506d58` |
| `prices/MSFT.json` | `ff25a94da04934417146c0e521962ae2778d82d484f682986d4e9eb6276929d5` |
| `prices/QQQ.json` | `bfe1fd9948767f64a2df469235ae6e95f7f1d8c8eb05982a2c9d8b07b2b81b82` |
| `prices/SPY.json` | `e9d968d7c7fb81dbd4b9856ac983dc9bb6b6479ba535c78a5ab41d2527e524b4` |
| `tests.json` | `5539f5f6ab1a34f9ab074cbd48e368871650bd4b9c39e4f73cbc8e62d657b599` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0109 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
