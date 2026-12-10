# P26127 rNPS Q4'26 (F2F) · Bảng số liệu

Dashboard tabulation tự động: chọn câu → bảng % / số phiếu / sig test, cột cố định theo `pipeline/config.json`, lọc theo status và theo đáp án, NPS dạng đồng hồ có so sánh quý trước.

**Luồng:** SurveyToGo → Google Sheet (Apps Script, 15 phút) → GitHub Actions (15 phút) → `data.enc.json` (mã hóa) → GitHub Pages.

- Dữ liệu được mã hóa bằng mật khẩu (secret `DASH_PASS`); chỉ chứa mã đáp án câu đóng/câu số, không có tên, SĐT, địa chỉ, tên PVV, câu mở.
- Tiêu đề câu hỏi, cột cố định, điểm quý trước: `pipeline/config.json`.
- Cài một lần: Settings → Secrets and variables → Actions → thêm `SHEET_ID` (link Google Sheet) và `DASH_PASS` (mật khẩu xem); Settings → Pages → Deploy from branch `main` / root; Actions → "Cập nhật data dashboard" → Run workflow.
