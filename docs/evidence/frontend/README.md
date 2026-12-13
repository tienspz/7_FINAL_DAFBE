# Bằng chứng frontend — chế độ chữ lớn cho người lớn tuổi

Ảnh local chụp ngày **2026-12-12** trên bản build production (`npm run build` + `vite preview`).
Ảnh cuối và `production-metrics.json` chụp lại ngày **2026-12-13** trên bản công khai thật ở
Vercel, snapshot `v20261211.6`.

| Tệp | Route | Viewport | Cỡ chữ | Theme |
|---|---|---|---|---|
| `overview-normal.png` | `/` | 1440×1000 | Chuẩn (18px, zoom 1.0) | Sáng |
| `overview-xlarge.png` | `/` | 1440×1000 | Rất lớn (zoom 1.24 ≈ 22.3px) | Sáng |
| `overview-xlarge-dark.png` | `/` | 1440×1000 | Rất lớn (zoom 1.24 ≈ 22.3px) | Tối |
| `financials-xlarge.png` | `/financials` | 1440×1100 | Rất lớn (zoom 1.24 ≈ 22.3px) | Sáng |
| `overview-mobile.png` | `/` | 390×844 | Chuẩn | Tối |
| `overview-mobile-large-dark.png` | `/` | 390×844 | Lớn (zoom 1.12 ≈ 20.2px) | Tối |
| `overview-mobile-xlarge-dark.png` | `/` | 390×844 | Rất lớn (zoom 1.24 ≈ 22.3px) | Tối |
| `financials-mobile-xlarge-scrolled.png` | `/financials`, cuộn 800px | 390×844 | Rất lớn | Tối |
| `production-live-large.png` | `/` trên Vercel | 1440×1000 | Lớn | Sáng |

`production-metrics.json` ghi lại số đo của bản công khai trên Vercel (4 cấu hình:
desktop, desktop-Lớn, mobile, `/ml`): snapshot `v20261211.6`, nhãn “Bản công khai”,
**0 request `/api/*`**, **0 console error**, **0 tràn ngang**.

`metrics.json` ghi lại số đo từ Playwright cho từng ảnh:

- `bodyFont = 18px`, `line-height = 29.7px` (1.65) — mức nền theo HHS Health Literacy Online.
- Nút `Aa` có kích thước tối thiểu **44×44px** ở cỡ chuẩn; khi phóng to là 50×49 hoặc 64×55.
- `horizontalOverflow = 0` ở cả 7 cấu hình: không có thanh cuộn ngang.
- `consoleErrors = 0`.
- Chu kỳ bấm `Aa`: Chuẩn → Lớn → Rất lớn → Chuẩn; lưu vào `localStorage.aicor-text-size`.
  Reload trang vẫn giữ cỡ đã chọn.

## Sửa lỗi sticky đi kèm

`body { overflow-x: hidden }` từng biến body thành scroll container và làm topbar / thước quý
`position: sticky` không bám. Đã đổi sang `overflow-x: clip` (giữ fallback `hidden`).
Đo tại `scrollY=800` trên `/financials`:

| Cỡ chữ | Topbar | Thước quý | Chồng lấn |
|---|---|---|---|
| Chuẩn | `top=0`, cao 64px | `top=64`, cao 50px | 0px |
| Rất lớn | `top=0`, cao 124px | `top=124`, cao 62px | 0px |

## Cách tái lập

```powershell
# Terminal 1
python -m backend --port 8000 --no-auto-refresh

# Terminal 2
cd web
npm run build
npm run preview -- --port 4173 --strictPort

# Terminal 3
cd web
node --input-type=module -e "import { chromium } from '@playwright/test'; ..."
```

Script chụp đầy đủ nằm trong lịch sử phiên làm việc; các giá trị quan trọng đã được lưu trong
`metrics.json` để không phụ thuộc vào việc chạy lại Playwright.
