"""Chạy thử GĐ1:  python -m bai_container.demo_gd1  [--trong]
In thống kê bãi và mặt cắt một bay (nhìn dọc trục bay: cột = hàng, dòng = tầng)."""
import sys
from .mo_hinh import ket_noi, tao_bai, thong_ke, kiem_tra_toan_ven
from .nap_du_lieu import nap_csv


def ve_mat_cat(con, ma_bay):
    rows = con.execute("SELECT hang, tang, ma_iso, tang_toi_da FROM v_trang_thai_o WHERE ma_bay=?", (ma_bay,)).fetchall()
    H = rows[0]["tang_toi_da"]
    o = {(r["hang"], r["tang"]): r["ma_iso"] for r in rows}
    print(f"\nMặt cắt bay {ma_bay}  (X = có container, . = trống)")
    for t in range(H, 0, -1):
        print(f"  T{t} | " + " ".join("X" if o[(h, t)] else "." for h in range(1, 7)))
    print("       " + " ".join(str(h) for h in range(1, 7)) + "  <- hàng")


def main():
    con = ket_noi()               # CSDL trong bộ nhớ; truyền tên tệp .db để lưu lại
    tao_bai(con)
    if "--trong" not in sys.argv:
        nap_csv(con)
    print("Thống kê:", thong_ke(con))
    loi = kiem_tra_toan_ven(con)
    print("Kiểm tra toàn vẹn:", "không có lỗi" if not loi else loi)
    ve_mat_cat(con, "M-02")
    ve_mat_cat(con, "M-12+13")


if __name__ == "__main__":
    main()
