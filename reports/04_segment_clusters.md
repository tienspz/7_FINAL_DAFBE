# Báo cáo 4 — Phân cụm mảng kinh doanh và độ ổn định

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.15` sinh lúc `2026-12-07T03:35:36Z`.

Nguồn: `web/public/data/ml_models.json` → `segment_clusters`.
81 quan sát mảng-quý, scaler `StandardScaler`, 3 đặc trưng.

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._

## 1. Chọn số cụm

Quy tắc: k chọn theo silhouette lớn nhất trong 2..4, yêu cầu mỗi cụm có ít nhất 5 quan sát và không tách một mảng sang nhiều cụm. Độ ổn định bootstrap được báo cáo nhưng không dùng để chọn k.

| k | Silhouette | Kích thước cụm | Toàn vẹn mảng | Đủ điều kiện |
| --- | --- | --- | --- | --- |
| 2 | 0,5532 | 13 · 68 | có | có |
| 3 | 0,5639 | 55 · 13 · 13 | có | có |
| 4 | 0,5864 | 4 · 53 · 11 · 13 | không | không |

Chọn **k = 3**, silhouette 0,5639.

## 2. Hồ sơ cụm

| Cụm | Nhãn | Số quan sát | Tăng trưởng TB | Tỷ trọng TB | Doanh thu TB (M$) | Độ biến động | Thành viên |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | `Động cơ tăng trưởng` | 55 | +20,76% | 28,9% | 21.123,9 | 23,08% | GOOGL — Google Cloud, MSFT — Intelligent Cloud, MSFT — More Personal Computing, MSFT — Productivity & Business Processes |
| 1 | `Mảng thử nghiệm quy mô nhỏ` | 13 | +17,21% | 0,4% | 407,3 | 57,21% | GOOGL — Other Bets |
| 2 | `Trụ cột doanh thu` | 13 | +11,66% | 84,8% | 82.030,9 | 3,59% | GOOGL — Google Services |

## 3. Độ ổn định bootstrap

| Chỉ số | Giá trị |
| --- | --- |
| ARI trung bình | 0,8450 |
| Phân vị 5% của ARI | 0,4277 |
| Số lần bootstrap | 200 |

ARI bootstrap đo mức ổn định của phép gán cụm, không đo chất lượng kinh doanh của cách chia.

## 4. Mảng dẫn dắt

| Mã | Mảng | Quý | Doanh thu (M$) | Tăng trưởng | Tỷ trọng | Thay đổi tỷ trọng | Cụm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | Google Services | 2026-Q3 | 96.302,0 | +10,63% | 75,5% | -13,30% | 2 |
| MSFT | Productivity & Business Processes | 2026-Q2 | 37.847,0 | +14,30% | 42,0% | +8,91% | 0 |
| MSFT | Intelligent Cloud | 2026-Q2 | 39.306,0 | +31,55% | 43,7% | +1,90% | 0 |
| GOOGL | Google Cloud | 2026-Q3 | 30.709,0 | +102,61% | 24,1% | +13,39% | 0 |
| GOOGL | Other Bets | 2026-Q3 | 372,0 | +8,14% | 0,3% | -0,12% | 1 |
| MSFT | More Personal Computing | 2026-Q2 | 12.854,0 | -4,44% | 14,3% | -10,81% | 0 |

## 5. Hạn chế ghi trong artifact

- Mỗi mảng chỉ có 9 quan sát quý có tăng trưởng YoY; cụm là mô tả, không phải dự báo.
- MSFT đổi cấu trúc mảng năm 2026; chỉ mảng comparable=true được dùng.
- Nhãn cụm do thuật toán gán theo tỷ trọng/tăng trưởng, không phải phân loại của công ty.
- Bootstrap ARI có thể thấp ở đuôi phân phối vì mẫu mảng-quý nhỏ.
