"""GĐ3 – chọn vị trí: kiểm tra thứ tự tiêu chí và tính hợp lệ của vị trí chọn."""
import itertools
from bai_container.mo_hinh import ket_noi, tao_bai, kiem_tra_toan_ven
from bai_container.nap_du_lieu import nap_csv
from bai_container.quy_tac import ContainerDen, vi_tri_hop_le
from bai_container.chon_vi_tri import chon_vi_tri, so_cont_bi_chan
from bai_container.trang_thai import ghi_dat
from bai_container.sinh_du_lieu import sinh_container, ma_iso


def bai():
    con = ket_noi(); tao_bai(con); return con


def test_bai_trong_chon_bay_gan_XL01_tang_1():
    tot, _ = chon_vi_tri(bai(), ContainerDen("CSQU3054383", "D", 20))
    assert tot["ma_o"] == "M-01-H1-T1"

def test_uu_tien_khong_tao_dao_chuyen_hon_chong_thap():
    con = bai()
    # mọi chồng bay M-01..03 có 1 cont rời bãi lúc 5 h, trừ chồng M-03 H6 có cont rời lúc 50 h
    for i, (ma_bay, h) in enumerate(itertools.product(["M-01", "M-02", "M-03"], range(1, 7))):
        tg = 50 if (ma_bay, h) == ("M-03", 6) else 5
        ghi_dat(con, ContainerDen(ma_iso(i), "D", 20, tg_roi_bai_h=tg), f"{ma_bay}-H{h}-T1")
    tot, bang = chon_vi_tri(con, ContainerDen("CSQU3054383", "D", 20, tg_roi_bai_h=20))
    assert tot["ma_o"] == "M-03-H6-T2" and tot["k1_dao_chuyen"] == 0
    assert all(u["k1_dao_chuyen"] == 1 for u in bang[1:])

def test_khong_biet_thoi_diem_thi_bo_tieu_chi_1():
    assert so_cont_bi_chan([{"tg_roi_bai_h": 1.0}], None) == 0
    assert so_cont_bi_chan([{"tg_roi_bai_h": None}], 5.0) == 0
    assert so_cont_bi_chan([{"tg_roi_bai_h": 1.0}, {"tg_roi_bai_h": 9.0}], 5.0) == 1

def test_vi_tri_chon_luon_nam_trong_tap_hop_le_va_toan_ven():
    """Thử ngẫu nhiên 150 container trên bãi 120 cont: vị trí chọn phải thuộc tập hợp lệ; bãi không bao giờ lỗi."""
    con = bai(); nap_csv(con)
    for c in sinh_container(150, seed=7):
        tot, _ = chon_vi_tri(con, c)
        if tot is None:
            assert vi_tri_hop_le(con, c)[0] == []
            continue
        assert tot["ma_o"] in {u["ma_o"] for u in vi_tri_hop_le(con, c)[0]}
        ghi_dat(con, c, tot["ma_o"])
    assert kiem_tra_toan_ven(con) == []
