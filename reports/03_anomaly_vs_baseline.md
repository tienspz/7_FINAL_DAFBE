# Báo cáo 3 — Bất thường ngày giao dịch vs baseline đơn giản

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-07` · artifact `v20261207.1` sinh lúc `2026-12-08T03:02:40Z`.

Nguồn: `web/public/data/ml_models.json` → `anomalies`.
Mô hình `IsolationForest` (contamination 0.05, 200 cây, seed 20261108); baseline `top_abs_daily_return`.

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._

## 1. Làm giàu quanh sự kiện AI

| Chỉ số | Isolation Forest | Baseline \|return\| |
| --- | --- | --- |
| Số sự kiện trúng (±1 phiên) | 7/18 | 6/18 |
| Tỷ lệ trúng | 38,89% | 33,33% |
| Kỳ vọng ngẫu nhiên | 2,0279 | 2,5060 |
| Lift so với ngẫu nhiên | 3,4519 | 2,3943 |
| p hoán vị | 0,0018 | 0,0314 |

Hoán vị 10000 lần. Kết luận artifact: `enriched` — Ngày công bố AI rơi vào cửa sổ bất thường nhiều hơn ngẫu nhiên có ý nghĩa thống kê (mẫu nhỏ, tham khảo).

## 2. So sánh trực tiếp với baseline

| Ô | Số sự kiện |
| --- | --- |
| Cả hai cùng bắt | 5 |
| Chỉ Isolation Forest bắt | 2 |
| Chỉ baseline bắt | 1 |
| Không bên nào bắt | 10 |
| McNemar p | 1,0000 |

Kết luận: `not_better_than_naive` — Isolation Forest không vượt baseline biến động đơn giản; giá trị của mô hình chỉ là xếp hạng mức bất thường, không phải phát hiện sự kiện.

## 3. Mật độ cờ theo mã

| Mã | Số phiên | Ngày bị gắn cờ | Baseline gắn cờ | Tỷ lệ nền | Khoảng dữ liệu |
| --- | --- | --- | --- | --- | --- |
| GOOGL | 1506 | 76 | 76 | 5,05% | 2020-12-08 → 2026-12-07 |
| MSFT | 1506 | 76 | 76 | 5,05% | 2020-12-08 → 2026-12-07 |

## 4. Từng sự kiện

| Ngày công bố | Mã | Nhóm | IF trúng | Ngày IF | Baseline trúng | Ngày baseline |
| --- | --- | --- | --- | --- | --- | --- |
| 2023-01-23 | MSFT | partnership | không | — | có | 2023-01-20 |
| 2023-02-06 | GOOGL | model_launch | có | 2023-02-07 | có | 2023-02-07 |
| 2023-03-16 | MSFT | product_launch | có | 2023-03-16 | có | 2023-03-16 |
| 2023-12-06 | GOOGL | model_launch | có | 2023-12-07 | có | 2023-12-07 |
| 2024-02-15 | GOOGL | model_launch | không | — | không | — |
| 2024-05-20 | MSFT | product_launch | không | — | không | — |
| 2024-12-11 | GOOGL | model_launch | có | 2024-12-11 | có | 2024-12-10 |
| 2025-05-06 | GOOGL | model_launch | có | 2025-05-07 | có | 2025-05-07 |
| 2025-05-19 | MSFT | platform_launch | không | — | không | — |
| 2025-10-28 | MSFT | partnership | không | — | không | — |
| 2025-11-18 | GOOGL | model_launch | có | 2025-11-19 | không | — |
| 2026-01-26 | MSFT | infrastructure | có | 2026-01-23 | không | — |
| 2026-05-19 | GOOGL | model_launch | không | — | không | — |
| 2026-05-20 | GOOGL | model_launch | không | — | không | — |
| 2026-06-22 | MSFT | infrastructure | không | — | không | — |
| 2026-07-20 | MSFT | infrastructure | không | — | không | — |
| 2026-08-13 | GOOGL | model_launch | không | — | không | — |
| 2026-09-15 | GOOGL | model_launch | không | — | không | — |

## 5. Hạn chế ghi trong artifact

- Contamination cố định 5% là lựa chọn phân tích, không phải ngưỡng thị trường.
- Chỉ 18 sự kiện AI; kiểm định hoán vị có độ phân giải thô.
- Baseline |return| top 5% đạt cùng số sự kiện; không có bằng chứng IF vượt baseline.
- Trùng ngày không hàm ý quan hệ nhân quả hay khuyến nghị giao dịch.
