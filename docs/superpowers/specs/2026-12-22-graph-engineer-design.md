# Thiết kế: Graph Engineer cho nghiên cứu MATLAB/Simulink

Ngày: 2026-12-22 · Trạng thái: đã soát độc lập, chờ người dùng duyệt

Ký hiệu: **[Bạn]** là điều người dùng đã nói hoặc đã chọn. **[Đề xuất]** là lựa chọn của người thiết kế, có thể sửa.

## 1. Mục đích

- **[Bạn]** Xây một Graph Engineer quanh Claude Code: workflow, công cụ, memory, plugin và Human-in-the-Loop. Hệ thống đọc bài báo khoa học và mô phỏng MATLAB/Simulink theo chủ đề người hướng dẫn giao.
- **[Bạn]** Tận dụng tối đa MCP, plugin, repo có sẵn; không có mới tự viết.
- **[Bạn]** Chủ đề có thể thuộc bốn lĩnh vực: điều khiển và động cơ; điện tử công suất; robot, xe, UAV; tín hiệu và AI.
- **[Bạn]** Tái hiện trước, cải tiến sau.
- **[Đề xuất]** Kết quả cần đạt: một mô phỏng tái hiện được kết quả của bài báo. Mỗi con số truy ngược được về trang trong bài báo hoặc về một giả định người dùng đã duyệt.

"Graph" ở đây là đồ thị điều phối công việc (bước, cạnh, trạng thái, cổng kiểm tra), không phải knowledge graph.

## 2. Phạm vi

**Làm trong bản đầu**

- Một lệnh `/research <chủ đề>` chạy trọn graph, dừng ở bốn điểm duyệt, tắt máy vẫn chạy tiếp được.
- Tái hiện một bài báo chính cho mỗi lần chạy. Các bài khác (tối đa 5 bài được đọc kỹ) dùng để bổ sung tham số và đối chiếu.
- Kiểm thử hệ thống bằng một bài toán có đáp số biết trước.

**Không làm**

- LightRAG, RAGFlow, cơ sở dữ liệu graph **[Bạn]**. MinerU, Docling cũng không dùng; đọc PDF bằng công cụ Read của Claude Code **[Bạn]**.
- LangGraph hoặc ứng dụng chạy ngoài Claude Code.
- Nhánh cải tiến bài báo **[Bạn]**: để bản sau, dùng mô hình đã tái hiện làm mốc so sánh.
- Giao diện web, sinh code nhúng, chạy thời gian thực.
- Đóng gói thành plugin để chia sẻ. Bản đầu là file trong dự án.

**Bị coi là thất bại, dù chạy được**

- AI tự điền tham số bài báo không ghi mà không báo.
- AI chỉnh tham số hoặc nới sai số để kết quả "khớp".
- Mô hình được dựng khi người dùng chưa duyệt mô hình toán.
- Báo "đạt" khi phép so sánh chưa thực sự chạy.

## 3. Hiện trạng máy (kiểm tra ngày 2026-12-22)

- MATLAB R2025a tại `E:\Phong - Software test\Matlab`, có thư mục Simulink, Control System, Simscape (`physmod`), Simulink Test, Stateflow và nhiều toolbox khác. Có thư mục không đồng nghĩa có license; bước đầu tiên là kiểm tra bằng `license('test', ...)`.
- MATLAB và Simulink Agentic Toolkit 2026.11.a cùng MATLAB MCP Server v0.16.0 **đã được cài** tại `~\.matlab\agentic-toolkits`, nhưng mới cấu hình cho Gemini CLI. `claude mcp list` chưa có server nào.
- Chưa có `pdftoppm` (Poppler) trong PATH. Theo tài liệu, Read cần nó để đọc PDF theo khoảng trang, nên phải cài ở bước 1 (hỏi người dùng trước khi tải).
- Có Python 3.13, uv, Node, Git. Dự án là thư mục trống, chưa có git.

Hệ quả: không cần cài lại toolkit, chỉ cần nối nó vào Claude Code.

## 4. Các hướng đã cân nhắc

| Hướng | Được | Mất |
|---|---|---|
| A. Chỉ skill và CLAUDE.md | Nhanh, dễ sửa | AI có thể bỏ bước, bỏ qua điểm duyệt |
| **B. Kết hợp skill, subagent, hook, file trạng thái** | Điểm duyệt chặn bằng code, chạy tiếp được | Phải viết và kiểm thử hook, file trạng thái |
| C. Toàn bộ bằng Workflow script | Thứ tự chạy chặt nhất | Không dừng giữa chừng để hỏi được; phải tách script tại mỗi điểm duyệt |

**[Bạn]** chọn B.

## 5. Graph

```text
N0 Nhận đề ─(đã có PDF)────────┐
   └→ N1 Tìm bài báo ────────→ ★G1 → [Chờ PDF nếu thiếu] → N2 Đọc → N3 Đọc đối chứng → [C1]
C1 đạt → N4 Đặc tả → ★G2 → N5 Dựng Simulink → [C2] → N6 Chạy → [C3] → N7 Đánh giá độc lập → ★G4 → N8 Báo cáo
```

Các cạnh quay lại và rẽ nhánh:

| Từ | Điều kiện | Tới |
|---|---|---|
| G1 | `TỪ CHỐI G1: lý do` | N1 |
| Chờ PDF | Đã có PDF bài chính trong `inbox/` | N2 |
| Chờ PDF | Người dùng đổi bài | G1 |
| C1 | Thiếu hoặc lệch, lần đầu | N2, đọc lại đúng chỗ thiếu |
| C1 | Bài chính không có kết quả nào để so | G1, đề nghị đổi bài |
| G2 | `TỪ CHỐI G2: lý do` | N4 |
| G2 | `G2 ĐỌC LẠI: lý do` | N2 |
| C2, C3 | Không đạt, còn lượt | N5 |
| C2, C3 | Không đạt, hết 3 lượt | G3 |
| N5 | AI thấy đặc tả sai, ở bất kỳ lượt nào | N4, rồi bắt buộc qua G2 |
| G3 | `G3 SỬA TIẾP` | N5, thêm 3 lượt |
| G3 | `G3 ĐỔI GIẢ ĐỊNH` | N4 |
| G3 | `G3 DỪNG` | N7, kết luận "không tái hiện được" |
| G4 | `TỪ CHỐI G4: lý do` | N4, rồi bắt buộc qua G2 |
| G4 | `G4 DỪNG` | N8, báo cáo ghi "chưa được duyệt" |

Bộ đếm lượt sửa về 0 mỗi khi G2 được duyệt lại. N7 luôn chạy trước G4. Vấn đề nghiêm trọng do N7 nêu không tự đổi hướng graph, nhưng phải nằm trên cùng ở G4 và trong báo cáo.

N = bước, C = cổng bằng code, ★G = người dùng duyệt.

### Các bước

| Bước | Ai làm | Công cụ | Đầu ra |
|---|---|---|---|
| N0 Nhận đề | Phiên chính, hỏi người dùng | – | `brief.json`: chủ đề, yêu cầu của người hướng dẫn, sản phẩm cần nộp, PDF có sẵn (nếu có thì bỏ qua N1) |
| N1 Tìm bài | Phiên chính | paper-search-mcp | `candidates.json`: tối đa 10 bài, lý do chọn, có toàn văn hay không |
| N2 Đọc | Subagent `paper-reader`, mỗi bài một agent | Read (PDF) | `papers/<id>/card.json` |
| N3 Đọc đối chứng | Subagent `extraction-checker`, ngữ cảnh mới | Read (PDF) | `papers/<id>/check.json`: từng công thức, tham số khớp hay lệch |
| N4 Đặc tả | Phiên chính | Skill `specifying-plant-models`, `specifying-mbd-algorithms` | `spec.json` và `spec.md` cho người đọc |
| N5 Dựng | Phiên chính | `model_edit`, `model_check`, skill `building-simulink-models` | `model/*.slx`, `model/params.m` |
| N6 Chạy | `graph.py`, gọi `matlab -batch` | `ge_run.m` | `results/<lượt>/<kịch bản>/signals.csv`, `metrics.json`, hình |
| N7 Đánh giá | Subagent `result-evaluator`, ngữ cảnh mới, không sửa file mô hình | Read, công cụ đọc mô hình | `evaluation.json`: vấn đề, mức nghiêm trọng, bằng chứng |
| N8 Báo cáo | Phiên chính | Skill docx có sẵn | `report.docx`, mô hình, script chạy lại |

Dựng mô hình nằm ở phiên chính để người dùng theo dõi được trong MATLAB.

**Nguồn bằng chứng.** AI dùng phiên MATLAB tương tác (qua MCP) để dựng và chạy nháp. Kết quả nháp không được tính. C2, N6 và C3 do `graph.py` tự mở một MATLAB riêng bằng `matlab -batch`, chạy script cố định `ge_run.m` trên file `.slx` đã lưu và `spec.json` đã duyệt. Vì vậy AI không thể nộp số liệu tự viết, và kết quả nào cũng chạy lại được từ file. Đổi lại, mỗi lượt tốn thêm thời gian khởi động MATLAB. File kết quả ghi kèm mã băm của mô hình và đặc tả; mã băm lệch là kết quả hết hiệu lực.

### Cổng bằng code

- **C1 Đủ dữ liệu**, chỉ áp dụng cho bài chính:
  - Lần đầu, thiếu giá trị của ký hiệu nào hoặc N2 và N3 lệch nhau thì không đạt, đọc lại một lần đúng chỗ đó.
  - Sau lần đọc lại, tham số vẫn thiếu được ghi thành giả định cần duyệt; chỗ vẫn lệch thì nêu cả hai giá trị để người dùng chọn ở G2.
  - Không có kết quả nào để so thì quay về G1.
- **C2 Mô hình đúng đặc tả:** mô hình biên dịch được, không có cổng hở, giá trị tham số thực tế trong mô hình bằng `spec.json`.
- **C3 Khớp tiêu chí:** `compare.py` tính sai số và trả đạt hoặc không đạt. AI không được tự kết luận.

### Quy tắc vòng sửa

- Tối đa 3 lượt sửa, đếm chung cho lỗi C2 và C3. Hết lượt thì sang G3.
- Trong vòng sửa, AI chỉ được sửa cách dựng: nối khối, solver, bước tính, đơn vị. Muốn đổi công thức, tham số, giả định hay tiêu chí thì phải quay lại N4 và G2.
- Mỗi lượt ghi: triệu chứng, nguyên nhân nghi ngờ, thay đổi, kết quả.

## 6. Dữ liệu trao đổi

**`card.json`**: thông tin bài báo; danh sách công thức (LaTeX, ý nghĩa, trang); tham số (ký hiệu, giá trị, đơn vị, trang); điều kiện đầu, tín hiệu vào, solver nếu có; kết quả để so (loại, giá trị, trang/hình); danh sách "không ghi trong bài".

**`spec.json`**: lĩnh vực; mô tả mô hình theo một hoặc nhiều dạng (phương trình, sơ đồ mạch hoặc cơ cấu, thuật toán); tham số, mỗi giá trị có nguồn là một trong `paper` (kèm mã bài, trang), `derived` (kèm phép tính), `assumption` (kèm lý do); danh sách kịch bản; **tiêu chí đạt**, chốt trước khi chạy. `spec.md` được sinh từ `spec.json` bằng code nên hai file không lệch nhau.

**Đơn vị tái hiện [Đề xuất]:** một số hình hoặc bảng được chọn của bài chính, không phải cả bài. AI đề xuất, người dùng chốt ở G2. Mỗi hình cần một hoặc nhiều **kịch bản** (tín hiệu vào, thời gian, tham số thay đổi, file mô hình). So sánh "A nhanh hơn B" là hai kịch bản. Bộ đếm lượt sửa dùng chung cho mọi kịch bản.

**Tiêu chí đạt** có ba loại **[Đề xuất]**:

| Loại | Cách so | Ngưỡng mặc định |
|---|---|---|
| `scalar` (vd. độ vọt lố) | Sai số tương đối; dùng sai số tuyệt đối khi giá trị tham chiếu gần 0 | 5% |
| `curve` | NRMSE so với các điểm tham chiếu, chuẩn hóa theo biên độ | 10% |
| `ordering` (vd. bộ A nhanh hơn bộ B) | Đúng thứ tự | Phải đúng |

Người dùng chỉnh ngưỡng tại G2. Giá trị đọc bằng mắt từ hình phải gắn nhãn `read_from_figure` và hiển thị rõ ở G2 và báo cáo. Kết quả tổng "đạt" khi mọi tiêu chí bắt buộc đều đạt.

### Hồ sơ lĩnh vực

Graph, cổng và điểm duyệt giống nhau cho cả bốn lĩnh vực. Phần khác nhau nằm trong một file hồ sơ cho mỗi lĩnh vực: cách mô tả mô hình, toolbox cần có, skill MathWorks nên nạp, và cách so kết quả phù hợp.

| Lĩnh vực | Lưu ý khi so kết quả |
|---|---|
| Điều khiển, động cơ | So đáp ứng theo thời gian, độ vọt lố, thời gian xác lập |
| Điện tử công suất | Không so từng điểm sóng đóng cắt; so giá trị trung bình, hiệu dụng, độ gợn, THD |
| Robot, xe, UAV | So sai số bám quỹ đạo; ghi rõ hệ tọa độ và đơn vị góc |
| Tín hiệu, AI | Cố định hạt giống ngẫu nhiên; so giá trị trung bình qua nhiều lần chạy |

Bản đầu viết cả bốn hồ sơ, nhưng chỉ hồ sơ **điều khiển, động cơ** được nghiệm thu đầy đủ bằng bài mẫu. Ba hồ sơ còn lại mang nhãn "chưa kiểm chứng" và hiển thị nhãn này ở G2, cho tới khi mỗi hồ sơ tái hiện xong một bài.

## 7. Human-in-the-Loop

| Điểm | Người dùng thấy gì | Lựa chọn |
|---|---|---|
| G1 Bài báo | Bảng bài ứng viên, đề xuất bài chính | Duyệt, đổi bài, tìm lại |
| G2 Mô hình toán | Công thức, bảng tham số kèm trang, **giả định tách riêng lên đầu**, tiêu chí đạt | Duyệt, sửa, quay lại đọc |
| G3 Hết lượt sửa | Bảng sai số, nhật ký ba lượt sửa, nguyên nhân khả dĩ | Sửa tiếp (thêm 3 lượt), đổi giả định, dừng |
| G4 Kết quả | Sai số cuối, nhận xét của bước đánh giá độc lập, các hạn chế | Duyệt, yêu cầu sửa, dừng |

**Cách duyệt:** người dùng gõ `DUYỆT G1` (kèm mã bài nếu đổi bài chính), `DUYỆT G2`, `DUYỆT G4`, hoặc một lệnh trong bảng cạnh ở mục 5. Chấp nhận chữ thường và không dấu. Hook `UserPromptSubmit` đọc tin nhắn này và ghi `approvals.json`, kèm mã băm của file được duyệt. Mỗi lượt duyệt gắn với một file: G1 với `candidates.json`, G2 với `spec.json`, G4 với kết quả lượt cuối và `evaluation.json`. Nếu `spec.json` đổi sau G2, graph tự quay về G2; mô hình và kết quả cũ được giữ nhưng đánh dấu hết hiệu lực. AI không có lệnh nào để tự duyệt.

Hook này cũng chạy với báo cáo của subagent và tin nhắn tự động, và tài liệu Claude Code không nêu trường nào để phân biệt. Vì vậy chỉ ghi nhận khi **toàn bộ** tin nhắn đúng mẫu lệnh duyệt và graph đang chờ đúng điểm đó. Phải có test cho trường hợp câu `DUYỆT G2` nằm lẫn trong báo cáo của subagent.

**Khi thiếu PDF** (bài trả phí): sau G1 graph dừng ở trạng thái chờ và liệt kê bài cần tải; người dùng bỏ file vào `inbox/`. Thiếu bài phụ thì vẫn đi tiếp. Không dùng Sci-Hub.

**Khi dừng (G3 DỪNG):** qua N7 rồi G4 với kết luận "không tái hiện được". Báo cáo vẫn được xuất, ghi rõ chỗ lệch.

## 8. Thành phần cần viết

```text
CLAUDE.md                        quy tắc chung, trỏ tới memory/
.mcp.json                        matlab, paper-search (ghim phiên bản)
.claude/settings.json            đăng ký hook
.claude/skills/research/         lệnh /research; mỗi bước một file hướng dẫn
.claude/agents/                  paper-reader, extraction-checker, result-evaluator
.claude/hooks/record_approval.py ghi lượt duyệt từ tin nhắn người dùng
.claude/hooks/guard.py           chặn thao tác sai bước
engine/graph.py                  trạng thái, chuyển bước, đếm lượt sửa
engine/checks.py                 cổng C1, C2
engine/compare.py                cổng C3
engine/matlab/ge_run.m           kiểm tra tham số, chạy kịch bản, ghi kết quả
engine/schemas/                  JSON Schema cho mọi file trao đổi
engine/domains/                  bốn hồ sơ lĩnh vực
memory/advisor.md, lessons.md    yêu cầu của người hướng dẫn; bài học mô phỏng
runs/<ngày>_<tên>/               mọi file của một lần chạy
inbox/                           PDF người dùng tự tải
tests/
```

**`graph.py`** là nơi duy nhất ghi `state.json`: `start`, `status`, `advance`, `resume`. `advance` tự chạy cổng tương ứng và từ chối nếu đầu ra sai schema, cổng không đạt hoặc chưa duyệt. Bảng bước và cạnh là một cấu trúc dữ liệu, có lệnh in ra Mermaid.

**`guard.py`** (hook `PreToolUse`), chỉ hoạt động khi có lần chạy đang mở:

- Trước khi G2 được duyệt: chặn `model_edit`, `model_test`, `evaluate_matlab_code`, `run_matlab_file`, `run_matlab_test_file`, và lệnh shell gọi `matlab`.
- Luôn chặn ghi trực tiếp vào `state.json`, `approvals.json`, `results/`. Kết quả chỉ do `ge_run.m` ghi.
- Khi chặn, trả lý do và bước cần làm tiếp.

Hook là hàng rào chống AI làm tắt, không phải lớp bảo mật. Một lệnh shell cố tình vẫn có thể vượt qua; bước N7 và mã băm giúp phát hiện.

**Dùng lại, không viết:** toolkit MathWorks (công cụ và skill), paper-search-mcp, skill docx. Skill `reproduce` của labrat (MIT) chỉ dùng làm tài liệu tham khảo. Chỉ nạp nhóm skill MathWorks cần dùng để không làm đầy ngữ cảnh.

**Memory:** `advisor.md` giữ yêu cầu lặp lại của người hướng dẫn; `lessons.md` giữ lỗi mô phỏng và cách sửa. Cuối mỗi lần chạy, AI đề xuất dòng cần thêm và người dùng đồng ý mới ghi. Memory không chứa nội dung bài báo.

## 9. Xử lý lỗi

| Tình huống | Xử lý |
|---|---|
| MATLAB không kết nối | Thử lại một lần, rồi dừng và báo cách mở; giữ nguyên bước |
| Mô phỏng chạy quá lâu | Đặt giới hạn thời gian trong `spec.json`, mặc định 10 phút; quá hạn tính là một lượt sửa |
| Nguồn tìm bài lỗi hoặc giới hạn tốc độ | Dùng nguồn khác; ghi rõ nguồn nào không tra được |
| PDF dạng ảnh, công thức mờ | Đánh dấu độ tin cậy thấp, đưa lên G2 |
| Thiếu toolbox | Phát hiện ở N4 và báo trước G2 |
| Máy tắt giữa chừng | `/research resume` đọc `state.json`; bước dở dang chạy lại từ đầu |

## 10. Kiểm thử, mô phỏng, đánh giá

1. **Kiểm thử đơn vị (pytest):** chuyển bước, đếm lượt sửa, mã băm lượt duyệt, hook, ba loại so sánh, dữ liệu rỗng hoặc NaN phải ra "không đạt".
2. **Chạy khô graph:** thay mọi bước bằng đầu ra giả, đi qua mọi nhánh mà không gọi AI hay MATLAB: thành công, thiếu dữ liệu, lệch 3 lần, đổi giả định, dừng, từ chối, tắt giữa chừng.
3. **Bài mẫu biết đáp số:** một PDF tự soạn về động cơ DC (J=0,01; b=0,1; K=0,01; R=1; L=0,5). Tốc độ xác lập với 1 V là K/(Rb+K²) ≈ 0,0999 rad/s, đáp ứng có nghiệm giải tích. Bài mẫu gồm hai kịch bản: vòng hở, và vòng kín điều khiển tốc độ bằng PI với đáp ứng tính trước từ hàm truyền.
4. **Cài lỗi có chủ đích:** (a) xóa một tham số khỏi PDF, C1 phải nêu ra và G2 phải hiện nó thành giả định; (b) đổi tham số trong mô hình, C2 phải bắt; (c) đổi dấu hồi tiếp tốc độ của vòng PI, C3 phải bắt (không dùng nhánh sức phản điện, vì đổi dấu nhánh đó chỉ làm lệch khoảng 0,2%, dưới ngưỡng); (d) yêu cầu dựng mô hình khi chưa duyệt G2, hook phải chặn.
5. **Chủ đề thật đầu tiên** của người hướng dẫn, chỉ sau khi 1–4 đạt.

**Tiêu chí nghiệm thu bản đầu**

- Bài mẫu đi từ PDF đến báo cáo, sai số tốc độ xác lập dưới 1%.
- Bắt được cả bốn lỗi cài.
- 100% tham số trong báo cáo có nguồn hoặc nhãn giả định.
- Tắt phiên giữa N5 rồi chạy tiếp được.

Mỗi lần chạy ghi thời gian, số lượt sửa và cổng nào không đạt cho từng bước, để biết khâu nào yếu.

## 11. Thứ tự xây

1. **Nối công cụ:** MATLAB và paper-search vào Claude Code; kiểm tra license; chạy thử `matlab -batch` và đo thời gian khởi động; thử đọc PDF theo khoảng trang; mở và chạy một mô hình mẫu.
2. **Khung graph:** `graph.py`, schema, hook, chạy khô.
3. **Nhánh đọc:** N0–N4, C1, G1, G2.
4. **Nhánh mô phỏng:** N5–N8, C2, C3, G3, G4.
5. **Hiệu chuẩn:** bài mẫu và bốn lỗi cài.
6. **Chủ đề thật.**

**Các điểm tài liệu chưa xác nhận, phải thử thật ở bước 1–2:**

- `PreToolUse` từ chối có còn hiệu lực trong chế độ auto và bypass permissions không. Nếu không, thêm luật deny trong `settings.json`.
- `UserPromptSubmit` nhận gì khi tin nhắn đến từ người dùng và từ subagent.
- Read đọc PDF theo khoảng trang trên máy này (cần `pdftoppm` của Poppler), và đọc đúng công thức, chỉ số dưới, bảng tham số.

Bước 1 làm trước vì nếu MATLAB không điều khiển được từ Claude Code thì cả thiết kế phải đổi.

## 12. Người xây tự quyết

Cách viết nội bộ của `graph.py`, thư viện kiểm tra schema, chi tiết hình vẽ, lời hướng dẫn trong skill, bố cục báo cáo, tên chính xác của công cụ MCP khi khớp trong hook.

## 13. Giả định cần người dùng xác nhận

- Báo cáo bằng tiếng Việt, file Word, kèm mô hình `.slx` và script chạy lại.
- Chỉ một người dùng trên máy này.
- Chủ đề thật đầu tiên sẽ có trước bước 6. Nên bắt đầu bằng một chủ đề điều khiển hoặc động cơ.
