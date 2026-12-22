# N3: Đọc đối chứng

Đầu ra: `papers/<mã bài chính>/check.json`.

Gọi một subagent `extraction-checker`. Chỉ đưa cho nó:

- Đường dẫn PDF của bài chính (hoặc các file `pages_*.pdf`).
- Đường dẫn `papers/<mã>/check_request.json`.
- Đường dẫn file cần ghi và `engine/schemas/check.json`.

Không nhắc tới giá trị nào đã đọc được, không đưa `card.json`. Nếu hai lần đọc không độc lập, cổng C1 không còn ý nghĩa.

`advance` tự so hai lần đọc. Lần đầu có chỗ thiếu hoặc lệch thì graph quay lại N2 một lần.
