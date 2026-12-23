# ControlTheory_AutoResearch: Graph Engineer

Graph Engineer đưa một chủ đề nghiên cứu từ bài báo khoa học tới mô phỏng MATLAB/Simulink đã kiểm chứng, kèm báo cáo Word. Bạn làm việc với nó bằng cách trò chuyện trong Claude Code. Claude làm từng bước, `engine` kiểm tra đầu ra trước khi cho đi tiếp, và bạn quyết định ở bốn điểm G1, G2, G3, G4.

## Đồ thị

![Đồ hình Graph Engineer: từ đề bài N0 tới hoàn tất, với bốn điểm duyệt G1 đến G4](docs/images/graph-engineer.svg)

Để dễ đọc, hình bỏ bớt các đường sau:

| Khi nào | Graph quay về |
|---|---|
| Đang chờ PDF mà bạn gõ `ĐỔI BÀI` | G1 |
| `spec.json` bị sửa sau khi bạn duyệt G2 | G2, để duyệt lại |
| Mô hình bị sửa sau lần kiểm chứng cuối | N5, để kiểm chứng lại |
| Bản đánh giá bị sửa sau G4 | G4, để duyệt lại |

Không có bước N6.

### Từng bước

| Bước | Việc được làm | Kết quả |
|---|---|---|
| N0 | Làm rõ đề bài, chọn lĩnh vực | `brief.json` |
| N1 | Tìm bài báo. Bỏ qua nếu bạn đã đưa PDF | `candidates.json` |
| **G1** | **Bạn chọn bài báo chính** | |
| Chờ PDF | Nhận file, cắt PDF dài hơn 10 trang | `papers/<mã bài>/` |
| N2 | Đọc công thức, tham số, kết quả | `card.json` |
| N3 | Một agent khác đọc lại độc lập, rồi so hai lần đọc | `check.json`, `open_issues.json` |
| N4 | Lập mô hình toán, giả định, tiêu chí đạt | `spec.json`, `spec.md` |
| **G2** | **Bạn duyệt đặc tả** | |
| N5 | Dựng mô hình Simulink, chạy và so với bài báo | `model/`, `results/` |
| **G3** | **Bạn gỡ, chỉ khi đã hết lượt sửa** | |
| N7 | Một agent độc lập tìm lỗi mà phép so số bỏ sót | `evaluation.json` |
| **G4** | **Bạn duyệt kết quả** | |
| N8 | Viết báo cáo và đóng gói | `report/`, `deliverables/` |

N3 có thể đưa graph về N2 để đọc lại một lần, hoặc về G1 nếu bài báo không có kết quả nào để so.

## Yêu cầu

- Claude Code.
- MATLAB có Simulink, kèm Simulink Agentic Toolkit (đã dùng với R2025a).
- [uv](https://docs.astral.sh/uv/) và Python 3.13 trở lên.

`.claude/settings.json` có một đường dẫn riêng tới thư mục toolkit; sửa lại cho đúng máy của bạn.

## Bắt đầu nhanh

1. Mở Claude Code trong thư mục dự án. Nếu được hỏi, cho phép hai máy chủ `matlab` và `paper-search`.
2. Gõ chủ đề, kèm đường dẫn PDF nếu đã có bài báo:

   ```text
   /research Điều khiển tốc độ động cơ DC bằng PI, bài báo ở inbox/bai_bao.pdf
   ```

3. Trả lời câu hỏi về yêu cầu của người hướng dẫn và những gì cần nộp.
4. Khi Claude dừng ở một điểm duyệt, đọc phần trình bày rồi gõ lệnh, ví dụ `DUYỆT G1`.
5. Khi xong, lấy kết quả trong `runs/<tên lần chạy>/deliverables/`.

`/research status` cho biết đang ở bước nào, `/research resume` tiếp tục lần chạy đang mở.

## Ba quy tắc

1. **Không tự điền số bài báo không ghi.** Số thiếu được ghi là giả định và bạn duyệt ở G2.
2. **Không đổi đề giữa chừng.** Sau G2, muốn đổi công thức, tham số, giả định hay tiêu chí thì phải duyệt lại G2.
3. **Không sửa tay kết quả.** Chỉ `engine` được ghi `results/`, trạng thái và lượt duyệt.

Hook chặn những thao tác làm tắt thường gặp, nhưng không phải lớp bảo mật tuyệt đối.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `engine/` | Giữ trạng thái đồ thị, kiểm tra đầu ra, chấm kết quả |
| `.claude/skills/research/` | Skill `/research` và hướng dẫn từng bước |
| `.claude/agents/` | Agent đọc bài, đọc đối chứng, đánh giá |
| `.claude/hooks/` | Ghi lượt duyệt và chặn thao tác sai bước |
| `memory/` | Yêu cầu của người hướng dẫn và bài học mô phỏng |
| `tests/` | `uv run pytest`; test cần MATLAB: `uv run pytest -m matlab` |
| `docs/` | Tài liệu |

`runs/` và `inbox/` không được đưa vào git.

## Giới hạn hiện tại

- Bốn lĩnh vực đã có hồ sơ (điều khiển và động cơ, điện tử công suất, robot, tín hiệu và AI) đều chưa được đánh dấu là đã hiệu chuẩn.
- Hệ thống ưu tiên tái hiện bài báo. Phần cải tiến làm sau khi đã tái hiện được.
- Giá trị đọc bằng mắt từ hình kém chính xác hơn giá trị trong bảng.
- Chưa thử với model reference và data dictionary của Simulink.

## Tài liệu

- [Hướng dẫn sử dụng đầy đủ](docs/manual.md): lệnh duyệt, nội dung cần xem trước khi duyệt, xử lý trục trặc
- [Kết quả thử khả thi](docs/feasibility.md)
- [Các quyết định thiết kế](docs/decisions.md)
- [Hiệu chuẩn](docs/calibration.md)
