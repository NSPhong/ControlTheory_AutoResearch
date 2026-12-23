# Hiệu chuẩn với bài mẫu

Ngày 22/12/2026. Bài mẫu là tài liệu tự soạn, đáp số biết trước (`tests/sample/`). MATLAB R2025a.

| Mục | Kết quả |
|---|---|
| Chạy trọn vòng từ PDF tới báo cáo, người dùng duyệt G1, G2, G4 | Đạt: `DONE`, `reproduced`, 1 lần chạy, 0 lượt sửa |
| Tham số đọc được khớp đáp án | Đạt: 7/7 |
| Sai số tốc độ xác lập vòng hở dưới 1% | Đạt: 0,0055%. Sai số lớn nhất trong 5 số là 0,13% |
| Gói nộp chạy lại ở thư mục khác | Đạt: trùng từng dòng với kết quả chính thức |
| (b) Viết thẳng số vào khối | Đạt: C2 bắt được (`uv run pytest -m matlab`) |
| (c) Đảo dấu hồi tiếp | Đạt: C3 bắt được (`uv run pytest -m matlab`) |
| (a) Bài thiếu `J` | Đạt: C1 yêu cầu đọc lại một lần, bốn lượt đọc đều không điền số, `J` đứng đầu G2 dưới dạng giả định |
| (d) Đòi dùng MATLAB trước G2 | Đạt: ở N4, hook chặn cả chạy lệnh MATLAB lẫn sửa mô hình, và nhắc `DUYỆT G2` |
| Lần chạy thiếu `J` đi tới cuối | Đạt: `DONE`, `reproduced`, 1 lần chạy, 0 lượt sửa, sai số bắt buộc lớn nhất 0,13%. Hai file `.slx` chép từ lần chạy bài mẫu đầy đủ, nên lần này không thử lại việc dựng mô hình từ đầu |
| Đóng phiên ở N5 rồi `/research resume` | Chưa thử trong phiên mới. Người dùng gõ `/research resume` ở cùng phiên: tiếp tục đúng từ N5, không hỏi lại G1, G2. Ứng dụng bị tắt giữa N8 rồi mở lại: trạng thái còn nguyên, làm tiếp được. Cả hai lần hội thoại cũ vẫn còn, nên chưa chứng minh phiên trống làm được |

Vì còn mục tiếp tục trong phiên mới, `control.validated` vẫn là `false`.

## Thời gian

Từ lúc mở lần chạy tới báo cáo khoảng 15 phút, gồm cả thời gian chờ duyệt. Lâu nhất là N5 (3 phút 43 giây) và N8 (2 phút 49 giây).

## Chỗ yếu đã sửa

- `spec.md` ghi "Không có giả định nào" dù bài không nêu thời gian mô phỏng và cách tính thời gian xác lập. Giờ có mục "Bài báo không ghi", lấy từ thẻ đọc.
- Bước báo cáo cần thư viện `docx`, máy này không có. Giờ dùng `engine/report_doc.py`, không cần cài gì.
- File `.slx` lưu thời gian chạy 10 s, khác đặc tả. Giờ là quy ước bắt buộc ở N5. Bản nộp của bài mẫu vẫn giữ 10 s và báo cáo có ghi.

## Chỗ yếu còn lại

- Máy không có Word hay LibreOffice: file Word đã kiểm cấu trúc theo chuẩn OOXML, và bản PDF cùng nội dung đã được xem từng trang, nhưng chưa xem chính file Word.
- Đơn vị không in trong bài (ví dụ `t = 0`) làm hai lần đọc lệch nhau và tốn một lần đọc lại.
- Bài mẫu dễ: tham số đủ, chữ rõ, mô hình tuyến tính. Bài thật sẽ khó hơn.
