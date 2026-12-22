# N2: Đọc bài báo

Đầu ra: `papers/<mã>/card.json` cho mỗi bài có `read: true` trong `candidates.json` và có PDF.

Gọi subagent `paper-reader`, mỗi bài một agent, tất cả trong một lần gọi để chạy song song. Đưa cho mỗi agent:

- Đường dẫn đầy đủ của `papers/<mã>/`. Nếu có các file `pages_*.pdf`, agent đọc chúng thay cho `paper.pdf`.
- Đường dẫn file cần ghi và `engine/schemas/card.json`.
- Yêu cầu của người hướng dẫn, để agent chú ý đúng kết quả.

Khi quay lại bước này để đọc lại, lý do nằm trong `status`. Đưa cho agent danh sách ký hiệu và công thức cần xem lại, cùng thẻ cũ trong `archive/`. **Không** đưa giá trị mà người đọc thứ hai tìm được, để lần đọc này vẫn độc lập.
