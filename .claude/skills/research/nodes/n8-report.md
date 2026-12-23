# N8: Báo cáo

Đầu ra: `report/report.docx`, và thư mục `deliverables/`.

1. Chạy `uv run python -m engine.graph report-data`. Lệnh này ghi `report/report_data.json`, hình trong `report/figures/`, và gói `deliverables/`.
2. Dựng `report/report.docx` bằng `engine/report_doc.py` (lớp `Doc`; tạo luôn bản `report.html` cùng nội dung, không cần cài gì), tiếng Việt. Ví dụ dùng nằm trong `tests/test_report_doc.py`. Script dựng báo cáo để trong thư mục tạm. Mọi con số lấy từ `report_data.json`, không gõ lại từ trí nhớ. Thứ tự:
   1. Kết luận: `verdict` và `status_text`, nguyên văn.
   2. Yêu cầu của người hướng dẫn và phần nào đã trả lời được.
   3. Bài báo chính và các bài bổ sung.
   4. Mô hình: công thức, bảng tham số kèm cột nguồn.
   5. Giả định, điều bài không ghi (`not_stated`) và đã chọn thế nào, và giá trị đọc bằng mắt từ hình.
   6. Kết quả so với bài báo: bảng sai số và hình.
   7. Vấn đề còn lại, nghiêm trọng nhất trước, và các hạn chế.
   8. Cách chạy lại.
3. Lần chạy không tái hiện được thì nói thẳng ở câu đầu, nêu chỗ lệch và nguyên nhân khả dĩ.
4. In `report.html` ra `report/report.pdf` bằng Edge (`msedge --headless --no-pdf-header-footer --print-to-pdf=<pdf> <html>`) rồi đọc từng trang: bảng tràn, hình mờ, công thức lỗi. PDF có cùng nội dung nhưng không phải bản Word được dựng hình; máy không có Word hay LibreOffice thì nói rõ với người dùng là chưa xem được chính file Word.
5. Chạy lại `report-data` để chép `report.docx` vào `deliverables/`, rồi `advance`.
6. Đề xuất dòng mới cho `memory/lessons.md` và `memory/advisor.md`. Người dùng đồng ý mới ghi.
