"""Nạp trạng thái bãi ban đầu từ danh_muc_120_container.csv (hồ sơ nckh_v4).
Tệp này không có khối lượng và thời điểm rời bãi -> để trống (NULL), xem ASSUMPTIONS.md mục D."""
import csv
from pathlib import Path
from .iso6346 import hop_le
from .mo_hinh import ten_o

MA_LOAI = {"Khô": "D", "Lạnh": "R", "Mở nóc": "O", "Bồn": "T"}
MA_HUONG = {"Nhập": "N", "Xuất": "X"}
CSV_MAC_DINH = Path(__file__).resolve().parent.parent / "du_lieu" / "danh_muc_120_container.csv"


def nap_csv(con, duong_dan=CSV_MAC_DINH) -> int:
    """Đọc CSV, kiểm tra mã ISO 6346, ghi vào bảng container + ton_bai. Trả về số container đã nạp."""
    dem = 0
    with open(duong_dan, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            ma = r["ma_iso6346"].strip().upper()
            if not hop_le(ma):
                raise ValueError(f"Mã ISO 6346 sai: {ma}")
            # 'M-04+05-H1-T2' -> mã bay 'M-04+05'
            khu, bay, h, t = r["vi_tri"].split("-")
            ma_o = ten_o(f"{khu}-{bay}", int(h[1:]), int(t[1:]))
            con.execute("INSERT INTO container (ma_iso, loai, co_ft, huong, size_type) VALUES (?,?,?,?,?)",
                        (ma, MA_LOAI[r["loai"]], int(r["co_ft"]), MA_HUONG[r["huong"]], r["size_type"]))
            con.execute("INSERT INTO ton_bai (ma_iso, ma_o) VALUES (?,?)", (ma, ma_o))
            dem += 1
    con.execute("INSERT INTO nhat_ky (su_kien, noi_dung) VALUES ('NAP_CSV', ?)", (f"{dem} container",))
    con.commit()
    return dem
