# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-14` · artifact `v20261214.3` sinh lúc `2026-12-15T10:52:05Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261215T105002Z_7c132a55`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `090a89ec752721c29e131f0f6bb0c2248e0513bd9f5f454e4c0137653516f11e` |
| `decision.json` | `2d1bccaa5b6d6a1c6b35dbfb1dc4d37d0f1963c901d5b9ea69c867a7cb70fb93` |
| `financials.json` | `86bcbddb9ad21174abc048ed9b175caf3e755a337b8759ed5de20cccbc73e6c5` |
| `investor.json` | `b68795f3a75825f6693c5f7d0cced5a8fa8965e47562cf75bbc2d656ed63e7dc` |
| `methodology.json` | `290d28b99f511e980fc80b31bbe07e297877fc5263b6ea6e579162bedc4e9947` |
| `ml_models.json` | `c9fecb6a2c02ba4f801f58db5d7ce11dfc621a58758ba1b5506731a0b361a61e` |
| `overview.json` | `dae1087c297fb1894a55e536732a811a3998ff8cf25671959c76ea81795fa8bc` |
| `prices/GOOGL.json` | `4949a33253fa8857a88a192e5efe88608820a389d87e4213ad7db21b5ed3f26d` |
| `prices/MSFT.json` | `5e14b98c651bf72430becc312f65894af72b349f799426197bea8a8fc9399a19` |
| `prices/QQQ.json` | `8cde258ac3e11ddd19e3e04ef2d22734dd366594bec0d6504a74e239b20932d4` |
| `prices/SPY.json` | `a711762c99d62fcc40dcab9075bda9c5405e0cb37ebfa2e512f3ac33ff60832c` |
| `tests.json` | `678e546650d577202539502124380d9dd98e0bc4aee0199cde05c0ea478b7c23` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0109 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
