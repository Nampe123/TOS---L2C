"""Tham số bãi. Mọi số ở đây xem nguồn trong ASSUMPTIONS.md (mục A, B).
Muốn đổi kích thước bãi chỉ cần sửa tệp này, không phải sửa code khác."""

# Mã loại container -> tên tiếng Việt
LOAI = {"D": "Khô", "R": "Lạnh", "O": "Mở nóc", "T": "Bồn"}

# Số tầng tối đa theo loại [ĐT-v4, người dùng duyệt 18/12/2026]
TANG_TOI_DA = {"D": 4, "R": 3, "O": 2, "T": 1}

MA_KHU = "M"        # 1 khu (block) duy nhất
SO_HANG = 6         # số hàng (row) mỗi bay
TONG_SO_O_20 = 19   # chiều dài khu tính theo ô 20 ft (bay 1..19)

# Phân khu theo bay [ĐT-v4, hàm zones_final() phương án L2c]:
# (loại, cỡ ft, bay 20 ft đầu tiên (đánh số từ 1), số bay của nhóm)
# Bay 40 ft chiếm 2 ô 20 ft liền nhau. Ô số 17 để trống làm ô đệm cách ly khu bồn.
PHAN_KHU = [
    ("D", 20, 1, 3),    # ô 1, 2, 3
    ("D", 40, 4, 4),    # ô 4+5, 6+7, 8+9, 10+11
    ("R", 40, 12, 1),   # ô 12+13 – khu lạnh, có ổ cắm điện
    ("O", 20, 14, 1),   # ô 14
    ("O", 40, 15, 1),   # ô 15+16
    ("T", 20, 18, 2),   # ô 18, 19 (ô 17 là ô đệm)
]
O_DEM = [17]

# Hình học (dùng cho GĐ4 vận chuyển và vẽ) [ĐT-v4, params.py]
BUOC_O_20_M = 6.296      # bước một ô 20 ft theo chiều dọc khu, m
Y_HANG_1_M = 1.219       # tâm hàng 1, m
BUOC_HANG_M = 2.838      # bước hàng = rộng container 2,438 + khe 0,4, m
CAO_CONTAINER_M = 2.591  # cao container 8'6", m

# ---- Vận chuyển (GĐ4)
# Điểm bàn giao xe tải XL-01: dưới công-xôn, đầu khối phía cổng (ASSUMPTIONS F2, video quy trình)
X_XL01_M = 0.0           # toạ độ dọc khu của XL-01, m [GĐ]
# Thời gian cẩu theo mô hình BB2 (Zhang et al., 2024): chạy gantry + gắp 30 s + đặt 30 s;
# chuyển động xe con và nâng hạ đã nằm trong 30 s gắp/đặt (ASSUMPTIONS F3)
V_GANTRY_M_S = 1.75
T_GAP_S = 30.0
T_DAT_S = 30.0
# Xe tải và cổng – GIẢ ĐỊNH, chỉ để có dòng thời gian minh hoạ, đổi được trên giao diện
QUANG_DUONG_CONG_XL01_M = 150.0   # cổng vào -> XL-01, và XL-01 -> cổng ra [GĐ]
V_XE_TAI_M_S = 15 / 3.6           # 15 km/h trong cảng [GĐ]
T_CONG_S = 30.0                   # thời gian xử lý tại cổng (OCR + đối chiếu) [GĐ]
T_XAC_NHAN_TAY_S = 60.0           # khi OCR đọc sai chữ số kiểm tra -> nhân viên nhập tay [GĐ]

# ---- Bản 2 (hệ thống TOS nhiều xe)
T_THU_LAI_KHOA_S = 20.0   # thời gian nâng nhẹ + hạ lại khung chụp khi cảm biến khóa báo chưa đủ 4/4 [GĐ]
