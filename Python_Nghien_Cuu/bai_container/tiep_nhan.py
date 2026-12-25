"""GĐ2 – Kiểm tra tiếp nhận: cho container vào bãi hay từ chối, kèm lý do.

Thứ tự kiểm tra (dừng ở lỗi đầu tiên của nhóm dữ liệu, gom hết lý do của nhóm sức chứa):
  1. Mã ISO 6346 đúng cấu trúc và chữ số kiểm tra       (ASSUMPTIONS D3)
  2. Container chưa có trong bãi                          (không nhập trùng)
  3. Loại, cỡ hợp lệ; khối lượng > 0 nếu có               (C7, D1)
  4. Bãi có khu đúng loại + cỡ                            (A5, C2, C3)
  5. Còn ít nhất một vị trí thỏa mọi quy tắc xếp chồng    (B, C1, C4, C5)
"""
from dataclasses import dataclass, field
from . import cau_hinh as ch
from .iso6346 import hop_le as iso_hop_le
from .quy_tac import ContainerDen, vi_tri_hop_le


@dataclass
class KetQuaTiepNhan:
    cho_vao: bool
    ly_do: list = field(default_factory=list)
    so_vi_tri_hop_le: int = 0

    def __str__(self):
        return ("CHO VÀO" if self.cho_vao else "TỪ CHỐI") + " – " + "; ".join(self.ly_do)


def kiem_tra_tiep_nhan(con, cont: ContainerDen, khoa=None, giu_cho_bay=None) -> KetQuaTiepNhan:
    ma = cont.ma_iso.upper().replace(" ", "")
    if not iso_hop_le(ma):
        return KetQuaTiepNhan(False, [f"Mã {ma} sai cấu trúc hoặc sai chữ số kiểm tra ISO 6346"])
    if con.execute("SELECT 1 FROM ton_bai WHERE ma_iso = ?", (ma,)).fetchone():
        return KetQuaTiepNhan(False, [f"{ma} đã có trong bãi"])
    if cont.loai not in ch.LOAI:
        return KetQuaTiepNhan(False, [f"Loại '{cont.loai}' không thuộc {list(ch.LOAI)}"])
    if cont.co_ft not in (20, 40):
        return KetQuaTiepNhan(False, [f"Cỡ {cont.co_ft} ft không được hỗ trợ (chỉ 20/40 ft)"])
    if cont.khoi_luong_kg is not None and cont.khoi_luong_kg <= 0:
        return KetQuaTiepNhan(False, ["Khối lượng phải > 0"])
    ten = f"{ch.LOAI[cont.loai]} {cont.co_ft} ft"
    if not con.execute("SELECT 1 FROM bay WHERE loai = ? AND co_ft = ?", (cont.loai, cont.co_ft)).fetchone():
        return KetQuaTiepNhan(False, [f"Bãi không có khu cho container {ten}"])
    ds, ly_do = vi_tri_hop_le(con, cont, khoa=khoa, giu_cho_bay=giu_cho_bay)
    if not ds:
        chi_tiet = [f"{n} chồng: {ld}" for ld, n in ly_do.items()]
        return KetQuaTiepNhan(False, [f"Khu {ten} không còn vị trí hợp lệ"] + chi_tiet)
    return KetQuaTiepNhan(True, [f"Khu {ten} còn {len(ds)} vị trí hợp lệ"], len(ds))
