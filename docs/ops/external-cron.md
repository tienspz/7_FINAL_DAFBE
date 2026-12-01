# Cron ngoài cho snapshot (cron-job.org)

GitHub Actions không chạy đủ lịch `schedule` cho repo công khai: đo từ 2026-11-08 đến 2026-12-01 trên
workflow `data-crawl.yml`, lịch cũ `17 * * * *` chỉ tạo ra **3,09 run/ngày**, gap giữa hai lần chạy có
median **7,9 giờ**, p90 **11,5 giờ**, max **21 giờ**, và 9,9% run lỗi. Vì vậy workflow hiện chỉ cam kết
**2 slot/ngày** (`17 22` và `17 13` UTC); muốn dữ liệu mới hơn thì dùng cron ngoài dưới đây.

Cách xử lý: một cron bên ngoài gọi GitHub mỗi 60 phút, GitHub chạy workflow ngay (không phụ thuộc scheduler).
Đây là **tuỳ chọn dày hơn lịch mặc định**: workflow `data-crawl` hiện chạy 2 slot/ngày, nên chỉ bật cron
ngoài khi thật sự cần dữ liệu mới hơn 15 giờ; bật rồi thì mỗi giờ sẽ có một run crawl đầy đủ.

## Dịch vụ đã chọn

**cron-job.org** — miễn phí toàn bộ (không cần thẻ), không giới hạn số job theo chính sách fair use, chạy được
mỗi phút, hỗ trợ **POST + header tùy biến + body JSON**, có test run và lịch sử 50 lần chạy gần nhất kèm
response. Giới hạn cần biết: timeout 30 giây/lần, chỉ đọc 64 KB response, job tự tắt sau hơn 25 lần lỗi liên
tiếp, REST API mặc định 100 request/ngày. (Nguồn: <https://cron-job.org/en/faq>, <https://docs.cron-job.org/rest-api.html>.)

Yêu cầu của GitHub dispatch chỉ mất ~0,3 giây và trả `204`, nên các giới hạn trên không ảnh hưởng.

## Job cần tạo

| Trường | Giá trị |
|---|---|
| Title | `AICOR scheduled snapshot refresh` |
| URL | `https://api.github.com/repos/tienspz/7_FINAL_DAFBE/dispatches` |
| Method | `POST` |
| Schedule | mỗi giờ, phút `0`, timezone `UTC` (`hours = [-1]`, `minutes = [0]`) |
| Header `Authorization` | `Bearer <GitHub fine-grained PAT>` |
| Header `Accept` | `application/vnd.github+json` |
| Header `Content-Type` | `application/json` |
| Body | `{"event_type":"refresh-snapshot","client_payload":{"reason":"cron-job.org"}}` |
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
**trả job về lịch mỗi giờ**. Vì mỗi lần cron-job.org gọi dispatch là một run crawl đầy đủ trên GitHub, lịch
“mỗi phút” trước đây tạo ra 2–3 run chồng nhau; phút-đơn-chọn lặp lại sau 60 phút nên chỉ kích hoạt tối đa
một run. Không in token ra màn hình.

### B. Bạn tự bấm trong Console

Tạo job với đúng bảng cấu hình ở trên, dùng nút **Test run** để thử, rồi bật job.

## Cách kiểm chứng một run thật

Một run chỉ được coi là đến từ cron ngoài khi **cả hai** điều sau đúng:

1. Lịch sử của cron-job.org có lần chạy `httpStatus = 204` đúng thời điểm.
2. GitHub có run mới với `event = repository_dispatch` (không phải `schedule`), tạo trong vòng vài giây sau
   lần chạy đó, và run kết thúc `success` với bước `Acceptance check` + `Commit and push data` xanh.

Lần kiểm chứng đầu tiên (dispatch thủ công bằng `scripts/trigger_refresh.py`, không qua cron-job.org) là run
[`46356970761`](https://github.com/tienspz/7_FINAL_DAFBE/actions/runs/46356970761): success sau 12,5 phút,
publish snapshot `v20261127.15`.

## Cảnh báo khi cron chết im lặng

Site vẫn trả 200 dù cron đã ngừng: dữ liệu chỉ cũ dần. Vì vậy mỗi run `data-crawl` bắt đầu bằng
`python -m scripts.check_snapshot_age --max-age-hours 3`: nếu `generated_at` của snapshot đã publish cũ hơn
3 giờ (ba nhịp refresh bị lỡ) thì run ghi annotation `::warning::` và một dòng trong Step Summary, nhưng
không làm fail run. Chạy tay:

```sh
python -m scripts.check_snapshot_age                    # ngưỡng mặc định 3 giờ
python -m scripts.check_snapshot_age --strict           # exit 1 khi quá cũ
AICOR_SNAPSHOT_ALERT_HOURS=2 python -m scripts.check_snapshot_age
```

Workflow dùng ngưỡng 16 giờ (nhịp 2 slot/ngày); cron ngoài chạy mỗi giờ nên snapshot bình thường trẻ hơn 1,2 giờ (đo trên 40 commit
gần nhất của `web/public/data/manifest.json`), còn lịch `schedule` mặc định của GitHub có gap median 8,1 giờ
nên sẽ bị cảnh báo đúng.

## Bảo mật và vận hành

- Token nằm trong header của job ở cron-job.org; dùng token riêng, chỉ quyền Actions trên đúng repo này, và
  thu hồi (revoke) nếu nghi ngờ lộ. Không dùng token cá nhân đang lưu cho `git push`.
- Token hết hạn thì job trả `401`; cron-job.org gửi email cảnh báo và tự tắt sau hơn 25 lần lỗi liên tiếp.
- Nếu một giờ không có run nào trong Actions, xem lịch sử job ở Console trước; lỗi thường là token hết hạn
  hoặc GitHub đổi endpoint. Warning `Snapshot … đã cũ … giờ` trong Step Summary của run kế tiếp là dấu hiệu
  đã có một quãng không publish snapshot nào.
- Workflow `data-crawl` vẫn giữ 2 slot `schedule` để làm lớp dự phòng ngược lại (cron ngoài chết thì vẫn có dữ liệu).
