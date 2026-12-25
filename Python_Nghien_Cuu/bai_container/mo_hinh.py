"""GĐ1 – Mô hình dữ liệu bãi trên SQLite.

Cấp bậc: KHU -> BAY -> HÀNG -> TẦNG. Một "vị trí" (o_xep) = (bay, hàng, tầng).
Trạng thái ô KHÔNG lưu thành cột mà được TÍNH từ bảng ton_bai (view v_trang_thai_o),
để không bao giờ bị lệch giữa "ô ghi là trống" và "thực tế có container".
"""
from __future__ import annotations
import sqlite3
from . import cau_hinh as ch

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS bay (                 -- một bay 20 ft hoặc 40 ft
  ma_bay      TEXT PRIMARY KEY,                  -- 'M-02' hoặc 'M-04+05'
  ma_khu      TEXT NOT NULL,
  o_dau       INTEGER NOT NULL,                  -- số ô 20 ft đầu tiên (1..19)
  co_ft       INTEGER NOT NULL CHECK (co_ft IN (20, 40)),
  loai        TEXT NOT NULL CHECK (loai IN ('D','R','O','T')),
  tang_toi_da INTEGER NOT NULL CHECK (tang_toi_da >= 1),
  so_hang     INTEGER NOT NULL,
  x_m         REAL NOT NULL                      -- toạ độ tâm bay dọc khu, m
);

CREATE TABLE IF NOT EXISTS o_xep (               -- vị trí xếp = bay + hàng + tầng
  ma_o        TEXT PRIMARY KEY,                  -- 'M-04+05-H1-T2'
  ma_bay      TEXT NOT NULL REFERENCES bay(ma_bay),
  hang        INTEGER NOT NULL,
  tang        INTEGER NOT NULL,
  co_o_cam    INTEGER NOT NULL DEFAULT 0,        -- 1 = có ổ cắm điện (khu lạnh)
  UNIQUE (ma_bay, hang, tang)
);

CREATE TABLE IF NOT EXISTS container (
  ma_iso      TEXT PRIMARY KEY CHECK (length(ma_iso) = 11),
  loai        TEXT NOT NULL CHECK (loai IN ('D','R','O','T')),
  co_ft       INTEGER NOT NULL CHECK (co_ft IN (20, 40)),
  huong       TEXT NOT NULL CHECK (huong IN ('N','X')),   -- N = nhập, X = xuất
  khoi_luong_kg REAL,                            -- có thể trống (dữ liệu 120 cont chưa có)
  tg_roi_bai_h REAL,                             -- thời điểm rời bãi dự kiến, giờ mô phỏng kể từ t = 0; có thể trống
  size_type   TEXT
);

CREATE TABLE IF NOT EXISTS ton_bai (             -- container ĐANG nằm ở đâu (mỗi cont <= 1 ô, mỗi ô <= 1 cont)
  ma_iso      TEXT PRIMARY KEY REFERENCES container(ma_iso),
  ma_o        TEXT NOT NULL UNIQUE REFERENCES o_xep(ma_o),
  tg_vao      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS nhat_ky (             -- nhật ký sự kiện (chỉ ghi thêm)
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  thoi_diem   TEXT NOT NULL DEFAULT (datetime('now')),
  su_kien     TEXT NOT NULL,
  noi_dung    TEXT
);

-- Trạng thái từng ô: TRONG / CO_CONT; bi_chong = 1 nếu tầng ngay trên đang có container
CREATE VIEW IF NOT EXISTS v_trang_thai_o AS
SELECT o.ma_o, o.ma_bay, o.hang, o.tang, o.co_o_cam, b.loai AS loai_khu, b.co_ft, b.tang_toi_da,
       t.ma_iso,
       CASE WHEN t.ma_iso IS NULL THEN 'TRONG' ELSE 'CO_CONT' END AS trang_thai,
       EXISTS (SELECT 1 FROM o_xep o2 JOIN ton_bai t2 ON t2.ma_o = o2.ma_o
               WHERE o2.ma_bay = o.ma_bay AND o2.hang = o.hang AND o2.tang = o.tang + 1) AS bi_chong
FROM o_xep o JOIN bay b ON b.ma_bay = o.ma_bay
LEFT JOIN ton_bai t ON t.ma_o = o.ma_o;

-- Chiều cao từng chồng (bay, hàng)
CREATE VIEW IF NOT EXISTS v_chong AS
SELECT o.ma_bay, o.hang, b.loai AS loai_khu, b.tang_toi_da,
       COUNT(t.ma_iso) AS so_cont, COALESCE(MAX(CASE WHEN t.ma_iso IS NOT NULL THEN o.tang END), 0) AS tang_cao_nhat
FROM o_xep o JOIN bay b ON b.ma_bay = o.ma_bay
LEFT JOIN ton_bai t ON t.ma_o = o.ma_o
GROUP BY o.ma_bay, o.hang;
"""


def ten_bay(o_dau: int, co_ft: int) -> str:
    """'M-02' cho bay 20 ft, 'M-04+05' cho bay 40 ft (giống nhãn trong danh mục 120 container)."""
    if co_ft == 20:
        return f"{ch.MA_KHU}-{o_dau:02d}"
    return f"{ch.MA_KHU}-{o_dau:02d}+{o_dau + 1:02d}"


def ten_o(ma_bay: str, hang: int, tang: int) -> str:
    return f"{ma_bay}-H{hang}-T{tang}"


def ket_noi(duong_dan: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(duong_dan)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def tao_bai(con: sqlite3.Connection) -> None:
    """Tạo bảng + sinh toàn bộ bay và vị trí xếp theo cau_hinh.PHAN_KHU."""
    con.executescript(SCHEMA)
    if con.execute("SELECT COUNT(*) FROM bay").fetchone()[0]:
        return                                   # đã tạo rồi -> không tạo lại
    for loai, co, o_dau, so_bay in ch.PHAN_KHU:
        buoc = 2 if co == 40 else 1
        for k in range(so_bay):
            u = o_dau + k * buoc                 # ô 20 ft đầu tiên của bay
            x = (u - 1 + buoc / 2) * ch.BUOC_O_20_M
            mb = ten_bay(u, co)
            H = ch.TANG_TOI_DA[loai]
            con.execute("INSERT INTO bay VALUES (?,?,?,?,?,?,?,?)",
                        (mb, ch.MA_KHU, u, co, loai, H, ch.SO_HANG, round(x, 3)))
            for hang in range(1, ch.SO_HANG + 1):
                for tang in range(1, H + 1):
                    con.execute("INSERT INTO o_xep VALUES (?,?,?,?,?)",
                                (ten_o(mb, hang, tang), mb, hang, tang, 1 if loai == "R" else 0))
    con.commit()


def kiem_tra_toan_ven(con: sqlite3.Connection) -> list[str]:
    """Kiểm tra dữ liệu tồn bãi có vi phạm ràng buộc vật lý/quy tắc không. Trả về danh sách lỗi (rỗng = tốt)."""
    loi = []
    # 1) Container "treo": có ở tầng t > 1 nhưng tầng t-1 cùng chồng trống
    for r in con.execute("""SELECT s.ma_o, s.ma_iso FROM v_trang_thai_o s
                            WHERE s.trang_thai='CO_CONT' AND s.tang > 1 AND NOT EXISTS (
                              SELECT 1 FROM v_trang_thai_o d WHERE d.ma_bay=s.ma_bay AND d.hang=s.hang
                              AND d.tang=s.tang-1 AND d.trang_thai='CO_CONT')"""):
        loi.append(f"{r['ma_iso']} ở {r['ma_o']} bị treo (tầng dưới trống)")
    # 2) Sai loại / sai cỡ so với khu
    for r in con.execute("""SELECT t.ma_iso, t.ma_o, c.loai, c.co_ft, b.loai AS lk, b.co_ft AS ck
                            FROM ton_bai t JOIN container c USING (ma_iso)
                            JOIN o_xep o ON o.ma_o=t.ma_o JOIN bay b ON b.ma_bay=o.ma_bay
                            WHERE c.loai<>b.loai OR c.co_ft<>b.co_ft"""):
        loi.append(f"{r['ma_iso']} ({r['loai']}/{r['co_ft']}ft) nằm sai khu {r['lk']}/{r['ck']}ft tại {r['ma_o']}")
    # 3) Vượt sức chứa hiệu dụng của bay n_max = S·H − (H − 1) (để luôn còn chỗ đảo chuyển trong bay)
    for r in con.execute("""SELECT ma_bay, SUM(so_cont) AS n, tang_toi_da AS H FROM v_chong GROUP BY ma_bay"""):
        if r["n"] > n_max(ch.SO_HANG, r["H"]):
            loi.append(f"Bay {r['ma_bay']} có {r['n']} cont > n_max = {n_max(ch.SO_HANG, r['H'])}")
    return loi


def n_max(S: int, H: int) -> int:
    """Số container tối đa trong một bay S hàng, H tầng để luôn đảo chuyển được trong bay
    (Zhu et al., 2012 – đã dùng trong đề tài nckh_v4): n_max = S·H − (H − 1)."""
    return S * H - (H - 1)


def thong_ke(con: sqlite3.Connection) -> dict:
    """Số liệu tổng quan của bãi."""
    q = lambda s: con.execute(s).fetchone()[0]
    return {
        "so_bay": q("SELECT COUNT(*) FROM bay"),
        "so_vi_tri": q("SELECT COUNT(*) FROM o_xep"),
        "so_o_cam_lanh": q("SELECT SUM(co_o_cam) FROM o_xep"),
        "so_container": q("SELECT COUNT(*) FROM ton_bai"),
        "suc_chua_hieu_dung": sum(n_max(r[0], r[1]) for r in con.execute("SELECT so_hang, tang_toi_da FROM bay")),
        "teu": q("SELECT COALESCE(SUM(c.co_ft/20),0) FROM ton_bai JOIN container c USING (ma_iso)"),
    }
