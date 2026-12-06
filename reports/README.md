# Bộ báo cáo tái lập — AICOR

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.11` sinh lúc `2026-12-06T07:09:36Z`.

Mọi con số dưới đây được đọc trực tiếp từ artifact đã publish; không có số nào được chép tay.

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._

## Cách tái lập

```bash
python -m scripts.build_reports           # ghi lại toàn bộ reports/
python -m scripts.build_reports --check    # báo lỗi nếu reports/ lệch artifact
```

Artifact đầu vào: `data/verified/manifest.json`, `web/public/data/manifest.json`, `web/public/data/ml_models.json` (schema ML `2.3`, trạng thái `experimental`).

## Mục lục

| Tệp | Nội dung |
| --- | --- |
| [`01_forecast_baseline_vs_challenger.md`](01_forecast_baseline_vs_challenger.md) | Baseline vs challenger của dự báo doanh thu, kèm holdout và hệ số. |
| [`02_event_study.md`](02_event_study.md) | CAR quanh 18 sự kiện AI, CI bootstrap, placebo, độ nhạy ngày và benchmark. |
| [`03_anomaly_vs_baseline.md`](03_anomaly_vs_baseline.md) | Isolation Forest so với baseline biến động đơn giản trên cùng 18 sự kiện. |
| [`04_segment_clusters.md`](04_segment_clusters.md) | Phân cụm mảng-quý: chọn k, hồ sơ cụm, ổn định bootstrap. |
| [`05_data_quality.md`](05_data_quality.md) | Số dòng, chất lượng ô metric, link nguồn, checksum và trạng thái model card. |

Dữ liệu máy đọc kèm theo: `01_forecast_holdout.csv`, `01_forecast_metrics.csv`, `02_event_study_events.csv`, `02_event_study_windows.csv`, `03_anomaly_companies.csv`, `03_anomaly_events.csv`, `04_segment_assignments.csv`, `04_segment_clusters.csv`, `05_data_quality_checksums.csv`, `05_data_quality_rows.csv`.

## Tóm tắt một trang

| Hạng mục | Kết quả từ artifact |
| --- | --- |
| Dự báo doanh thu | Mô hình chưa vượt baseline carry-forward YoY; điểm dự báo dùng baseline, ML chỉ là challenger. |
| Bất thường ngày | 6/18 sự kiện AI rơi vào cửa sổ bất thường (gấp 2.9 lần ngẫu nhiên, p=0.011); baseline \|return\| đơn giản cũng đạt 6/18. |
| Phân cụm mảng | K-means chọn 3 cụm trên 81 quan sát mảng-quý (silhouette 0.56, ARI bootstrap 0.84). |
| Số công ty dự báo | 2 |
| Quý đích dự báo | 2026-Q4 |
| Ngày bị gắn cờ bất thường | 152 |
| Quan sát mảng-quý | 81 |
| Sự kiện event study dùng được | 18/18 |
| Số dòng dữ liệu | facts 4.677 · prices 6.040 · segments 461 |
| Chất lượng | missing 0 · verified_ratio 1,00 |

## Cách đọc các báo cáo này

- Không có kết luận nhân quả: event study chỉ là hiệp biến quanh ngày công bố, n nhỏ (18 sự kiện).
- Không phải tín hiệu giao dịch: kết quả dự báo vẫn dùng baseline `growth_persistence`.
- Kết quả event study same-day **không robust** với quy ước ngày; luôn đọc cột next-session.
- Isolation Forest chỉ xếp hạng mức bất thường, không phát hiện sự kiện.
