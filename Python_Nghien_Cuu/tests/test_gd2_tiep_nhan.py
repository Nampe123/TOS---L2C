"""GĐ2 – kiểm tra tiếp nhận: mỗi quy tắc có ít nhất 1 phép thử cho vào và 1 phép thử từ chối."""
import pytest
from bai_container.mo_hinh import ket_noi, tao_bai
from bai_container.nap_du_lieu import nap_csv
from bai_container.quy_tac import ContainerDen
from bai_container.tiep_nhan import kiem_tra_tiep_nhan
from bai_container.trang_thai import ghi_dat
from bai_container.sinh_du_lieu import ma_iso

OK = "CSQU3054383"


@pytest.fixture
def bai():
    con = ket_noi(); tao_bai(con); return con


def test_bai_trong_cho_vao(bai):
    kq = kiem_tra_tiep_nhan(bai, ContainerDen(OK, "D", 20))
    assert kq.cho_vao and kq.so_vi_tri_hop_le == 3 * 6          # 3 bay khô 20 ft × 6 chồng

def test_sai_ma_iso(bai):
    kq = kiem_tra_tiep_nhan(bai, ContainerDen("CSQU3054384", "D", 20))
    assert not kq.cho_vao and "ISO 6346" in kq.ly_do[0]

def test_trung_ma(bai):
    nap_csv(bai)
    assert not kiem_tra_tiep_nhan(bai, ContainerDen("VMUU0000025", "D", 20)).cho_vao

@pytest.mark.parametrize("loai,co,doan", [("X", 20, "Loại"), ("D", 45, "45 ft"), ("T", 40, "không có khu"),
                                          ("R", 20, "không có khu")])
def test_loai_co_khong_hop_le(bai, loai, co, doan):
    kq = kiem_tra_tiep_nhan(bai, ContainerDen(OK, loai, co))
    assert not kq.cho_vao and doan in kq.ly_do[0]

def test_khoi_luong_am(bai):
    assert not kiem_tra_tiep_nhan(bai, ContainerDen(OK, "D", 20, khoi_luong_kg=-5)).cho_vao


def lap_day(con, loai, co, so_luong, kl=None):
    """Đặt liên tiếp container vào khu cho tới khi đủ `so_luong` (luôn đặt vào ô GĐ2 còn cho phép)."""
    from bai_container.quy_tac import vi_tri_hop_le
    for i in range(so_luong):
        c = ContainerDen(ma_iso(900000 + i, "TST"), loai, co, khoi_luong_kg=kl)
        ds, _ = vi_tri_hop_le(con, c)
        ghi_dat(con, c, ds[0]["ma_o"])

def test_bon_chi_1_tang_va_day(bai):
    lap_day(bai, "T", 20, 12)                                     # 2 bay × 6 hàng × 1 tầng
    kq = kiem_tra_tiep_nhan(bai, ContainerDen(OK, "T", 20))
    assert not kq.cho_vao and any("đủ 1 tầng" in x for x in kq.ly_do)

def test_lanh_toi_da_n_max(bai):
    lap_day(bai, "R", 40, 16)                                     # n_max(6, 3) = 16 < 18 ô cắm
    kq = kiem_tra_tiep_nhan(bai, ContainerDen(OK, "R", 40))
    assert not kq.cho_vao and any("n_max" in x for x in kq.ly_do)

def test_lanh_khong_sang_khu_kho_khi_day(bai):
    lap_day(bai, "R", 40, 16)
    assert bai.execute("""SELECT COUNT(*) FROM ton_bai t JOIN o_xep o USING(ma_o) JOIN bay b USING(ma_bay)
                          WHERE b.loai <> 'R'""").fetchone()[0] == 0

def test_nang_duoi_nhe_tren(bai):
    for h in range(1, 7):                                         # 6 chồng mở nóc 20 ft, mỗi chồng 1 cont 5 t
        ghi_dat(bai, ContainerDen(ma_iso(800000 + h, "TST"), "O", 20, khoi_luong_kg=5000), f"M-14-H{h}-T1")
    assert not kiem_tra_tiep_nhan(bai, ContainerDen(OK, "O", 20, khoi_luong_kg=9000)).cho_vao
    assert kiem_tra_tiep_nhan(bai, ContainerDen(OK, "O", 20, khoi_luong_kg=4000)).cho_vao
    assert kiem_tra_tiep_nhan(bai, ContainerDen(OK, "O", 20)).cho_vao   # chưa biết khối lượng -> không áp dụng
