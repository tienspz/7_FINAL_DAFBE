# Backend realtime & automation stress — 2026-12-13

Môi trường đo: Windows, Python 3.14, chạy backend in-process với snapshot
`web/public/data` (`v20261211.4`). Số liệu thô nằm trong
[`realtime-automation-stress-2026-12-13.json`](realtime-automation-stress-2026-12-13.json).

## Điểm nghẽn tìm được

1. **SSE giữ slot sau khi tab đóng.** `http.server` chỉ phát hiện client mất khi
   ghi socket kế tiếp, mà vòng SSE không ghi gì giữa hai event. Với heartbeat
   30s, 128 tab đóng rồi mở lại ngay lập tức đều nhận `503 sse_capacity`; slot
   chỉ được trả sau heartbeat. Đây là lỗi thực tế khi người dùng refresh hàng
   loạt hoặc mạng chập chờn.
2. **Backlog TCP mặc định quá nhỏ.** `socketserver` để `request_queue_size=5`,
   trong khi một đợt reconnect có thể mở 128 kết nối SSE cùng lúc.
3. **Refresh kẹt vĩnh viễn nếu thread không start được.** `RefreshRunner`
   chuyển trạng thái sang `running` trước khi gọi `thread.start()`; nếu
   `start()` ném `RuntimeError`, scheduler và mọi request sau đó thấy
   `409 refresh already in progress` mãi mãi.
4. **GitHub dispatch có thể báo thành công nhầm.** Nếu lần đọc danh sách run
   trước khi dispatch thất bại, code cũ coi như repo chưa có run nào rồi chọn
   run lớn nhất sau đó — có thể là một run cũ đã `completed: success`. Kết quả
   là backend báo refresh thành công nhưng snapshot không hề đổi.

## Cách khắc phục

- Thêm `_peer_closed()`: `select` không chờ và `recv(MSG_PEEK)` mỗi 0.5s. Slot
  được trả ngay khi TCP FIN đến, không phụ thuộc heartbeat.
- Nâng `AicorHttpServer.request_queue_size` lên 256 để chịu được reconnect
  storm 128 kết nối.
- Nếu `thread.start()` lỗi, đánh dấu job `failed`, phát
  `refresh_finished` và trả `503`; lần trigger sau vẫn chạy được.
- Nếu không đọc được run list trước dispatch, dừng refresh với
  `GitHub baseline lookup failed` thay vì đoán run. Scheduler sẽ thử lại ở
  tick sau.

## Kết quả sau khắc phục

| Bài đo | Kết quả |
|---|---|
| 128 SSE slot đóng rồi reconnect ngay | giải phóng **509,6 ms**; **128/128** kết nối mới nhận `200` |
| Fan-out một event tới 128 subscriber | **128/128** nhận; publish → subscriber cuối **40,9 ms** |
| 64 trigger refresh đồng thời | **1** nhận `202`, **63** nhận `409`; job cuối `succeeded` |
| 400 request `/api/health`, 32 worker | p50 **172,7 ms**, p95 **403,5 ms**, max **505,8 ms** (mỗi request mở kết nối mới) |

## Ghi chú

- Đây là đo trên backend local. Vercel production đang chạy **static-only**,
  đọc `/data/*.json`, nên các cải thiện SSE/automation không xuất hiện trên
  URL Vercel cho tới khi backend được deploy ở một host thường trực và
  `VITE_AICOR_API_BASE` được trỏ tới host đó.
- Backlog 256 là giới hạn mềm; nếu mở nhiều hơn `AICOR_MAX_SSE_SUBSCRIBERS`
  thì server vẫn trả `503` kèm `Retry-After` theo thiết kế.
