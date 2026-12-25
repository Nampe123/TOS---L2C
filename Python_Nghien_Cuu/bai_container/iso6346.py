"""Kiểm tra mã container ISO 6346: 3 chữ chủ sở hữu + 1 chữ loại (U/J/Z) + 6 số sê-ri + 1 số kiểm tra.
Thuật toán: chữ cái A=10, B=12... (bỏ 11, 22, 33); ký tự thứ i nhân 2^i; tổng mod 11; dư 10 -> 0.
Ví dụ chuẩn trong tiêu chuẩn: CSQU3054383."""
import string


def _gia_tri_chu():
    bang, v = {}, 10
    for ch in string.ascii_uppercase:
        if v % 11 == 0:      # bỏ qua bội số của 11
            v += 1
        bang[ch] = v
        v += 1
    return bang


GIA_TRI_CHU = _gia_tri_chu()


def chu_so_kiem_tra(ma10: str) -> int:
    """Tính chữ số kiểm tra cho 10 ký tự đầu."""
    tong = sum((int(c) if c.isdigit() else GIA_TRI_CHU[c]) * 2 ** i for i, c in enumerate(ma10.upper()))
    du = tong % 11
    return 0 if du == 10 else du


def hop_le(ma: str) -> bool:
    """True nếu mã đúng cấu trúc và đúng chữ số kiểm tra."""
    ma = ma.upper().replace(" ", "")
    dung_cau_truc = (len(ma) == 11 and ma[:3].isalpha() and ma[3] in "UJZ" and ma[4:].isdigit())
    return dung_cau_truc and chu_so_kiem_tra(ma[:10]) == int(ma[10])
