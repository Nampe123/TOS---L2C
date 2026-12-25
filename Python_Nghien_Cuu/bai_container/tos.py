"""BẢN 2 – Hệ thống điều hành bãi (TOS) mô phỏng NHIỀU XE cùng lúc, theo video "phòng điều khiển".

Khác bản 1 (van_chuyen.MoPhong, phục vụ từng xe một):
  * Mỗi xe là một GIAO DỊCH (IN-xxx nhập / OUT-xxx xuất) có trạng thái, lưu trong bảng giao_dich.
  * TOS GIỮ CHỖ ngay khi xe qua cổng (bảng giu_cho) -> hai xe đang trên đường không bao giờ được cấp cùng một chồng;
    chỗ đang giữ được tính vào n_max của bay.
  * Chồng có container đang chờ xuất bị KHÓA, không xếp thêm container lên (tránh tự tạo đảo chuyển).
  * Mô phỏng sự kiện rời rạc (DES): cổng vào 1 làn, 1 cẩu RMG-01 phục vụ xe tại XL-01 theo thứ tự tới (FIFO),
    cổng ra riêng. Ghi sự kiện theo nguồn: Cổng / TOS / ECS / RMG-01 (bảng su_kien) -> truy vết được.

Quy ước thời điểm ghi CSDL: thay đổi tồn bãi của một lệnh cẩu được ghi ngay khi lệnh BẮT ĐẦU (kế hoạch đã chốt,
không ai khác được chạm vào các chồng liên quan vì cẩu chỉ có một). Thời gian trong bảng là thời gian mô phỏng (s).
"""
import heapq
import random
from . import cau_hinh as ch
from .iso6346 import hop_le as iso_hop_le
from .quy_tac import ContainerDen, xet_chong, cac_chong
from .tiep_nhan import kiem_tra_tiep_nhan
from .chon_vi_tri import chon_vi_tri
from .trang_thai import tim_container, ghi_dat, ghi_nhac
from .mo_hinh import ten_o

SCHEMA_TOS = """
CREATE TABLE IF NOT EXISTS giao_dich (
  ma_gd TEXT PRIMARY KEY, loai TEXT NOT NULL CHECK (loai IN ('NHAP','XUAT')),
  ma_iso TEXT, bien_so TEXT, trang_thai TEXT NOT NULL,
  loai_cont TEXT, co_ft INTEGER, khoi_luong_kg REAL, tg_roi_bai_h REAL,
  ma_o_giu TEXT, ma_o_thuc TEXT, so_dao_chuyen INTEGER NOT NULL DEFAULT 0, ly_do TEXT,
  t_den REAL, t_qua_cong REAL, t_toi_xl REAL, t_cau_bat_dau REAL, t_cau_xong REAL, t_ra REAL);
CREATE TABLE IF NOT EXISTS giu_cho (
  ma_gd TEXT PRIMARY KEY REFERENCES giao_dich(ma_gd), ma_bay TEXT NOT NULL, hang INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS su_kien (
  id INTEGER PRIMARY KEY AUTOINCREMENT, t REAL NOT NULL, nguon TEXT NOT NULL, ma_gd TEXT, ma_iso TEXT, noi_dung TEXT);
CREATE TABLE IF NOT EXISTS lenh_cau (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ma_gd TEXT, viec TEXT, ma_iso TEXT, tu TEXT, den TEXT,
  t_bat_dau REAL, t_ket_thuc REAL, x_dau REAL, x_cuoi REAL);
"""
# Trạng thái giao dịch
CHO_CONG, DANG_TOI_XL, CHO_CAU, CAU_DANG_LAM, DANG_RA, HOAN_TAT, TU_CHOI, LOI, GIU_XE = (
    "CHỜ CỔNG", "ĐANG TỚI XL-01", "CHỜ CẨU", "CẨU ĐANG LÀM", "ĐANG RA CỔNG", "HOÀN TẤT", "TỪ CHỐI", "LỖI", "GIỮ XE")
CON_MO = (CHO_CONG, DANG_TOI_XL, CHO_CAU, CAU_DANG_LAM)       # giao dịch chưa xong phần trong bãi


class HeThongTOS:
    def __init__(self, con, seed=1, p_loi_ocr=0.0, p_loi_khoa=0.0, **ts):
        self.con = con
        con.executescript(SCHEMA_TOS)
        self.rng = random.Random(seed)
        self.p_loi_ocr, self.p_loi_khoa = p_loi_ocr, p_loi_khoa
        self.v_gantry = ts.get("v_gantry", ch.V_GANTRY_M_S)
        self.t_gap, self.t_dat = ts.get("t_gap", ch.T_GAP_S), ts.get("t_dat", ch.T_DAT_S)
        self.d_xe, self.v_xe = ts.get("d_xe", ch.QUANG_DUONG_CONG_XL01_M), ts.get("v_xe", ch.V_XE_TAI_M_S)
        self.t = 0.0                    # đồng hồ mô phỏng (thời điểm sự kiện vừa xử lý)
        self.x_cau = ch.X_XL01_M
        self.cau_ranh_luc = 0.0
        self.cong_ranh_luc = 0.0
        self.hang_doi_xl = []           # ma_gd chờ cẩu tại XL-01 (FIFO)
        self.cau_ban = False
        self._su_kien = []              # heap (t, stt, loai, ma_gd)
        self._stt = 0
        self.dem = {"NHAP": 0, "XUAT": 0}

    # ================= tiện ích
    def _lap_lich(self, t, loai, ma_gd):
        self._stt += 1
        heapq.heappush(self._su_kien, (t, self._stt, loai, ma_gd))

    def ghi(self, t, nguon, ma_gd, noi_dung, ma_iso=None):
        if ma_iso is None and ma_gd:
            r = self.con.execute("SELECT ma_iso FROM giao_dich WHERE ma_gd=?", (ma_gd,)).fetchone()
            ma_iso = r[0] if r else None
        self.con.execute("INSERT INTO su_kien (t, nguon, ma_gd, ma_iso, noi_dung) VALUES (?,?,?,?,?)",
                         (t, nguon, ma_gd, ma_iso, noi_dung))

    def gd(self, ma_gd):
        return self.con.execute("SELECT * FROM giao_dich WHERE ma_gd=?", (ma_gd,)).fetchone()

    def _cap_nhat(self, ma_gd, **cot):
        sets = ", ".join(f"{k}=?" for k in cot)
        self.con.execute(f"UPDATE giao_dich SET {sets} WHERE ma_gd=?", (*cot.values(), ma_gd))

    def _ocr(self, ma):
        if self.rng.random() >= self.p_loi_ocr:
            return ma
        i = self.rng.randrange(4, 11)
        return ma[:i] + str((int(ma[i]) + 1 + self.rng.randrange(9)) % 10) + ma[i + 1:]

    def khoa_va_giu_cho(self, tru_gd=None):
        """Các chồng đang bị khóa + số chỗ giữ mỗi bay (bỏ qua giao dịch tru_gd)."""
        khoa, giu_bay = {}, {}
        for r in self.con.execute("SELECT * FROM giu_cho"):
            if r["ma_gd"] == tru_gd:
                continue
            khoa[(r["ma_bay"], r["hang"])] = "đang giữ chỗ cho xe khác"
            giu_bay[r["ma_bay"]] = giu_bay.get(r["ma_bay"], 0) + 1
        for r in self.con.execute(f"SELECT ma_gd, ma_iso FROM giao_dich WHERE loai='XUAT' AND ma_gd IS NOT ? "
                                  f"AND trang_thai IN ({','.join('?' * len(CON_MO))})", (tru_gd, *CON_MO)):
            vt = tim_container(self.con, r["ma_iso"]) if r["ma_iso"] else None
            if vt:
                khoa[(vt["ma_bay"], vt["hang"])] = "có container chờ xuất"
        return khoa, giu_bay

    # ================= tạo giao dịch (xe được hẹn tới cổng lúc t_den)
    def them_xe_nhap(self, cont: ContainerDen, bien_so, t_den):
        self.dem["NHAP"] += 1
        ma_gd = f"IN-{self.dem['NHAP']:03d}"
        self.con.execute("""INSERT INTO giao_dich (ma_gd, loai, ma_iso, bien_so, trang_thai, loai_cont, co_ft,
                            khoi_luong_kg, tg_roi_bai_h, t_den) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                         (ma_gd, "NHAP", cont.ma_iso.upper().replace(" ", ""), bien_so, CHO_CONG, cont.loai, cont.co_ft,
                          cont.khoi_luong_kg, cont.tg_roi_bai_h, t_den))
        self._lap_lich(t_den, "DEN_CONG", ma_gd)
        return ma_gd

    def them_xe_xuat(self, ma_iso, bien_so, t_den):
        """ma_iso = None: TOS chọn ngẫu nhiên một container trong bãi lúc xe qua cổng (dùng cho dòng xe ngẫu nhiên)."""
        self.dem["XUAT"] += 1
        ma_gd = f"OUT-{self.dem['XUAT']:03d}"
        self.con.execute("INSERT INTO giao_dich (ma_gd, loai, ma_iso, bien_so, trang_thai, t_den) VALUES (?,?,?,?,?,?)",
                         (ma_gd, "XUAT", ma_iso.upper().replace(" ", "") if ma_iso else None, bien_so, CHO_CONG, t_den))
        self._lap_lich(t_den, "DEN_CONG", ma_gd)
        return ma_gd

    # ================= vòng lặp sự kiện
    def chay(self, den_t=float("inf")):
        """Xử lý mọi sự kiện có thời điểm <= den_t. Trả về số sự kiện đã xử lý."""
        n = 0
        while self._su_kien and self._su_kien[0][0] <= den_t:
            t, _, loai, ma_gd = heapq.heappop(self._su_kien)
            self.t = t
            getattr(self, "_" + loai.lower())(t, ma_gd)
            n += 1
        if den_t != float("inf"):
            self.t = max(self.t, den_t)
        self.con.commit()
        return n

    def con_su_kien(self):
        return len(self._su_kien)

    # ---- cổng vào: 1 làn, xử lý lần lượt
    def _den_cong(self, t, ma_gd):
        g = self.gd(ma_gd)
        bat_dau = max(t, self.cong_ranh_luc)
        tg = ch.T_CONG_S
        if g["loai"] == "NHAP":
            doc = self._ocr(g["ma_iso"])
            if not iso_hop_le(doc):
                tg += ch.T_XAC_NHAN_TAY_S
                self.ghi(bat_dau, "Cổng", ma_gd, f"OCR đọc {doc}: sai chữ số kiểm tra → nhân viên xác nhận tay")
            else:
                self.ghi(bat_dau, "Cổng", ma_gd, f"OCR đọc {doc}, biển số {g['bien_so']}")
        else:
            self.ghi(bat_dau, "Cổng", ma_gd, f"LPR đọc biển số {g['bien_so']}, tìm lệnh lấy {ma_gd}")
        self.cong_ranh_luc = bat_dau + tg
        self._lap_lich(self.cong_ranh_luc, "XU_LY_CONG", ma_gd)

    def _xu_ly_cong(self, t, ma_gd):
        g = self.gd(ma_gd)
        ok = self._tos_nhap(t, g) if g["loai"] == "NHAP" else self._tos_xuat(t, g)
        if ok:
            self._cap_nhat(ma_gd, trang_thai=DANG_TOI_XL, t_qua_cong=t)
            self._lap_lich(t + self.d_xe / self.v_xe, "TOI_XL", ma_gd)
        else:
            self._cap_nhat(ma_gd, trang_thai=TU_CHOI, t_qua_cong=t, t_ra=t)

    def _tos_nhap(self, t, g):
        cont = ContainerDen(g["ma_iso"], g["loai_cont"], g["co_ft"], "N", g["khoi_luong_kg"], g["tg_roi_bai_h"])
        trung = self.con.execute(f"""SELECT ma_gd FROM giao_dich WHERE loai='NHAP' AND ma_iso=? AND ma_gd<>?
                                   AND trang_thai IN ({','.join('?' * len(CON_MO))})""", (cont.ma_iso, g["ma_gd"], *CON_MO)).fetchone()
        if trung:
            ly_do = [f"{cont.ma_iso} đang có giao dịch nhập {trung[0]} chưa xong"]
        else:
            khoa, giu_bay = self.khoa_va_giu_cho()
            kq = kiem_tra_tiep_nhan(self.con, cont, khoa, giu_bay)
            ly_do = kq.ly_do
            if kq.cho_vao:
                tot, _ = chon_vi_tri(self.con, cont, khoa=khoa, giu_cho_bay=giu_bay)
                self.con.execute("INSERT INTO giu_cho VALUES (?,?,?)", (g["ma_gd"], tot["ma_bay"], tot["hang"]))
                self._cap_nhat(g["ma_gd"], ma_o_giu=tot["ma_o"], ly_do="; ".join(ly_do))
                self.ghi(t, "TOS", g["ma_gd"], f"CHO VÀO – giữ chỗ {tot['ma_o']} (đảo chuyển dự kiến {tot['k1_dao_chuyen']}, "
                                               f"tầng {tot['k2_tang']}, cách XL-01 {tot['k3_quang_duong_m']:.1f} m); chỉ dẫn xe tới XL-01")
                return True
        self._cap_nhat(g["ma_gd"], ly_do="; ".join(ly_do))
        self.ghi(t, "TOS", g["ma_gd"], "TỪ CHỐI – " + "; ".join(ly_do))
        return False

    def _tos_xuat(self, t, g):
        ma = g["ma_iso"]
        dang_xuat = {r[0] for r in self.con.execute(
            f"SELECT ma_iso FROM giao_dich WHERE loai='XUAT' AND ma_gd<>? AND ma_iso IS NOT NULL "
            f"AND trang_thai IN ({','.join('?' * len(CON_MO))})", (g["ma_gd"], *CON_MO))}
        if ma is None:                                   # dòng xe ngẫu nhiên: chọn container lúc qua cổng
            ds = [r[0] for r in self.con.execute("SELECT ma_iso FROM ton_bai ORDER BY ma_iso") if r[0] not in dang_xuat]
            if ds:
                ma = self.rng.choice(ds)
                self._cap_nhat(g["ma_gd"], ma_iso=ma)
        if ma is None:
            ly = "bãi không còn container để lấy"
        elif ma in dang_xuat:
            ly = f"{ma} đã có lệnh xuất khác chưa xong"
        elif tim_container(self.con, ma) is None:
            ly = f"{ma} không có trong bãi"
        else:
            vt = tim_container(self.con, ma)
            self._cap_nhat(g["ma_gd"], ma_o_giu=vt["ma_o"])
            self.ghi(t, "TOS", g["ma_gd"], f"Khớp lệnh lấy: {ma} ở {vt['ma_o']}, {vt['so_cont_de_len']} container đè lên "
                                           f"→ dự kiến {vt['so_cont_de_len']} lượt đảo chuyển; chỉ dẫn xe tới XL-01", ma)
            return True
        self._cap_nhat(g["ma_gd"], ly_do=ly)
        self.ghi(t, "TOS", g["ma_gd"], "TỪ CHỐI – " + ly, ma)
        return False

    # ---- xe tới điểm bàn giao, xếp hàng chờ cẩu
    def _toi_xl(self, t, ma_gd):
        self._cap_nhat(ma_gd, trang_thai=CHO_CAU, t_toi_xl=t)
        self.ghi(t, "ECS", ma_gd, "Xe dừng đúng vị trí XL-01" + (", chốt moóc đã mở" if self.gd(ma_gd)["loai"] == "NHAP" else ", moóc trống"))
        self.hang_doi_xl.append(ma_gd)
        if not self.cau_ban:
            self._bat_dau_lenh_cau(t)

    def _cau_xong(self, t, ma_gd):
        self.cau_ban = False
        if self.gd(ma_gd)["trang_thai"] == CAU_DANG_LAM:
            self._cap_nhat(ma_gd, trang_thai=DANG_RA)
        if self.hang_doi_xl:
            self._bat_dau_lenh_cau(t)

    def _ra_cong(self, t, ma_gd):
        g = self.gd(ma_gd)
        if g["trang_thai"] == LOI:                       # xe ra không qua đối chiếu hàng
            self._cap_nhat(ma_gd, t_ra=t)
            return
        if g["loai"] == "NHAP":
            self._cap_nhat(ma_gd, trang_thai=HOAN_TAT, t_ra=t)
            self.ghi(t, "Cổng", ma_gd, "Xe rỗng ra cổng – giao dịch nhập hoàn tất")
            return
        doc = self._ocr(g["ma_iso"])
        khop = doc == g["ma_iso"]
        if not khop and not iso_hop_le(doc):             # đọc sai chữ số kiểm tra -> nhân viên xác nhận tay
            t += ch.T_XAC_NHAN_TAY_S
            khop = True
            self.ghi(t, "Cổng", ma_gd, f"OCR cổng ra đọc {doc}: sai chữ số kiểm tra → xác nhận tay")
        self._cap_nhat(ma_gd, trang_thai=HOAN_TAT if khop else GIU_XE, t_ra=t)
        self.ghi(t, "Cổng", ma_gd, f"Cổng ra: biển số {g['bien_so']} + mã {doc} " +
                 ("khớp lệnh xuất, mở barie" if khop else "KHÔNG khớp lệnh xuất, giữ xe kiểm tra"))

    # ================= lệnh cẩu
    def _cau_chay(self, t, x_dich, ma_gd, viec, ma_iso, tu, den, t_them=0.0):
        """Ghi một đoạn công việc của cẩu: chạy gantry tới x_dich + t_them giây thao tác. Trả về thời điểm xong."""
        x0 = self.x_cau
        t_xong = t + abs(x_dich - x0) / self.v_gantry + t_them
        self.con.execute("INSERT INTO lenh_cau (ma_gd, viec, ma_iso, tu, den, t_bat_dau, t_ket_thuc, x_dau, x_cuoi) "
                         "VALUES (?,?,?,?,?,?,?,?,?)", (ma_gd, viec, ma_iso, tu, den, t, t_xong, x0, x_dich))
        self.x_cau = x_dich
        return t_xong

    def _khoa_chup(self, t, ma_gd, ma_iso):
        """Gắp: hạ khung + khóa 4 chốt xoay. Giả lập lỗi khóa với xác suất p_loi_khoa -> thử lại (thêm thời gian)."""
        if self.rng.random() < self.p_loi_khoa:
            self.ghi(t, "ECS", ma_gd, "Cảm biến khóa báo 3/4 – nâng nhẹ, hạ lại khung chụp", ma_iso)
            t += ch.T_THU_LAI_KHOA_S
        self.ghi(t, "ECS", ma_gd, "Tiếp xúc góc 4/4, chốt xoay đã khóa – cho phép nâng", ma_iso)
        return t

    def _x_bay(self, ma_bay):
        return self.con.execute("SELECT x_m FROM bay WHERE ma_bay=?", (ma_bay,)).fetchone()[0]

    def _bat_dau_lenh_cau(self, t):
        ma_gd = self.hang_doi_xl.pop(0)
        self.cau_ban = True
        g = self.gd(ma_gd)
        self._cap_nhat(ma_gd, trang_thai=CAU_DANG_LAM, t_cau_bat_dau=t)
        self.ghi(t, "RMG-01", ma_gd, f"Nhận lệnh {ma_gd}")
        t_xong = self._lenh_nhap(t, g) if g["loai"] == "NHAP" else self._lenh_xuat(t, g)
        self._cap_nhat(ma_gd, t_cau_xong=t_xong)
        self._lap_lich(t_xong, "CAU_XONG", ma_gd)

    def _lenh_nhap(self, t, g):
        ma_gd, ma = g["ma_gd"], g["ma_iso"]
        cont = ContainerDen(ma, g["loai_cont"], g["co_ft"], "N", g["khoi_luong_kg"], g["tg_roi_bai_h"])
        t = self._cau_chay(t, ch.X_XL01_M, ma_gd, "Về XL-01", ma, None, "XL-01")
        # kiểm tra lại chỗ giữ TRƯỚC khi gắp (chồng có thể đã đổi do lệnh xuất lấy container bên dưới)
        r = self.con.execute("SELECT ma_bay, hang FROM giu_cho WHERE ma_gd=?", (ma_gd,)).fetchone()
        khoa, giu_bay = self.khoa_va_giu_cho(tru_gd=ma_gd)
        chong = next(c for c in cac_chong(self.con, cont.loai, cont.co_ft) if (c["ma_bay"], c["hang"]) == (r["ma_bay"], r["hang"]))
        ma_o, ly = xet_chong(self.con, cont, chong, giu_cho_bay=giu_bay.get(r["ma_bay"], 0))
        self.con.execute("DELETE FROM giu_cho WHERE ma_gd=?", (ma_gd,))
        if ma_o is None:
            tot, _ = chon_vi_tri(self.con, cont, khoa=khoa, giu_cho_bay=giu_bay)
            if tot is None:                               # hiếm: không còn chỗ -> không gắp, xe chở container ra
                self.ghi(t, "TOS", ma_gd, f"Chỗ giữ không còn hợp lệ ({ly}) và không còn vị trí khác → hủy lệnh, xe chở container ra")
                self._cap_nhat(ma_gd, trang_thai=LOI, ly_do=ly)
                self._lap_lich(t + self.d_xe / self.v_xe, "RA_CONG", ma_gd)
                return t
            ma_o = tot["ma_o"]
            self.ghi(t, "TOS", ma_gd, f"Chỗ giữ không còn hợp lệ ({ly}) → cấp lại {ma_o}")
        t = self._khoa_chup(t, ma_gd, ma)
        t = self._cau_chay(t, ch.X_XL01_M, ma_gd, "Gắp khỏi moóc", ma, "XL-01", None, self.t_gap)
        # xe rỗng rời XL-01 ngay khi container đã nhấc khỏi moóc
        self._lap_lich(t + self.d_xe / self.v_xe + ch.T_CONG_S, "RA_CONG", ma_gd)
        x = self._x_bay(ma_o.rsplit("-H", 1)[0])
        t = self._cau_chay(t, x, ma_gd, "Mang tới ô và đặt", ma, "XL-01", ma_o, self.t_dat)
        ghi_dat(self.con, cont, ma_o, t)
        self._cap_nhat(ma_gd, ma_o_thuc=ma_o)
        self.ghi(t, "RMG-01", ma_gd, f"Đã đặt tại {ma_o}, mở chốt xoay; TOS cập nhật tồn bãi")
        return t

    def _lenh_xuat(self, t, g):
        ma_gd, ma = g["ma_gd"], g["ma_iso"]
        vt = tim_container(self.con, ma)
        x_ng = self._x_bay(vt["ma_bay"])
        khoa, giu_bay = self.khoa_va_giu_cho(tru_gd=ma_gd)
        t = self._cau_chay(t, x_ng, ma_gd, "Tới bay nguồn", ma, None, vt["ma_bay"])
        for ma_tren in reversed(vt["ds_phia_tren"]):
            c = ghi_nhac(self.con, ma_tren, t)
            dich, _ = chon_vi_tri(self.con, c, bo_qua_chong=(vt["ma_bay"], vt["hang"]), x_goc=x_ng,
                                  khoa=khoa, giu_cho_bay=giu_bay)
            if dich is None:      # dự phòng: cho phép đảo vào chồng đang giữ chỗ / chờ xuất (n_max bảo đảm còn chỗ vật lý)
                dich, _ = chon_vi_tri(self.con, c, bo_qua_chong=(vt["ma_bay"], vt["hang"]), x_goc=x_ng, giu_cho_bay=giu_bay)
                if dich is None:  # cuối cùng: bỏ cả số chỗ giữ (xe nhập liên quan có thể bị cấp lại vị trí)
                    dich, _ = chon_vi_tri(self.con, c, bo_qua_chong=(vt["ma_bay"], vt["hang"]), x_goc=x_ng)
                if dich is not None:
                    self.ghi(t, "TOS", ma_gd, f"Phương án dự phòng: đảo {ma_tren} vào chồng đang bị khóa {dich['ma_o']} "
                                              f"(giao dịch liên quan sẽ được kiểm tra lại khi tới lượt)", ma_tren)
            if dich is None:
                ghi_dat(self.con, c, ten_o(vt["ma_bay"], vt["hang"], self._cao(vt) + 1), t)
                self.ghi(t, "TOS", ma_gd, f"Không còn vị trí để đảo {ma_tren} → hủy lệnh lấy")
                self._cap_nhat(ma_gd, trang_thai=LOI, ly_do=f"không đảo được {ma_tren}")
                self._lap_lich(t + self.d_xe / self.v_xe, "RA_CONG", ma_gd)
                return t
            t = self._khoa_chup(t, ma_gd, ma_tren)
            t = self._cau_chay(t, x_ng, ma_gd, "Đảo chuyển: gắp", ma_tren, f"{vt['ma_bay']}-H{vt['hang']}", None, self.t_gap)
            t = self._cau_chay(t, dich["x_m"], ma_gd, "Đảo chuyển: đặt", ma_tren, None, dich["ma_o"], self.t_dat)
            ghi_dat(self.con, c, dich["ma_o"], t)
            self.ghi(t, "RMG-01", ma_gd, f"Đảo chuyển {ma_tren} → {dich['ma_o']}", ma_tren)
            t = self._cau_chay(t, x_ng, ma_gd, "Quay lại bay nguồn", None, None, vt["ma_bay"])
            self.con.execute("UPDATE giao_dich SET so_dao_chuyen = so_dao_chuyen + 1 WHERE ma_gd=?", (ma_gd,))
        t = self._khoa_chup(t, ma_gd, ma)
        t = self._cau_chay(t, x_ng, ma_gd, "Gắp container cần lấy", ma, vt["ma_o"], None, self.t_gap)
        ghi_nhac(self.con, ma, t)
        self._cap_nhat(ma_gd, ma_o_thuc=vt["ma_o"])
        self.ghi(t, "TOS", ma_gd, f"Giải phóng ô {vt['ma_o']}")
        t = self._cau_chay(t, ch.X_XL01_M, ma_gd, "Mang về XL-01, đặt lên moóc", ma, vt["ma_o"], "XL-01", self.t_dat)
        self.ghi(t, "ECS", ma_gd, "Đã đặt tải lên moóc tại XL-01; xe khóa chốt moóc, rời đi")
        self._lap_lich(t + self.d_xe / self.v_xe, "RA_CONG", ma_gd)
        return t

    def _cao(self, vt):
        return self.con.execute("SELECT so_cont FROM v_chong WHERE ma_bay=? AND hang=?", (vt["ma_bay"], vt["hang"])).fetchone()[0]

    def vi_tri_cau(self, t=None):
        """Vị trí cẩu tại thời điểm t (nội suy tuyến tính trong đoạn chạy; dùng để vẽ)."""
        t = self.t if t is None else t
        r = self.con.execute("SELECT * FROM lenh_cau WHERE t_bat_dau <= ? ORDER BY id DESC LIMIT 1", (t,)).fetchone()
        if r is None:
            return ch.X_XL01_M
        if t >= r["t_ket_thuc"] or r["x_dau"] == r["x_cuoi"]:
            return r["x_cuoi"] if t >= r["t_ket_thuc"] else r["x_dau"]
        t_chay = abs(r["x_cuoi"] - r["x_dau"]) / self.v_gantry
        f = min(1.0, (t - r["t_bat_dau"]) / t_chay) if t_chay else 1.0
        return r["x_dau"] + f * (r["x_cuoi"] - r["x_dau"])

    # ================= chỉ số đánh giá
    def kpi(self):
        q = lambda s, *a: self.con.execute(s, a).fetchone()
        xong = self.con.execute("SELECT * FROM giao_dich WHERE trang_thai IN (?,?)", (HOAN_TAT, GIU_XE)).fetchall()
        quay_vong = [r["t_ra"] - r["t_den"] for r in xong]
        cho_cau = [r["t_cau_bat_dau"] - r["t_toi_xl"] for r in xong]
        ban = q("SELECT COALESCE(SUM(t_ket_thuc - t_bat_dau), 0), MAX(t_ket_thuc) FROM lenh_cau")
        tong = q("SELECT COUNT(*) FROM giao_dich")[0]
        return {
            "so_giao_dich": tong,
            "hoan_tat": sum(1 for r in xong if r["trang_thai"] == HOAN_TAT),
            "tu_choi": q("SELECT COUNT(*) FROM giao_dich WHERE trang_thai=?", TU_CHOI)[0],
            "loi_giu_xe": q("SELECT COUNT(*) FROM giao_dich WHERE trang_thai IN (?,?)", LOI, GIU_XE)[0],
            "dang_xu_ly": q(f"SELECT COUNT(*) FROM giao_dich WHERE trang_thai IN ({','.join('?' * 5)})", *CON_MO, DANG_RA)[0],
            "quay_vong_tb_s": sum(quay_vong) / len(quay_vong) if quay_vong else None,
            "quay_vong_max_s": max(quay_vong) if quay_vong else None,
            "cho_cau_tb_s": sum(cho_cau) / len(cho_cau) if cho_cau else None,
            "tong_dao_chuyen": q("SELECT COALESCE(SUM(so_dao_chuyen), 0) FROM giao_dich")[0],
            "ti_le_ban_cau": (ban[0] / ban[1]) if ban[1] else None,
        }


def sinh_dong_xe(tos: HeThongTOS, n, xe_moi_gio, ti_le_nhap=0.5, seed=0, t_bat_dau=0.0, serial_dau=1):
    """Dòng xe ngẫu nhiên: khoảng cách giữa hai xe ~ phân phối mũ (dòng Poisson) [GĐ];
    container nhập sinh bởi sinh_du_lieu (giả định I8); xe xuất lấy container ngẫu nhiên lúc qua cổng."""
    from .sinh_du_lieu import sinh_container
    rng = random.Random(seed)
    ds_nhap = iter(sinh_container(n, seed, t_bat_dau / 3600, serial_dau))
    t, ma = t_bat_dau, []
    for _ in range(n):
        t += rng.expovariate(xe_moi_gio / 3600)
        bien = f"15C-{rng.randrange(1000):03d}.{rng.randrange(100):02d}"
        ma.append(tos.them_xe_nhap(next(ds_nhap), bien, t) if rng.random() < ti_le_nhap else tos.them_xe_xuat(None, bien, t))
    return ma
