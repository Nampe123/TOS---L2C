"""Vẽ mặt bằng và mặt cắt bãi bằng matplotlib (dùng cho giao diện GĐ6)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from . import cau_hinh as ch

MAU_KHU = {"D": "#4C78A8", "R": "#54A24B", "O": "#F58518", "T": "#B279A2"}
Y_LAN_XE = -3.0          # làn xe dưới công-xôn (vẽ minh hoạ, không theo tỉ lệ)
L20, L40, RONG = 6.058, 12.192, 2.438


def ve_mat_bang(con, x_cau=None, o_dich=None, xe_o_XL=False, tieu_de="Mặt bằng bãi", khoa=None):
    """khoa: {(ma_bay, hang): lý do} – viền nét đứt: xanh lá = đang giữ chỗ, đỏ = có container chờ xuất (bản 2)."""
    fig, ax = plt.subplots(figsize=(13, 4.2))
    bays = con.execute("SELECT * FROM bay").fetchall()
    chong = {(r["ma_bay"], r["hang"]): r["so_cont"] for r in con.execute("SELECT * FROM v_chong")}
    for b in bays:
        dai = L20 if b["co_ft"] == 20 else L40
        for h in range(1, ch.SO_HANG + 1):
            y = ch.Y_HANG_1_M + (h - 1) * ch.BUOC_HANG_M
            n = chong[(b["ma_bay"], h)]
            ax.add_patch(Rectangle((b["x_m"] - dai / 2, y - RONG / 2), dai, RONG, facecolor=MAU_KHU[b["loai"]],
                                   alpha=0.15 + 0.85 * n / b["tang_toi_da"], edgecolor="k", lw=0.5))
            ax.text(b["x_m"], y, f"{n}/{b['tang_toi_da']}", ha="center", va="center", fontsize=7)
        ax.text(b["x_m"], ch.Y_HANG_1_M + ch.SO_HANG * ch.BUOC_HANG_M - 0.6, b["ma_bay"][2:], ha="center", fontsize=7)
    for (mb, h), ly in (khoa or {}).items():
        b = next(x for x in bays if x["ma_bay"] == mb)
        dai = L20 if b["co_ft"] == 20 else L40
        y = ch.Y_HANG_1_M + (h - 1) * ch.BUOC_HANG_M
        ax.add_patch(Rectangle((b["x_m"] - dai / 2, y - RONG / 2), dai, RONG, fill=False, ls="--", lw=2,
                               edgecolor="green" if "giữ chỗ" in ly else "red"))
    if o_dich:                                        # tô viền ô đích
        r = con.execute("SELECT o.hang, b.x_m, b.co_ft FROM o_xep o JOIN bay b USING(ma_bay) WHERE ma_o=?", (o_dich,)).fetchone()
        if r:
            dai = L20 if r["co_ft"] == 20 else L40
            y = ch.Y_HANG_1_M + (r["hang"] - 1) * ch.BUOC_HANG_M
            ax.add_patch(Rectangle((r["x_m"] - dai / 2, y - RONG / 2), dai, RONG, fill=False, edgecolor="red", lw=2.5))
    ax.axhline(Y_LAN_XE, color="gray", ls="--", lw=0.8)
    ax.plot(ch.X_XL01_M, Y_LAN_XE, "s", color="black"); ax.text(ch.X_XL01_M + 0.5, Y_LAN_XE - 1.4, "XL-01", fontsize=8)
    if xe_o_XL:
        ax.add_patch(Rectangle((ch.X_XL01_M - 3, Y_LAN_XE - 0.8), 6, 1.6, color="gold"))
    if x_cau is not None:                             # cẩu RMG = dải ngang qua toàn khẩu độ
        ax.add_patch(Rectangle((x_cau - 1.0, Y_LAN_XE - 1.5), 2.0, ch.SO_HANG * ch.BUOC_HANG_M + 3.5,
                               color="orangered", alpha=0.35))
        ax.text(x_cau, ch.SO_HANG * ch.BUOC_HANG_M + 1.4, "RMG-01", color="orangered", ha="center", fontsize=8)
    ax.set_xlim(-8, ch.TONG_SO_O_20 * ch.BUOC_O_20_M + 2); ax.set_ylim(Y_LAN_XE - 2.5, ch.SO_HANG * ch.BUOC_HANG_M + 2.5)
    ax.set_aspect("equal"); ax.set_xlabel("x dọc khu (m)"); ax.set_yticks([])
    ax.set_title(tieu_de + "  (số trong ô = số tầng đang có / tối đa; màu: khô xanh dương, lạnh xanh lá, mở nóc cam, bồn tím)", fontsize=9)
    fig.tight_layout()
    return fig


def ve_mat_cat(con, ma_bay, to_dam=None):
    """Mặt cắt một bay: cột = hàng, dòng = tầng; ghi mã container."""
    rows = con.execute("SELECT * FROM v_trang_thai_o WHERE ma_bay=?", (ma_bay,)).fetchall()
    H = rows[0]["tang_toi_da"]
    fig, ax = plt.subplots(figsize=(8, 0.9 * H + 1))
    for r in rows:
        mau = MAU_KHU[r["loai_khu"]] if r["ma_iso"] else "white"
        ax.add_patch(Rectangle((r["hang"] - 0.48, r["tang"] - 0.45), 0.96, 0.9, facecolor=mau, alpha=0.8,
                               edgecolor="red" if r["ma_iso"] and r["ma_iso"] == to_dam else "k",
                               lw=2.5 if r["ma_iso"] == to_dam and to_dam else 0.6))
        if r["ma_iso"]:
            ax.text(r["hang"], r["tang"], r["ma_iso"][:4] + "\n" + r["ma_iso"][4:], ha="center", va="center", fontsize=7, color="white")
    ax.set_xlim(0.4, ch.SO_HANG + 0.6); ax.set_ylim(0.4, H + 0.6)
    ax.set_xticks(range(1, ch.SO_HANG + 1)); ax.set_xticklabels([f"H{h}" for h in range(1, ch.SO_HANG + 1)])
    ax.set_yticks(range(1, H + 1)); ax.set_yticklabels([f"T{t}" for t in range(1, H + 1)])
    ax.set_title(f"Mặt cắt bay {ma_bay}", fontsize=10)
    fig.tight_layout()
    return fig
