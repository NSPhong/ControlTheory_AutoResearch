# N0: Nhận đề

Đầu ra: `brief.json` theo `engine/schemas/brief.json`.

1. Đọc `memory/advisor.md` ở gốc dự án. Điều đã có ở đó thì không hỏi lại.
2. Hỏi người dùng những gì còn thiếu, gộp vào một lần hỏi:
   - Người hướng dẫn yêu cầu gì: tái hiện kết quả nào, so sánh gì, thời hạn?
   - Cần nộp gì: báo cáo, mô hình, hình?
   - Đã có PDF nào chưa?
3. Chọn `domain`: `control` (điều khiển, động cơ), `power` (điện tử công suất), `robotics` (robot, xe, UAV), `signal_ai` (tín hiệu, AI). Chủ đề nằm giữa hai lĩnh vực thì chọn theo thứ cần so kết quả.
4. `provided_pdfs` là đường dẫn đầy đủ. Có PDF thì graph bỏ qua bước tìm bài.
