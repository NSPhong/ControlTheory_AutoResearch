# N7: Đánh giá độc lập

Đầu ra: `evaluation.json`.

Nếu là phiên MATLAB mới, chạy trước lệnh `addpath...; satk_initialize` trong `nodes/n5-build.md`, để agent đọc được mô hình.

Gọi một subagent `result-evaluator`. Chỉ đưa đường dẫn đầy đủ của:

- `brief.json`, `spec.json`, `model/`.
- `results/<lượt cuối>/`, trong đó có `verification.json`.
- PDF bài chính, hoặc các file `pages_*.pdf`.
- File cần ghi và `engine/schemas/evaluation.json`.

Không đưa `repairs.md`, không kể đã sửa gì, không nói bạn nghĩ kết quả đúng hay sai. Sau khi người dùng duyệt G4, sửa `evaluation.json` hay mô hình thì graph quay lại. Agent nêu vấn đề bạn không đồng ý thì vẫn giữ nguyên, và trình bày cả hai ý kiến ở G4.
