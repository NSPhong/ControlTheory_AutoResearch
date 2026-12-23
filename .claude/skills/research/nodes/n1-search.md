# N1: Tìm bài báo

Đầu ra: `candidates.json` theo `engine/schemas/candidates.json`. Tối đa 10 bài, `read: true` cho tối đa 5 bài, gồm bài chính.

1. Tìm bằng công cụ của máy chủ `paper-search`. Dùng ít nhất hai nguồn, ví dụ OpenAlex và arXiv; tìm bằng tiếng Anh với hai hoặc ba cách diễn đạt.
2. Chọn bài theo thứ tự ưu tiên:
   1. Đúng yêu cầu của người hướng dẫn.
   2. Có bảng tham số đầy đủ và kết quả bằng số hoặc đồ thị rõ. Bài hay mà thiếu tham số thì không tái hiện được.
   3. Có toàn văn truy cập mở.
3. Bài truy cập mở: tải PDF vào `inbox/<mã bài>.pdf` ở gốc dự án. Luôn để `use_scihub` là false. Bài trả phí: ghi `fulltext: false`, người dùng sẽ tự tải.
4. `id` chỉ gồm chữ không dấu, số, dấu chấm, gạch ngang, gạch dưới; mã arXiv dùng được ngay.
5. `reason`: một câu nói rõ bài có gì để tái hiện. Chưa mở toàn văn thì ghi "chưa kiểm tra bảng tham số".

Nguồn nào lỗi hoặc giới hạn tốc độ thì đổi nguồn khác, và nói với người dùng nguồn nào không tra được. Quay lại từ `TỪ CHỐI G1` thì đọc lý do trong `status` và tìm theo hướng đó.
