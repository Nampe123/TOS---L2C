"""GĐ6 – chạy giao diện phòng điều khiển không cần trình duyệt (streamlit.testing.AppTest)."""
from pathlib import Path
import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(Path(__file__).resolve().parent.parent / "app.py")
TRANG = ["Tổng quan", "Giao dịch cổng", "Quy hoạch bãi", "Tra cứu tồn bãi", "Lệnh thiết bị", "Nhật ký sự kiện", "Truy vết container"]


def mo():
    return AppTest.from_file(APP, default_timeout=90).run()


def bam(at, nhan):
    next(b for b in at.button if b.label == nhan).click().run()


def test_moi_trang_mo_khong_loi():
    at = mo()
    for t in TRANG:
        at.sidebar.radio[0].set_value(t).run()
        assert not at.exception, t
    assert at.sidebar.radio[0].value == TRANG[-1]

def test_nhap_va_xuat_qua_giao_dien():
    at = mo()
    at.sidebar.radio[0].set_value("Giao dịch cổng").run()
    bam(at, "Tạo giao dịch nhập")
    bam(at, "Tạo giao dịch xuất")
    bam(at, "Hết")
    assert not at.exception
    tos = at.session_state["tos"]
    trang_thai = [r[0] for r in tos.con.execute("SELECT trang_thai FROM giao_dich ORDER BY ma_gd")]
    assert trang_thai == ["HOÀN TẤT", "HOÀN TẤT"]
    for t in TRANG:                                           # các trang hiển thị được khi đã có dữ liệu
        at.sidebar.radio[0].set_value(t).run()
        assert not at.exception, t

def test_dong_xe_ngau_nhien():
    at = mo()
    at.sidebar.radio[0].set_value("Giao dịch cổng").run()
    bam(at, "Tạo dòng xe")
    bam(at, "Hết")
    assert not at.exception
    assert at.session_state["tos"].kpi()["so_giao_dich"] == 30
