# Kết quả thử khả thi (Task 1)

Ngày 2026-12-22, Windows 11 build 26300, MATLAB R2025a, Claude Code 2.1.195.

| Mục | Kết quả | Ghi chú |
|---|---|---|
| License | Đạt | Checkout được Simulink, Control, Simscape, Simscape Electrical, Simscape Multibody (`SimMechanics`), Simulink Test, Stateflow, Signal Processing, Deep Learning, Robotics, Motor Control, UAV |
| MATLAB qua MCP | Đạt, cần hai điều chỉnh | Xem bên dưới |
| `matlab -batch` | Đạt | Lần đầu 33 giây, các lần sau 5–6 giây; chạy được khi phiên MCP đang mở |
| Đọc PDF | Đạt với file ngắn | Đọc trọn file 3 trang: đúng mọi công thức, chỉ số dưới, giá trị và đơn vị. Đọc theo khoảng trang báo thiếu `pdftoppm` |
| Tìm và tải bài | Đạt, cần một điều chỉnh | OpenAlex và arXiv trả kết quả; tải được PDF arXiv 14 trang |
| `PreToolUse` từ chối | Đạt | Chặn được trong chế độ auto. Hook cũng nhận lệnh của subagent, có thêm trường `agent_id`. Chưa thử ở chế độ bypass permissions |
| `UserPromptSubmit` | Đạt | Báo cáo của subagent cũng đi qua hook, không có trường phân biệt, nhưng nội dung luôn nằm trong thẻ `<agent-message>` |

## Điều chỉnh bắt buộc

1. **`--log-folder` ngoài AppData.** Mặc định, máy chủ MATLAB đặt socket trong `%TEMP%` và báo `access denied for socket file`. Lỗi đã biết: matlab/matlab-mcp-server số 37 và 120. Dùng `~/.matlab/mcp-logs`; thư mục phải có sẵn.
2. **Gọi `satk_initialize` mỗi phiên MATLAB.** Nếu chưa gọi, `model_edit` báo `Unrecognized function`. Bước N5 gọi:
   `addpath(fullfile(getenv('USERPROFILE'),'.matlab','agentic-toolkits','simulink')); satk_initialize`
3. **`operations` của `model_edit` là chuỗi JSON một dòng**; `scope` gốc là `root`.
4. **paper-search-mcp 0.1.4 cần `mcp<2`**, nếu không sẽ lỗi `No module named 'mcp.server.fastmcp'`.
5. **Hook phải tự ghi UTF-8 ra stdout.** Console của máy dùng mã GBK, in tiếng Việt trực tiếp sẽ lỗi.

## Quyết định

- Không cài Poppler. PDF dài được cắt thành các phần tối đa 10 trang bằng `pypdf`, mỗi phần đọc trọn file.

## Nối trong Claude Code

- Hai máy chủ trong `.mcp.json`, ba agent và skill `/research` đã nạp được trong phiên Claude Code của ứng dụng desktop. `satk_initialize` gọi qua MCP báo PASS.
- `.claude/settings.json` chặn hẳn công cụ `download_scihub`.
