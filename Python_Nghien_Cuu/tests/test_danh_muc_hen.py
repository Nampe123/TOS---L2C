"""Danh mục hẹn 360 xe nhập bãi: dữ liệu hợp lệ, TOS nhận được, giao diện tự điền khi chọn mã."""
from pathlib import Path
import pytest
from bai_container.mo_hinh import ket_noi, tao_bai, kiem_tra_toan_ven
from bai_container.nap_du_lieu import nap_csv
from bai_container.danh_muc_hen import (sinh_danh_muc, doc_danh_muc, kiem_tra, tra_cuu, container_den,
                                        CO_CAU, CSV_DANH_MUC)
from bai_container.tos import HeThongTOS, HOAN_TAT, TU_CHOI, LOI, GIU_XE

KET_THUC = (HOAN_TAT, TU_CHOI, LOI, GIU_XE)


def test_360_ma_hop_le_khong_trung():
    ds = sinh_danh_muc()
    assert len(ds) == 360 and kiem_tra(ds) == []

def test_csv_khop_bo_sinh_theo_seed():
    """Tệp CSV đi kèm phải đúng là kết quả của bộ sinh (không ai sửa tay lệch)."""
    tu_csv = doc_danh_muc()
    for r in sinh_danh_muc():
        c = tu_csv[r["ma_iso6346"]]
        assert (c["loai"], c["co_ft"], c["bien_so"], c["khoi_luong_kg"], c["roi_bai_sau_gio"]) == \
               (r["loai"], r["co_ft"], r["bien_so"], r["khoi_luong_kg"], r["roi_bai_sau_gio"])

def test_khong_trung_120_container_dang_co():
    con = ket_noi(); tao_bai(con); nap_csv(con)
    co_san = {r[0] for r in con.execute("SELECT ma_iso FROM container")}
    assert not co_san & set(doc_danh_muc())

def test_tra_cuu_bo_dau_cach_va_chu_thuong():
    dm = doc_danh_muc()
    ma = next(iter(dm))
    assert tra_cuu(dm, " " + ma.lower()[:4] + " " + ma[4:]) is dm[ma]
    assert tra_cuu(dm, "MSKU1234565") is None

@pytest.mark.parametrize("nhom", list(CO_CAU))
def test_moi_nhom_vao_bai_trong_duoc(nhom):
    """Một container mỗi nhóm loại–cỡ, bãi trống: TOS phải nhận và đặt xong."""
    dm = doc_danh_muc()
    r = next(x for x in dm.values() if (x["loai"], x["co_ft"]) == nhom)
    con = ket_noi(); tao_bai(con)
    s = HeThongTOS(con)
    ma = s.them_xe_nhap(container_den(r, 0.0), r["bien_so"], 0.0); s.chay()
    g = s.gd(ma)
    assert g["trang_thai"] == HOAN_TAT, g["ly_do"]
    assert g["bien_so"] == r["bien_so"] and g["khoi_luong_kg"] == r["khoi_luong_kg"]

def test_hen_toan_bo_360_xe_bai_toan_ven():
    """Cả 360 xe theo giờ hẹn vào bãi 120 container: mọi giao dịch kết thúc, CSDL toàn vẹn,
    số vào được không vượt sức chứa hiệu dụng còn trống."""
    con = ket_noi(); tao_bai(con); nap_csv(con)
    s = HeThongTOS(con, seed=1)
    for r in doc_danh_muc().values():
        t = r["gio_hen_toi_cong_h"] * 3600
        s.them_xe_nhap(container_den(r, t / 3600), r["bien_so"], t)
    s.chay()
    tt = [x[0] for x in con.execute("SELECT trang_thai FROM giao_dich")]
    assert len(tt) == 360 and set(tt) <= set(KET_THUC)
    assert kiem_tra_toan_ven(con) == []
    assert tt.count(HOAN_TAT) <= 197 - 120 and tt.count(HOAN_TAT) > 0


# ---------- giao diện
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_chon_ma_tu_dien_va_tao_giao_dich():
    AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
    at = AppTest.from_file(APP, default_timeout=90).run()
    at.sidebar.radio[0].set_value("Giao dịch cổng").run()
    dm = at.session_state["danh_muc"]
    ma = list(dm)[4]
    r = dm[ma]
    at.selectbox[0].set_value(ma).run()
    assert not at.exception
    assert any(ma in i.value and r["bien_so"] in i.value for i in at.info)     # thẻ thông tin hiện ra
    assert at.text_input(key=f"ma_{ma}").value == ma                          # ô nhập đã tự điền
    assert at.text_input(key=f"bien_{ma}").value == r["bien_so"]
    assert at.number_input(key=f"kl_{ma}").value == r["khoi_luong_kg"]
    next(b for b in at.button if b.label == "Tạo giao dịch nhập").click().run()
    g = at.session_state["tos"].con.execute(
        "SELECT ma_iso, bien_so, khoi_luong_kg, co_ft FROM giao_dich WHERE loai = 'NHAP'").fetchone()
    assert tuple(g) == (ma, r["bien_so"], r["khoi_luong_kg"], r["co_ft"])
    assert any(ma in x.value for x in at.success)
    assert ma not in at.selectbox[0].options                                  # đã dùng thì bỏ khỏi danh sách


def test_nut_hen_toan_bo_qua_giao_dien():
    AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
    at = AppTest.from_file(APP, default_timeout=180).run()
    at.sidebar.radio[0].set_value("Giao dịch cổng").run()
    next(b for b in at.button if b.label == "Hẹn toàn bộ danh mục").click().run()
    next(b for b in at.button if b.label == "Hết").click().run()
    assert not at.exception
    tos = at.session_state["tos"]
    assert tos.kpi()["so_giao_dich"] == 360 and tos.con_su_kien() == 0
    assert at.selectbox[0].options == ["— Nhập tay —"]
