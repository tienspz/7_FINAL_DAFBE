# Báo cáo 2 — Event study quanh công bố AI

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.11` sinh lúc `2026-12-06T07:09:36Z`.

Nguồn: `web/public/data/ml_models.json` → `event_study`.
Benchmark chính `SPY`, market model `market_model_ols`, cửa sổ ước lượng [-120; -21].

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._

## 1. CAR theo cửa sổ sự kiện

| Cửa sổ | n | CAR trung bình | Trung vị | % phiên dương | CI 95% (bootstrap) | p placebo | Holm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `-1,+1` | 18 | +1,53% | +0,96% | 66,7% | [-0,45%; +3,47%] | 0,0040 | 0,012 |
| `-5,+5` | 18 | +0,32% | -1,51% | 44,4% | [-2,56%; +3,36%] | 0,2927 | 0,585 |
| `0,+20` | 18 | -0,14% | -1,55% | 33,3% | [-3,60%; +3,85%] | 0,4196 | 0,585 |

Placebo: 1000 lần rút ngày ngẫu nhiên cùng mã, p một phía; CI: bootstrap_percentile 2000 lần (seed 20261109).

## 2. Tập sự kiện không chồng lấn

Quy tắc: `greedy_keep_earliest_pairwise_gap_above_separation`, khoảng tách 20 phiên → giữ 13/18 sự kiện.

| Cửa sổ | n | CAR trung bình | Trung vị | % phiên dương | CI 95% | p placebo | Holm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `-1,+1` | 13 | +1,66% | +1,45% | 61,5% | [-0,77%; +4,08%] | 0,0070 | 0,021 |
| `-5,+5` | 13 | -0,39% | -2,14% | 38,5% | [-3,70%; +3,10%] | 0,5724 | 1,000 |
| `0,+20` | 13 | -1,50% | -1,38% | 30,8% | [-5,23%; +1,91%] | 0,7512 | 1,000 |

## 3. Độ nhạy theo quy ước ngày sự kiện

Dời sự kiện thêm một phiên: `shift_event_one_trading_session_forward`. CAR `-1,+1` same-day +1,53% (p 0,0040) → next-session -0,46% (p 0,7962); chênh -1,99%. Kết luận: `sensitive` — Kết quả đổi dấu hoặc mất ý nghĩa khi dời ngày sự kiện một phiên; không nên đọc kết quả same-day như một phát hiện độc lập.

| Cửa sổ | n | CAR trung bình | Trung vị | % phiên dương | CI 95% | p placebo | Holm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `-1,+1` | 18 | -0,46% | -0,55% | 44,4% | [-1,65%; +0,71%] | 0,7962 | 1,000 |
| `-5,+5` | 18 | -0,44% | -2,14% | 44,4% | [-3,24%; +2,43%] | 0,5754 | 1,000 |
| `0,+20` | 18 | +0,27% | -0,44% | 44,4% | [-3,08%; +3,97%] | 0,3047 | 0,914 |

## 4. Độ nhạy theo benchmark

Benchmark thay thế `QQQ`: CAR `-1,+1` +0,99% (p 0,0190), chênh so với benchmark chính -0,54%; cùng dấu: có.

| Cửa sổ | n | CAR trung bình | Trung vị | % phiên dương | CI 95% | p placebo | Holm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `-1,+1` | 18 | +0,99% | +0,97% | 61,1% | [-0,76%; +2,74%] | 0,0190 | 0,057 |
| `-5,+5` | 18 | -0,88% | -2,23% | 38,9% | [-3,48%; +1,86%] | 0,7842 | 1,000 |
| `0,+20` | 18 | -0,78% | -1,48% | 27,8% | [-4,40%; +3,49%] | 0,6224 | 1,000 |

## 5. Tổng hợp theo nhóm sự kiện

Chỉ để mô tả; mỗi nhóm 1–10 sự kiện nên CI rất rộng, không kiểm định riêng.

| Nhóm | Số sự kiện | CAR `-1,+1` trung bình | CI 95% |
| --- | --- | --- | --- |
| `infrastructure` | 3 | +2,11% | [-0,04%; +6,08%] |
| `model_launch` | 10 | +0,93% | [-2,15%; +4,06%] |
| `partnership` | 2 | +1,30% | [+0,51%; +2,10%] |
| `platform_launch` | 1 | +0,81% | [—; —] |
| `product_launch` | 2 | +4,24% | [+1,45%; +7,03%] |

## 6. Danh sách sự kiện

| Ngày công bố | Ngày giao dịch | Mã | Nhóm | CAR `-1,+1` | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| 2023-01-23 | 2023-01-23 | MSFT | partnership | +0,51% | ok |
| 2023-02-06 | 2023-02-06 | GOOGL | model_launch | +1,10% | ok |
| 2023-03-16 | 2023-03-16 | MSFT | product_launch | +7,03% | ok |
| 2023-12-06 | 2023-12-06 | GOOGL | model_launch | +5,21% | ok |
| 2024-02-15 | 2024-02-15 | GOOGL | model_launch | -4,61% | ok |
| 2024-05-20 | 2024-05-20 | MSFT | product_launch | +1,45% | ok |
| 2024-12-11 | 2024-12-11 | GOOGL | model_launch | +9,66% | ok |
| 2025-05-06 | 2025-05-06 | GOOGL | model_launch | -6,61% | ok |
| 2025-05-19 | 2025-05-19 | MSFT | platform_launch | +0,81% | ok |
| 2025-10-28 | 2025-10-28 | MSFT | partnership | +2,10% | ok |
| 2025-11-18 | 2025-11-18 | GOOGL | model_launch | +6,75% | ok |
| 2026-01-26 | 2026-01-26 | MSFT | infrastructure | +6,08% | ok |
| 2026-05-19 | 2026-05-19 | GOOGL | model_launch | -2,44% | ok |
| 2026-05-20 | 2026-05-20 | GOOGL | model_launch | -2,98% | ok |
| 2026-06-22 | 2026-06-22 | MSFT | infrastructure | -0,04% | ok |
| 2026-07-20 | 2026-07-20 | MSFT | infrastructure | +0,29% | ok |
| 2026-08-13 | 2026-08-13 | GOOGL | model_launch | -0,70% | ok |
| 2026-09-15 | 2026-09-15 | GOOGL | model_launch | +3,87% | ok |

## 7. Hạn chế ghi trong artifact

- Chỉ tương quan quanh sự kiện; không phải nhân quả hay khuyến nghị đầu tư.
- n=18 sự kiện dùng được, cửa sổ CAR chồng lấn nên các quan sát không độc lập; tập không chồng lấn chỉ còn một phần và được báo cáo riêng.
- Market model một nhân tố (SPY) bỏ qua beta biến thiên và tin tức ngành.
- Cửa sổ [0,+20] dài, dễ hấp thụ các sự kiện khác; đây là phân tích exploratory.
- Placebo chỉ so sánh với phân bố CAR của chính hai mã này, không phải kiểm định nhân quả.
- p đã hiệu chỉnh Holm cho 3 cửa sổ, nhưng vẫn chưa hiệu chỉnh cho các phân tích khác trong dự án.
- Ngày sự kiện là phiên đầu tiên sau published_date; nếu tin công bố sau giờ đóng cửa, phản ứng thực tế ở phiên kế tiếp. Xem sensitivity.next_session.
- Khoảng tin cậy 95% bootstrap cho CAR trung bình; nếu khoảng chứa 0 thì chưa đủ bằng chứng về phản ứng dương.
- Category aggregate có n rất nhỏ (1-10 sự kiện/nhóm); chỉ để mô tả, không kiểm định.
