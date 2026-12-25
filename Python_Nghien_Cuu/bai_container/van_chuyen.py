"""GĐ4 – Mô phỏng vận chuyển xe tải <-> vị trí trong bãi, theo quy trình trong video:

NHẬP BÃI: cổng vào (OCR mã container) -> TOS kiểm tra tiếp nhận (GĐ2) -> TOS cấp vị trí (GĐ3)
          -> xe tới điểm bàn giao XL-01 -> RMG gắp (khóa 4/4 chốt xoay) -> chạy dọc ray tới bay
          -> xe con sang hàng, hạ, đặt -> ghi tồn bãi (GĐ5) -> xe rỗng ra cổng.
XUẤT BÃI: cổng vào (đọc biển số, khớp lệnh lấy) -> TOS tìm container (GĐ5) -> đảo chuyển các container
          đè lên (nếu có) -> RMG gắp container cần lấy -> về XL-01 đặt lên moóc
          -> cổng ra đối chiếu biển số + mã container với lệnh -> mở cổng.

Mô hình thời gian (ASSUMPTIONS F3): t_cẩu = |Δx| / v_gantry + t_gắp + t_đặt  (BB2, Zhang et al., 2024).
Đây là THỜI GIAN MÔ PHỎNG, không phải số đo. Một xe được phục vụ xong mới tới xe sau (1 cẩu, tuần tự).
"""
import random
from dataclasses import dataclass, field
from . import cau_hinh as ch
from .iso6346 import hop_le as iso_hop_le
from .quy_tac import ContainerDen
from .tiep_nhan import kiem_tra_tiep_nhan
from .chon_vi_tri import chon_vi_tri
from .trang_thai import tim_container, ghi_dat, ghi_nhac


@dataclass
class Buoc:
    t_bat_dau: float     # s, thời gian mô phỏng
    t_ket_thuc: float
    tac_nhan: str        # 'Cổng', 'TOS', 'Xe tải', 'RMG-01'
    mo_ta: str
    x_cau_m: float       # vị trí cẩu dọc ray khi kết thúc bước
    vi_tri_xe: str       # 'cổng vào' | 'đường' | 'XL-01' | 'cổng ra' | 'đã ra'


@dataclass
class KetQua:
    loai_lenh: str                # 'NHẬP' | 'XUẤT'
    ma_lenh: str
    ma_iso: str
    thanh_cong: bool
    ly_do: list = field(default_factory=list)
    ma_o: str = None
    so_dao_chuyen: int = 0
    buoc: list = field(default_factory=list)
    bang_diem: list = field(default_factory=list)

    @property
    def thoi_gian_s(self):
        return max(b.t_ket_thuc for b in self.buoc) - min(b.t_bat_dau for b in self.buoc) if self.buoc else 0.0


class MoPhong:
    """Trạng thái mô phỏng: đồng hồ, vị trí cẩu, bộ sinh số ngẫu nhiên (cho lỗi OCR giả lập)."""

    def __init__(self, con, p_loi_ocr=0.0, seed=1, **tham_so):
        self.con, self.t, self.x_cau = con, 0.0, ch.X_XL01_M
        self.p_loi_ocr, self.rng = p_loi_ocr, random.Random(seed)
        self.dem_in = self.dem_out = 0
        # tham số có thể đổi trên giao diện; mặc định lấy từ cau_hinh
        self.v_gantry = tham_so.get("v_gantry", ch.V_GANTRY_M_S)
        self.t_gap = tham_so.get("t_gap", ch.T_GAP_S)
        self.t_dat = tham_so.get("t_dat", ch.T_DAT_S)
        self.d_xe = tham_so.get("d_xe", ch.QUANG_DUONG_CONG_XL01_M)
        self.v_xe = tham_so.get("v_xe", ch.V_XE_TAI_M_S)

    # ---------- tiện ích
    def _ocr(self, ma):
        """Giả lập camera OCR: với xác suất p_loi_ocr đọc sai 1 chữ số."""
        if self.rng.random() >= self.p_loi_ocr:
            return ma
        i = self.rng.randrange(4, 11)
        return ma[:i] + str((int(ma[i]) + 1 + self.rng.randrange(9)) % 10) + ma[i + 1:]

    def _cong(self, kq, ma_doc_that, tieu_de):
        """Bước cổng: OCR đọc mã; nếu sai chữ số kiểm tra -> nhân viên xác nhận tay (thêm thời gian)."""
        doc = self._ocr(ma_doc_that)
        t0 = self.t
        if iso_hop_le(doc):
            self.t += ch.T_CONG_S
            mo_ta = f"{tieu_de}: OCR đọc {doc}, đúng chữ số kiểm tra"
        else:
            self.t += ch.T_CONG_S + ch.T_XAC_NHAN_TAY_S
            mo_ta = f"{tieu_de}: OCR đọc {doc} – SAI chữ số kiểm tra → nhân viên xác nhận tay {ma_doc_that}"
        kq.buoc.append(Buoc(t0, self.t, "Cổng", mo_ta, self.x_cau, "cổng vào" if "vào" in tieu_de else "cổng ra"))
        return doc

    def _them(self, kq, dt, tac_nhan, mo_ta, xe):
        kq.buoc.append(Buoc(self.t, self.t + dt, tac_nhan, mo_ta, self.x_cau, xe))
        self.t += dt

    def _cau_chay(self, kq, x_dich, mo_ta, xe):
        x0, dt = self.x_cau, abs(x_dich - self.x_cau) / self.v_gantry
        self.x_cau = x_dich
        self._them(kq, dt, "RMG-01", f"{mo_ta} (chạy {x0:.1f} → {x_dich:.1f} m, {dt:.0f} s)", xe)

    def _xe_va_cau_toi_XL(self, kq, xe_tu_cong):
        """Xe chạy cổng -> XL-01 SONG SONG với cẩu chạy về XL-01; bước sau bắt đầu khi cả hai đã tới."""
        t0, x0 = self.t, self.x_cau
        t_xe = self.d_xe / self.v_xe if xe_tu_cong else 0.0
        t_cau = abs(ch.X_XL01_M - x0) / self.v_gantry
        self.x_cau = ch.X_XL01_M
        self.t = t0 + max(t_xe, t_cau)
        kq.buoc.append(Buoc(t0, self.t, "Xe tải + RMG-01",
                            f"Xe chạy cổng → XL-01 ({t_xe:.0f} s); cẩu về XL-01 ({t_cau:.0f} s); chờ nhau", self.x_cau, "XL-01"))

    def _x_bay(self, ma_bay):
        return self.con.execute("SELECT x_m FROM bay WHERE ma_bay = ?", (ma_bay,)).fetchone()[0]

    # ---------- NHẬP BÃI
    def nhap_bai(self, cont: ContainerDen, bien_so="15C-000.00") -> KetQua:
        cont.ma_iso = cont.ma_iso.upper().replace(" ", "")
        self.dem_in += 1
        kq = KetQua("NHẬP", f"IN-{self.dem_in:03d}", cont.ma_iso, False)
        self._cong(kq, cont.ma_iso, f"Cổng vào, xe {bien_so}")
        tn = kiem_tra_tiep_nhan(self.con, cont)                       # GĐ2
        kq.ly_do = tn.ly_do
        if not tn.cho_vao:
            self._them(kq, 0, "TOS", "TỪ CHỐI: " + "; ".join(tn.ly_do), "cổng vào")
            self._them(kq, self.d_xe / self.v_xe, "Xe tải", "Xe quay đầu ra cổng", "đã ra")
            return kq
        tot, kq.bang_diem = chon_vi_tri(self.con, cont)               # GĐ3
        kq.ma_o = tot["ma_o"]
        self._them(kq, 0, "TOS", f"CHO VÀO – cấp vị trí {tot['ma_o']} (đảo chuyển dự kiến {tot['k1_dao_chuyen']}, "
                                 f"tầng {tot['k2_tang']}, cách XL-01 {tot['k3_quang_duong_m']} m); gửi lệnh {kq.ma_lenh}", "cổng vào")
        self._xe_va_cau_toi_XL(kq, xe_tu_cong=True)
        self._them(kq, self.t_gap, "RMG-01", "Hạ khung chụp, khóa 4/4 chốt xoay, nâng container khỏi moóc", "XL-01")
        t_xe_ra = self.t                                              # xe rỗng ra cổng song song với cẩu
        self._cau_chay(kq, tot["x_m"], f"Chạy dọc ray tới bay {tot['ma_bay']}", "đường")
        self._them(kq, self.t_dat, "RMG-01", f"Xe con sang hàng {tot['hang']}, hạ xuống tầng {tot['tang']}, mở chốt xoay", "đường")
        ghi_dat(self.con, cont, tot["ma_o"], self.t)                  # GĐ5
        self.con.commit()
        t_ra = t_xe_ra + self.d_xe / self.v_xe + ch.T_CONG_S
        kq.buoc.append(Buoc(t_xe_ra, t_ra, "Xe tải", "Xe rỗng rời XL-01, ra cổng", self.x_cau, "đã ra"))
        self.t = max(self.t, t_ra)
        kq.buoc.sort(key=lambda b: b.t_bat_dau)                       # xếp các bước song song theo thời gian
        kq.thanh_cong = True
        return kq

    # ---------- XUẤT BÃI
    def xuat_bai(self, ma_iso, bien_so="15C-000.00") -> KetQua:
        ma_iso = ma_iso.upper().replace(" ", "")
        self.dem_out += 1
        kq = KetQua("XUẤT", f"OUT-{self.dem_out:03d}", ma_iso, False)
        t0 = self.t
        self.t += ch.T_CONG_S
        kq.buoc.append(Buoc(t0, self.t, "Cổng", f"Cổng vào: đọc biển số {bien_so}, khớp lệnh lấy {kq.ma_lenh} ({ma_iso})",
                            self.x_cau, "cổng vào"))
        vt = tim_container(self.con, ma_iso)                          # GĐ5
        if vt is None:
            kq.ly_do = [f"{ma_iso} không có trong bãi"]
            self._them(kq, 0, "TOS", "TỪ CHỐI: " + kq.ly_do[0], "cổng vào")
            return kq
        kq.ma_o = vt["ma_o"]
        self._them(kq, 0, "TOS", f"{ma_iso} ở {vt['ma_o']} (tầng {vt['tang']}), có {vt['so_cont_de_len']} container đè lên",
                   "cổng vào")
        # Xe chạy tới XL-01 trong lúc cẩu đi đảo chuyển và lấy hàng
        t_xe_toi = self.t + self.d_xe / self.v_xe
        kq.buoc.append(Buoc(self.t, t_xe_toi, "Xe tải", "Xe đưa moóc trống tới XL-01", self.x_cau, "XL-01"))
        x_nguon = self._x_bay(vt["ma_bay"])
        self._cau_chay(kq, x_nguon, f"Tới bay {vt['ma_bay']}", "XL-01")
        for ma_tren in reversed(vt["ds_phia_tren"]):                  # nhấc từ trên xuống
            c_tren = ghi_nhac(self.con, ma_tren, self.t)
            dich, _ = chon_vi_tri(self.con, c_tren, bo_qua_chong=(vt["ma_bay"], vt["hang"]), x_goc=x_nguon)
            if dich is None:                                          # không còn chỗ đảo: trả về chỗ cũ, báo lỗi
                ghi_dat(self.con, c_tren, self._o_dinh(vt), self.t)
                self.con.commit()
                kq.ly_do = [f"Không còn vị trí để đảo chuyển {ma_tren}"]
                self._them(kq, 0, "TOS", "DỪNG: " + kq.ly_do[0], "XL-01")
                return kq
            self._them(kq, self.t_gap, "RMG-01", f"Đảo chuyển: gắp {ma_tren}", "XL-01")
            self._cau_chay(kq, dich["x_m"], f"Mang {ma_tren} tới bay {dich['ma_bay']}", "XL-01")
            self._them(kq, self.t_dat, "RMG-01", f"Đặt {ma_tren} vào {dich['ma_o']}", "XL-01")
            ghi_dat(self.con, c_tren, dich["ma_o"], self.t)
            self._cau_chay(kq, x_nguon, f"Quay lại bay {vt['ma_bay']}", "XL-01")
            kq.so_dao_chuyen += 1
        self._them(kq, self.t_gap, "RMG-01", f"Hạ khung, khóa 4/4 chốt xoay, nâng {ma_iso}", "XL-01")
        ghi_nhac(self.con, ma_iso, self.t)
        self._cau_chay(kq, ch.X_XL01_M, "Mang container về XL-01", "XL-01")
        if self.t < t_xe_toi:
            self._them(kq, t_xe_toi - self.t, "RMG-01", "Chờ xe tới XL-01", "XL-01")
        self._them(kq, self.t_dat, "RMG-01", "Căn theo moóc, hạ container, mở chốt xoay", "XL-01")
        self._them(kq, self.d_xe / self.v_xe, "Xe tải", "Xe theo làn một chiều ra cổng", "đường")
        doc = self._cong(kq, ma_iso, f"Cổng ra, xe {bien_so}")
        khop = doc == ma_iso or not iso_hop_le(doc)                   # đọc sai đã được xác nhận tay ở _cong
        kq.buoc[-1].mo_ta += " – khớp lệnh xuất, mở cổng" if khop else " – KHÔNG khớp lệnh, giữ xe"
        kq.buoc[-1].vi_tri_xe = "đã ra" if khop else "cổng ra"
        self.con.commit()
        kq.buoc.sort(key=lambda b: b.t_bat_dau)
        kq.thanh_cong = khop
        return kq

    def _o_dinh(self, vt):
        """Ô trống thấp nhất của chồng nguồn (để trả container về khi không đảo được)."""
        n = self.con.execute("SELECT so_cont FROM v_chong WHERE ma_bay=? AND hang=?", (vt["ma_bay"], vt["hang"])).fetchone()[0]
        return f"{vt['ma_bay']}-H{vt['hang']}-T{n + 1}"
