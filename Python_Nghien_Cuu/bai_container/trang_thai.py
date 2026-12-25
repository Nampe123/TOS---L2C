"""GĐ5 – Theo dõi trạng thái ô: ô trống hay có container, đã bị chồng lên chưa, container đang ở tầng mấy.

"Tự nhận biết" trong phần mềm = TRUY VẤN CSDL tồn bãi (nguồn sự thật duy nhất). Mọi thay đổi vị trí
đều phải đi qua ghi_dat() / ghi_nhac(), nơi kiểm tra ràng buộc vật lý:
  - chỉ đặt vào ô trống, tầng 1 hoặc ngay trên một container (không treo);
  - chỉ nhấc container KHÔNG bị chồng lên.
Camera thật không có -> CamBienGiaLap đọc chiều cao chồng với xác suất sai p_loi, dùng để thử khâu
đối chiếu (sau này thay bằng nhận dạng ArUco đã thử trong nckh_v4)."""
import random
from .quy_tac import ContainerDen
from .mo_hinh import ten_o


class LoiTrangThai(Exception):
    """Thao tác vi phạm ràng buộc vật lý của chồng container."""


def trang_thai_o(con, ma_o):
    r = con.execute("SELECT * FROM v_trang_thai_o WHERE ma_o = ?", (ma_o,)).fetchone()
    if r is None:
        raise KeyError(f"Không có ô {ma_o}")
    tren = [x[0] for x in con.execute("""
        SELECT t.ma_iso FROM o_xep o JOIN ton_bai t ON t.ma_o = o.ma_o
        WHERE o.ma_bay = ? AND o.hang = ? AND o.tang > ? ORDER BY o.tang""", (r["ma_bay"], r["hang"], r["tang"]))]
    return dict(ma_o=ma_o, ma_bay=r["ma_bay"], hang=r["hang"], tang=r["tang"], trang_thai=r["trang_thai"],
                ma_iso=r["ma_iso"], bi_chong=bool(r["bi_chong"]), ds_phia_tren=tren)


def tim_container(con, ma_iso):
    """Container đang ở ô nào, tầng mấy, có bao nhiêu container đè lên (None nếu không có trong bãi)."""
    r = con.execute("SELECT ma_o FROM ton_bai WHERE ma_iso = ?", (ma_iso,)).fetchone()
    if r is None:
        return None
    tt = trang_thai_o(con, r[0])
    tt["so_cont_de_len"] = len(tt["ds_phia_tren"])
    return tt


def ghi_dat(con, cont: ContainerDen, ma_o, t_s=0.0):
    """Ghi container vào ô (sau khi cẩu đặt xong)."""
    tt = trang_thai_o(con, ma_o)
    if tt["trang_thai"] != "TRONG":
        raise LoiTrangThai(f"Ô {ma_o} đã có {tt['ma_iso']}")
    if tt["tang"] > 1 and trang_thai_o(con, ten_o(tt["ma_bay"], tt["hang"], tt["tang"] - 1))["trang_thai"] == "TRONG":
        raise LoiTrangThai(f"Ô {ma_o}: tầng dưới trống, container sẽ bị treo")
    con.execute("""INSERT INTO container (ma_iso, loai, co_ft, huong, khoi_luong_kg, tg_roi_bai_h, size_type)
                   VALUES (?,?,?,?,?,?,?) ON CONFLICT(ma_iso) DO UPDATE SET loai=excluded.loai, co_ft=excluded.co_ft,
                   huong=excluded.huong, khoi_luong_kg=excluded.khoi_luong_kg, tg_roi_bai_h=excluded.tg_roi_bai_h""",
                (cont.ma_iso, cont.loai, cont.co_ft, cont.huong, cont.khoi_luong_kg, cont.tg_roi_bai_h, cont.size_type))
    con.execute("INSERT INTO ton_bai (ma_iso, ma_o) VALUES (?,?)", (cont.ma_iso, ma_o))
    con.execute("INSERT INTO nhat_ky (su_kien, noi_dung) VALUES ('DAT', ?)", (f"t={t_s:.0f}s {cont.ma_iso} -> {ma_o}",))


def ghi_nhac(con, ma_iso, t_s=0.0):
    """Xoá container khỏi ô (cẩu đã nhấc lên). Trả về ContainerDen để đặt lại nơi khác."""
    tt = tim_container(con, ma_iso)
    if tt is None:
        raise LoiTrangThai(f"{ma_iso} không có trong bãi")
    if tt["bi_chong"]:
        raise LoiTrangThai(f"{ma_iso} đang bị {tt['so_cont_de_len']} container đè lên, không nhấc được")
    r = con.execute("SELECT * FROM container WHERE ma_iso = ?", (ma_iso,)).fetchone()
    con.execute("DELETE FROM ton_bai WHERE ma_iso = ?", (ma_iso,))
    con.execute("INSERT INTO nhat_ky (su_kien, noi_dung) VALUES ('NHAC', ?)", (f"t={t_s:.0f}s {ma_iso} <- {tt['ma_o']}",))
    return ContainerDen(r["ma_iso"], r["loai"], r["co_ft"], r["huong"], r["khoi_luong_kg"], r["tg_roi_bai_h"], r["size_type"])


class CamBienGiaLap:
    """Giả lập cảm biến đo chiều cao chồng. Với xác suất p_loi, kết quả lệch ±1 tầng (seed cố định để lặp lại được)."""

    def __init__(self, p_loi=0.0, seed=0):
        self.p_loi, self.rng = p_loi, random.Random(seed)

    def doc_chieu_cao(self, so_cont_thuc, H):
        if self.rng.random() < self.p_loi:
            huong = [d for d in (-1, 1) if 0 <= so_cont_thuc + d <= H]   # lệch nhưng không ra ngoài [0, H]
            return so_cont_thuc + self.rng.choice(huong)
        return so_cont_thuc


def doi_chieu(con, cam_bien: CamBienGiaLap):
    """So chiều cao chồng theo CSDL với cảm biến; trả về danh sách chồng lệch để người vận hành kiểm tra lại."""
    lech = []
    for r in con.execute("SELECT ma_bay, hang, so_cont, tang_toi_da FROM v_chong ORDER BY ma_bay, hang"):
        do = cam_bien.doc_chieu_cao(r["so_cont"], r["tang_toi_da"])
        if do != r["so_cont"]:
            lech.append(dict(ma_bay=r["ma_bay"], hang=r["hang"], csdl=r["so_cont"], cam_bien=do))
    return lech
