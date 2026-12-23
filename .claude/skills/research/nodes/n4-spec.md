# N4: Lập mô hình toán

Đầu ra: `spec.json` theo `engine/schemas/spec.json`. `spec.md` và `model/params.m` được sinh tự động, không viết tay.

## Chuẩn bị

1. Đọc `papers/*/card.json`, `open_issues.json`, và lý do trong `status` nếu bị trả lại. Bản cũ nằm trong `archive/`; chép lại rồi sửa đúng chỗ được yêu cầu.
2. Đọc hồ sơ lĩnh vực `engine/domains/<domain>.json` ở gốc dự án: chỉ số nên dùng, lưu ý, toolbox cần có, nhóm skill MathWorks nên có.
3. Gọi `detect_matlab_toolboxes`. Thiếu toolbox thì báo ngay, và chọn cách dựng không cần toolbox đó nếu có.
4. Dùng skill `specifying-plant-models` cho đối tượng vật lý, `specifying-mbd-algorithms` cho bộ điều khiển và thuật toán. Chỉ lấy cách phân tích; đầu ra vẫn là `spec.json`.

## Viết đặc tả

- **targets:** một số hình hoặc bảng của bài chính, đủ để trả lời yêu cầu của người hướng dẫn. Không cố tái hiện cả bài.
- **scenarios:** mỗi điều kiện chạy là một kịch bản. So sánh hai bộ điều khiển là hai kịch bản. `overrides` chỉ dùng tên đã có trong `parameters`. `timeout_s` mặc định 600. Có ngẫu nhiên thì ghi `seeds`, và mô hình dùng biến `ge_seed`.
- **parameters:** mọi con số mà mô hình cần, kể cả biên độ tín hiệu vào và điều kiện đầu.

| Tình huống | `source` |
|---|---|
| Có trong bài | `paper`, kèm mã bài và trang. Ký hiệu, giá trị, đơn vị, trang phải đúng y như trong `card.json` (hoặc `check.json`); `advance` so từng cái |
| Tính ra được, kể cả đổi đơn vị | `derived`, kèm phép tính |
| Bài không ghi | `assumption`, kèm lý do chọn giá trị đó và ảnh hưởng dự kiến |

- Ký hiệu còn thiếu trong `open_issues.json` mà mô hình không cần: ghi vào `unused_symbols` kèm lý do.
- Mục "Bài báo không ghi" trong `spec.md` lấy từ `not_stated` của thẻ đọc. Bạn chọn thế nào cho từng điểm thì nói rõ với người dùng ở G2.
- Hai lần đọc lệch nhau: chọn giá trị có căn cứ hơn, ghi giá trị còn lại vào `alternatives`.
- Hệ số trong công thức phụ thuộc đơn vị: đổi hết về SI, ghi `derived`.
- **criteria:** ngưỡng là tỉ lệ: `scalar` 0.05, `curve` 0.10, `ordering` phải đúng. Muốn ngưỡng khác thì nói rõ lý do với người dùng ở G2. Giá trị đọc bằng mắt từ hình có `read_from_figure: true`. `expected` bằng 0 thì cần `abs_tolerance`. `expected` luôn là số của bài báo, không phải số bạn tự tính.
- `settling_time_2pct` và `rise_time_10_90` tính từ t = 0, mức 0% là giá trị tại t = 0. Đặt bước nhảy ở t = 0; nếu bài đặt muộn hơn thì cộng thời điểm đó vào `expected` và ghi rõ.
- Tên MATLAB và tên tín hiệu: chữ cái, số, gạch dưới, bắt đầu bằng chữ cái, không trùng từ khóa.

Trước khi `advance`, kiểm tra thứ nguyên của từng công thức và ước lượng nhanh một kết quả bằng tay. Bài báo có lỗi in thì nêu ra ở G2, không lặng lẽ sửa.
