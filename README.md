# P26127 – rNPS Q4'26 (F2F) · Data Tables

Dashboard tabulation tự động: chọn câu hỏi → bảng Count / % / Sig test, chia cột theo câu bất kỳ, lọc theo status và theo code.

**Luồng dữ liệu:** SurveyToGo → Google Sheet (Apps Script `stg_sync.gs`, 15 phút) → GitHub Actions (15 phút) → `data.json` → GitHub Pages (`index.html`).

- Dữ liệu (`data.enc.json`) được mã hóa bằng mật khẩu (secret `DASH_PASS`), chỉ chứa mã đáp án các câu đóng/câu số; **không** có tên, SĐT, địa chỉ, tên PVV, câu mở.
- Sửa tiêu đề câu hỏi: `pipeline/titles.json`.
- Chạy tay: tab **Actions → Cập nhật data dashboard → Run workflow**.

Cài một lần: Settings → Secrets and variables → Actions → thêm 2 secret `SHEET_ID` (ID hoặc link Google Sheet) và `DASH_PASS` (mật khẩu xem dashboard); Settings → Pages → Deploy from branch `main` / root.
