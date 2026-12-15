# Cron ngoài cho snapshot (cron-job.org)

GitHub Actions không chạy đủ lịch `schedule` cho repo công khai: đo từ 2026-11-08 đến 2026-12-01 trên
workflow `data-crawl.yml`, lịch cũ `17 * * * *` chỉ tạo ra **3,09 run/ngày**, gap giữa hai lần chạy có
median **7,9 giờ**, p90 **11,5 giờ**, max **21 giờ**, và 9,9% run lỗi. Vì vậy workflow hiện chỉ cam kết
**2 slot/ngày** (`17 22` và `17 13` UTC); muốn dữ liệu mới hơn thì dùng cron ngoài dưới đây.

Cách xử lý: một cron bên ngoài gọi GitHub mỗi 60 phút và trigger workflow **watchdog** bằng
`workflow_dispatch` (workflow `data-watchdog.yml`, ref `main`). Watchdog cũng nhận
`repository_dispatch` event `check-freshness` cho các tích hợp khác. Nó đọc snapshot đã publish; chỉ khi
snapshot cũ hơn **14 giờ** và không có crawl nào đang chạy/queued nó mới dispatch `data-crawl.yml` với
`force_commit=true`. Vì vậy job ngoài không tạo một crawl đầy đủ mỗi giờ, nhưng vẫn bảo đảm snapshot không bị
bỏ quên khi lịch `schedule` của GitHub im lặng.

## Dịch vụ đã chọn

**cron-job.org** — miễn phí toàn bộ (không cần thẻ), không giới hạn số job theo chính sách fair use, chạy được
mỗi phút, hỗ trợ **POST + header tùy biến + body JSON**, có test run và lịch sử 50 lần chạy gần nhất kèm
response. Giới hạn cần biết: timeout 30 giây/lần, chỉ đọc 64 KB response, job tự tắt sau hơn 25 lần lỗi liên
tiếp, REST API mặc định 100 request/ngày. (Nguồn: <https://cron-job.org/en/faq>, <https://docs.cron-job.org/rest-api.html>.)

Yêu cầu của GitHub dispatch chỉ mất ~0,3 giây và trả `204`, nên các giới hạn trên không ảnh hưởng.

## Job cần tạo

| Trường | Giá trị |
|---|---|
| Title | `AICOR hourly snapshot refresh` |
| URL | `https://api.github.com/repos/tienspz/7_FINAL_DAFBE/actions/workflows/data-watchdog.yml/dispatches` |
| Method | `POST` |
| Schedule | mỗi giờ, phút `0`, timezone `UTC` (`hours = [-1]`, `minutes = [0]`) |
| Header `Authorization` | `Bearer <GitHub fine-grained PAT>` |
| Header `Accept` | `application/vnd.github+json` |
| Header `Content-Type` | `application/json` |
| Body | `{"ref":"main"}` |
| Notification | bật khi job fail và khi job bị tự tắt |

GitHub trả `204 No Content` khi nhận dispatch; `401/403` nghĩa là token sai hoặc thiếu quyền, `404` nghĩa là
token không thấy repo hoặc workflow.

## Hai cách bật

### A. Tôi cấu hình qua REST API (cần 2 giá trị từ bạn)

1. Tạo tài khoản tại <https://console.cron-job.org/signup> (email + mật khẩu, không cần thẻ).
2. Console → **Settings** → tạo **API key**.
3. Tạo GitHub **fine-grained PAT**: Settings → Developer settings → Personal access tokens → Fine-grained
   tokens → *Only select repositories: `tienspz/7_FINAL_DAFBE`*, quyền **Actions: Read and write**.
4. Ghi hai giá trị vào file `.env.cron` ở thư mục gốc repo (đã nằm trong `.gitignore`, không bao giờ commit):

   ```sh
   CRONJOB_API_KEY=...
   GITHUB_TOKEN_DISPATCH=github_pat_...
   ```

5. Chạy:

   ```sh
   set -a; . ./.env.cron; set +a
   python -m scripts.setup_cron_job --verify    # tạo job + chứng minh 1 lần chạy thật
   python -m scripts.setup_cron_job --status     # xem lịch và lần chạy kế tiếp
   ```

`--verify` chỉ đặt job vào **một phút duy nhất trong giờ** (phút kế tiếp) rồi chờ tối đa 90 giây để
cron-job.org thực thi thật, in ra `executed_at`, `httpStatus` (`204` là đạt), `executions_observed` rồi
**trả job về lịch mỗi giờ**. Vì mỗi lần cron-job.org gọi dispatch là một run watchdog trên GitHub, lịch
“mỗi phút” trước đây tạo ra nhiều run chồng nhau; phút-đơn-chọn lặp lại sau 60 phút nên chỉ kích hoạt tối đa
một run. Không in token ra màn hình.

### B. Bạn tự bấm trong Console

Tạo job với đúng bảng cấu hình ở trên, dùng nút **Test run** để thử, rồi bật job.

## Cách kiểm chứng một run thật

Một run chỉ được coi là đến từ cron ngoài khi **cả hai** điều sau đúng:

1. Lịch sử của cron-job.org có lần chạy `httpStatus = 204` đúng thời điểm.
2. GitHub có run mới của **`data-watchdog.yml`** với `event = workflow_dispatch` (không phải `schedule`),
   tạo trong vòng vài giây sau lần chạy đó. Nếu snapshot lúc đó cũ hơn 14 giờ, watchdog dispatch thêm một
   run `data-crawl.yml` (`event = workflow_dispatch`) với `force_commit=true`; nếu snapshot còn tươi,
   watchdog kết thúc mà không tạo crawl — đó là hành vi đúng, không phải cron hỏng.

Lần kiểm chứng đầu tiên (dispatch thủ công bằng `scripts/trigger_refresh.py`, không qua cron-job.org) là run
[`46356970761`](https://github.com/tienspz/7_FINAL_DAFBE/actions/runs/46356970761): success sau 12,5 phút,
publish snapshot `v20261127.15`. Đó là đường trigger trực tiếp `data-crawl.yml`; job cron-job.org hiện dùng
đường watchdog ở trên.

## Cảnh báo khi cron chết im lặng

Site vẫn trả 200 dù cron đã ngừng: dữ liệu chỉ cũ dần. Watchdog là lớp cảnh báo chính:

- Khi snapshot cũ hơn **14 giờ**, watchdog tạo (hoặc cập nhật) một issue có label `snapshot-stale`, nêu
  `generated_at`, tuổi snapshot và run watchdog. Issue được giữ mở cho đến khi một lần kiểm tra thấy snapshot
  trẻ lại thì tự đóng.
- Cùng lúc watchdog dispatch `data-crawl.yml` với `force_commit=true` nếu không có crawl nào đang chạy/queued.
  `force_commit` bảo đảm `generated_at` được làm mới ngay cả khi dữ liệu không đổi; nếu không, một snapshot
  cũ có thể tiếp tục cũ dù mọi crawl đều thành công.
- Nếu watchdog không chạy được (GitHub schedule chết và cron ngoài cũng chết), cron-job.org vẫn gửi email
  cảnh báo khi job fail hoặc bị tự tắt; đó là lớp cuối cùng.

Mỗi run `data-crawl` cũng bắt đầu bằng `python -m scripts.check_snapshot_age --max-age-hours 16`: nếu
`generated_at` đã cũ hơn 16 giờ thì run ghi annotation `::warning::` và một dòng trong Step Summary, nhưng
không làm fail run. Ngưỡng 16 giờ ở đây cao hơn 14 giờ của watchdog để không cảnh báo sai trên nhịp hai
slot/ngày (khoảng cách xấu nhất 15 giờ). Chạy tay:

```sh
python -m scripts.check_snapshot_age                    # ngưỡng mặc định 3 giờ
python -m scripts.check_snapshot_age --max-age-hours 14 --strict
AICOR_SNAPSHOT_ALERT_HOURS=2 python -m scripts.check_snapshot_age
```

## Bảo mật và vận hành

- Token nằm trong header của job ở cron-job.org; dùng token riêng, chỉ quyền Actions trên đúng repo này, và
  thu hồi (revoke) nếu nghi ngờ lộ. Không dùng token cá nhân đang lưu cho `git push`.
- Token hết hạn thì job trả `401`; cron-job.org gửi email cảnh báo và tự tắt sau hơn 25 lần lỗi liên tiếp.
- Nếu không thấy run `data-watchdog` nào trong Actions theo lịch, xem lịch sử job ở Console trước; lỗi thường
  là token hết hạn hoặc GitHub đổi endpoint. Có thể gọi tay watchdog bằng
  `python -m scripts.trigger_refresh --event check-freshness` hoặc Actions → *Data freshness watchdog* →
  *Run workflow*.
- Workflow `data-watchdog` và `data-crawl` vẫn giữ `schedule` của GitHub làm lớp dự phòng ngược lại (cron ngoài
  chết thì vẫn có dữ liệu); cron ngoài là lớp bảo đảm khi `schedule` bị bỏ lỡ.
