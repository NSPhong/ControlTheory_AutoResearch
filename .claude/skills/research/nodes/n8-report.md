# N8: Báo cáo

Đầu ra: `report/report.docx`, và thư mục `deliverables/`.

1. Chạy `uv run python -m engine.graph report-data`. Lệnh này ghi `report/report_data.json`, hình trong `report/figures/`, và gói `deliverables/`.
2. Dựng `report/report.docx` bằng skill docx, tiếng Việt. Mọi con số lấy từ `report_data.json`, không gõ lại từ trí nhớ. Thứ tự:
   1. Kết luận: `verdict` và `status_text`, nguyên văn.
   2. Yêu cầu của người hướng dẫn và phần nào đã trả lời được.
   3. Bài báo chính và các bài bổ sung.
   4. Mô hình: công thức, bảng tham số kèm cột nguồn.
   5. Giả định, và giá trị đọc bằng mắt từ hình.
   6. Kết quả so với bài báo: bảng sai số và hình.
   7. Vấn đề còn lại, nghiêm trọng nhất trước, và các hạn chế.
   8. Cách chạy lại.
3. Lần chạy không tái hiện được thì nói thẳng ở câu đầu, nêu chỗ lệch và nguyên nhân khả dĩ.
4. Chuyển báo cáo sang ảnh và xem từng trang: bảng tràn, hình mờ, công thức lỗi. Không chuyển được thì báo người dùng là chưa xem.
5. Chạy lại `report-data` để chép `report.docx` vào `deliverables/`, rồi `advance`.
6. Đề xuất dòng mới cho `memory/lessons.md` và `memory/advisor.md`. Người dùng đồng ý mới ghi.
