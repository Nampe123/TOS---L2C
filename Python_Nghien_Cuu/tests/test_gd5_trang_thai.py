"""GĐ5 – theo dõi trạng thái ô và ràng buộc vật lý khi đặt / nhấc."""
import pytest
from bai_container.mo_hinh import ket_noi, tao_bai
from bai_container.nap_du_lieu import nap_csv
from bai_container.quy_tac import ContainerDen
from bai_container.trang_thai import (trang_thai_o, tim_container, ghi_dat, ghi_nhac, LoiTrangThai,
                                      CamBienGiaLap, doi_chieu)


@pytest.fixture
def bai():
    con = ket_noi(); tao_bai(con); return con

A, B = ContainerDen("CSQU3054383", "D", 20), ContainerDen("VMUU0000025", "D", 20)


def test_dat_va_bi_chong(bai):
    ghi_dat(bai, A, "M-01-H1-T1"); ghi_dat(bai, B, "M-01-H1-T2")
    ta = tim_container(bai, A.ma_iso)
    assert ta["tang"] == 1 and ta["bi_chong"] and ta["ds_phia_tren"] == [B.ma_iso]
    assert not tim_container(bai, B.ma_iso)["bi_chong"]
    assert trang_thai_o(bai, "M-01-H1-T3")["trang_thai"] == "TRONG"

def test_khong_dat_treo(bai):
    with pytest.raises(LoiTrangThai):
        ghi_dat(bai, A, "M-01-H1-T2")

def test_khong_dat_de_len_o_da_co(bai):
    ghi_dat(bai, A, "M-01-H1-T1")
    with pytest.raises(LoiTrangThai):
        ghi_dat(bai, B, "M-01-H1-T1")

def test_khong_nhac_container_bi_de(bai):
    ghi_dat(bai, A, "M-01-H1-T1"); ghi_dat(bai, B, "M-01-H1-T2")
    with pytest.raises(LoiTrangThai):
        ghi_nhac(bai, A.ma_iso)
    ghi_nhac(bai, B.ma_iso)
    assert not tim_container(bai, A.ma_iso)["bi_chong"]

def test_cam_bien_khong_loi_thi_khong_lech(bai):
    nap_csv(bai)
    assert doi_chieu(bai, CamBienGiaLap(0.0)) == []

def test_cam_bien_luon_loi_thi_moi_chong_deu_lech(bai):
    nap_csv(bai)
    lech = doi_chieu(bai, CamBienGiaLap(1.0, seed=2))
    assert len(lech) == 72                                        # 12 bay × 6 hàng; chồng 0 hoặc đủ tầng vẫn lệch 1 phía
