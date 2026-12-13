# ML layer — dự báo trên dữ liệu đang có

Lớp học máy của AICOR chạy **trên kho dữ liệu chuẩn hóa đã publish** (`web/public/data/`), không đọc nguồn mạng và không ghi đè dữ liệu tài chính. Kết quả là một artifact JSON có phiên bản, có SHA-256 cho từng đầu vào, tái lập được bằng một lệnh.

## 1. Đầu vào / đầu ra (data contract)

| Vai trò | Tệp | Ghi chú |
|---|---|---|
| Đầu vào | `financials.json` | 38 quý (19/công ty), metric đã xác minh + `derived_metrics` |
| Đầu vào | `prices/MSFT.json`, `prices/GOOGL.json` | 1.510 phiên/mã (2020-12-01 → 2026-12-04) |
| Đầu vào | `prices/SPY.json`, `prices/QQQ.json` | benchmark cho event study; SPY là chính, QQQ là kiểm tra độ nhạy |
| Đầu vào | `ai_analysis.json` | 18 sự kiện AI đã kiểm chứng bằng chứng |
| Đầu ra | `ml_models.json` | artifact duy nhất frontend/backend đọc |
| Đầu ra | `manifest.json` | thêm key `ml_models`, checksum SHA-256 và row counts |
| Đầu ra | `DataProcessedView/ml_models__*.csv` | bản trải phẳng để kiểm tra bằng Excel |

`ml_models.json` ghi `inputs.sha256` cho 6 tệp đầu vào; acceptance check đối chiếu các hash này với checksum trong manifest. Vì vậy không thể sửa tay một con số ML mà không lộ ra. Schema hiện tại là **2.3**: thêm event study, khoảng tin cậy bootstrap, kiểm tra độ nhạy theo quy ước ngày và benchmark QQQ; các trường cũ của schema 2.1–2.2 vẫn giữ nguyên.

### 1.1. Cấu trúc mã nguồn

| Tệp | Vai trò |
|---|---|
| `pipeline/ml/features.py` | Tạo panel quý, lag và feature; tra cứu theo quý lịch để không rò rỉ thông tin tương lai. |
| `pipeline/ml/models.py` | Ước lượng Ridge/Lasso trên rolling origin, 4 baseline, khoảng dự báo; Isolation Forest + baseline; K-means, silhouette và ARI bootstrap. |
| `pipeline/ml/event_study.py` | Market model OLS, CAR `[-1,+1]`, `[-5,+5]`, `[0,+20]`, placebo, CI bootstrap, sensitivity next-session và benchmark QQQ. |
| `pipeline/ml/runner.py` | Ráp `ml_models.json` schema 2.3: gọi features/models/event-study, ghi `inputs.sha256`, seed và phiên bản thư viện. |
| `pipeline/ml/__init__.py` | Export `build_ml_payload_from_snapshot` cho pipeline và script rebuild. |
| `pipeline/run.py` | Chạy bước ML sau khi ghi dashboard/prices; thêm `ml_models.json` vào manifest. |
| `scripts/rebuild_ml.py` | Tái lập artifact offline; `--check` so artifact hiện tại với bản rebuild mà không ghi file. |
| `tests/test_ml.py` | Kiểm tra contract, tính tái lập, edge case thời gian và các verdict. |

Đầu ra: `web/public/data/ml_models.json` (frontend đọc trực tiếp, backend phục vụ `/api/data/ml_models`), `DataProcessedView/ml_models__*.csv` (bản trải phẳng) và key `ml_models` trong `manifest.json`.

Lớp ML chỉ dùng `numpy 2.4.6`, `pandas 3.0.3` và `scikit-learn 1.8.0` (pin trong `requirements.txt`); không có Deep Learning.

## 2. Bốn mô hình + một event study

Bốn model card vẫn là `revenue_forecast`, `investment_growth`, `anomaly_detection`, `segment_clustering`. Event study là **phân tích bổ sung**, không phải model card thứ năm và không thay đổi điểm dự báo được xuất bản.

### 2.1 Dự báo doanh thu quý tới — `revenue_forecast`

**Bài toán.** Dự báo doanh thu quý `t+1` từ thông tin có tại quý `t`. Mục tiêu không phải log level mà là **tăng trưởng log YoY**:

```text
g(t+1) = log(revenue(t+1)) − log(revenue(t−3))
revenue_hat(t+1) = revenue(t−3) × exp(g_hat(t+1))
```

`revenue(t−3)` là doanh thu cùng quý năm trước, đã biết tại thời điểm dự báo. Nhờ vậy mô hình không phải học lại trend level, và phép biến đổi không dùng thông tin tương lai.

**Đặc trưng.** Log doanh thu quý trước và 2 quý trước; mùa vụ của quý dự báo (sin/cos); R&D intensity; CapEx intensity; biên hoạt động; biên FCF; lợi suất cổ phiếu quý; biến giả công ty.

**Kiểm định.** Rolling-origin expanding window **theo quý**, không phải `TimeSeriesSplit` trên các hàng gộp hai công ty:

- tối thiểu 8 quý huấn luyện;
- 6 fold kiểm định, mỗi fold là quý kế tiếp;
- `gap = 1` quý: fold huấn luyện kết thúc trước quý test ít nhất một quý, để nhãn `t+1` không chồng với đặc trưng của quý test;
- tổng cộng **12 điểm ngoài mẫu** (2 công ty × 6 quý).

Cùng một bộ fold được dùng cho mọi ứng viên Ridge/Lasso và cho cả bốn baseline. α được chọn theo MAE log trung bình trên các fold; sau đó refit trên toàn bộ 30 hàng để tạo dự báo Q4 2026. Vì mẫu quá nhỏ, chưa có nested CV; đây là giới hạn được ghi trong model card.

**Bốn baseline, không phải hai.** Một baseline yếu không chứng minh được mô hình có giá trị:

| Baseline | Quy tắc |
|---|---|
| `seasonal_naive` | Doanh thu quý t+1 = doanh thu cùng quý năm trước (tăng trưởng 0) |
| `last_quarter_naive` | Doanh thu quý t+1 = doanh thu quý t |
| `mean_growth_naive` | Tăng trưởng YoY t+1 = trung bình tăng trưởng trong tập train |
| `growth_persistence` | Tăng trưởng YoY t+1 = tăng trưởng YoY hiện tại của quý t |

`growth_persistence` là baseline mạnh nhất và là **điểm dự báo được xuất bản**. Đây là quyết định có chủ đích: khi mô hình ML thua baseline trên chính giao thức của nó, xuất bản mô hình thua là sai về mặt kỹ thuật.

**Khoảng dự báo.** Dùng phân vị thực nghiệm 80% của `|residual|` ngoài mẫu trong log space (`method="higher"`), không giả định phân phối chuẩn. Khoảng được tính từ phần dư của **baseline carry-forward** — đúng mô hình được xuất bản — và coverage backtest được báo cáo thay vì tuyên bố 80% trên lý thuyết.

**Kết quả trên bộ số liệu khoá `course-v20261204.7`:**

| Hạng mục | Kết quả |
|---|---|
| Baseline được chọn | `growth_persistence`: MAE log **0,016073**; MAPE **1,59%**; R² log **0,9863** |
| ML challenger | Ridge α=10: MAE log **0,020929**; MAPE **2,06%**; skill so với baseline **−30,21%** |
| Verdict | `did_not_beat_baselines` — ML không vượt baseline tốt nhất |
| Dự báo Q4 2026 MSFT | **96.556 M$** (khoảng 80%: 94.657–98.493); YoY +18,8% |
| Dự báo Q4 2026 GOOGL | **141.890 M$** (khoảng 80%: 139.099–144.737); YoY +24,65% |
| ML challenger Q4 2026 | MSFT 101.181 M$; GOOGL 138.832 M$ — chỉ hiển thị để đối chiếu |
| Coverage backtest | **83,33%** (12 điểm) |

MAE log theo 6 fold của ML: 0,0259 / 0,0017 / 0,0120 / 0,0320 / 0,0325 / 0,0215. Fold 2025-Q2 gần như hoàn hảo, nhưng fold 2025-Q4 và 2026-Q1 lệch hơn baseline; dao động này là lý do phải báo cả phân phối theo fold.

**Vì sao không ép ML thắng?** Với 19 quý/công ty, tăng trưởng YoY gần như random walk. Baseline carry-forward học đúng một tham số duy nhất (giữ nguyên tăng trưởng hiện tại), trong khi Ridge phải ước lượng 11 hệ số từ 30 hàng. Trên 12 điểm kiểm định, việc thêm CapEx/margin/stock return không tạo ra tín hiệu đủ mạnh để bù phương sai ước lượng. Kết quả âm này là bằng chứng hữu ích, không phải lỗi cần che.

### 2.2 Đầu tư quý trước → tăng trưởng quý sau — `investment_growth`

- **Bài toán**: `RevenueGrowthYoY(t+1)` có được giải thích tốt hơn persistence (`RevenueGrowthYoY(t)`) không?
- **Đặc trưng**: tăng trưởng doanh thu hiện tại, tăng trưởng R&D/CapEx, các tỷ trọng, biên, lợi suất cổ phiếu, biến giả công ty.
- **Kiểm định**: cùng giao thức rolling-origin expanding window, 7 quý, 14 điểm sau khi trừ độ trễ YoY.
- **Kết quả**: Lasso α=0,005; MAE **2,361 pp** so với persistence **1,710 pp**; skill **−38,08%**; đúng hướng **57,14%**. Verdict `did_not_beat_persistence`.
- **Mục đích**: đọc **hướng liên hệ** qua hệ số chuẩn hóa; không dùng mô hình này để dự báo.

Hệ số dương lớn nhất trong mẫu: CapEx intensity, biên hoạt động, log doanh thu quý trước và 2 quý trước. Đây là liên hệ thống kê, không phải nhân quả; hệ số không ổn định qua các fold vì n rất nhỏ.

### 2.3 Ngày bất thường quanh sự kiện AI — `anomaly_detection`

- **Đặc trưng ngày**: lợi suất, biên độ trong ngày `(high−low)/close`, thay đổi log khối lượng, độ biến động 5 phiên.
- **Mô hình**: `IsolationForest(n_estimators=200, contamination=0.05, random_state=seed)` fit riêng cho từng mã trên 1.505 phiên.
- **Kiểm định làm giàu**: mỗi sự kiện AI ánh xạ vào phiên giao dịch gần nhất; "trúng" nếu trong cửa sổ ±1 phiên có ngày bị gắn cờ. So sánh với phân phối hoán vị 10.000 lần.
- **Baseline bắt buộc**: top 5% `|daily return|`. Kết quả: Isolation Forest **6/18**, baseline cũng **6/18**; McNemar **p = 1,0** → `not_better_than_naive`. Permutation p của IF là 0,0112, nhưng không đủ để nói IF tốt hơn baseline đơn giản.
- **Diễn giải**: giá trị của IF là xếp hạng mức bất thường, không phải phát hiện sự kiện nhân quả. n=18 sự kiện là mẫu rất nhỏ.

### 2.4 Phân nhóm mảng kinh doanh — `segment_clustering`

- **Quan sát**: mảng × quý có đủ tăng trưởng YoY và tỷ trọng doanh thu (81 quan sát).
- Chỉ dùng segment `comparable=true`; hàng `quality_flag=low` chỉ được giữ khi là Q4 suy ra từ 10-K (`derived=true`), đồng bộ quality mode B.
- **Đặc trưng**: tăng trưởng YoY, tỷ trọng doanh thu, log10 doanh thu; chuẩn hóa `StandardScaler`.
- **Chọn k**: silhouette lớn nhất trong `2..4`, yêu cầu mỗi cụm ≥ 5 quan sát **và không tách một mảng sang nhiều cụm**.
- **Kết quả**: `k=3`, silhouette **0,5639**; bootstrap ARI **0,845** (200 lần, p05 0,428) — cụm ổn định vừa phải, không phải bằng chứng nhân quả.
- **Đóng góp tăng trưởng**: `(doanh thu cuối − đầu) / (doanh thu hợp nhất cuối − đầu)` cho từng mảng; trong mỗi công ty các đóng góp cộng lại xấp xỉ 1.

### 2.5 Event study quanh sự kiện AI — phân tích bổ sung

- **Câu hỏi**: quanh ngày công bố sự kiện AI, cổ phiếu MSFT/GOOGL có abnormal return lũy kế (CAR) khác 0 so với market model không? Đây là **tương quan quanh sự kiện**, không phải nhân quả.
- **Market model**: `R_i,t = α + β·R_SPY,t + ε`, OLS trên cửa sổ `[-120,-21]` phiên; cửa sổ ước lượng kết thúc 21 phiên trước sự kiện nên return trong event window không tham gia fit.
- **Event day**: phiên giao dịch đầu tiên sau `published_date`. Vì dữ liệu sự kiện chỉ có ngày, không có giờ, artifact chạy thêm **sensitivity next-session** (dời một phiên) để mô phỏng tin công bố sau giờ đóng cửa.
- **Cửa sổ CAR**: `[-1,+1]`, `[-5,+5]`, `[0,+20]`; placebo 1.000 lần rút ngày ngẫu nhiên cùng mã, p một phía, Holm cho 3 cửa sổ.
- **Khoảng tin cậy**: bootstrap percentile 2.000 lần cho CAR trung bình; CI 95% được báo cáo trong artifact và UI.
- **Kết quả trên bộ số liệu khoá `course-v20261204.7`**: 18/18 sự kiện dùng được. CAR `[-1,+1]` trung bình **+1,53%**, trung vị +0,96%, 66,7% dương; placebo p = **0,004**, Holm = **0,012**; CI 95% **[-0,45%; +3,47%]**. Tập không chồng lấn 13/18 sự kiện: CAR trung bình +1,66%, p = 0,007, Holm = 0,021.
- **Độ nhạy**: dời sự kiện thêm một phiên, CAR `[-1,+1]` đổi thành **−0,46%**, p = **0,796**, Holm = 1,0. Vì vậy kết quả same-day **không robust** với quy ước ngày; phải đọc cả hai cột và không coi p = 0,004 là phát hiện độc lập.
- **Benchmark QQQ**: CAR trung bình +0,99%, p = 0,019, cùng dấu với SPY nhưng nhỏ hơn; không thay đổi kết luận thận trọng.
- **Category aggregate**: chỉ để mô tả; mỗi nhóm 1–10 sự kiện, CI rất rộng, không kiểm định riêng.

## 3. Kết quả trên bộ số liệu khoá `course-v20261204.7`

| Hạng mục | Kết quả | Diễn giải |
|---|---|---|
| Dự báo doanh thu | Baseline carry-forward: MAE log 0,0161; MAPE 1,59%; coverage 83,33% | **Được chọn làm điểm dự báo**; ML Ridge α=10 kém hơn 30,21% |
| Dự báo 2026-Q4 | MSFT 96.556 M$ [94.657; 98.493]; GOOGL 141.890 M$ [139.099; 144.737] | Khoảng 80% từ phần dư baseline; Q4 chưa công bố nên là dự báo ngoài mẫu thật |
| Đầu tư → tăng trưởng | Lasso α=0,005; MAE 2,361 pp so với persistence 1,710 pp; đúng hướng 57,14% | **Không vượt baseline** → chỉ đọc hệ số, không dùng dự báo |
| Bất thường / sự kiện AI | IF 6/18; baseline lợi suất tuyệt đối 6/18; McNemar p=1,0; permutation p=0,0112 | **Không tốt hơn baseline**; chỉ dùng để xếp hạng bất thường |
| Phân cụm mảng | k=3, silhouette 0,5639, 81 quan sát, ARI bootstrap 0,845 | Trụ cột (Google Services), động cơ tăng trưởng (Cloud + các mảng MSFT), mảng nhỏ (Other Bets) |
| Event study | CAR [-1,+1] +1,53%, CI 95% [-0,45%; +3,47%], placebo p=0,004; next-session −0,46%, p=0,796 | **Exploratory, không robust theo quy ước ngày**; không phải tín hiệu giao dịch |

Các fold dự báo của ML có MAE log lần lượt 0,0259 / 0,0017 / 0,0120 / 0,0320 / 0,0325 / 0,0215. Artifact báo cả phân phối theo fold, không chỉ một con số tổng.

## 4. Vì sao không dùng foundation model thời gian

Đã tham khảo các mô hình zero-shot hiện đại: **Chronos** (Ansari et al., 2024), **TimesFM** (Das et al., 2024) và **Moirai** (Woo et al., 2024). Chúng rất mạnh khi có hàng trăm đến hàng nghìn chuỗi, hoặc một chuỗi dài với mùa vụ rõ. Ở đây:

- chỉ có 19 quý/công ty, 30 hàng sau lag, 12 điểm kiểm định;
- chuỗi là doanh thu quý của **một** công ty, không phải panel lớn;
- mục tiêu là tăng trưởng YoY, gần random walk; pretraining trên web-scale không bổ sung thông tin về Microsoft/Alphabet 2025–2026;
- mô hình foundation cần runtime/weights lớn, khó tái lập offline trong CI và khó giải thích từng hệ số.

Vì vậy lựa chọn đúng là mô hình tuyến tính nhỏ + baseline mạnh + kiểm định trung thực. Khi có ≥ 40 quý/công ty hoặc panel nhiều công ty, mới nên thử gradient boosting có kiểm soát, hierarchical model hoặc fine-tune foundation model. Đây là kết luận từ việc so sánh độ phù hợp của phương pháp, không phải từ việc chạy thử các mô hình đó trên 19 quý.

## 5. Cách chạy và tái lập

```bash
# Sinh artifact từ snapshot đã publish, cập nhật checksum trong manifest
python -m scripts.rebuild_ml

# Kiểm tra artifact hiện tại có khớp bản rebuild không (không ghi file)
python -m scripts.rebuild_ml --check

# Pipeline đầy đủ: bước ML chạy sau khi ghi 7 tệp dashboard + prices
python -m pipeline.run --mode full

# Contract offline (không crawl nguồn)
python -c "from scripts.acceptance_check import contract_checks; print(contract_checks())"
```

Backend phục vụ artifact qua `GET /api/data/ml_models` (đối chiếu SHA-256 với manifest như mọi dataset khác). Frontend đọc qua `useMLModels()` với fallback tệp tĩnh `/data/ml_models.json`.

## 6. Vì sao thiết kế như vậy

- **Không random split**: dữ liệu quý có thứ tự; random split sẽ để mô hình "nhìn thấy tương lai".
- **Rolling-origin theo quý, không theo hàng**: gộp hai công ty rồi split theo row sẽ để quý của MSFT rò rỉ sang quý của GOOGL. Mỗi fold ở đây là một quý lịch.
- **Gap 1 quý**: nhãn `t+1` của tập train không được chồng với đặc trưng của quý test.
- **Bốn baseline**: baseline yếu không chứng minh được giá trị; carry-forward YoY là chuẩn phải vượt.
- **Chọn mô hình xuất bản theo bằng chứng**: ML thua baseline thì baseline được xuất bản; ML vẫn nằm trong artifact như challenger.
- **Khoảng tin cậy thực nghiệm**: phân vị của |residual|, báo coverage thay vì giả định chuẩn.
- **Ghi lại cả thất bại**: growth analysis và anomaly đều có verdict âm tính, thay vì ẩn đi.
- **Mọi thứ có hash**: đầu vào, seed, phiên bản thư viện và snapshot đều nằm trong artifact.
- **Event study tách khỏi model card**: không thêm mô hình thứ năm, không đổi điểm dự báo; kết quả chỉ là tương quan quanh sự kiện và có sensitivity theo quy ước ngày.

## 7. Giới hạn

- 19 quý/công ty; sau lag và target còn 30 hàng huấn luyện, 12 điểm kiểm định. Đây là mẫu nhỏ, không đủ để tuyên bố mô hình "tốt" nói chung.
- Chọn α và báo cáo trên cùng các fold; chưa có nested CV vì mẫu quá nhỏ.
- Khoảng tin cậy dùng phân vị thực nghiệm trên 12 điểm; đây là xấp xỉ, chưa phải conformal prediction có bảo đảm.
- Baseline `growth_persistence` dùng tăng trưởng YoY hiện tại; nếu tăng trưởng đổi chế độ đột ngột, baseline sẽ chậm thích nghi.
- Isolation Forest gắn nhãn theo `contamination=5%` — đổi ngưỡng sẽ đổi số ngày bất thường và p-value.
- Kiểm định sự kiện AI có 18 điểm dữ liệu; p-value chỉ nên đọc như tín hiệu tham khảo.
- **Event study rất nhạy với quy ước ngày**: dời sự kiện một phiên đổi CAR [-1,+1] từ +1,53% thành −0,46% và p từ 0,004 thành 0,796. Dữ liệu sự kiện chỉ có `published_date`, không có giờ công bố, nên không phân biệt được tin trước/sau giờ đóng cửa.
- **CI 95% của CAR [-1,+1] chứa 0** ([-0,45%; +3,47%]); p placebo một phía không đủ để kết luận có phản ứng dương. Phải đọc CI và sensitivity cùng lúc.
- Placebo chỉ một phía (chỉ kiểm tra phản ứng dương), chưa hiệu chỉnh cho toàn bộ phân tích trong dự án; QQQ chỉ là kiểm tra độ nhạy, không thay thế SPY.
- Category aggregate có 1–10 sự kiện/nhóm; không dùng để suy rộng hay kiểm định.
- K-means trên 81 quan sát mảng-quý; các quý của cùng một mảng không độc lập hoàn toàn.
- MSFT đổi cấu trúc mảng năm 2026 và có điều chỉnh phân loại giữa các mảng; tăng trưởng mảng có thể phản ánh tái phân loại, không chỉ tăng trưởng hữu cơ.

## 8. Hướng nâng cấp

1. **Dữ liệu dài hơn**: kéo lịch sử 2015–2021 để có ≥ 40 quý/công ty; khi đó mới nên thử SARIMAX, gradient boosting có kiểm soát hoặc hierarchical model.
2. **Panel nhiều công ty**: nếu có 50–100 công ty cùng ngành, thử pooled/global model hoặc fine-tune foundation model; khi đó mới có đủ chuỗi để zero-shot có ý nghĩa.
3. **Khoảng tin cậy tốt hơn**: conformal prediction theo rolling origin thay cho phân vị thực nghiệm.
4. **Đặc trưng tần suất cao**: nowcast doanh thu quý bằng dữ liệu giá/khối lượng tháng và chỉ số cloud (nếu có nguồn hợp lệ), tránh dùng dữ liệu tương lai.
5. **Kiểm soát drift**: lưu mọi lần rebuild, so sánh phân phối phần dư và hệ số giữa các snapshot; cảnh báo khi hệ số đổi dấu.
6. **SHAP / PDP** cho mô hình cây nếu chuyển sang gradient boosting, kèm ràng buộc giải thích.
7. **Kiểm định đa giả thuyết** cho nhóm mô hình/ngưỡng contamination, tương tự Holm đang dùng cho BT1–BT5.
8. **Backtest registry**: bảng cố định các mốc dự báo (2023-Q1 → 2026-Q3) để mọi thay đổi mô hình được chấm trên cùng một bộ điểm.
9. **Event study — giờ công bố**: thêm `published_time`/`after_close` vào schema sự kiện để chọn đúng phiên; nếu chưa có, giữ bảng sensitivity same-day/next-session như hiện tại.
10. **Event study — inference**: bổ sung p-value hai phía và bootstrap cho từng cửa sổ; hiện tại placebo chỉ một phía.
11. **Event study — benchmark**: QQQ đã có; có thể thêm sector ETF hoặc market model hai nhân tố khi có dữ liệu.

## 9. Tham khảo

- Hyndman & Athanasopoulos, *Forecasting: Principles and Practice* (3rd ed.) — https://otexts.com/fpp3/
- Makridakis, Spiliotis & Assimakopoulos (2018), *Statistical and Machine Learning forecasting methods: Concerns and ways forward*, PLOS ONE — https://doi.org/10.1371/journal.pone.0194889
- Makridakis et al. (2022), *M5 accuracy competition: Results, findings, and conclusions*, International Journal of Forecasting — https://doi.org/10.1016/j.ijforecast.2021.11.013
- Alexandrov et al. (2022), *Forecast evaluation for data scientists: common pitfalls and best practices*, Data Mining and Knowledge Discovery — https://link.springer.com/article/10.1007/s10618-022-00894-5
- scikit-learn, *Time series* — https://scikit-learn.org/stable/common_pitfalls.html
- Stankeviciute, Alaa & van der Schaar (2021), *Conformal Time-series Forecasting* — https://arxiv.org/abs/2107.00363
- Ansari et al. (2024), *Chronos: Learning the Language of Time Series* — https://arxiv.org/abs/2403.07815
- Das et al. (2024), *A decoder-only foundation model for time-series forecasting* (TimesFM) — https://arxiv.org/abs/2310.10688
- Woo et al. (2024), *Unified Training of Universal Time Series Forecasting Transformers* (Moirai) — https://arxiv.org/abs/2402.02592
- scikit-learn, *IsolationForest* — https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html
- scikit-learn, *silhouette_score* — https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html
