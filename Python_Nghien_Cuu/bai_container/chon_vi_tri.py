"""GĐ3 – Chọn vị trí xếp (thuật toán chấm điểm đơn giản, ASSUMPTIONS mục E).

Với mỗi vị trí hợp lệ (đỉnh chồng, đã qua quy tắc của GĐ2) tính bộ tiêu chí, so sánh THEO THỨ TỰ TỪ ĐIỂN
(tiêu chí trước quan trọng tuyệt đối hơn tiêu chí sau):
  k1 = số container trong chồng sẽ rời bãi SỚM HƠN container mới
       -> mỗi container như vậy sẽ phải đảo chuyển 1 lần khi lấy ra (mục tiêu: hạn chế đảo container).
       Nếu container mới hoặc container bên dưới chưa biết thời điểm rời bãi thì không tính (k1 bỏ qua).
  k2 = tầng đặt (chồng thấp hơn tốt hơn -> giữ chỗ cho đảo chuyển, chồng ổn định hơn).
  k3 = quãng đường cẩu chạy dọc ray |x_bay − x_XL01| (m) -> ngắn hơn thì chu kỳ nhập/xuất nhanh hơn.
  k4 = mã ô (chỉ để kết quả luôn xác định, không mang ý nghĩa kỹ thuật).
Độ phức tạp: O(số chồng × số tầng) – bãi 72 chồng nên tức thời.
Giới hạn: đây là luật tham lam một bước; chính sách tối ưu hơn (LEV/DTCc của đề tài) xem báo cáo nckh_v4.
"""
from . import cau_hinh as ch
from .quy_tac import ContainerDen, vi_tri_hop_le, container_trong_chong


def so_cont_bi_chan(ben_duoi, tg_moi):
    """Số container ở dưới rời bãi sớm hơn container mới (đều phải biết thời điểm)."""
    if tg_moi is None:
        return 0
    return sum(1 for c in ben_duoi if c["tg_roi_bai_h"] is not None and c["tg_roi_bai_h"] < tg_moi)


def cham_diem(con, cont: ContainerDen, ung_vien, x_goc=None):
    """Thêm khóa (k1, k2, k3) vào từng ứng viên và trả về danh sách đã sắp xếp (tốt nhất đầu tiên).
    x_goc: điểm đo quãng đường k3 (mặc định XL-01; khi đảo chuyển = bay nguồn)."""
    x_goc = ch.X_XL01_M if x_goc is None else x_goc
    for u in ung_vien:
        ben_duoi = container_trong_chong(con, u["ma_bay"], u["hang"])
        u["k1_dao_chuyen"] = so_cont_bi_chan(ben_duoi, cont.tg_roi_bai_h)
        u["k2_tang"] = u["tang"]
        u["k3_quang_duong_m"] = round(abs(u["x_m"] - x_goc), 3)
    return sorted(ung_vien, key=lambda u: (u["k1_dao_chuyen"], u["k2_tang"], u["k3_quang_duong_m"], u["ma_o"]))


def chon_vi_tri(con, cont: ContainerDen, bo_qua_chong=None, x_goc=None, khoa=None, giu_cho_bay=None):
    """Trả về (vị trí tốt nhất hoặc None, bảng xếp hạng mọi ứng viên)."""
    ung_vien, _ = vi_tri_hop_le(con, cont, bo_qua_chong, khoa, giu_cho_bay)
    bang = cham_diem(con, cont, ung_vien, x_goc)
    return (bang[0] if bang else None), bang
