# Vercel: health probe (DP-05) và rollback / lưu snapshot (DP-07)

Tài liệu này là quy trình vận hành cho phần Vercel trong SPEC: Vercel Cron gọi `/api/health` để phát hiện
dữ liệu cũ, và cách rollback khi một snapshot hoặc một bản deploy có vấn đề.

## 1. `/api/health` + Vercel Cron (DP-05)

| Hạng mục | Giá trị |
|---|---|
| Function | `web/api/health.ts` → route `GET|POST /api/health` |
| Cron | `web/vercel.json` → `{"path": "/api/health", "schedule": "0 6 * * *"}` (06:00 UTC mỗi ngày) |
| Bảo vệ | `Authorization: Bearer $CRON_SECRET` (NFR-11a). Thiếu `CRON_SECRET` ⇒ endpoint trả `503` và tự tắt, giống `backend/server.py` |
| Ngưỡng cũ | `AICOR_STALE_AFTER_SECONDS` (mặc định `21600` = 6 giờ) |
| Kích hoạt lại pipeline | `GITHUB_TOKEN_DISPATCH` + `AICOR_GITHUB_REPOSITORY`; gọi `repository_dispatch` event `refresh-snapshot` cho `data-crawl.yml` trên `main` |

Vì sao phải đọc `manifest.json` từ chính domain đang phục vụ: function chạy cùng deployment với site, nên
`generated_at` nó so sánh là dữ liệu người dùng thật sự nhận được, không phải file trong repo.

Luồng xử lý:

1. Không có `CRON_SECRET` → `503 {"status":"unavailable"}`.
2. Sai/không có bearer token → `401 {"status":"unauthorized"}`.
3. Không tải được `/data/manifest.json` → `503` kèm lý do.
4. Manifest trẻ hơn ngưỡng → `200 {"status":"ok","dispatched":false}`.
5. Manifest cũ hơn ngưỡng → `200 {"status":"degraded","dispatched":true}` và GitHub nhận dispatch; nếu thiếu
   `GITHUB_TOKEN_DISPATCH`/`AICOR_GITHUB_REPOSITORY` thì `dispatched:false` kèm `dispatch_reason` nêu
   chính xác biến nào thiếu (không im lặng).
6. `generated_at` thiếu hoặc không parse được → coi là **stale** (dữ liệu không có mốc thời gian thì không
   được phép trông "tươi").

Kiểm tra tay (một lần):

```sh
curl -sS -H "Authorization: Bearer $CRON_SECRET" https://<domain>/api/health | python -m json.tool
# 401 khi không có header, 503 khi chưa đặt CRON_SECRET trên Vercel
```

Giới hạn gói Vercel Hobby: 2 cron job/project và tần suất tối đa **1 lần/ngày** mỗi job. Vì vậy lịch ở
trên là hằng ngày; nhịp làm mới thật do workflow GitHub `data-crawl` đảm nhiệm với **2 slot/ngày**
(`17 22` và `17 13` UTC — xem `docs/ops/external-cron.md` nếu cần dày hơn). Đổi sang gói trả phí thì có thể
tăng tần suất bằng cách sửa `crons[].schedule`.

Biến môi trường cần đặt trong Vercel → Project → Settings → Environment Variables (không commit giá trị):
`CRON_SECRET`, `GITHUB_TOKEN_DISPATCH` (fine-grained PAT, chỉ quyền `Actions: write` trên repo này),
`AICOR_GITHUB_REPOSITORY` (`tienspz/7_FINAL_DAFBE`), tuỳ chọn `AICOR_GITHUB_WORKFLOW`,
`AICOR_GITHUB_REF`, `AICOR_STALE_AFTER_SECONDS`.

## 2. Rollback (DP-07)

### 2.1 Rollback một bản deploy web

1. Vercel → Project → **Deployments** → chọn deployment cuối cùng còn tốt → **Promote to Production**.
2. Kiểm tra lại: `/data/manifest.json` trả đúng `snapshot_version` mong muốn và trang chủ trả `200`.
3. Nếu nguyên nhân là code trong repo, sửa bằng commit mới trên `main` (không force-push).

Bản deploy cũ vẫn giữ nguyên sau khi promote, nên có thể promote ngược lại nếu bản vừa promote cũng lỗi.

### 2.2 Rollback một snapshot dữ liệu

Commit dữ liệu của bot có dạng `chore(data): refresh snapshot vYYYYMMDD.N (… UTC) [skip ci]` và chỉ sửa
`data/`, `web/public/data/`, `docs/evidence/`. Cách rollback:

```sh
git log --oneline -- web/public/data/manifest.json | head -20   # tìm commit snapshot tốt gần nhất
git revert --no-edit <commit-snapshot-lỗi>                       # tạo commit đảo, giữ nguyên lịch sử
git push origin main
```

Sau đó chạy lại pipeline để publish snapshot mới (`python -m scripts.trigger_refresh --reason "rollback"`,
hoặc Actions → *Data crawl (twice daily)* → *Run workflow*). Không dùng `git reset`/force-push lên `main`: lịch sử
snapshot là bằng chứng của DP-07 và là thứ để rollback.

### 2.3 Kiểm tra sau rollback

- `curl -sS https://<domain>/data/manifest.json | python -m json.tool` → `snapshot_version` khớp bản muốn.
- `python -m scripts.snapshot_history --min 10` → `ok: true`.
- Nếu rollback do dữ liệu sai: ghi lý do vào PR/issue và chạy `python -m scripts.acceptance_check --report`
  để lưu lại các contract fail tại thời điểm đó.

## 3. Quy định lưu snapshot: giữ ≥ 10 bản (DP-07)

- **Quy định:** lịch sử `main` phải còn ít nhất **10 snapshot** (`vYYYYMMDD.N`) truy được qua commit của
  `web/public/data/manifest.json`. Không rewrite/force-push, không squash các commit snapshot, không xoá
  `docs/evidence/` của snapshot đã publish.
- **Kiểm tra:**

  ```sh
  python -m scripts.snapshot_history            # JSON: count, minimum, ok, versions
  python -m scripts.snapshot_history --min 10   # exit 1 nếu ít hơn 10
  ```

- **Thực thi tự động:** job `retention` trong `.github/workflows/ci.yml` checkout với `fetch-depth: 0`
  (mặc định `1` sẽ chỉ thấy commit mới nhất) rồi chạy `python -m scripts.snapshot_history --min 10`;
  run CI đỏ nếu lịch sử còn ít hơn 10 snapshot.
- **Khi nào được dọn:** chỉ dọn (nếu có) sau khi `snapshot_history --min 10` vẫn `ok: true`; hiện repo
  không có bước tự động xoá snapshot nào, nên quy định này là ràng buộc khi thao tác tay.
- Lưu ý: CI checkout mặc định `fetch-depth: 1` nên script chỉ đếm đúng khi chạy trên máy có đủ lịch sử
  (local hoặc checkout `fetch-depth: 0`).
