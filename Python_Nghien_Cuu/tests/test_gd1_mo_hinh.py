"""Kiểm thử GĐ1. Chạy: python -m pytest -q tests"""
import sqlite3
import pytest
from bai_container import cau_hinh as ch
from bai_container.iso6346 import hop_le, chu_so_kiem_tra
from bai_container.mo_hinh import ket_noi, tao_bai, thong_ke, kiem_tra_toan_ven, n_max
from bai_container.nap_du_lieu import nap_csv


@pytest.fixture
def bai_trong():
    con = ket_noi(); tao_bai(con); return con


@pytest.fixture
def bai_120(bai_trong):
    nap_csv(bai_trong); return bai_trong


def them(con, ma, loai, co, ma_o):
    con.execute("INSERT INTO container (ma_iso, loai, co_ft, huong) VALUES (?,?,?,'N')", (ma, loai, co))
    con.execute("INSERT INTO ton_bai (ma_iso, ma_o) VALUES (?,?)", (ma, ma_o))


# ---- ISO 6346
def test_iso_vi_du_chuan():
    assert chu_so_kiem_tra("CSQU305438") == 3 and hop_le("CSQU3054383")

def test_iso_sai_mot_chu_so_bi_phat_hien():
    assert not hop_le("CSQU3054384")          # đổi chữ số kiểm tra
    assert not hop_le("CSQU305438")           # thiếu ký tự
    assert not hop_le("CSQX3054383")          # chữ loại thiết bị không phải U/J/Z


# ---- Cấu trúc bãi: tính tay từ cau_hinh rồi so với CSDL
def test_so_bay_va_vi_tri(bai_trong):
    tk = thong_ke(bai_trong)
    assert tk["so_bay"] == sum(n for *_, n in ch.PHAN_KHU) == 12
    # 3·24 + 4·24 (khô H4) + 1·18 (lạnh H3) + 2·12 (mở nóc H2) + 2·6 (bồn H1) = 222
    assert tk["so_vi_tri"] == 222
    assert tk["so_o_cam_lanh"] == 1 * 6 * 3 == 18    # mỗi vị trí khu lạnh 1 ổ cắm
    assert tk["suc_chua_hieu_dung"] == 7 * 21 + 16 + 2 * 11 + 2 * 6

def test_khong_bay_nao_dung_o_dem(bai_trong):
    for r in bai_trong.execute("SELECT o_dau, co_ft FROM bay"):
        chiem = {r[0]} if r[1] == 20 else {r[0], r[0] + 1}
        assert not chiem & set(ch.O_DEM)

def test_cac_bay_khong_chong_lan_nhau(bai_trong):
    da_dung = []
    for o_dau, co in bai_trong.execute("SELECT o_dau, co_ft FROM bay"):
        da_dung += [o_dau] if co == 20 else [o_dau, o_dau + 1]
    assert len(da_dung) == len(set(da_dung)) and max(da_dung) <= ch.TONG_SO_O_20

def test_tang_toi_da_dung_theo_loai(bai_trong):
    for loai, H in bai_trong.execute("SELECT loai_khu, MAX(tang) FROM v_trang_thai_o GROUP BY loai_khu"):
        assert H == ch.TANG_TOI_DA[loai]

def test_n_max():
    assert n_max(6, 4) == 21 and n_max(6, 1) == 6


# ---- Nạp 120 container
def test_nap_120(bai_120):
    tk = thong_ke(bai_120)
    assert tk["so_container"] == 120
    assert kiem_tra_toan_ven(bai_120) == []

def test_tao_bai_hai_lan_khong_nhan_doi(bai_trong):
    tao_bai(bai_trong)
    assert thong_ke(bai_trong)["so_vi_tri"] == 222


# ---- Ràng buộc CSDL và trạng thái ô
def test_mot_o_chi_mot_container(bai_trong):
    them(bai_trong, "CSQU3054383", "D", 20, "M-01-H1-T1")
    with pytest.raises(sqlite3.IntegrityError):
        them(bai_trong, "VMUU0000025", "D", 20, "M-01-H1-T1")

def test_o_khong_ton_tai_bi_tu_choi(bai_trong):
    with pytest.raises(sqlite3.IntegrityError):
        them(bai_trong, "CSQU3054383", "T", 20, "M-18-H1-T2")   # bồn chỉ có 1 tầng

def test_trang_thai_bi_chong(bai_trong):
    them(bai_trong, "CSQU3054383", "D", 20, "M-01-H1-T1")
    them(bai_trong, "VMUU0000025", "D", 20, "M-01-H1-T2")
    st = {r["ma_o"]: r for r in bai_trong.execute("SELECT * FROM v_trang_thai_o WHERE ma_bay='M-01' AND hang=1")}
    assert st["M-01-H1-T1"]["trang_thai"] == "CO_CONT" and st["M-01-H1-T1"]["bi_chong"] == 1
    assert st["M-01-H1-T2"]["bi_chong"] == 0 and st["M-01-H1-T3"]["trang_thai"] == "TRONG"

def test_phat_hien_container_treo_va_sai_khu(bai_trong):
    them(bai_trong, "CSQU3054383", "D", 20, "M-01-H1-T2")       # tầng 1 trống -> treo
    them(bai_trong, "VMUU0000025", "D", 20, "M-18-H1-T1")       # khô nằm ở khu bồn
    loi = kiem_tra_toan_ven(bai_trong)
    assert len(loi) == 2 and "treo" in loi[0] and "sai khu" in loi[1]
