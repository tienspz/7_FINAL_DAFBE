# AICOR Frontend — Tiến độ triển khai

| Pha | Tên pha | Trạng thái | Skill đã dùng | Bằng chứng | Còn lại |
|---|---|---|---|---|---|
| 0 | Recon & Plan | **Hoàn thành có giới hạn** | frontend-design, frontend-testing | Đối chiếu `FRONTEND_PLAN.md`, dữ liệu tĩnh và cấu hình frontend. | Backend HTTP thật chưa xác minh được trong môi trường này. |
| 1 | Design System | **Hoàn thành** | frontend-design, web-design-guidelines | Dark/light tokens, UI kit, typography, focus state và ảnh tham chiếu đã có. | Không còn mục chặn. |
| 2 | Scaffold + Data Layer | **Hoàn thành** | vercel-react-best-practices, frontend-testing | TypeScript pass; 8/8 Vitest; E2E kiểm fallback khi API trả 500; kiểm tra envelope và snapshot đồng nhất. | ETag 304/live API chưa được kiểm chứng với backend thật. |
| 3 | Shell + Tổng quan | **Hoàn thành** | frontend-design, frontend-testing | 19 quý được lấy từ dữ liệu; URL query cho bộ lọc; dữ liệu KPI/biểu đồ có nguồn; responsive 360/768/1440. | Brush kéo chọn quý chưa nối hai chiều với biểu đồ. |
| 4 | Các trang còn lại | **Hoàn thành** | frontend-design, frontend-testing | Sáu trang domain được smoke-test trên Desktop Chrome và Mobile Chrome; đã sửa tên trường dữ liệu theo JSON thật. | Các giới hạn dữ liệu được ghi ở `GAPS.md`. |
| 5 | Motion & Chi tiết | **Hoàn thành** | vercel-react-best-practices, frontend-testing | Reduced-motion được kiểm tra; ECharts lazy-load; chart tải theo module; export PNG/CSV và kịch bản được test. | Không còn mục chặn. |
| 6 | Rà soát thẩm mỹ & nội dung | **Hoàn thành cơ bản** | frontend-design | 24 ảnh: sáu trang ở dark/light, desktop/mobile; đã sửa lỗi nội dung hiển thị `undefined`, giá phân khúc rỗng giả và cắt nội dung rủi ro trên mobile. | Cần review sản phẩm cuối trên backend/snapshot triển khai thực tế. |
| 7 | Audit thiết kế & UX | **Một phần** | web-design-guidelines | Kiểm tra focus, reduced motion, nhãn biểu đồ và tương phản các cặp màu token đại diện (4.56:1–13.27:1). | Chưa chạy axe hoặc audit WCAG tự động toàn trang. |
| 8 | Verify cuối & Bàn giao | **Chưa hoàn tất** | frontend-testing | `npm run typecheck`, `npm test` (8/8), `npm run build`, `npm run test:e2e` (32/32); ảnh lưu trong `evidence/`. Bundle lớn nhất 249.55 kB minified / 82.14 kB gzip. | Chưa chạy Lighthouse Mobile Performance ≥85; chưa xác minh API/SSE trực tiếp; brush/crosshair đồng bộ còn thiếu. |

## Kết luận

Frontend có thể chạy với dữ liệu JSON tĩnh và các kiểm tra hiện có đều xanh, nhưng **chưa thể đánh dấu toàn bộ giai đoạn frontend hoàn tất** theo `FRONTEND_PLAN.md`. Pha 8 còn mở cho đến khi Lighthouse đạt ngưỡng, backend/SSE thật được xác minh và tương tác brush/crosshair được hoàn thiện.

Các lệnh xác minh cuối:

```powershell
cd web
npm run typecheck
npm test
npm run build
npm run test:e2e
```

## Pha 9 — ML thử nghiệm trên snapshot v20261127.5 (2026-11-29)

| Gate | Nội dung | Trạng thái | Bằng chứng |
|---|---|---|---|
| 1 | Kiểm kê module, phát hiện `main` và `origin/main` không có tổ tiên chung | Xong | `docs/upgrade/GATE_REPORT.md` mục 0–1; `git merge-base` rỗng |
| 2 | Regenerate ML trên snapshot mới, đánh giá ngoài mẫu + baseline | Xong | `python -m scripts.rebuild_ml`; forecast skill −0.3021 ⇒ `did_not_beat_baselines`; anomaly p=0.0442; k=3, ARI 0.845 |
| 3 | Artifact/schema/checksum/tests | Xong | `--check` pass, rebuild byte-identical, `pytest` 213 passed / 2 skipped |
| 4 | Insight trong trang AI, `/ml` là trang kỹ thuật không vào nav | Xong | `typecheck` PASS, `build` PASS, Playwright 53 passed / 1 skipped |
| 5 | Automation + deploy | Xong (static) | GitHub run 3,5 phút; cron 2 slot/ngày; Vercel live tại `https://aicor-financial-research.vercel.app/`; realtime SSE cần backend công khai riêng |

Ghi chú: khối insight dùng baseline `growth_persistence` cho điểm publish vì Ridge/Lasso không vượt
baseline; `/data/overview.json` và mọi con số hiển thị vẫn lấy từ snapshot, không suy diễn.

### Xác minh sau push (2026-11-29)

- CI (kèm job `web`) trên `a46434e`: **success**.
- Bot crawl `46237312895`: **success** ≈12,4 phút, commit `ef37b64` snapshot **v20261127.6** có
  `ml_models.json` + 18 CSV ML và checksum trong manifest.
- Lần push đầu fail vì `requirements.txt` thiếu `scikit-learn`; đã sửa và thêm test guard.
- Vercel: domain cũ `7-final-dafbe.vercel.app` vẫn 404; production hiện tại là
  `https://aicor-financial-research.vercel.app/` (xác minh 2026-12-13, snapshot `v20261211.6`).

## Pha 10 — Checksum trên Windows + deploy Vercel tự động (2026-11-30)

| Việc | Trạng thái | Bằng chứng |
|---|---|---|
| `python -m scripts.rebuild_ml --check` chuẩn hoá newline trước khi băm | Xong | `scripts/rebuild_ml.py` (`_normalized_newlines`); test `test_rebuild_check_hashes_content_not_line_endings`, `test_rebuild_check_still_rejects_a_wrong_checksum` |
| Workflow deploy `web/` lên Vercel production | Xong, fallback chạy tay | `.github/workflows/deploy-web.yml` |
| Production live đúng snapshot | **Xong** | `https://aicor-financial-research.vercel.app/`; snapshot `v20261211.6` khớp repo ngày 2026-12-13 |
| Kiểm tra deploy tự động sau push | **Xong** | `.github/workflows/verify-web.yml` (bundle mới + snapshot + checksum 12 tệp + 4 route, không cần secret) |

Bối cảnh: checkout Windows với `core.autocrlf=true` ghi `web/public/data/ml_models.json` thành CRLF
(96 274 byte, 3 273 CRLF) trong khi blob trong git là LF (93 001 byte, sha256 `967fa285…41a7ab4`).
`--check` cũ băm bytes của working tree nên báo stale sai dù dữ liệu đúng; giờ cả hai phía băm nội dung sau
khi quy CRLF/CR về LF, nên blob trong git, bản checkout Linux của CI và bản checkout Windows cho cùng digest.

Deploy hiện do **Vercel Git integration** của project `aicor-financial-research` thực hiện: mỗi push
`main` có thay đổi `web/**` được build với Root Directory `web`, Framework Vite, Output `dist`.
Workflow `verify-web` chạy sau push, chờ CSS bundle mới xuất hiện trên site, so `snapshot_version` live
với repo và smoke-test `/`, `/ml`, `/data/manifest.json`, `/data/ml_models.json`.

Workflow `deploy-web` chỉ còn là fallback chạy tay (`workflow_dispatch`) khi Git integration không dùng
được. Muốn dùng fallback, thêm 3 secret: `VERCEL_TOKEN`, `VERCEL_PROJECT_ID`, `VERCEL_ORG_ID`.
Thiếu secret thì preflight fail rõ ràng, không báo xanh giả.

Chi tiết trạng thái live và phần realtime còn thiếu: xem `web/GAPS.md` mục 5.

## Pha 11 — Đo cron thật và thêm đường trigger dự phòng (2026-11-30)

| Việc | Trạng thái | Bằng chứng |
|---|---|---|
| Khảo sát vì sao dữ liệu không đều | Xong | 54 run `schedule` từ 2026-11-13 đến 2026-11-30: **3,18 run/ngày** thay vì 24; gap median **8,12h**, mean 7,69h, max 12,32h; **0/53** gap ≤ 1,5h; phút khởi động rải 2–59 |
| Trigger dự phòng ngoài GitHub scheduler | Xong | `repository_dispatch` event `refresh-snapshot` trong `data-crawl.yml`; `scripts/trigger_refresh.py` (7 test); ghi trigger + lý do vào Step Summary |
| Sửa lỗi race khi hai run crawl chạy chồng | Xong | run `46355205065` fail ở bước commit; sửa `scripts/ci_sync_data.py` (autostash + nhận snapshot remote mới hơn); 2 test mới |
| Kiểm chứng end-to-end bằng dispatch thật | Xong | `python -m scripts.trigger_refresh` → HTTP 204 → run [`46356970761`](https://github.com/tienspz/7_FINAL_DAFBE/actions/runs/46356970761) success sau 12,5 phút, commit `1014e6d` snapshot **v20261127.15** |
| Gắn dịch vụ cron bên ngoài | **Chưa** | cần tài khoản dịch vụ (cron-job.org / VPS / Vercel cron); hướng dẫn ở `GAPS.md` mục 6 |

Nguyên nhân đo được: GitHub chỉ chạy một phần các mốc `schedule` cho repo công khai — run xuất hiện ở
phút ngẫu nhiên (2–59) chứ không dồn về phút 17, và số run/ngày chỉ bằng ~13% yêu cầu, nên dữ liệu già đi
6–12 giờ giữa hai lần cập nhật. Bản thân workflow chạy đúng: 55/60 run kết thúc success (5 failure là lỗi dữ
liệu/race đã xử lý), thời lượng ~3,4–12,4 phút.

Lỗi thật phát hiện trong lúc kiểm chứng: lần dispatch đầu (`46355205065`) crawl + acceptance đều pass nhưng
chết ở bước commit vì một run push vừa publish trước — push bị reject rồi `pull --rebase` từ chối chạy vì
cây làm việc còn file pipeline ghi sau commit. Đã sửa: retry rebase có `--autostash`, và nếu snapshot trên
`origin/main` đã mới hơn hoặc bằng thì coi như thành công (dữ liệu không hề cũ).

Lệnh kiểm tra: `python -m pytest -q` → **226 passed, 2 skipped**; `python -m scripts.rebuild_ml --check` →
`ML artifact is current`.

## Pha 12 — Bật cron ngoài thật bằng cron-job.org (2026-11-30)

| Việc | Trạng thái | Bằng chứng |
|---|---|---|
| Chọn dịch vụ cron miễn phí phù hợp | Xong | cron-job.org: miễn phí, POST + header/body tùy biến, lịch mỗi phút, REST API + lịch sử thực thi |
| Cấu hình job (URL dispatch, POST, Bearer token, body `{"ref":"main"}`, mỗi giờ phút 0 UTC) | Xong trong code, **chờ credential** | `scripts/setup_cron_job.py`, `docs/ops/external-cron.md` |
| Watchdog nhận trigger ngoài, cảnh báo issue khi snapshot >14h | Xong | `.github/workflows/data-watchdog.yml`; `workflow_dispatch` + `repository_dispatch` type `check-freshness`; issue label `snapshot-stale` |
| Kiểm chứng bằng run thật đến từ cron-job.org | **Chưa** | cần `CRONJOB_API_KEY` + GitHub PAT (tài khoản của bạn) |

`scripts/setup_cron_job.py --verify` tạo/ cập nhật job qua REST API, **chỉ đặt job vào một phút duy nhất trong
giờ** (phút kế tiếp), chờ tối đa 90 giây cho lần chạy thật (`httpStatus 204`), in `executed_at`/`duration_ms`/
`executions_observed`, rồi trả job về lịch mỗi giờ. Job gọi watchdog, không gọi thẳng crawl: watchdog chỉ
dispatch khi snapshot cũ hơn 14 giờ và chưa có crawl đang chạy/queued, nên lịch “mỗi phút” không tạo nhiều
crawl chồng nhau. 8 test trong `tests/test_setup_cron_job.py` phủ payload, phút kế tiếp (kể cả wrap), đường
tạo mới, đường cập nhật, cảnh báo khi thấy nhiều hơn một execution, dispatch lỗi 401 và việc thiếu credential.
Token không bao giờ được in ra.

| Việc | Trạng thái | Bằng chứng |
|---|---|---|
| Cảnh báo snapshot quá cũ (cron chết im lặng) | Xong | `scripts/check_snapshot_age.py` + bước `Warn when the previous snapshot is too old` trong `data-crawl.yml`; 8 test trong `tests/test_check_snapshot_age.py` |

Hai giá trị cần bạn tạo (hướng dẫn từng bước: `docs/ops/external-cron.md`): API key của cron-job.org, và
GitHub fine-grained PAT chỉ cho repo này với quyền **Actions: Read and write**. Sau đó:

```sh
set -a; . ./.env.cron; set +a
python -m scripts.setup_cron_job --verify
```

## Pha 13 — GitHub schedule im lặng ngày 14–15/12 (2026-12-15)

- Snapshot publish cuối là `v20261211.10`, `generated_at=2026-12-14T10:03:28Z`. Watchdog chạy lần cuối
  `17:19Z` ngày 14/12; đến `05:42Z` ngày 15/12 không có run `schedule` nào nữa, snapshot đã cũ **19,6 giờ**.
  Đây là lịch GitHub bị bỏ lỡ, không phải lỗi crawl/acceptance; lỗi push cạnh tranh ngày 13/12 đã được xử lý
  riêng bằng `paths-ignore` cho commit Markdown.
- Đã chạy `workflow_dispatch` với `force_commit=true` (run `49473349612`) để publish snapshot mới ngay:
  success sau 6,4 phút, commit `b5f152d`, snapshot **v20261214.1** (`generated_at=2026-12-15T05:49:52Z`,
  `data_as_of=2026-12-14`); Vercel live đã cập nhật cùng snapshot.
- Push code sửa watchdog sau đó kích hoạt crawl bình thường, publish **v20261214.2**
  (`generated_at=2026-12-15T06:00:24Z`, commit `e21cee7`). Vercel live đã cập nhật; verify-web chạy tay
  (run `49475803104`) success: snapshot khớp repo, toàn bộ checksum dữ liệu công khai khớp và 4 route trả 200.
- Watchdog nay nhận trigger ngoài qua `workflow_dispatch` (cron-job.org) và `repository_dispatch` event
  `check-freshness` (tích hợp khác); cron ngoài chỉ cần gọi watchdog mỗi giờ. Khi snapshot >14h watchdog tạo
  issue `snapshot-stale`, dispatch crawl với `force_commit=true`, và tự đóng issue khi snapshot trẻ lại.
  Nhờ vậy cron ngoài không tạo một crawl đầy đủ mỗi giờ.
- Đã kiểm chứng watchdog bằng dispatch thật: run
  [`49474974848`](https://github.com/tienspz/7_FINAL_DAFBE/actions/runs/49474974848) (`repository_dispatch`)
  và run [`49475433541`](https://github.com/tienspz/7_FINAL_DAFBE/actions/runs/49475433541)
  (`workflow_dispatch`, đúng đường cron-job.org dùng) đều success; snapshot lúc đó trẻ nên bước dispatch bị
  skip, bước đóng issue chạy và xác nhận không có issue `snapshot-stale` nào mở.
- GitHub **Settings → Actions** đã kiểm tra: Actions enabled, `allowed_actions=all`, cả 5 workflow `active`.
- Việc còn lại: đặt `CRONJOB_API_KEY` + `GITHUB_TOKEN_DISPATCH` trong `.env.cron` và chạy
  `python -m scripts.setup_cron_job --verify` để bật cron-job.org thật.
