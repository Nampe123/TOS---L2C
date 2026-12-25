"""Giao diện PHÒNG ĐIỀU KHIỂN – hệ thống quản lý và bố trí container tự động (bản 2).
Chạy:  python -m streamlit run app.py   (hoặc bấm đúp chay_phan_mem.bat, hoặc nút Run ▷ trong VS Code)
Mọi xử lý nằm trong gói bai_container; tệp này chỉ hiển thị và nhận thao tác."""
import sqlite3
import subprocess
import sys
from pathlib import Path

# ---- Kiểm tra môi trường trước khi chạy (lỗi hay gặp trên máy mới)
if sys.version_info < (3, 9):
    sys.exit(f"Cần Python >= 3.9, máy đang dùng {sys.version.split()[0]}")
try:
    import pandas as pd
    import matplotlib.pyplot as plt
    import streamlit as st
    from streamlit import runtime
except ImportError as e:
    sys.exit(f"Thiếu thư viện ({e.name}). Mở Terminal tại thư mục này và chạy:\n"
             f'    "{sys.executable}" -m pip install -r requirements.txt')

# Bấm nút Run (▷) trong VS Code = "python app.py" -> Streamlit không hiện giao diện. Tự gọi lại đúng lệnh.
if not runtime.exists():
    sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve())]))

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bai_container import cau_hinh as ch
from bai_container.mo_hinh import tao_bai, thong_ke, kiem_tra_toan_ven
from bai_container.nap_du_lieu import nap_csv
from bai_container.quy_tac import ContainerDen
from bai_container.trang_thai import trang_thai_o, tim_container, CamBienGiaLap, doi_chieu
from bai_container.tos import HeThongTOS, sinh_dong_xe, HOAN_TAT, TU_CHOI, LOI, GIU_XE
from bai_container.ve import ve_mat_bang, ve_mat_cat
from bai_container.danh_muc_hen import doc_danh_muc, tra_cuu, container_den

st.set_page_config(page_title="TOS L2c – Điều hành bãi container", layout="wide")
TEN_LOAI = {v: k for k, v in ch.LOAI.items()}


def khoi_tao(co_120, seed, p_ocr, p_khoa):
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    tao_bai(con)
    if co_120:
        nap_csv(con)
    st.session_state.con = con
    st.session_state.tos = HeThongTOS(con, seed=seed, p_loi_ocr=p_ocr, p_loi_khoa=p_khoa)
    st.session_state.serial = 1
    st.session_state.danh_muc = doc_danh_muc()


def phut(s):
    return "–" if s is None else f"{s / 60:.1f} phút"


# ================= Thanh bên: menu như phòng điều khiển trong video + đồng hồ mô phỏng
with st.sidebar:
    st.title("TOS L2c")
    st.caption("Điều hành bãi container – MÔ PHỎNG")
    trang = st.radio("Bàn điều độ", ["Tổng quan", "Giao dịch cổng", "Quy hoạch bãi", "Tra cứu tồn bãi",
                                     "Lệnh thiết bị", "Nhật ký sự kiện", "Truy vết container"])
    with st.expander("Khởi tạo / tham số", expanded="con" not in st.session_state):
        kieu = st.radio("Bãi ban đầu", ["120 container của đề tài", "Bãi trống"])
        seed = st.number_input("Seed ngẫu nhiên", 0, 10**6, 1)
        p_ocr = st.slider("Xác suất OCR đọc sai 1 chữ số [GĐ]", 0.0, 1.0, 0.0, 0.05)
        p_khoa = st.slider("Xác suất khóa chốt xoay chưa đủ 4/4 lần đầu [GĐ]", 0.0, 1.0, 0.0, 0.05)
        if st.button("Khởi tạo lại", type="primary") or "con" not in st.session_state:
            khoi_tao(kieu.startswith("120"), seed, p_ocr, p_khoa)
    tos = st.session_state.tos
    with st.expander("Thông số thiết bị"):
        tos.v_gantry = st.number_input("Tốc độ gantry (m/s)", 0.1, 5.0, ch.V_GANTRY_M_S)
        tos.t_gap = st.number_input("Thời gian gắp (s)", 0.0, 300.0, ch.T_GAP_S)
        tos.t_dat = st.number_input("Thời gian đặt (s)", 0.0, 300.0, ch.T_DAT_S)
        tos.d_xe = st.number_input("Cổng → XL-01 (m) [GĐ]", 0.0, 2000.0, ch.QUANG_DUONG_CONG_XL01_M)
        tos.v_xe = st.number_input("Tốc độ xe (km/h) [GĐ]", 1.0, 60.0, ch.V_XE_TAI_M_S * 3.6) / 3.6
    st.subheader(f"Đồng hồ: {tos.t / 60:.1f} phút")
    st.caption(f"Còn {tos.con_su_kien()} sự kiện chờ xử lý")
    c1, c2, c3 = st.columns(3)
    if c1.button("+1 ph"):
        tos.chay(tos.t + 60)
    if c2.button("+10 ph"):
        tos.chay(tos.t + 600)
    if c3.button("Hết"):
        tos.chay()

con = st.session_state.con
khoa, _ = tos.khoa_va_giu_cho()


def bang_gd(where="1=1", args=()):
    return pd.read_sql(f"""SELECT ma_gd, loai, ma_iso, bien_so, trang_thai, ma_o_giu AS vi_tri_giu_hoac_lay,
                           ma_o_thuc, so_dao_chuyen, ROUND(t_den) AS t_den_s, ROUND(t_ra) AS t_ra_s,
                           ROUND(t_ra - t_den) AS quay_vong_s, ly_do FROM giao_dich WHERE {where} ORDER BY t_den""",
                       con, params=args)


# ================= TỔNG QUAN
if trang == "Tổng quan":
    tk, k = thong_ke(con), tos.kpi()
    c = st.columns(6)
    c[0].metric("Container trong bãi", tk["so_container"]); c[1].metric("TEU", tk["teu"])
    c[2].metric("Lấp đầy / Σn_max", f"{tk['so_container'] / tk['suc_chua_hieu_dung']:.0%}")
    c[3].metric("Giao dịch", k["so_giao_dich"]); c[4].metric("Hoàn tất", k["hoan_tat"]); c[5].metric("Từ chối", k["tu_choi"])
    c = st.columns(6)
    c[0].metric("Đang xử lý", k["dang_xu_ly"]); c[1].metric("Lỗi / giữ xe", k["loi_giu_xe"])
    c[2].metric("Quay vòng xe TB", phut(k["quay_vong_tb_s"])); c[3].metric("Quay vòng lớn nhất", phut(k["quay_vong_max_s"]))
    c[4].metric("Chờ cẩu TB", phut(k["cho_cau_tb_s"])); c[5].metric("Tổng đảo chuyển", k["tong_dao_chuyen"])
    ban = '–' if k['ti_le_ban_cau'] is None else f"{k['ti_le_ban_cau']:.0%}"
    st.caption(f"Tỉ lệ bận cẩu: {ban}. "
               "Mọi thời gian là thời gian MÔ PHỎNG.")
    xe_xl = con.execute("SELECT COUNT(*) FROM giao_dich WHERE trang_thai IN ('CHỜ CẨU','CẨU ĐANG LÀM')").fetchone()[0]
    st.pyplot(ve_mat_bang(con, tos.vi_tri_cau(), None, xe_xl > 0, f"t = {tos.t / 60:.1f} phút", khoa))
    st.caption("Viền nét đứt xanh lá = chồng đang GIỮ CHỖ cho xe đang tới; đỏ = chồng có container CHỜ XUẤT (khóa, không xếp thêm).")
    st.dataframe(bang_gd("trang_thai NOT IN (?,?,?,?)", (HOAN_TAT, TU_CHOI, LOI, GIU_XE)), hide_index=True, use_container_width=True)

# ================= GIAO DỊCH CỔNG
elif trang == "Giao dịch cổng":
    a, b = st.columns(2)
    # ---- Tra cứu danh mục hẹn 360 xe nhập (du_lieu/danh_muc_360_xe_nhap.csv, dữ liệu giả định [GĐ])
    dm = st.session_state.danh_muc
    da_vao = {r[0] for r in con.execute("SELECT ma_iso FROM giao_dich WHERE loai = 'NHAP'")}
    NHAP_TAY = "— Nhập tay —"
    con_lai = [m for m in dm if m not in da_vao]
    chon = a.selectbox(f"Tra mã trong danh mục hẹn ({len(con_lai)}/{len(dm)} xe chưa vào) – bấm vào ô rồi gõ để tìm",
                       [NHAP_TAY] + con_lai)
    r = tra_cuu(dm, chon)
    if r:
        a.info(f"**{r['ma_iso6346']}** ({r['size_type']}) – {ch.LOAI[r['loai']]} {r['co_ft']} ft, "
               f"{r['khoi_luong_kg']:,.0f} kg  \nXe **{r['bien_so']}**, hẹn tới cổng lúc {r['gio_hen_toi_cong_h'] * 60:.0f} phút "
               f"mô phỏng; rời bãi sau {r['roi_bai_sau_gio']:g} giờ" + (f"  \n{r['ghi_chu']}" if r["ghi_chu"] else ""))
    k = chon                                   # khóa riêng theo mã -> đổi mã là ô nhập tự điền lại
    with a.form("nhap"):
        st.subheader("Hẹn xe giao (nhập bãi)")
        ma = st.text_input("Mã container ISO 6346", r["ma_iso6346"] if r else "MSKU1234565", key=f"ma_{k}")
        x1, x2 = st.columns(2)
        loai = x1.selectbox("Loại", list(TEN_LOAI), index=list(TEN_LOAI).index(ch.LOAI[r["loai"]]) if r else 0,
                            key=f"loai_{k}")
        co = x2.selectbox("Cỡ (ft)", [20, 40], index=[20, 40].index(r["co_ft"]) if r else 1, key=f"co_{k}")
        kl = x1.number_input("Khối lượng (kg), 0 = chưa biết", 0.0, 40000.0, r["khoi_luong_kg"] if r else 0.0, 100.0,
                             key=f"kl_{k}")
        tg = x2.number_input("Rời bãi sau (giờ), 0 = chưa biết", 0.0, 1000.0, r["roi_bai_sau_gio"] if r else 0.0,
                             key=f"tg_{k}")
        bien = x1.text_input("Biển số", r["bien_so"] if r else "15C-012.34", key=f"bien_{k}")
        sau = x2.number_input("Tới cổng sau (s)", 0.0, 400000.0,
                              max(0.0, r["gio_hen_toi_cong_h"] * 3600 - tos.t) if r else 0.0, key=f"sau_{k}")
        if st.form_submit_button("Tạo giao dịch nhập", type="primary"):
            rr = tra_cuu(dm, ma)                       # mã gõ tay nhưng có trong danh mục -> bổ sung ô bỏ trống
            if rr and not kl:
                kl = rr["khoi_luong_kg"]
            if rr and not tg:
                tg = rr["roi_bai_sau_gio"]
            m = tos.them_xe_nhap(ContainerDen(ma, TEN_LOAI[loai], co, "N", kl or None,
                                              (tos.t + sau) / 3600 + tg if tg else None,
                                              rr["size_type"] if rr else None), bien, tos.t + sau)
            st.session_state.thong_bao = f"Đã tạo {m} ({ma}, xe {bien}). Bấm +1 ph / Hết ở thanh bên để chạy mô phỏng."
            st.rerun()                                 # vẽ lại để bỏ mã vừa dùng khỏi danh sách hẹn
    if "thong_bao" in st.session_state:
        a.success(st.session_state.pop("thong_bao"))
    with a.expander(f"Hẹn toàn bộ {len(con_lai)} xe còn lại trong danh mục"):
        st.caption("Mỗi xe tới cổng đúng giờ hẹn trong danh mục (xe đã quá giờ hẹn thì tới ngay). "
                   "Bãi chỉ có 197 vị trí hiệu dụng; phần mềm chưa tự sinh xe xuất, nên khi bãi đầy TOS sẽ TỪ CHỐI xe nhập.")
        if st.button("Hẹn toàn bộ danh mục"):
            for m in con_lai:
                rr = dm[m]
                t_den = max(tos.t, rr["gio_hen_toi_cong_h"] * 3600)
                tos.them_xe_nhap(container_den(rr, t_den / 3600), rr["bien_so"], t_den)
            st.session_state.thong_bao = f"Đã hẹn {len(con_lai)} xe. Bấm 'Hết' để chạy tới khi xong."
            st.rerun()
    with b.form("xuat"):
        st.subheader("Hẹn xe nhận (xuất bãi)")
        ds = [r[0] for r in con.execute("SELECT ma_iso FROM ton_bai ORDER BY ma_iso")]
        ma_x = st.selectbox("Container cần lấy", ds) if ds else None
        y1, y2 = st.columns(2)
        bien_x = y1.text_input("Biển số", "15C-056.78"); sau_x = y2.number_input("Tới cổng sau (s) ", 0.0, 36000.0, 0.0)
        if st.form_submit_button("Tạo giao dịch xuất", type="primary") and ma_x:
            st.success(f"Đã tạo {tos.them_xe_xuat(ma_x, bien_x, tos.t + sau_x)}.")
    with st.expander("Dòng xe ngẫu nhiên (thử tải)"):
        st.caption("Khoảng cách giữa hai xe theo phân phối mũ (dòng Poisson); loại/khối lượng/thời điểm rời bãi theo giả định I8. "
                   "Xe xuất lấy một container ngẫu nhiên trong bãi khi qua cổng.")
        z = st.columns(4)
        n = z[0].number_input("Số xe", 1, 1000, 30); lam = z[1].number_input("Xe / giờ", 1.0, 200.0, 20.0)
        tl = z[2].slider("Tỉ lệ xe nhập", 0.0, 1.0, 0.5); sd = z[3].number_input("Seed dòng xe", 0, 10**6, 0)
        if st.button("Tạo dòng xe"):
            sinh_dong_xe(tos, n, lam, tl, sd, tos.t, st.session_state.serial)
            st.session_state.serial += n
            st.success(f"Đã hẹn {n} xe. Bấm 'Hết' để chạy tới khi xong.")
    st.subheader("Danh sách giao dịch")
    st.dataframe(bang_gd(), hide_index=True, use_container_width=True)

# ================= QUY HOẠCH BÃI
elif trang == "Quy hoạch bãi":
    st.pyplot(ve_mat_bang(con, tos.vi_tri_cau(), None, False, "Quy hoạch bãi L2c", khoa))
    ds_bay = [r[0] for r in con.execute("SELECT ma_bay FROM bay ORDER BY o_dau")]
    mb = st.selectbox("Mặt cắt chồng xếp – chọn bay", ds_bay)
    st.pyplot(ve_mat_cat(con, mb))
    giu = pd.read_sql("SELECT g.ma_gd, g.ma_bay, g.hang, d.ma_iso, d.trang_thai FROM giu_cho g JOIN giao_dich d USING(ma_gd)", con)
    st.write("Chỗ đang giữ:"); st.dataframe(giu, hide_index=True)

# ================= TRA CỨU TỒN BÃI
elif trang == "Tra cứu tồn bãi":
    q = st.text_input("Mã container hoặc mã ô (vd M-02-H1-T1)", "VMUU0000025").strip().upper()
    try:
        tt = trang_thai_o(con, q) if q.startswith(ch.MA_KHU + "-") else tim_container(con, q)
    except KeyError as e:
        tt = None; st.warning(str(e))
    if tt:
        c = st.columns(4)
        c[0].metric("Vị trí", tt["ma_o"]); c[1].metric("Tầng", tt["tang"])
        c[2].metric("Container phía trên", len(tt["ds_phia_tren"]))
        c[3].metric("Khả năng tiếp cận", "Đỉnh chồng" if not tt["bi_chong"] else f"{len(tt['ds_phia_tren'])} lượt đảo")
        st.write(f"Trạng thái ô: **{tt['trang_thai']}**" + (f" – {tt['ma_iso']}" if tt["ma_iso"] else "")
                 + (f"; bị chồng bởi {tt['ds_phia_tren']}" if tt["bi_chong"] else "; chưa bị chồng"))
        st.pyplot(ve_mat_cat(con, tt["ma_bay"], tt["ma_iso"]))
    elif not q.startswith(ch.MA_KHU + "-"):
        st.info("Container không có trong bãi.")
    st.subheader("Đối chiếu với cảm biến giả lập")
    p = st.slider("Xác suất cảm biến đọc lệch ±1 tầng", 0.0, 1.0, 0.05, 0.01)
    if st.button("Quét toàn bãi"):
        lech = doi_chieu(con, CamBienGiaLap(p, seed=int(tos.t)))
        st.write(f"{len(lech)} / 72 chồng lệch giữa CSDL và cảm biến → cần kiểm tra lại"); st.dataframe(pd.DataFrame(lech), hide_index=True)
    loi = kiem_tra_toan_ven(con)
    (st.success("Kiểm tra toàn vẹn CSDL: không có lỗi") if not loi else st.error(loi))

# ================= LỆNH THIẾT BỊ
elif trang == "Lệnh thiết bị":
    lc = pd.read_sql("SELECT ma_gd, viec, ma_iso, tu, den, ROUND(t_bat_dau) AS bat_dau_s, ROUND(t_ket_thuc) AS ket_thuc_s, "
                     "ROUND(x_dau,1) AS x_dau_m, ROUND(x_cuoi,1) AS x_cuoi_m FROM lenh_cau ORDER BY id", con)
    if len(lc):
        fig, ax = plt.subplots(figsize=(12, 3))
        ax.plot(lc[["bat_dau_s", "ket_thuc_s"]].values.ravel() / 60, lc[["x_dau_m", "x_cuoi_m"]].values.ravel(), lw=1)
        ax.axvline(tos.t / 60, color="red", ls="--", lw=0.8)
        ax.set_xlabel("thời gian mô phỏng (phút)"); ax.set_ylabel("vị trí RMG-01 dọc ray (m)"); ax.set_title("Hành trình cẩu")
        fig.tight_layout(); st.pyplot(fig)
    st.dataframe(lc, hide_index=True, use_container_width=True)

# ================= NHẬT KÝ SỰ KIỆN
elif trang == "Nhật ký sự kiện":
    nguon = st.multiselect("Nguồn", ["Cổng", "TOS", "ECS", "RMG-01"], ["Cổng", "TOS", "ECS", "RMG-01"])
    sk = pd.read_sql("SELECT ROUND(t) AS t_s, nguon, ma_gd, ma_iso, noi_dung FROM su_kien ORDER BY t, id", con)
    st.dataframe(sk[sk.nguon.isin(nguon)], hide_index=True, use_container_width=True)

# ================= TRUY VẾT CONTAINER
elif trang == "Truy vết container":
    ds = [r[0] for r in con.execute("SELECT DISTINCT ma_iso FROM su_kien WHERE ma_iso IS NOT NULL ORDER BY ma_iso")]
    if not ds:
        st.info("Chưa có giao dịch nào. Tạo giao dịch ở 'Giao dịch cổng' rồi chạy mô phỏng.")
    else:
        m = st.selectbox("Container", ds)
        vt = tim_container(con, m)
        st.write(f"Hiện tại: **{vt['ma_o'] if vt else 'không còn trong bãi'}**")
        st.dataframe(bang_gd("ma_iso = ?", (m,)), hide_index=True, use_container_width=True)
        st.dataframe(pd.read_sql("SELECT ROUND(t) AS t_s, nguon, ma_gd, noi_dung FROM su_kien WHERE ma_iso = ? ORDER BY t, id",
                                 con, params=(m,)), hide_index=True, use_container_width=True)
