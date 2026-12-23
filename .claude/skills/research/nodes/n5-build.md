# N5: Dựng và sửa mô hình

Đầu ra: một file `model/<tên>.slx` cho mỗi `model` trong `spec.json`.

## Mỗi phiên MATLAB mới

Gọi `evaluate_matlab_code` một lần, vì công cụ Simulink chưa nằm trong path:

```matlab
addpath(fullfile(getenv('USERPROFILE'),'.matlab','agentic-toolkits','simulink')); satk_initialize
```

Không kết nối được thì thử lại một lần, rồi dừng và báo người dùng mở MATLAB. Không trừ lượt sửa.

## Quy ước bắt buộc

- Mọi tham số trong khối dùng tên biến `matlab_name`, không viết số. Cổng C2 không đạt nếu có tham số không khối nào dùng.
- Không đặt tham số trong model workspace hay `InitFcn`; chúng che mất giá trị của đặc tả.
- Mỗi tín hiệu trong `outputs` là tín hiệu vô hướng, đặt tên đúng y như vậy và bật ghi log. Tín hiệu vectơ thì tách từng thành phần.
- Quy ước này áp dụng cả bên trong khối có mask. Tham số của mask trùng tên với đặc tả phải nhận đúng biến đó.
- `StopTime` lưu trong mỗi file bằng `stop_time` của kịch bản, để người mở file bấm Run ra đúng đồ thị.
- Không dùng khối Stop Simulation: kịch bản dừng sớm là không đạt.
- Không để cổng vào hở. Cổng cố ý không dùng thì nối khối Ground.
- Khối ngẫu nhiên dùng seed là `ge_seed`.

## Dựng

1. Đọc `memory/lessons.md` ở gốc dự án và `spec.json`.
2. Chạy `model/params.m` để nạp tham số cho lần chạy nháp.
3. Dùng skill `building-simulink-models`. Với `model_edit`: `scope` gốc là `root`, `operations` là một chuỗi JSON.
4. Chạy `model_check`, chạy nháp, xem đáp ứng có hợp lý không.
5. Lưu mọi mô hình vào `model/`, rồi `advance`.

`advance` mở một MATLAB riêng và chạy mọi kịch bản, có thể lâu. Chạy lệnh này ở nền, và không gọi `advance` lần thứ hai khi lần trước chưa xong.

## Khi không đạt

Đọc kết quả trong `status`. Trước mỗi lần sửa, ghi vào `repairs.md`: triệu chứng, nguyên nhân nghi ngờ và vì sao, thay đổi. Sau đó ghi kết quả. Mỗi lượt sửa một nguyên nhân.

- **Được sửa:** nối khối, dấu, solver, bước tính, cách rời rạc hóa, ghi log.
- **Không được sửa:** công thức, giá trị tham số, giả định, tiêu chí. Thấy đặc tả sai thì chạy `uv run python -m engine.graph revise-spec --reason "..."`; người dùng sẽ duyệt lại ở G2.
- Báo `Lỗi hạ tầng`: đọc nhật ký được nêu, xử lý hoặc báo người dùng. Lượt sửa không bị trừ.

Có 3 lượt sửa sau lần dựng đầu. Đừng dùng một lượt để thử may rủi.
