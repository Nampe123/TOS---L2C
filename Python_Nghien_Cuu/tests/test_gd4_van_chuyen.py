"""GĐ4 – mô phỏng vận chuyển: đúng thời gian theo công thức, đúng trạng thái sau nhập/xuất."""
import pytest
from bai_container import cau_hinh as ch
from bai_container.mo_hinh import ket_noi, tao_bai, kiem_tra_toan_ven, thong_ke
from bai_container.nap_du_lieu import nap_csv
from bai_container.quy_tac import ContainerDen
from bai_container.trang_thai import tim_container
from bai_container.van_chuyen import MoPhong
from bai_container.sinh_du_lieu import sinh_container


def bai(nap=True):
    con = ket_noi(); tao_bai(con)
    if nap:
        nap_csv(con)
    return con


def test_nhap_bai_trong_thoi_gian_tinh_tay():
    m = MoPhong(bai(False))
    kq = m.nhap_bai(ContainerDen("CSQU3054383", "D", 20))
    assert kq.thanh_cong and kq.ma_o == "M-01-H1-T1"
    x = 3.148                                                     # tâm bay M-01
    t_xe = ch.QUANG_DUONG_CONG_XL01_M / ch.V_XE_TAI_M_S           # 36 s
    t_cau_xong = ch.T_CONG_S + t_xe + ch.T_GAP_S + x / ch.V_GANTRY_M_S + ch.T_DAT_S
    t_xe_ra = ch.T_CONG_S + t_xe + ch.T_GAP_S + t_xe + ch.T_CONG_S
    assert kq.thoi_gian_s == pytest.approx(max(t_cau_xong, t_xe_ra))
    assert m.x_cau == pytest.approx(x)

def test_nhap_bi_tu_choi_khong_doi_bai():
    con = bai()
    kq = MoPhong(con).nhap_bai(ContainerDen("CSQU3054384", "D", 20))
    assert not kq.thanh_cong and thong_ke(con)["so_container"] == 120

def test_xuat_co_dao_chuyen():
    con = bai()
    vt = tim_container(con, "VMUU0000025")
    assert vt["so_cont_de_len"] == 1
    kq = MoPhong(con).xuat_bai("VMUU0000025")
    assert kq.thanh_cong and kq.so_dao_chuyen == 1
    assert tim_container(con, "VMUU0000025") is None
    assert thong_ke(con)["so_container"] == 119 and kiem_tra_toan_ven(con) == []

def test_xuat_container_khong_co():
    kq = MoPhong(bai()).xuat_bai("CSQU3054383")
    assert not kq.thanh_cong

def test_nhap_xuat_lien_tiep_giu_toan_ven():
    """150 lượt nhập ngẫu nhiên xen kẽ xuất: bãi không bao giờ vi phạm ràng buộc, đồng hồ không lùi."""
    con = bai(); m = MoPhong(con, p_loi_ocr=0.1, seed=3)
    t_truoc = 0
    for i, c in enumerate(sinh_container(150, seed=11)):
        m.nhap_bai(c)
        if i % 3 == 0:
            ma = con.execute("SELECT ma_iso FROM ton_bai ORDER BY ma_iso LIMIT 1 OFFSET ?", (i % 50,)).fetchone()[0]
            m.xuat_bai(ma)
        assert m.t >= t_truoc; t_truoc = m.t
    assert kiem_tra_toan_ven(con) == []

def test_ocr_doc_sai_thi_cong_mat_them_thoi_gian():
    m = MoPhong(bai(False), p_loi_ocr=1.0, seed=0)                # luôn đọc sai 1 chữ số
    kq = m.nhap_bai(ContainerDen("CSQU3054383", "D", 20))
    b = kq.buoc[0]
    assert "xác nhận tay" in b.mo_ta and b.t_ket_thuc - b.t_bat_dau == ch.T_CONG_S + ch.T_XAC_NHAN_TAY_S
