# Báo cáo 5 — Chất lượng dữ liệu và provenance

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-11` · artifact `v20261211.7` sinh lúc `2026-12-13T09:44:32Z`.

Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).
Run sinh artifact: `run_20261213T094228Z_06db0bee`; quý mới nhất `2026-Q3`.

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
| `ai_analysis.json` | `8221532749b8cddcb70c5ba38e78c7017540fa18a9177a5357bf5aa30ee6f223` |
| `decision.json` | `9c7d1af0eda7c7829b0853c2a718cd0f3f0255a22bac458deef5251880cfafc8` |
| `financials.json` | `0cd14ab985a82b9f2bb95d299c10118d33a426966c7faf989f5c7206751214c5` |
| `investor.json` | `0ba69d7e2264edf4b134670c10617d25858ff9d76a6a1eeaefb49cb2096110dc` |
| `methodology.json` | `c70bf822fd6413a6163983f5ee835fbb082fcf35f4fe58ebea2a4131a2af7633` |
| `ml_models.json` | `d7d655b347f52e13a078f84bedf07951114f156b3635783d678ab35d72c65023` |
| `overview.json` | `bbf4a4529a34ca26f174e3134df35f3ca00516e1488f36ff5a9964c093dd0b33` |
| `prices/GOOGL.json` | `dbe603d342bc91571bf14218b51732bd509cd1d4dbd9b65167072431c85d4c80` |
| `prices/MSFT.json` | `4defe453627c85b9faf94a2db34630799f27158dd255fab42e587d422879f82f` |
| `prices/QQQ.json` | `4263a8bd005c37dfb00011f7c609228231cb958d1ae499cc0ff55e3b5b12d7e0` |
| `prices/SPY.json` | `95cd08ff06b82dad2ac35e5ab612e0ef260a957174eb4ca28fdbfb6fb0172e15` |
| `tests.json` | `914d74a89628a6318127927a67766cc58bdef6d14238683c51c4ac99af833dd1` |

## 6. Trạng thái mô hình

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0459 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | — | `descriptive` |
