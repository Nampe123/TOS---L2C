"""Bản 2 – hệ thống TOS nhiều xe: giữ chỗ, khóa chồng chờ xuất, mô phỏng sự kiện rời rạc."""
import itertools
import pytest
from bai_container.mo_hinh import ket_noi, tao_bai, kiem_tra_toan_ven
from bai_container.nap_du_lieu import nap_csv
from bai_container.quy_tac import ContainerDen
from bai_container.trang_thai import ghi_dat, tim_container
from bai_container.van_chuyen import MoPhong
from bai_container.sinh_du_lieu import ma_iso
from bai_container.tos import HeThongTOS, sinh_dong_xe, HOAN_TAT, TU_CHOI, LOI, GIU_XE

KET_THUC = (HOAN_TAT, TU_CHOI, LOI, GIU_XE)


def bai(nap=False):
    con = ket_noi(); tao_bai(con)
    if nap:
        nap_csv(con)
    return con


def test_mot_xe_nhap_khop_ban_1():
    """Đối chiếu chéo: 1 xe nhập vào bãi 120 container -> thời gian quay vòng bằng mô phỏng bản 1."""
    c1, c2 = bai(True), bai(True)
    cont = lambda: ContainerDen("CSQU3054383", "D", 40, "N", 20000, 10)
    t_ban1 = MoPhong(c1).nhap_bai(cont()).thoi_gian_s
    s = HeThongTOS(c2); ma = s.them_xe_nhap(cont(), "15C-012.34", 0.0); s.chay()
    g = s.gd(ma)
    assert g["trang_thai"] == HOAN_TAT and g["t_ra"] - g["t_den"] == pytest.approx(t_ban1)
    assert g["ma_o_giu"] == g["ma_o_thuc"]

def test_giu_cho_khong_cap_trung():
    """Khu bồn còn đúng 1 chỗ, 2 xe bồn tới gần như cùng lúc: xe 2 phải bị từ chối (bản 1 sẽ cấp trùng)."""
    con = bai()
    for i, (b, h) in enumerate(list(itertools.product(["M-18", "M-19"], range(1, 7)))[:11]):
        ghi_dat(con, ContainerDen(ma_iso(i), "T", 20), f"{b}-H{h}-T1")
    s = HeThongTOS(con)
    a = s.them_xe_nhap(ContainerDen(ma_iso(100), "T", 20), "A", 0.0)
    b = s.them_xe_nhap(ContainerDen(ma_iso(101), "T", 20), "B", 1.0)
    s.chay()
    assert s.gd(a)["trang_thai"] == HOAN_TAT and s.gd(b)["trang_thai"] == TU_CHOI
    assert "giữ chỗ" in s.gd(b)["ly_do"]

def test_khong_xep_len_chong_dang_cho_xuat():
    con = bai()
    for i, (b, h) in enumerate(itertools.product(["M-01", "M-02", "M-03"], range(1, 7))):
        ghi_dat(con, ContainerDen(ma_iso(i), "D", 20), f"{b}-H{h}-T1")
    s = HeThongTOS(con)
    s.them_xe_xuat(ma_iso(0), "X", 0.0)                       # container ở M-01-H1-T1
    vao = s.them_xe_nhap(ContainerDen(ma_iso(500), "D", 20), "N", 1.0)
    s.chay(den_t=100)                                         # cả hai đã qua cổng, cẩu chưa làm xong
    assert s.gd(vao)["ma_o_giu"] == "M-01-H2-T2"              # không phải M-01-H1-T2 (chồng chờ xuất)

def test_chay_tung_doan():
    s = HeThongTOS(bai(True))
    s.them_xe_nhap(ContainerDen("CSQU3054383", "D", 20), "A", 0.0)
    s.them_xe_nhap(ContainerDen(ma_iso(7), "D", 20), "B", 1000.0)
    s.chay(den_t=500)
    assert s.con_su_kien() > 0 and s.t == 500
    s.chay()
    assert s.con_su_kien() == 0

@pytest.mark.parametrize("seed,co_khoi_luong", [(0, True), (1, True), (2, False), (3, False)])
def test_bat_bien_khi_tai_cao(seed, co_khoi_luong):
    """300 xe, 40 xe/giờ, 75 % nhập, có lỗi OCR và lỗi khóa: mọi bất biến phải giữ."""
    con = bai(True)
    s = HeThongTOS(con, seed=seed, p_loi_ocr=0.2, p_loi_khoa=0.2)
    sinh_dong_xe(s, 300, 40, ti_le_nhap=0.75, seed=seed)
    if not co_khoi_luong:
        con.execute("UPDATE giao_dich SET khoi_luong_kg = NULL")
    s.chay()
    assert kiem_tra_toan_ven(con) == []
    assert con.execute("SELECT COUNT(*) FROM giu_cho").fetchone()[0] == 0
    gds = con.execute("SELECT * FROM giao_dich").fetchall()
    assert all(g["trang_thai"] in KET_THUC and g["t_ra"] >= g["t_den"] for g in gds)
    lenh = con.execute("SELECT t_bat_dau, t_ket_thuc FROM lenh_cau ORDER BY id").fetchall()
    assert all(a["t_ket_thuc"] <= b["t_bat_dau"] + 1e-9 for a, b in zip(lenh, lenh[1:]))   # 1 cẩu: không chồng việc
    for g in gds:                                             # container nhập xong phải nằm trong bãi hoặc đã được xuất sau đó
        if g["loai"] == "NHAP" and g["trang_thai"] == HOAN_TAT:
            assert tim_container(con, g["ma_iso"]) or con.execute(
                "SELECT 1 FROM giao_dich WHERE loai='XUAT' AND ma_iso=? AND trang_thai=?", (g["ma_iso"], HOAN_TAT)).fetchone()
    loi = sum(g["trang_thai"] == LOI for g in gds)
    assert loi <= (0.06 if co_khoi_luong else 0.01) * len(gds)

def test_kpi():
    s = HeThongTOS(bai(True))
    sinh_dong_xe(s, 20, 10, seed=5); s.chay()
    k = s.kpi()
    assert k["so_giao_dich"] == 20 and k["dang_xu_ly"] == 0 and 0 < k["ti_le_ban_cau"] <= 1
