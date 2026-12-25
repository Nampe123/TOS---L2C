# ASSUMPTIONS.md – Phần mềm mô phỏng quản lý bãi container

Trạng thái: **người dùng đã duyệt toàn bộ đề xuất Bước 0 ("ok", 18/12/2026)** → mọi mục dưới đây mang nhãn [ND] + nguồn gốc của đề xuất.
Nhãn:

- **[ND]** người dùng xác nhận / cung cấp
- **[ĐT-v4]** lấy từ hồ sơ đề tài `nckh_v4/` (đã có trong dự án, bản thân cũng là giả định thiết kế, chưa đo thực)
- **[GĐ]** giả định của phần mềm, cần kiểm chứng sau

## A. Kích thước bãi
| # | Nội dung | Đề xuất mặc định | Nguồn đề xuất |
|---|---|---|---|
| A1 | Số khu (block) | 1 khu "M" | ĐT-v4, phương án L2c |
| A2 | Chiều dài khu (theo ô 20 ft) | **19** (đính chính, xem mục H) | ĐT-v4 (`zones_final()`, danh mục 120 cont) |
| A3 | Số hàng (row) mỗi bay | 6 | ĐT-v4 |
| A4 | Container 40 ft chiếm 2 bay 20 ft liền nhau; không trộn 20/40 trong cùng một bay | có | ĐT-v4 |
| A5 | Phân khu theo bay (mỗi bay chỉ chứa 1 loại container) | **khô 20 (ô 1–3) – khô 40 (4–11) – lạnh 40 (12–13) – mở nóc 20 (14) – mở nóc 40 (15–16) – ô đệm 17 – bồn 20 (18–19)** (đính chính, xem mục H) | ĐT-v4 (`zones_final()`) |

## B. Số tầng tối đa theo loại
| Loại | Mã | Tầng tối đa đề xuất | Nguồn |
|---|---|---|---|
| Khô | D | 4 | ĐT-v4 |
| Lạnh | R | 3 | ĐT-v4 |
| Mở nóc | O | 2 | ĐT-v4 |
| Bồn | T | 1 | ĐT-v4 |

Ràng buộc chung đề xuất: chỉ được đặt lên ô đã có container ở tầng dưới (không "treo"); để luôn đảo chuyển được trong một bay, số container tối đa/bay = S·H − (H − 1) (Zhu et al., 2012 – đã dùng trong đề tài).

## C. Quy tắc riêng từng loại (CẦN NGƯỜI DÙNG QUYẾT)
| # | Câu hỏi | Đề xuất |
|---|---|---|
| C1 | Lạnh: số ổ cắm và bố trí (mỗi ô mặt đất có 1 ổ cắm? hay mỗi chồng có N ổ?) | mỗi vị trí (bay, hàng, tầng) trong khu lạnh có 1 ổ cắm → từ chối khi hết ổ |
| C2 | Lạnh: container lạnh rỗng/không cắm điện có được xếp vào khu khô? | không |
| C3 | Mở nóc: có được đặt container khác lên trên không? | chỉ chồng mở nóc lên mở nóc, tối đa 2 tầng |
| C4 | Bồn: có phải hàng nguy hiểm (DG)? cần ô đệm cách ly bao nhiêu bay? | 1 bay đệm, không chồng (1 tầng) |
| C5 | Quy tắc khối lượng: nặng dưới – nhẹ trên? | có (container trên ≤ container dưới) |
| C6 | Tách nhập/xuất trong một bay? | không tách, dùng thời điểm rời bãi để xếp |
| C7 | Có loại 45 ft / 40 HC không? | không, chỉ 20 ft và 40 ft |

## D. Dữ liệu đầu vào
| # | Câu hỏi | Đề xuất |
|---|---|---|
| D1 | Container đến có những trường nào? | mã ISO 6346, loại, cỡ 20/40, khối lượng, nhập/xuất, thời điểm rời bãi dự kiến (có thể trống) |
| D2 | Trạng thái bãi ban đầu | hỗ trợ **cả hai**: bãi trống, hoặc nạp 120 container từ `du_lieu/danh_muc_120_container.csv` (chép từ nckh_v4) |
| D5 | Tệp 120 container không có khối lượng và thời điểm rời bãi | để trống (NULL). Quy tắc nặng-dưới-nhẹ-trên (C5) chỉ áp dụng khi CẢ HAI container đều có khối lượng [GĐ] |
| D3 | Có kiểm tra chữ số kiểm tra ISO 6346 khi tiếp nhận? | có |
| D4 | Dòng container đến trong mô phỏng | người dùng nhập tay + chế độ sinh ngẫu nhiên có seed |

## E. Tiêu chí chọn vị trí (GĐ3)
Đề xuất thuật toán đơn giản trước: chấm điểm từng chồng hợp lệ, ưu tiên theo thứ tự
1. Không đặt lên container rời bãi **sớm hơn** (tránh tạo đảo chuyển) – nếu có thời điểm rời bãi;
2. Chồng thấp hơn (giữ chỗ cho đảo chuyển);
3. Gần điểm giao nhận xe tải (giảm thời gian cẩu).
Nếu không có thời điểm rời bãi → bỏ tiêu chí 1. Trong đề tài, chính sách tương ứng là LEV/DTCc; phần mềm này sẽ dùng bản rút gọn, ghi rõ khác biệt.

## F. Mô phỏng vận chuyển (GĐ4)
| # | Câu hỏi | Đề xuất |
|---|---|---|
| F1 | Thiết bị | 1 cẩu RMG (bản đầu), 2 cẩu là mở rộng sau |
| F2 | Điểm giao nhận xe tải | dưới công-xôn ở đầu khối phía cổng |
| F3 | Tốc độ, thời gian gắp/đặt | gantry 1,75 m/s; gắp 30 s; đặt 30 s (Zhang et al., 2024 – BB2) |
| F4 | Hiển thị | hoạt ảnh 2D theo bước (xe tải → cẩu → vị trí), không phải 3D |

## G. Giới hạn đã biết
- Không nối phần cứng; "tự nhận biết container chồng" (GĐ5) thực hiện bằng **truy vấn CSDL** trạng thái ô. Nhận diện bằng camera thật không làm được trong phần mềm này; thay thế: mô-đun giả lập cảm biến (có thể tiêm lỗi đọc sai để thử đối chiếu), sau này thay bằng ArUco đã thử trong `nckh_v4`.
- Thời gian trong mô phỏng là thời gian mô hình, không phải số đo.

## H. Đính chính sau khi duyệt (18/12/2026)
Câu hỏi Bước 0 ghi "24 bay, lạnh – khô – mở nóc – đệm – bồn". Khi dựng GĐ1, đối chiếu với mã nguồn `nckh_v4` (`yardsim/layout.py::zones_final`) và tệp `danh_muc_120_container.csv` thì thấy:
- 24 ô là số của bản **v3** (README nckh_v3). Bản **v4** dùng 19 ô 20 ft, 12 bay.
- Thứ tự khu v4 là khô – lạnh – mở nóc – đệm – bồn (thứ tự "lạnh gần cổng" là của hàm cũ `zones_v3`).
Phần mềm dùng số **v4** để nạp đúng 120 container của đề tài. Bố trí nằm trong `bai_container/cau_hinh.py` (`PHAN_KHU`), đổi được mà không sửa code khác.
Kết quả: 12 bay, 222 vị trí, 18 ổ cắm lạnh, sức chứa hiệu dụng Σ n_max = 197 container (xem `tests/test_gd1_mo_hinh.py`).

## I. Bổ sung khi làm GĐ2–GĐ6 (18/12/2026, sau khi người dùng gửi video quy trình và yêu cầu viết chương trình chạy được)
Quy trình GĐ4 dựng theo video "Quy trình nhập, xuất container (POV RMG)" do người dùng gửi. Claude chỉ xem **12 ảnh tĩnh** cắt đều từ video (không nghe tiếng). Các bước đọc được: cổng OCR → TOS cấp vị trí → xe tới điểm bàn giao XL-01 → RMG khóa 4/4 chốt xoay, nâng → chạy dọc ray, xe con sang hàng → đặt; xuất: xe nhận vào cổng (LPR, khớp lệnh lấy) → RMG tới ô, gắp → đặt lên moóc tại XL-01 → cổng ra đối chiếu biển số + mã container.

| # | Giả định | Giá trị | Nhãn |
|---|---|---|---|
| I1 | Vị trí XL-01 | x = 0 m (đầu khối phía cổng) | [GĐ] |
| I2 | Thời gian cẩu | \|Δx\|/v_gantry + 30 s gắp + 30 s đặt; xe con và nâng hạ đã gộp trong 30 s (như mô hình BB2) | [ND] F3 |
| I3 | Quãng đường cổng ↔ XL-01; tốc độ xe | 150 m; 15 km/h | [GĐ] – đổi được trên giao diện |
| I4 | Thời gian xử lý cổng; nhập tay khi OCR sai chữ số kiểm tra | 30 s; +60 s | [GĐ] |
| I5 | OCR giả lập | với xác suất p đổi 1 chữ số của mã (mặc định p = 0) | [GĐ] |
| I6 | Phục vụ tuần tự | 1 cẩu, 1 xe; xe sau tới khi xe trước xong. Xe chạy song song với cẩu trong cùng một lệnh | [GĐ] |
| I7 | Vị trí đích khi đảo chuyển | dùng chính bộ tiêu chí GĐ3, trừ chồng nguồn, k3 đo từ bay nguồn (có thể sang bay khác cùng khu) | [GĐ] |
| I8 | Sinh container ngẫu nhiên | tỉ lệ loại theo danh mục 120 cont; khối lượng đều 2–30 t; rời bãi đều 1–72 h | [GĐ] |
| I9 | Cảm biến giả lập | với xác suất p đọc chiều cao chồng lệch ±1 tầng | [GĐ] |

## J. Bản 2 – hệ thống điều hành nhiều xe (20/12/2026)
Dựng theo video "Quy trình nhập xuất container – POV RMG – Phòng điều khiển" do người dùng gửi. Claude chỉ xem **16 ảnh tĩnh** cắt đều từ video (không nghe tiếng). Các thành phần đọc được: giao diện TOS L2c có menu Giao dịch cổng / Quy hoạch bãi / Tra cứu tồn bãi / Lệnh thiết bị / Nhật ký sự kiện; TOS **giữ chỗ** khi duyệt hồ sơ từ cổng rồi phát lệnh xếp; ECS xác nhận điều kiện bàn giao và khóa 4/4; tra cứu "khả năng tiếp cận" (đỉnh chồng, số container phía trên, lượt đảo dự kiến) trước khi phát lệnh lấy; đồng bộ bàn giao và tồn bãi; cổng ra đối chiếu; truy vết container qua hai giao dịch.

| # | Giả định | Giá trị | Nhãn |
|---|---|---|---|
| J1 | Cổng vào 1 làn, xe qua lần lượt; cổng ra không xếp hàng | – | [GĐ] |
| J2 | 1 cẩu RMG-01 phục vụ xe tại XL-01 theo thứ tự tới (FIFO); cẩu đứng yên khi rảnh, bắt đầu chạy khi có lệnh | – | [GĐ] |
| J3 | Giữ chỗ theo CHỒNG (bay, hàng), được tính vào n_max của bay; tầng thực tế xác định lúc cẩu bắt đầu lệnh, kiểm tra lại mọi quy tắc, sai thì cấp lại | – | [GĐ] |
| J4 | Chồng có container đang chờ xuất bị khóa, không xếp thêm | – | [GĐ] (hệ quả của tiêu chí E1) |
| J5 | Đảo chuyển khi xuất: ưu tiên chồng không bị khóa; nếu hết chỗ thì được đảo vào chồng đang khóa (phương án dự phòng, có ghi nhật ký) | – | [GĐ] |
| J6 | Tồn bãi của một lệnh cẩu được ghi vào CSDL khi lệnh BẮT ĐẦU (chỉ có 1 cẩu nên không xung đột) | – | [GĐ] – quy ước mô hình |
| J7 | Khóa chốt xoay chưa đủ 4/4 với xác suất p → nâng nhẹ, hạ lại, mất thêm 20 s | p mặc định 0 | [GĐ] |
| J8 | Dòng xe ngẫu nhiên: khoảng cách giữa hai xe theo phân phối mũ; xe xuất lấy container ngẫu nhiên khi qua cổng | – | [GĐ] |

### Phát hiện từ thử tải (thử nghiệm số, không phải số đo)
Chạy 300 xe, 40 xe/giờ, 75 % xe nhập (bãi bị đầy dần), 6 seed (lệnh kiểm tra ở `tests/test_ban2_tos.py`):
- Khi **không** áp quy tắc nặng-dưới-nhẹ-trên (khối lượng để trống): 1 giao dịch lỗi / 1 800.
- Khi **có** quy tắc này (khối lượng ngẫu nhiên 2–30 t): 6–13 giao dịch lỗi / 300 (2–4 %), phần lớn là "không đảo được" do mọi chồng còn chỗ đều có container nhẹ hơn ở đỉnh.
→ Quy tắc C5 áp cứng cho cả đảo chuyển có thể làm kẹt lệnh lấy khi bãi gần đầy. Cần người dùng/giảng viên quyết định: giữ cứng, hay cho phép nới khi đảo chuyển tạm thời.

## K. Bản 2.1 – danh mục hẹn 360 xe nhập bãi (21/12/2026)
Người dùng yêu cầu 360 mã nhập bãi, khi xe vào thì hiện loại, cỡ, khối lượng, biển số, rời bãi sau. Không có nguồn dữ liệu container thật nên toàn bộ là dữ liệu sinh có seed.

| # | Giả định | Giá trị | Nhãn |
|---|---|---|---|
| K1 | Giờ hẹn tới cổng | dòng Poisson 5 xe/giờ từ đầu mô phỏng (xe cuối ≈ 69 h) | [GĐ] |
| K2 | Cơ cấu loại–cỡ | 3 × danh mục 120 container: khô 20 = 132, khô 40 = 189, lạnh 40 = 21, mở nóc 20 = 6, mở nóc 40 = 3, bồn 20 = 9 | [ĐT-v4] × 3 |
| K3 | Mã ISO 6346 | chủ sở hữu VMU, sê-ri 100001–100360, chữ số kiểm tra theo ISO 6346 | [GĐ] |
| K4 | Khối lượng toàn bộ | đều từ max(2 000 kg, vỏ giả định) tới 30 000 kg; vỏ: khô 20 = 2 200, khô 40 = 3 800, lạnh 40 = 4 600, mở nóc 20 = 2 300, mở nóc 40 = 3 900, bồn 20 = 3 600 kg | [GĐ] |
| K5 | Rời bãi sau | đều 1–72 giờ kể từ lúc vào bãi (như I8) | [GĐ] |
| K6 | Biển số | 15C-/15H- + 5 chữ số, không trùng | [GĐ] |
| K7 | Ghi chú | lạnh: nhiệt độ cài đặt −25/−18/+2/+5 °C; bồn: 1 trong 3 loại hàng (không nguy hiểm, lớp 3, lớp 8) – chỉ để hiển thị, TOS chưa dùng | [GĐ] |
