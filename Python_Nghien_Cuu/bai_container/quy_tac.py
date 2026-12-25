"""Quy tắc xếp chồng dùng chung cho GĐ2 (tiếp nhận), GĐ3 (chọn vị trí) và đảo chuyển khi xuất.
Mọi quy tắc đều có mã trong ASSUMPTIONS.md (B, C)."""
from dataclasses import dataclass
from typing import Optional
from . import cau_hinh as ch
from .mo_hinh import n_max, ten_o


@dataclass
class ContainerDen:
    """Thông tin một container đến cổng (ASSUMPTIONS D1)."""
    ma_iso: str
    loai: str                          # 'D' | 'R' | 'O' | 'T'
    co_ft: int                         # 20 | 40
    huong: str = "N"                   # 'N' nhập | 'X' xuất
    khoi_luong_kg: Optional[float] = None
    tg_roi_bai_h: Optional[float] = None   # giờ mô phỏng, None = chưa biết
    size_type: Optional[str] = None


def cac_chong(con, loai, co_ft):
    """Mọi chồng (bay, hàng) thuộc khu đúng loại + cỡ, kèm số cont của chồng và của cả bay."""
    return con.execute("""
        SELECT c.ma_bay, c.hang, c.so_cont, c.tang_toi_da AS H, b.x_m,
               (SELECT SUM(so_cont) FROM v_chong c2 WHERE c2.ma_bay = c.ma_bay) AS so_cont_bay
        FROM v_chong c JOIN bay b ON b.ma_bay = c.ma_bay
        WHERE b.loai = ? AND b.co_ft = ? ORDER BY b.o_dau, c.hang""", (loai, co_ft)).fetchall()


def container_trong_chong(con, ma_bay, hang):
    """Danh sách container trong chồng, từ tầng 1 lên trên (dict có tang, ma_iso, khoi_luong, tg_roi_bai_h)."""
    return [dict(r) for r in con.execute("""
        SELECT o.tang, t.ma_iso, c.khoi_luong_kg, c.tg_roi_bai_h
        FROM o_xep o JOIN ton_bai t ON t.ma_o = o.ma_o JOIN container c ON c.ma_iso = t.ma_iso
        WHERE o.ma_bay = ? AND o.hang = ? ORDER BY o.tang""", (ma_bay, hang))]


def xet_chong(con, cont: ContainerDen, chong, bay_nguon=None, giu_cho_bay=0):
    """Xét có đặt được `cont` lên đỉnh `chong` không.
    Trả về (ma_o đích hoặc None, lý do không đặt được hoặc None).
    bay_nguon: khi đảo chuyển trong cùng bay, container đang nhấc vẫn được đếm trong bay
               -> trừ 1 để số container của bay sau khi đặt không đổi.
    giu_cho_bay: số chỗ trong bay đã được TOS giữ cho xe đang tới (tính như đã có container)."""
    H, so_cont = chong["H"], chong["so_cont"]
    if so_cont >= H:                                           # quy tắc B: tầng tối đa
        return None, f"chồng đủ {H} tầng"
    so_cont_bay = chong["so_cont_bay"] - (1 if chong["ma_bay"] == bay_nguon else 0) + giu_cho_bay
    if so_cont_bay >= n_max(ch.SO_HANG, H):          # quy tắc B: giữ chỗ đảo chuyển
        return None, f"bay đã đạt n_max = {n_max(ch.SO_HANG, H)}"
    ma_o = ten_o(chong["ma_bay"], chong["hang"], so_cont + 1)
    if cont.loai == "R":                                       # quy tắc C1: lạnh cần ổ cắm
        co = con.execute("SELECT co_o_cam FROM o_xep WHERE ma_o = ?", (ma_o,)).fetchone()[0]
        if not co:
            return None, "vị trí không có ổ cắm điện"
    if so_cont and cont.khoi_luong_kg is not None:             # quy tắc C5: nặng dưới, nhẹ trên
        duoi = container_trong_chong(con, chong["ma_bay"], chong["hang"])[-1]
        if duoi["khoi_luong_kg"] is not None and cont.khoi_luong_kg > duoi["khoi_luong_kg"]:
            return None, "nặng hơn container bên dưới"
    return ma_o, None


def vi_tri_hop_le(con, cont: ContainerDen, bo_qua_chong=None, khoa=None, giu_cho_bay=None):
    """Mọi vị trí đặt được (đỉnh mỗi chồng hợp lệ) + thống kê lý do loại bỏ.
    bo_qua_chong: (ma_bay, hang) của chồng nguồn khi đảo chuyển -> không chọn lại chồng đó.
    khoa: tập (ma_bay, hang) đang bị khóa bởi giao dịch khác (giữ chỗ / có container chờ xuất) – bản 2.
    giu_cho_bay: {ma_bay: số chỗ đang giữ} – bản 2."""
    khoa, giu_cho_bay = khoa or {}, giu_cho_bay or {}
    hop_le, ly_do = [], {}
    for chong in cac_chong(con, cont.loai, cont.co_ft):
        if bo_qua_chong == (chong["ma_bay"], chong["hang"]):
            continue
        if (chong["ma_bay"], chong["hang"]) in khoa:
            ld = khoa[(chong["ma_bay"], chong["hang"])]
            ly_do[ld] = ly_do.get(ld, 0) + 1
            continue
        ma_o, ld = xet_chong(con, cont, chong, bo_qua_chong[0] if bo_qua_chong else None,
                             giu_cho_bay.get(chong["ma_bay"], 0))
        if ma_o:
            hop_le.append(dict(ma_o=ma_o, ma_bay=chong["ma_bay"], hang=chong["hang"],
                               tang=chong["so_cont"] + 1, x_m=chong["x_m"]))
        else:
            ly_do[ld] = ly_do.get(ld, 0) + 1
    return hop_le, ly_do
