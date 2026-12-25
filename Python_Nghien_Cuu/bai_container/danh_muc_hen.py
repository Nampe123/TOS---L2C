"""Danh mục HẸN XE NHẬP BÃI: 360 container có mã ISO 6346 hợp lệ và thông tin đi kèm.

Khi xe tới cổng, TOS tra mã container trong danh mục này và hiện ra: loại, cỡ, mã kích thước-kiểu,
khối lượng toàn bộ, biển số xe, thời gian dự kiến rời bãi, giờ hẹn tới cổng, ghi chú (nhiệt độ cài
đặt cho container lạnh, hàng nguy hiểm cho container bồn).

ĐÂY LÀ DỮ LIỆU GIẢ ĐỊNH [GĐ] sinh bằng máy có seed, KHÔNG phải container hay xe thật:
  - Cơ cấu loại–cỡ: đúng gấp 3 lần danh mục 120 container của đề tài
    (khô 20: 132, khô 40: 189, lạnh 40: 21, mở nóc 20: 6, mở nóc 40: 3, bồn 20: 9).
  - Mã chủ sở hữu VMU (giống 120 container đang có), số sê-ri từ 100001 để không trùng 120 mã cũ
    (VMUU0000xxx) và mã dòng xe ngẫu nhiên (SIMU...). Chữ số kiểm tra tính theo ISO 6346.
  - Mã kích thước-kiểu (ISO 6346): lấy theo các mã đã dùng trong danh mục 120 container.
  - Khối lượng toàn bộ (kg): phân bố đều từ 2 000 kg (giả định I8) tới 30 000 kg, không nhỏ hơn
    khối lượng vỏ giả định của từng loại (bảng VO_KG); không vượt 30 480 kg (khối lượng toàn bộ tối đa
    của container 1C/1A theo ISO 668).
  - Rời bãi sau: phân bố đều 1–72 giờ kể từ lúc vào bãi (giả định I8).
  - Giờ hẹn tới cổng: dòng Poisson 5 xe/giờ tính từ đầu mô phỏng (giả định K1).
  - Biển số: dạng biển xe tải Hải Phòng "15C-123.45" / "15H-123.45", không trùng nhau.
Muốn đổi giả định: sửa hằng số dưới đây rồi chạy  python -m bai_container.danh_muc_hen  để ghi lại CSV."""
import csv
import random
from pathlib import Path

from .iso6346 import chu_so_kiem_tra, hop_le
from .quy_tac import ContainerDen
from .cau_hinh import LOAI

MA_LOAI = {v: k for k, v in LOAI.items()}   # "Khô" -> "D"

SEED = 20261221
SO_LUONG = 360
CSV_DANH_MUC = Path(__file__).resolve().parent.parent / "du_lieu" / "danh_muc_360_xe_nhap.csv"

# (loại, cỡ): số container = 3 × danh mục 120 container (nckh_v4)
CO_CAU = {("D", 20): 132, ("D", 40): 189, ("R", 40): 21, ("O", 20): 6, ("O", 40): 3, ("T", 20): 9}
SIZE_TYPE = {("D", 20): "22G1", ("D", 40): "42G1", ("R", 40): "42R1", ("O", 20): "22U1", ("O", 40): "42U1",
             ("T", 20): "22T1"}
VO_KG = {("D", 20): 2200, ("D", 40): 3800, ("R", 40): 4600, ("O", 20): 2300, ("O", 40): 3900,
         ("T", 20): 3600}            # khối lượng vỏ giả định [GĐ]
KL_MIN_KG, KL_MAX_KG, KL_TOI_DA_ISO_KG = 2000, 30000, 30480
ROI_BAI_H = (1.0, 72.0)
XE_MOI_GIO = 5.0
NHIET_DO_LANH_C = [-25, -18, -18, 2, 5]   # nhiệt độ cài đặt container lạnh [GĐ]
HANG_BON = ["Không nguy hiểm (thực phẩm lỏng)", "Hàng nguy hiểm lớp 3 – chất lỏng dễ cháy",
            "Hàng nguy hiểm lớp 8 – chất ăn mòn"]   # [GĐ]

COT = ["stt", "ma_iso6346", "loai", "co_ft", "size_type", "khoi_luong_kg", "bien_so",
       "roi_bai_sau_gio", "gio_hen_toi_cong_h", "ghi_chu"]


def ma_iso(serial: int, chu_so_huu="VMU") -> str:
    ma10 = f"{chu_so_huu}U{serial:06d}"
    return ma10 + str(chu_so_kiem_tra(ma10))


def sinh_danh_muc(seed=SEED):
    """Trả về list[dict] 360 dòng, cùng seed thì cùng kết quả."""
    rng = random.Random(seed)
    nhom = [k for k, n in CO_CAU.items() for _ in range(n)]
    rng.shuffle(nhom)
    bien_da_dung, ds, t_hen = set(), [], 0.0
    for i, (loai, co) in enumerate(nhom, start=1):
        kl = round(rng.uniform(max(KL_MIN_KG, VO_KG[(loai, co)]), KL_MAX_KG), -1)
        while True:
            bien = f"15{rng.choice('CH')}-{rng.randint(100, 999)}.{rng.randint(0, 99):02d}"
            if bien not in bien_da_dung:
                bien_da_dung.add(bien)
                break
        t_hen += rng.expovariate(XE_MOI_GIO)
        ghi_chu = ""
        if loai == "R":
            ghi_chu = f"Cắm điện, cài đặt {rng.choice(NHIET_DO_LANH_C)} °C"
        elif loai == "T":
            ghi_chu = rng.choice(HANG_BON)
        elif loai == "O":
            ghi_chu = "Hàng không quá khổ chiều cao"
        ds.append({"stt": i, "ma_iso6346": ma_iso(100000 + i), "loai": loai, "co_ft": co,
                   "size_type": SIZE_TYPE[(loai, co)], "khoi_luong_kg": kl, "bien_so": bien,
                   "roi_bai_sau_gio": round(rng.uniform(*ROI_BAI_H), 1),
                   "gio_hen_toi_cong_h": round(t_hen, 3), "ghi_chu": ghi_chu})
    return ds


def ghi_csv(ds, duong_dan=CSV_DANH_MUC):
    with open(duong_dan, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel đọc đúng tiếng Việt
        w = csv.DictWriter(f, fieldnames=COT)
        w.writeheader()
        w.writerows({**r, "loai": LOAI[r["loai"]]} for r in ds)   # ghi tên tiếng Việt cho dễ đọc


def doc_danh_muc(duong_dan=CSV_DANH_MUC):
    """Đọc CSV -> dict {mã ISO: bản ghi}. Không có tệp thì sinh lại theo seed."""
    if not Path(duong_dan).exists():
        return {r["ma_iso6346"]: r for r in sinh_danh_muc()}
    kq = {}
    with open(duong_dan, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r["co_ft"] = int(r["co_ft"]); r["stt"] = int(r["stt"])
            r["loai"] = MA_LOAI.get(r["loai"], r["loai"])
            for k in ("khoi_luong_kg", "roi_bai_sau_gio", "gio_hen_toi_cong_h"):
                r[k] = float(r[k])
            kq[r["ma_iso6346"].strip().upper()] = r
    return kq


def tra_cuu(danh_muc, ma):
    """Tra một mã (bỏ dấu cách, không phân biệt hoa thường). Không có thì trả None."""
    return danh_muc.get(str(ma).upper().replace(" ", ""))


def container_den(ban_ghi, t_vao_h):
    """Đổi bản ghi danh mục thành ContainerDen; thời điểm rời bãi = lúc vào bãi + roi_bai_sau_gio."""
    return ContainerDen(ban_ghi["ma_iso6346"], ban_ghi["loai"], int(ban_ghi["co_ft"]), "N",
                        float(ban_ghi["khoi_luong_kg"]), t_vao_h + float(ban_ghi["roi_bai_sau_gio"]),
                        ban_ghi["size_type"])


def kiem_tra(ds):
    """Danh sách lỗi của danh mục (rỗng = đạt)."""
    loi = []
    ma = [r["ma_iso6346"] for r in ds]
    bien = [r["bien_so"] for r in ds]
    if len(ds) != SO_LUONG:
        loi.append(f"số dòng {len(ds)} ≠ {SO_LUONG}")
    if len(set(ma)) != len(ma):
        loi.append("trùng mã container")
    if len(set(bien)) != len(bien):
        loi.append("trùng biển số")
    loi += [f"mã sai chữ số kiểm tra: {m}" for m in ma if not hop_le(m)]
    for r in ds:
        k = (r["loai"], int(r["co_ft"]))
        if k not in CO_CAU:
            loi.append(f"{r['ma_iso6346']}: loại/cỡ không có khu chứa {k}")
        elif not VO_KG[k] <= float(r["khoi_luong_kg"]) <= KL_TOI_DA_ISO_KG:
            loi.append(f"{r['ma_iso6346']}: khối lượng ngoài giới hạn")
        if not ROI_BAI_H[0] <= float(r["roi_bai_sau_gio"]) <= ROI_BAI_H[1]:
            loi.append(f"{r['ma_iso6346']}: thời gian rời bãi ngoài 1–72 h")
    dem = {}
    for r in ds:
        dem[(r["loai"], int(r["co_ft"]))] = dem.get((r["loai"], int(r["co_ft"])), 0) + 1
    if dem != CO_CAU:
        loi.append(f"cơ cấu loại–cỡ sai: {dem}")
    return loi


if __name__ == "__main__":
    ds = sinh_danh_muc()
    assert not kiem_tra(ds), kiem_tra(ds)
    ghi_csv(ds)
    print(f"Đã ghi {len(ds)} dòng vào {CSV_DANH_MUC}")
