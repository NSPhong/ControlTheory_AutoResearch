# Graph Engineer

Đọc bài báo khoa học và tái hiện bằng MATLAB/Simulink. `engine/` giữ trạng thái và chấm kết quả; skill `/research` điều phối; người dùng duyệt ở G1, G2, G3, G4.

## Lệnh

- `/research <chủ đề>`, `/research resume`, `/research status`
- `uv run pytest`: test nhanh. `uv run pytest -m matlab`: test cần MATLAB, khoảng 90 giây.
- `uv run python -m engine.graph mermaid`: in graph. `stats`: thời gian và lượt sửa mỗi lần chạy.

## Ba quy tắc

1. Không tự điền tham số bài báo không ghi. Đó là giả định, và người dùng duyệt.
2. Sau G2, muốn đổi công thức, tham số hay tiêu chí thì quay lại G2.
3. Không ghi vào `results/`, `state.json`, `approvals.json`. Chỉ `engine` được ghi.

## Khi sửa code trong `engine/`

- Đóng lần chạy đang mở trước, vì hook chặn sửa `engine/`.
- `transitions`, `state`, `approvals`, `guard_rules` chỉ dùng thư viện chuẩn: hook chạy chúng bằng `python` ngoài môi trường uv.
- Đổi cạnh của graph thì sửa bảng `EDGES` và test chạy khô.

@memory/advisor.md
