# Hướng dẫn sử dụng Graph Engineer

Graph Engineer đưa một chủ đề nghiên cứu từ bài báo khoa học tới mô phỏng MATLAB/Simulink đã kiểm chứng, kèm báo cáo Word. Bạn làm việc với nó bằng cách trò chuyện trong Claude Code. Claude làm từng bước, `engine` kiểm tra đầu ra trước khi cho đi tiếp, và bạn quyết định ở bốn điểm G1, G2, G3, G4.

## Bắt đầu nhanh

1. Mở Claude Code trong thư mục dự án này. Nếu được hỏi, cho phép hai máy chủ `matlab` và `paper-search`.
2. Gõ chủ đề, kèm đường dẫn PDF nếu đã có bài báo:

   ```text
   /research Điều khiển tốc độ động cơ DC bằng PI, bài báo ở inbox/bai_bao.pdf
   ```

3. Trả lời câu hỏi về yêu cầu của người hướng dẫn và những gì cần nộp.
4. Khi Claude dừng ở một điểm duyệt, đọc phần trình bày rồi gõ lệnh, ví dụ `DUYỆT G1`.
5. Khi xong, lấy kết quả trong `runs/<tên lần chạy>/deliverables/`.

## Đồ hình

![Đồ hình Graph Engineer: từ đề bài N0 tới hoàn tất, với bốn điểm duyệt G1 đến G4](images/graph-engineer.svg)

Để dễ đọc, hình bỏ bớt các đường sau:

| Khi nào | Graph quay về |
|---|---|
| Đang chờ PDF mà bạn gõ `ĐỔI BÀI` | G1 |
| `spec.json` bị sửa sau khi bạn duyệt G2 | G2, để duyệt lại |
| Mô hình bị sửa sau lần kiểm chứng cuối | N5, để kiểm chứng lại |
| Bản đánh giá bị sửa sau G4 | G4, để duyệt lại |

Không có bước N6.

## Từng bước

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

## Lệnh tại các điểm duyệt

Lệnh phải là **toàn bộ tin nhắn, nằm trên một dòng**. Chữ hoa hay thường, có dấu hay không dấu đều được: `duyet g1` cũng hợp lệ. Câu thường như "ok, duyệt nhé" không được tính là duyệt.

| Điểm | Lệnh | Điều xảy ra |
|---|---|---|
| G1 | `DUYỆT G1` | Dùng bài chính được đề xuất |
| | `DUYỆT G1 <mã bài>` | Chọn bài khác trong danh sách |
| | `TỪ CHỐI G1: <lý do>` | Tìm lại theo lý do bạn nêu |
| Chờ PDF | `ĐỔI BÀI` | Quay lại chọn bài khác |
| G2 | `DUYỆT G2` | Khóa đặc tả, bắt đầu dựng mô hình |
| | `TỪ CHỐI G2: <lý do>` | Sửa lại đặc tả |
| | `G2 ĐỌC LẠI: <lý do>` | Đọc lại bài báo |
| G3 | `G3 SỬA TIẾP` | Thêm lượt sửa |
| | `G3 ĐỔI GIẢ ĐỊNH` | Quay lại sửa đặc tả, rồi duyệt lại G2 |
| | `G3 DỪNG` | Thôi sửa, vẫn đánh giá và viết báo cáo |
| G4 | `DUYỆT G4` | Viết báo cáo |
| | `TỪ CHỐI G4: <lý do>` | Quay lại sửa đặc tả, rồi duyệt lại G2 |
| | `G4 DỪNG` | Viết báo cáo, ghi rõ kết quả chưa được duyệt |

### Nên xem gì trước khi duyệt

- **G1:** bài có đúng yêu cầu của người hướng dẫn không, có đủ bảng tham số và kết quả bằng số hoặc đồ thị không.
- **G2:** đây là điểm quan trọng nhất. Mở `spec.md` và xem theo thứ tự: giả định, chỗ hai lần đọc lệch nhau, công thức nghi sai, giá trị tham số kèm số trang, tiêu chí đạt. Nên mở PDF để đối chiếu vài giá trị.
- **G3:** sai số còn bao nhiêu, đã thử sửa những gì, nguyên nhân nằm ở mô hình hay ở giả định.
- **G4:** các vấn đề nghiêm trọng do bước đánh giá nêu, sau đó mới tới sai số. Đạt tiêu chí số chưa chắc mô hình đã đúng.

Ngưỡng sai số mặc định là 5% cho giá trị đơn và 10% cho đường cong. Bạn có thể yêu cầu ngưỡng khác ở G2.

## Đưa bài báo vào

- **Đã có PDF:** nêu đường dẫn khi gõ `/research`. Đưa được nhiều file, tối đa 10; hệ thống đọc tối đa 5. File đầu tiên được đề xuất làm bài chính.
- **Bài trả phí:** Claude nêu mã bài. Bạn tự tải rồi đặt vào `inbox/<mã bài>.pdf`, sau đó nhắn cho Claude.
- **PDF bị khóa và dài hơn 10 trang:** in lại thành PDF mới rồi đưa vào.

Sci-Hub đã bị chặn trong cấu hình dự án.

## Tạm dừng, tiếp tục, theo dõi

| Gõ trong Claude Code | Tác dụng |
|---|---|
| `/research status` | Xem đang ở bước nào, còn thiếu gì |
| `/research resume` | Tiếp tục lần chạy đang mở, kể cả sau khi tắt máy |
| `/research resume <tên>` | Mở lại một lần chạy đã đóng |

Mỗi lúc chỉ có một lần chạy được mở. Muốn chuyển sang chủ đề khác, bảo Claude đóng lần chạy hiện tại; dữ liệu vẫn còn và mở lại được.

Bạn cũng có thể chạy trực tiếp trong terminal, tại thư mục dự án:

```powershell
uv run python -m engine.graph status
```

```powershell
uv run python -m engine.graph stats
```

`stats` cho biết thời gian từng bước và số lần phải quay lại.

## Kết quả nằm ở đâu

Mỗi lần chạy có một thư mục `runs/<tên lần chạy>/`:

| Mục | Nội dung |
|---|---|
| `spec.md` | Đặc tả để bạn đọc và duyệt ở G2 |
| `model/` | Mô hình Simulink và `params.m` |
| `results/<số>/` | Số liệu và kết quả chấm của từng lần kiểm chứng |
| `repairs.md` | Nhật ký các lần sửa mô hình |
| `report/` | Báo cáo Word và hình |
| `deliverables/` | Gói để nộp |
| `archive/` | Bản cũ của các file đã làm lại |

Để chạy lại mô phỏng trên máy khác, chép cả thư mục `deliverables/`, mở MATLAB và chạy `run_all.m`. Kết quả nằm trong `results_rerun/`. Máy đó cần có Simulink và các toolbox mà mô hình dùng.

`runs/` và `inbox/` không được đưa vào git. Hãy tự sao lưu những lần chạy quan trọng.

## Ba quy tắc của hệ thống

1. **Không tự điền số bài báo không ghi.** Số thiếu được ghi là giả định và bạn duyệt ở G2.
2. **Không đổi đề giữa chừng.** Sau G2, muốn đổi công thức, tham số, giả định hay tiêu chí thì phải duyệt lại G2.
3. **Không sửa tay kết quả.** Chỉ `engine` được ghi `results/`, trạng thái và lượt duyệt. Bạn cũng không nên sửa các file này.

Hook chặn những thao tác làm tắt thường gặp, nhưng không phải lớp bảo mật tuyệt đối.

## Khi gặp trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Đã gõ lệnh duyệt mà không đi tiếp | Kiểm tra lệnh có đứng một mình trên một dòng và đúng điểm hiện tại không. Gõ `/research status` để xem lệnh hợp lệ |
| Báo file đã đổi sau khi duyệt | Xem phần thay đổi rồi gõ lại lệnh duyệt |
| Không kết nối được MATLAB | Mở MATLAB rồi bảo Claude thử lại |
| `Unrecognized function` khi dựng mô hình | Bảo Claude chạy `satk_initialize` cho phiên MATLAB này |
| `Lỗi hạ tầng` ở N5 | Lượt sửa không bị trừ. Bảo Claude đọc nhật ký được nêu |
| Báo mô hình chưa thay đổi | Mô hình chưa được sửa hoặc chưa lưu |
| Hook chặn một lệnh | Đọc lý do. Hook đôi khi chặn nhầm lệnh chỉ đọc; khi đó dùng cách đọc file thông thường |

Không nên để Claude Code và Antigravity cùng điều khiển MATLAB trong lúc đang dựng mô hình; trường hợp này chưa được thử.

## Giới hạn hiện tại

- Bốn lĩnh vực đã có hồ sơ: điều khiển và động cơ, điện tử công suất, robot, tín hiệu và AI. Cả bốn đều **chưa được hiệu chuẩn** bằng một lần chạy trọn vẹn (ghi ngày 2026-12-22).
- Hệ thống ưu tiên tái hiện bài báo. Phần cải tiến làm sau khi đã tái hiện được.
- Giá trị đọc bằng mắt từ hình kém chính xác hơn giá trị trong bảng.
- Chưa thử với model reference và data dictionary của Simulink.

Tài liệu liên quan: [kết quả thử khả thi](feasibility.md), [các quyết định thiết kế](decisions.md).
