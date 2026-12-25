"""Sinh dòng container đến ngẫu nhiên (ASSUMPTIONS D4) – có seed để lặp lại được.

GIẢ ĐỊNH [GĐ] chỉ dùng để chạy thử, KHÔNG phải số liệu cảng:
  - tỉ lệ (loại, cỡ) lấy theo danh mục 120 container của đề tài;
  - khối lượng phân bố đều 2 000 – 30 000 kg;
  - thời điểm rời bãi phân bố đều 1 – 72 giờ sau thời điểm hiện tại (mô phỏng)."""
import random
from .iso6346 import chu_so_kiem_tra
from .quy_tac import ContainerDen

# (loại, cỡ): số container trong danh mục 120 cont (nckh_v4)
TI_LE = {("D", 20): 44, ("D", 40): 63, ("R", 40): 7, ("O", 20): 2, ("O", 40): 1, ("T", 20): 3}


def ma_iso(serial: int, chu_so_huu="SIM") -> str:
    ma10 = f"{chu_so_huu}U{serial:06d}"
    return ma10 + str(chu_so_kiem_tra(ma10))


def sinh_container(n, seed=0, t_hien_tai_h=0.0, serial_dau=1):
    rng = random.Random(seed)
    nhom, trong_so = list(TI_LE), list(TI_LE.values())
    ds = []
    for i in range(n):
        loai, co = rng.choices(nhom, trong_so)[0]
        ds.append(ContainerDen(ma_iso(serial_dau + i), loai, co, rng.choice("NX"),
                               round(rng.uniform(2000, 30000), -1), round(t_hien_tai_h + rng.uniform(1, 72), 2)))
    return ds
