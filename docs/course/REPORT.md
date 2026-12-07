# Báo cáo đồ án — AICOR

Nhãn khoá dữ liệu: **`course-v20261204.7`** · dữ liệu tính đến `2026-12-04` · artifact `v20261204.15` sinh lúc `2026-12-07T03:35:36Z` (run `run_20261207T033331Z_e93e7aa4`).

_Tệp này được sinh tự động bằng `python -m scripts.build_reports`; không sửa tay._ Mọi con số trong báo cáo này được đọc từ `data/verified/manifest.json`, `web/public/data/manifest.json` và `web/public/data/ml_models.json`; chi tiết theo từng mô hình nằm trong `reports/`.

## 1. Giới thiệu và câu hỏi nghiên cứu

AICOR là một đồ án môn học về việc đọc dữ liệu tài chính công khai của hai công ty niêm yết tại Mỹ (MSFT, GOOGL) song song với các công bố liên quan đến AI của chính họ. Đồ án đặt bốn câu hỏi đo được: dữ liệu quý có dự báo được doanh thu quý tới tốt hơn baseline đơn giản hay không; chi tiêu cho R&D và capex của quý trước có liên hệ với tăng trưởng quý sau hay không; ngày công bố AI có rơi vào các phiên giao dịch bất thường nhiều hơn ngẫu nhiên hay không; và các mảng kinh doanh có tạo thành những nhóm có hồ sơ tài chính giống nhau hay không.

Kết quả được trình bày như một bài tập đo lường, không phải một khuyến nghị đầu tư. Đồ án giữ bốn model card cố định và luôn so mỗi mô hình với một baseline rẻ hơn, dễ giải thích hơn, để câu trả lời trung thực có thể là “mô hình không thắng baseline”.

### Khung GQM

| Câu hỏi | Mục tiêu đo | Chỉ số quyết định | Cách đọc | Nguồn trong artifact |
| --- | --- | --- | --- | --- |
| RQ1 — Dự báo doanh thu quý tới | So challenger với baseline rẻ nhất trên cùng điểm đánh giá | `MAE (log)`, `RMSE (log)`, `MAPE` | Chỉ coi là thắng khi MAE thấp hơn baseline tốt nhất | `ml_models.json` → `forecast.model.metrics`, `model.baselines` |
| RQ2 — Đầu tư quý trước và tăng trưởng quý sau | Đo sức dự báo của Lasso so với persistence và trung bình mẫu | `MAE` tăng trưởng (điểm %), `skill_vs_persistence`, độ chính xác hướng | Hệ số chỉ đọc hướng liên hệ, không đọc như hiệu ứng nhân quả | `ml_models.json` → `growth_analysis.metrics`, `.baseline`, `.coefficients` |
| RQ3 — Ngày công bố AI và ngày bất thường | Đo CAR quanh ngày công bố và mức trùng với cờ bất thường | CAR `-1,+1`, CI bootstrap, p hoán vị, Holm, hit rate, lift | n nhỏ; đọc kèm độ nhạy ngày sự kiện và baseline \|return\| | `ml_models.json` → `event_study.summary`, `.placebo`, `anomalies.event_overlap` |
| RQ4 — Hồ sơ các mảng kinh doanh | Kiểm tra cấu trúc nhóm của quan sát mảng-quý | silhouette, kích thước cụm, ARI bootstrap và phân vị 5% | Chỉ mô tả; ARI thấp nghĩa là cách chia không ổn định | `ml_models.json` → `segment_clusters.silhouette`, `.stability` |

## 2. Related work

Đồ án đứng trên bốn nhánh tài liệu. Thứ nhất là event study trong tài chính (MacKinlay, 1997): lợi suất bất thường được tính bằng mô hình thị trường ước lượng trên một cửa sổ trước sự kiện, rồi cộng dồn thành CAR trong cửa sổ sự kiện. Cách làm ở đây theo đúng khung đó, với placebo và bootstrap để tránh đọc quá mức một con số CAR dương.

Thứ hai là thực hành đánh giá dự báo chuỗi thời gian (Hyndman & Athanasopoulos, *Forecasting: Principles and Practice*): luôn so với naive/persistence, dùng rolling origin thay vì một lần chia train-test, và báo cáo nhiều thước đo sai số vì mỗi thước đo phạt một kiểu lỗi khác nhau. Đồ án áp dụng nguyên tắc “baseline trước, mô hình sau”.

Thứ ba là phát hiện bất thường bằng Isolation Forest (Liu, Ting & Zhou, 2008) — phương pháp không giám sát, gắn cờ theo mật độ cô lập chứ không theo nhãn sự kiện. Vì vậy đồ án so nó với baseline ngưỡng |return| đơn giản và dùng kiểm định hoán vị thay vì coi cờ là “phát hiện”.

Thứ tư là tính ổn định của phân cụm (Hennig, 2007) và văn hoá model card (Mitchell et al., 2019): một cách chia cụm chỉ đáng báo cáo khi lặp lại được trên các mẫu bootstrap, và mỗi mô hình cần nói rõ nó dùng để làm gì, đo bằng gì, và thất bại ở đâu. Tài liệu về phản ứng của giá cổ phiếu trước tin công bố AI còn nhiều kết quả trái chiều, nên đồ án chỉ báo cáo hiệp biến quanh ngày công bố trong mẫu của mình.

## 3. Dữ liệu và provenance

Hai công ty (MSFT, GOOGL) với 38/38 quý tài chính kỳ vọng (19 quý mỗi công ty), 18 sự kiện công bố AI, 6.040 dòng giá và 461 dòng doanh thu theo mảng. Số dòng đầy đủ theo bảng:

| Bảng | Số dòng |
| --- | --- |
| `ai_events` | 18 |
| `facts` | 4.677 |
| `filings` | 48 |
| `financial_quarters` | 38 |
| `ml_anomaly_days` | 152 |
| `ml_event_study_events` | 18 |
| `ml_forecasts` | 2 |
| `prices` | 6.040 |
| `segments` | 461 |

Ô metric thiếu: 0; ô giá trị thấp (bị đánh dấu chứ không xoá): 34; quý bị loại khỏi phân tích: 16; tỷ lệ bản ghi verified 100,0%. Chất lượng liên kết nguồn: `blocked` 0, `broken` 0, `low` 0, `ok` 2.351, `pending` 0, `soft404` 0, `total` 2.351.

Mọi con số trong báo cáo đi qua một đường ống duy nhất: crawler tải dữ liệu thô, pipeline chuẩn hoá và kiểm tra, `scripts.rebuild_ml` sinh `ml_models.json`, và `scripts.build_reports` sinh `reports/` cùng báo cáo này. Bước cuối từ chối chạy nếu manifest verified, manifest web và `ml_models.json` không cùng một snapshot, nên không thể trộn số của hai lần crawl.

## 4. Phương pháp

**4.1 Dự báo doanh thu.** Mục tiêu là log doanh thu quý t+1; protocol `rolling-origin expanding window` với tối thiểu 8 quý train, 6 quý test và gap 1 quý, tổng 12 điểm đánh giá. Ứng viên gồm ridge/lasso ở vài mức alpha; baseline là persistence và trung bình. Điểm publish dùng `growth_persistence`; khoảng 80% lấy từ phân vị thực nghiệm của phần dư ngoài mẫu (coverage backtest 83,3%).

**4.2 Đầu tư và tăng trưởng.** Lasso (`alpha = 0.005`) trên 9 đặc trưng tài chính đã chuẩn hoá, 28 dòng dữ liệu, 14 điểm đánh giá theo rolling origin; baseline là persistence và trung bình tăng trưởng mẫu. Hệ số được đọc như hướng liên hệ trong mẫu.

**4.3 Event study.** Mô hình thị trường OLS (`market_model_ols`) với benchmark `SPY`, cửa sổ ước lượng [-120; -21] phiên và tối thiểu 60 quan sát. Ngày sự kiện là `first_trading_session_on_or_after_published_date`; CAR cộng dồn theo các cửa sổ -1,+1, -5,+5, 0,+20. Suy luận gồm placebo 1000 lần rút ngày ngẫu nhiên cùng mã, CI 95% theo `bootstrap_percentile` với 2000 lần lặp (seed 20261109) và hiệu chỉnh Holm cho nhiều cửa sổ.

**4.4 Bất thường.** `IsolationForest` trên 4 đặc trưng ngày (daily_return, intraday_range, volume_change, volatility_5d), contamination 0.05, 200 cây, seed 20261108. Baseline là `top_abs_daily_return` (top 5% |return| ngày). Mức trùng với sự kiện AI được kiểm bằng hoán vị 10000 lần và so trực tiếp bằng McNemar.

**4.5 Phân cụm.** K-means trên 81 quan sát mảng-quý, 3 đặc trưng, scaler `StandardScaler`; chọn k theo quy tắc `k chọn theo silhouette lớn nhất trong 2..4, yêu cầu mỗi cụm có ít nhất 5 quan sát và không tách một mảng sang nhiều cụm. Độ ổn định bootstrap được báo cáo nhưng không dùng để chọn k.` Độ ổn định được đo bằng ARI trên 200 mẫu bootstrap.

## 5. Kết quả

**5.1 Dự báo doanh thu.** Challenger `revenue_forecast` đạt MAE (log) 0,0209 trên 12 điểm, trong khi baseline tốt nhất đạt 0,0161; kết luận của artifact: `did_not_beat_baselines` — Mô hình không vượt baseline tốt nhất (growth_persistence); điểm dự báo xuất bản dùng baseline, ML chỉ là challenger.

| Mô hình | n | MAE (log) | RMSE (log) | MAPE (%) |
| --- | --- | --- | --- | --- |
| Challenger `revenue_forecast` | 12 | 0,0209 | 0,0270 | 2,06 |
| Baseline `seasonal_naive` | 12 | 0,1726 | 0,1745 | 15,82 |
| Baseline `last_quarter_naive` | 12 | 0,0913 | 0,1011 | 8,64 |
| Baseline `mean_growth_naive` | 12 | 0,0514 | 0,0560 | 4,99 |
| Baseline `growth_persistence` | 12 | 0,0161 | 0,0195 | 1,59 |

Điểm publish kèm khoảng 80%:

| Mã | Quý đích | Dự báo (M$) | Khoảng 80% (M$) | Tăng trưởng YoY |
| --- | --- | --- | --- | --- |
| GOOGL | 2026-Q4 | 141.889,6 | [139.098,7; 144.736,5] | +24,65% |
| MSFT | 2026-Q4 | 96.556,0 | [94.656,8; 98.493,3] | +18,80% |

**5.2 Đầu tư và tăng trưởng.** Lasso đạt MAE 2,36 điểm phần trăm so với 1,71 của persistence (skill -0,3808); độ chính xác hướng 57,1%. Kết luận: `did_not_beat_persistence`.

| Mô hình | n | MAE (điểm %) | RMSE (điểm %) | MAPE (%) |
| --- | --- | --- | --- | --- |
| Lasso (challenger) | 14 | 2,36 | 2,93 | 12,59 |
| Persistence (baseline) | 14 | 1,71 | 2,13 | — |
| Mean growth (baseline) | 14 | 4,45 | 5,34 | — |

**5.3 Event study.** CAR cửa sổ `-1,+1` trung bình +1,53% (CI 95% [-0,45%; +3,47%], p placebo 0,0040, Holm 0,012). Trên tập không chồng lấn còn 13 sự kiện, CAR là +1,66% (CI 95% [-0,77%; +4,08%]). Dời ngày sự kiện thêm một phiên làm CAR `-1,+1` đổi từ +1,53% (p 0,0040) sang -0,46% (p 0,7962), tức kết luận `sensitive`. Đổi benchmark sang `QQQ` cho CAR +0,99% (p 0,0190), cùng dấu: có.

| Tập sự kiện | n | CAR `-1,+1` | CI 95% | p placebo | Holm |
| --- | --- | --- | --- | --- | --- |
| Tập chính (18 sự kiện) | 18 | +1,53% | [-0,45%; +3,47%] | 0,0040 | 0,012 |
| Không chồng lấn | 13 | +1,66% | [-0,77%; +4,08%] | 0,0070 | 0,021 |

**5.4 Bất thường.** Isolation Forest bắt 6/18 sự kiện trong cửa sổ ±1 phiên (kỳ vọng ngẫu nhiên 2,04, lift 2,9471, p 0,0110). Baseline |return| cũng bắt 6/18 (p 0,0311); so trực tiếp, hai bên cùng bắt 5, chỉ Isolation Forest 1, chỉ baseline 1, McNemar p 1,0000 — `not_better_than_naive`.

**5.5 Phân cụm.** K-means chọn k = 3 với silhouette 0,5639 trên 81 quan sát; ARI bootstrap trung bình 0,8450, phân vị 5% 0,4277. Mức phân vị 5% cho thấy cách chia không ổn định như con số trung bình gợi ý.

**5.6 Tóm tắt model card.**

| Model card | Thuật toán | Chỉ số chính | Giá trị | Baseline | Kết luận |
| --- | --- | --- | --- | --- | --- |
| `revenue_forecast` | Ridge | MAE (log) | 0,0209 | 0,0161 | `did_not_beat_baselines` |
| `investment_growth` | Lasso | MAE (growth, pp) | 2,3611 | 1,7100 | `did_not_beat_persistence` |
| `anomaly_detection` | IsolationForest | p (hoán vị) | 0,0110 | 0,0500 | `enriched` |
| `segment_clustering` | KMeans | silhouette | 0,5639 | không có | `descriptive` |

## 6. Thảo luận và threats to validity

Kết quả rõ nhất của đồ án là một kết quả phủ định: với mẫu hiện có, mô hình học máy cho dự báo doanh thu và tăng trưởng không vượt baseline rẻ hơn. Đây không phải thất bại kỹ thuật mà là thông tin về độ lớn dữ liệu: vài chục quý của hai công ty không đủ để một mô hình nhiều tham số chứng minh giá trị ngoài mẫu. Event study cho một CAR dương có ý nghĩa theo placebo nhưng mất ý nghĩa khi dời ngày một phiên, nên chỉ nên đọc như quan sát trong mẫu.

- **Threat nội tại:** alpha được chọn và báo cáo trên cùng các fold, chưa có nested CV; kết quả có thể lạc quan nhẹ so với một quy trình chọn mô hình hoàn toàn tách biệt.
- **Threat ngoại tại:** chỉ hai công ty công nghệ lớn, 19 quý mỗi công ty, một thị trường; không suy rộng cho ngành khác hoặc giai đoạn khác.
- **Threat cấu trúc:** tăng trưởng YoY và mô hình thị trường một nhân tố là quy ước phân tích, không phải phép đo trực tiếp của “tác động AI”.
- **Threat thống kê:** 18 sự kiện, placebo có độ phân giải thô; nhiều cửa sổ và nhiều nhóm nên đã áp Holm, nhưng vẫn không đủ lực để khẳng định hiệu ứng nhỏ.
- **Threat kết luận:** bất kỳ con số nào ở trên cũng có thể đổi khi crawler làm mới dữ liệu; vì vậy nhãn khoá `course-v20261204.7` mới là thứ được trích dẫn, còn artifact version chỉ ghi trong state file.

Đồ án không đưa ra kết luận nhân quả, không coi CAR là tín hiệu giao dịch và không dùng kết quả phân cụm để khuyến nghị phân bổ.

## 7. Kỹ thuật và automation

Toàn bộ số liệu trong báo cáo sinh ra từ ba artifact và hai script, không có bước chép tay:

```bash
python -m scripts.rebuild_ml --check        # ml_models.json khớp snapshot hiện tại
python -m scripts.build_reports --check     # reports/ và báo cáo này khớp artifact
python -m pytest -q                         # bộ kiểm thử backend/pipeline/scripts
```

CI chạy ba job: `python` (compile, kiểm tra báo cáo, test suite), `web` (typecheck, unit test, build, Playwright e2e/a11y) và `retention` (giữ tối thiểu 10 snapshot để rollback). Bước `build_reports --check` là chốt chặn cho kịch bản bot `data-crawl` làm mới snapshot: nếu báo cáo không được sinh lại, CI đỏ ngay thay vì để tài liệu lệch dữ liệu.

Bản thân báo cáo cũng là đầu ra của script: `docs/course/REPORT.md` và `reports/*.md` được ghi bằng cùng một lần chạy, nên phần văn xuôi ở đây không thể “trôi” khỏi bảng số.

## 8. Limitations và future work

- Mẫu nhỏ: 38 quý tài chính, 28 dòng dùng được cho mô hình tăng trưởng, 18 sự kiện AI; mọi kiểm định chỉ có tính minh hoạ quy trình.
- Chưa có nested CV và chưa có kiểm định tiền định (pre-registration) cho lựa chọn alpha.
- Chưa có nhãn sự kiện bất thường độc lập, nên không thể báo cáo precision/recall thật cho phần phát hiện bất thường.
- Phân cụm chỉ dựa trên 81 quan sát mảng-quý; phân vị 5% của ARI cho thấy cần thêm dữ liệu trước khi dùng cách chia này để mô tả chiến lược mảng.
- Hướng mở rộng hợp lý: thêm công ty cùng ngành, kéo dài lịch sử, thử nhiều quy ước ngày sự kiện hơn, và dùng cross-fitting cho bước chọn mô hình — nhưng tất cả đều nằm ngoài phạm vi dữ liệu đã khoá của đồ án.
