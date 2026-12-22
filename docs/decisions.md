# Các quyết định AI đã tự chọn khi xây

Mỗi dòng: quyết định, lý do, và cái giá nếu quyết định đó sai.

- **Task 1** không cài Poppler, cắt PDF >10 trang bằng pypdf — Read trọn file ngắn đã đủ, tránh cài phần mềm — nếu sai: PDF nặng ảnh có thể đọc kém, khi đó cài Poppler
- **Task 1** --log-folder ~/.matlab/mcp-logs và mcp<2 — máy chủ không chạy nếu thiếu — nếu sai: chỉ phải sửa .mcp.json
- **Task 1** mở phiên mới (Step 5) dời tới trước Task 11 — đã thử máy chủ trực tiếp bằng client nhỏ — nếu sai: lỗi nối chỉ lộ ở Task 11
- **Task 3** mã băm lượt duyệt G3/G4 dùng verification.json thay comparison.json — kế hoạch gọi hai tên cho cùng một file, Task 6 chỉ sinh verification.json — nếu sai: đổi một tên file
- **Task 5** timeout_s là trường bắt buộc, không mặc định ngầm 600 — để người dùng thấy trong đặc tả — nếu sai: AI phải ghi thêm một số
- **Task 6** render_md nhận thêm open_issues và domain — kế hoạch yêu cầu in hai mục này nhưng chữ ký thiếu — nếu sai: không ảnh hưởng nơi gọi khác
- **Task 7** overrides chỉ được dùng biến có trong parameters — để mọi số đều có nguồn — nếu sai: AI phải khai thêm một tham số
- **Task 8** khi quay lại một bước, đầu ra cũ được cất vào archive/ — nếu không, advance sẽ nhận lại file cũ như bản mới — nếu sai: phải chép lại từ archive
- **Task 8** G2 chỉ nhận duyệt cho đúng bản spec.md đã trình bày — sửa spec.json tại G2 thì phải duyệt lại — nếu sai: thêm một lần gõ duyệt
- **Task 8** từ chối kiểm chứng lại khi mô hình chưa đổi sau lần không đạt — tránh mất lượt sửa vô ích — nếu sai: phải lưu lại file mô hình
- **Task 9** thêm engine/pdf.py, tự cắt PDF dài khi rời WAIT_PDF — đi cùng quyết định không cài Poppler — nếu sai: cài Poppler rồi bỏ module này
- **Task 9** bước kiểm tra "/research status" trong phiên mới dời tới Task 11 cùng việc chấp thuận MCP — cần người dùng mở phiên — nếu sai: lỗi nạp skill lộ muộn
- **Final** soát cả nhánh trước khi Task 11 và 12 xong — hai task đó cần người dùng, code đã đủ — nếu sai: sửa đổi sau hiệu chuẩn không được soát lần này
- **Final** mỗi tín hiệu một file CSV thay signals.csv chung — tín hiệu có mốc thời gian khác nhau — nếu sai: chỉ đổi compare.py và ge_run.m
- **Final** mô hình đổi sau kiểm chứng thì graph tự quay về N5 (cạnh mới) — nếu không sẽ kẹt ở N8 hoặc báo đạt cho mô hình khác — nếu sai: lưu lại file mô hình tốn thêm một lần chạy MATLAB
- **Final** tham số ghi nguồn là bài báo phải trùng ký hiệu, giá trị, đơn vị, trang với lần đọc — nếu sai: AI phải chép đúng cách viết đơn vị trong thẻ
- **Final** kịch bản dừng sớm là không đạt — nếu sai: bài toán có điều kiện dừng phải đặt stop_time phù hợp
- **Final** PDF khóa trên 10 trang chỉ báo người dùng, không cài thêm cryptography — cài cần hỏi — nếu sai: người dùng phải in lại PDF
- **Final** vượt hàng rào bằng shell cố ý, và ghi file qua evaluate_matlab_code — giữ, thiết kế đã nói hook không phải lớp bảo mật — nếu sai: AI cố tình vẫn làm giả được
- **Final** số viết thẳng ở Step, Saturation, Integrator không cảnh báo — giữ, kế hoạch giới hạn 4 loại khối; N7 đọc mô hình — nếu sai: một số lạ lọt qua C2
- **Final** settling time của tín hiệu không ổn định — giữ, giá trị cuối là định nghĩa thông dụng — nếu sai: chỉ số vô nghĩa với tín hiệu dốc
- **Final** quá hạn tổng của MATLAB là lỗi hạ tầng — giữ, đã có hạn riêng từng kịch bản — nếu sai: mô hình treo không trừ lượt
- **Final** đơn vị viết khác gây đọc lại một lần — giữ — nếu sai: tốn một lần đọc
- **Final** mô hình tham chiếu và data dictionary chưa thử — giữ, ngoài bản đầu — nếu sai: C2 có thể báo sai

- **Task 11** thêm engine/report_doc.py thay skill docx — máy không có thư viện docx, Word, LibreOffice — nếu sai: phải tự bảo trì khoảng 200 dòng

## Lỗi nhỏ biết trước, chưa sửa

- "thêm 3 lượt" ở G3 thực tế cho 4 lần chạy
- hàng rào chặn nhầm vài lệnh vô hại (đọc results/ bằng python open, ls engine/matlab trước G2)
- thiếu spec.json tại G2 thì advance báo lỗi thô
