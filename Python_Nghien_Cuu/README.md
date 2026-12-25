# Hệ thống quản lý và bố trí container tự động – phần mềm MÔ PHỎNG (bản 2, Python + SQLite + Streamlit)

Bản 2 (20/12/2026): giao diện **phòng điều khiển TOS** theo video, nhiều xe cùng lúc, giữ chỗ, khóa chồng chờ xuất,
nhật ký theo nguồn Cổng/TOS/ECS/RMG-01, truy vết container, chỉ số đánh giá (KPI). Lõi: `bai_container/tos.py`.

Chỉ mô phỏng, chưa nối phần cứng. Mọi giả định: `ASSUMPTIONS.md`. Thời gian trong chương trình là **thời gian mô phỏng**, không phải số đo.

## Cách nhanh nhất trên Windows
Giải nén TOÀN BỘ tệp zip (giữ nguyên thư mục `bai_container`, `du_lieu`, `tests` cạnh `app.py`), rồi bấm đúp `chay_phan_mem.bat`.
Trong VS Code: bấm nút Run (▷) ở `app.py` cũng được (từ bản 1.1 chương trình tự chuyển sang `streamlit run`).

## Cài đặt và chạy bằng lệnh (Python ≥ 3.9, mở cửa sổ lệnh tại thư mục này)
```
pip install -r requirements.txt
python -m streamlit run app.py             # mở giao diện trên trình duyệt (http://localhost:8501)
python -m pytest -q tests                  # 66 kiểm thử tự động
python -m bai_container.demo_gd1           # (tuỳ chọn) in thống kê bãi dạng chữ
```

## Bản 2.1 (21/12/2026): danh mục hẹn 360 xe nhập bãi
- `du_lieu/danh_muc_360_xe_nhap.csv` (mở được bằng Excel): 360 mã container ISO 6346 hợp lệ (VMUU1000014 … VMUU1003604), mỗi mã có loại, cỡ, mã kích thước-kiểu, khối lượng (kg), biển số xe, rời bãi sau (giờ), giờ hẹn tới cổng, ghi chú. **Dữ liệu giả định [GĐ]**, sinh bằng `python -m bai_container.danh_muc_hen` (seed 20261221), không phải container thật.
- Trang "Giao dịch cổng": ô **"Tra mã trong danh mục hẹn"** – bấm vào rồi gõ vài chữ số để tìm; chọn mã thì hiện thẻ thông tin và các ô Loại, Cỡ, Khối lượng, Biển số, Rời bãi sau, Tới cổng sau tự điền. Mã đã tạo giao dịch tự biến mất khỏi danh sách. Gõ tay một mã có trong danh mục mà để trống khối lượng / rời bãi thì TOS tự lấy từ danh mục.
- Mục "Hẹn toàn bộ … xe còn lại": tạo cả loạt theo giờ hẹn. Lưu ý: bãi chỉ có 197 vị trí hiệu dụng và phần mềm chưa tự sinh xe xuất, nên với bãi 120 container chỉ 67/360 xe vào được, bãi trống 164/360; còn lại bị TỪ CHỐI vì khu đầy (đúng logic, không phải lỗi).

## Cấu trúc
| Giai đoạn | Tệp | Việc làm |
|---|---|---|
| GĐ1 | `bai_container/cau_hinh.py`, `mo_hinh.py`, `iso6346.py`, `nap_du_lieu.py` | Tham số bãi; CSDL SQLite (bay, vị trí, container, tồn bãi, nhật ký); kiểm tra mã ISO 6346; nạp 120 container |
| GĐ2 | `quy_tac.py`, `tiep_nhan.py` | Quy tắc xếp chồng từng loại; quyết định cho vào / từ chối kèm lý do |
| GĐ3 | `chon_vi_tri.py` | Chấm điểm vị trí theo thứ tự: k1 không tạo đảo chuyển → k2 tầng thấp → k3 gần XL-01 |
| GĐ4 | `van_chuyen.py` | Mô phỏng nhập bãi và xuất bãi (có đảo chuyển) theo quy trình trong video; dòng thời gian từng bước |
| GĐ5 | `trang_thai.py` | Trạng thái ô (trống/có, đã bị chồng, tầng); chặn đặt treo / nhấc container bị đè; cảm biến giả lập + đối chiếu |
| Bản 2 | `tos.py` | Hệ thống điều hành: giao dịch IN/OUT có trạng thái, giữ chỗ, khóa chồng chờ xuất, mô phỏng sự kiện rời rạc nhiều xe, KPI |
| GĐ6 | `app.py`, `ve.py`, `tests/` | Giao diện phòng điều khiển 7 trang: Tổng quan, Giao dịch cổng, Quy hoạch bãi, Tra cứu tồn bãi, Lệnh thiết bị, Nhật ký sự kiện, Truy vết container; 53 kiểm thử |
| Bản 2.1 | `danh_muc_hen.py` | Danh mục hẹn 360 xe nhập (sinh, đọc CSV, tra cứu, kiểm tra) |
| Phụ | `sinh_du_lieu.py` | Sinh dòng container ngẫu nhiên có seed (giả định I8) |

## Kiểm thử (tests/)
- GĐ1 (13): ISO 6346, số bay/vị trí/ổ cắm tính tay so với CSDL, nạp 120 container không lỗi, ràng buộc 1 ô 1 container.
- GĐ2 (12): mỗi quy tắc có trường hợp cho vào và từ chối (mã sai, trùng, loại/cỡ sai, bồn 1 tầng, lạnh n_max, nặng dưới nhẹ trên).
- GĐ3 (4): thứ tự tiêu chí; 150 container ngẫu nhiên luôn được đặt vào vị trí hợp lệ, bãi luôn toàn vẹn.
- GĐ4 (6): thời gian nhập bãi trống khớp công thức tính tay; xuất có đảo chuyển; 150 lượt nhập/xuất xen kẽ có lỗi OCR vẫn toàn vẹn.
- GĐ5 (6): bị chồng / không treo / không nhấc container bị đè / cảm biến.
- Bản 2 (9): một xe nhập khớp thời gian bản 1; giữ chỗ không cấp trùng; không xếp lên chồng chờ xuất; chạy từng đoạn; 4 lần thử tải 300 xe (cẩu không chồng việc, mọi giao dịch kết thúc, bãi toàn vẹn); KPI.
- Bản 2.1 (13): 360 mã hợp lệ, không trùng mã/biển số, CSV khớp bộ sinh, không trùng 120 container cũ, tra cứu, mỗi nhóm loại–cỡ vào bãi trống được, hẹn cả 360 xe bãi vẫn toàn vẹn, giao diện tự điền và nút hẹn toàn bộ.
- GĐ6 (3): mở cả 7 trang, tạo giao dịch nhập + xuất và dòng xe ngẫu nhiên qua giao diện (AppTest).

## Cách dùng giao diện
1. Thanh bên → "Giao dịch cổng": tạo xe nhập / xe xuất, hoặc "Dòng xe ngẫu nhiên".
2. Bấm **+1 ph**, **+10 ph** hoặc **Hết** để chạy đồng hồ mô phỏng.
3. Xem "Tổng quan" (KPI, mặt bằng có chồng đang giữ chỗ / chờ xuất), "Lệnh thiết bị" (hành trình cẩu), "Nhật ký sự kiện", "Truy vết container".
Ghi chú: phần "GĐ4 mô phỏng 1 xe" (`van_chuyen.py`) vẫn giữ để đối chiếu, giao diện bản 2 dùng `tos.py`.

## Không làm được trong phần mềm này
- Nhận diện bằng camera thật, đọc biển số thật: thay bằng OCR giả lập (có thể cố ý cho đọc sai) và cảm biến chiều cao chồng giả lập.
- Mô phỏng 3D như video: giao diện vẽ mặt bằng 2D, mặt cắt bay và đồ thị hành trình cẩu.
- Nối PLC/ECS thật: các tín hiệu ECS (xe đúng vị trí, khóa 4/4) đang là sự kiện giả lập.
