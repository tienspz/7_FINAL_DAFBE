# Báo cáo 1 — Dự báo doanh thu: baseline vs challenger

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.12` sinh lúc `2026-12-06T07:18:39Z`.

Nguồn: `web/public/data/ml_models.json` → `forecast`, `forecast.model`, `model_cards[id=revenue_forecast]`.

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._

## 1. Điểm dự báo đã xuất bản

Điểm publish vẫn là `growth_persistence`; challenger `ridge_alpha_10` chỉ dùng để so sánh. Khoảng 80% dùng phân vị thực nghiệm của phần dư ngoài mẫu (coverage backtest 83,3%).

| Mã | Quý đích | Thực tế quý gốc (M$) | Dự báo publish (M$) | Khoảng 80% (M$) | Dự báo của challenger (M$) | Nguồn điểm | Tăng trưởng YoY |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | 2026-Q4 | 127.577 | 141.889,6 | [139.098,7; 144.736,5] | 138.832,4 | growth_persistence | +24,65% |
| MSFT | 2026-Q4 | 92.279 | 96.556,0 | [94.656,8; 98.493,3] | 101.181,5 | growth_persistence | +18,80% |

## 2. Chỉ số ngoài mẫu: challenger vs các baseline

Protocol: rolling-origin expanding window, tối thiểu 8 quý train, 6 quý test, gap 1 quý, 12 điểm đánh giá; mục tiêu `yoy_log_growth`.

| Mô hình | n | MAE (log) | RMSE (log) | MAPE (%) | Bias (log) |
| --- | --- | --- | --- | --- | --- |
| Mô hình challenger (`ridge_alpha_10`) | 12 | 0,0209 | 0,0270 | 2,06 | -0,0120 |
| Baseline `seasonal_naive` | 12 | 0,1726 | 0,1745 | 15,82 | -0,1726 |
| Baseline `last_quarter_naive` | 12 | 0,0913 | 0,1011 | 8,64 | -0,0912 |
| Baseline `mean_growth_naive` | 12 | 0,0514 | 0,0560 | 4,99 | -0,0514 |
| Baseline `growth_persistence` | 12 | 0,0161 | 0,0195 | 1,59 | -0,0129 |

Kết luận của artifact: `did_not_beat_baselines` — Mô hình không vượt baseline tốt nhất (growth_persistence); điểm dự báo xuất bản dùng baseline, ML chỉ là challenger.

## 3. Ứng viên đã thử

| Ứng viên | Thuật toán | alpha | MAE (log) | RMSE (log) |
| --- | --- | --- | --- | --- |
| `ridge_alpha_0.01` | Ridge | 0.01 | 0,0255 | 0,0366 |
| `ridge_alpha_0.1` | Ridge | 0.1 | 0,0251 | 0,0333 |
| `ridge_alpha_1` | Ridge | 1.0 | 0,0251 | 0,0285 |
| `ridge_alpha_3` | Ridge | 3.0 | 0,0235 | 0,0266 |
| `ridge_alpha_10` | Ridge | 10.0 | 0,0209 | 0,0270 |
| `lasso_alpha_0.0005` | Lasso | 0.0005 | 0,0226 | 0,0285 |
| `lasso_alpha_0.001` | Lasso | 0.001 | 0,0228 | 0,0264 |
| `lasso_alpha_0.005` | Lasso | 0.005 | 0,0215 | 0,0249 |
| `lasso_alpha_0.01` | Lasso | 0.01 | 0,0249 | 0,0293 |

## 4. Fold đánh giá

| Fold | Train rows | Test rows | Quý test đầu | Quý test cuối | MAE (log) |
| --- | --- | --- | --- | --- | --- |
| 1 | 16 | 2 | 2025-Q1 | 2025-Q1 | 0,0259 |
| 2 | 18 | 2 | 2025-Q2 | 2025-Q2 | 0,0017 |
| 3 | 20 | 2 | 2025-Q3 | 2025-Q3 | 0,0120 |
| 4 | 22 | 2 | 2025-Q4 | 2025-Q4 | 0,0320 |
| 5 | 24 | 2 | 2026-Q1 | 2026-Q1 | 0,0325 |
| 6 | 26 | 2 | 2026-Q2 | 2026-Q2 | 0,0215 |

## 5. Hệ số của mô hình đã chọn

| Biến | Hệ số | CI 95% | Độ ổn định dấu |
| --- | --- | --- | --- |
| `capex_intensity` | +0,0136 | [0,0099; 0,0161] | 1,00 |
| `operating_margin` | +0,0127 | [0,0046; 0,0168] | 1,00 |
| `lag1` | +0,0100 | [0,0033; 0,0133] | 1,00 |
| `lag2` | +0,0070 | [0,0018; 0,0108] | 1,00 |
| `stock_return_quarter` | +0,0065 | [0,0005; 0,0124] | 1,00 |
| `rd_intensity` | +0,0026 | [-0,0041; 0,0077] | 0,00 |
| `cos_next` | -0,0024 | [-0,0084; 0,0033] | 1,00 |
| `ticker_googl` | -0,0022 | [-0,0041; -0,0007] | 1,00 |
| `sin_next` | -0,0015 | [-0,0080; 0,0056] | 1,00 |
| `fcf_margin` | -0,0012 | [-0,0076; 0,0040] | 0,33 |

Hệ số chỉ dùng để đọc hướng liên hệ trong mẫu, không phải hiệu ứng nhân quả.

## 6. Holdout chi tiết

| Mã | Quý | Thực tế (M$) | Dự báo challenger (M$) | Baseline persistence (M$) | Chênh lệch (M$) |
| --- | --- | --- | --- | --- | --- |
| GOOGL | 2025-Q1 | 96.428,0 | 94.696,4 | 94.942,9 | -246,6 |
| MSFT | 2025-Q1 | 76.441,0 | 73.904,6 | 73.315,7 | +588,9 |
| GOOGL | 2025-Q2 | 102.346,0 | 102.419,2 | 100.440,2 | +1.978,9 |
| MSFT | 2025-Q2 | 77.673,0 | 77.464,3 | 77.454,3 | +10,0 |
| GOOGL | 2025-Q3 | 113.828,0 | 112.582,4 | 111.855,0 | +727,4 |
| MSFT | 2025-Q3 | 81.273,0 | 82.329,8 | 82.465,9 | -136,1 |
| GOOGL | 2025-Q4 | 109.896,0 | 104.167,2 | 106.471,1 | -2.303,9 |
| MSFT | 2025-Q4 | 82.886,0 | 83.758,7 | 81.779,6 | +1.979,2 |
| GOOGL | 2026-Q1 | 119.796,0 | 113.466,2 | 117.439,7 | -3.973,5 |
| MSFT | 2026-Q1 | 90.007,0 | 90.970,6 | 90.427,4 | +543,2 |
| GOOGL | 2026-Q2 | 127.577,0 | 124.542,6 | 127.148,1 | -2.605,5 |
| MSFT | 2026-Q2 | 92.279,0 | 94.042,6 | 91.457,6 | +2.584,9 |

## 7. Hạn chế ghi trong artifact

- Chỉ có 19 quý mỗi công ty; mô hình gộp hai công ty để có thêm quan sát.
- Kiểm định rolling-origin một bước, 6 quý cuối; không phải dự báo đa bước.
- Doanh thu quý 4 chưa công bố tại thời điểm chạy nên dự báo là ngoài mẫu thật.
- Chọn alpha và báo cáo trên cùng các fold; chưa có nested CV vì mẫu quá nhỏ.
- Mô hình không vượt baseline carry-forward YoY, nên điểm dự báo xuất bản dùng baseline; ML chỉ là challenger.
