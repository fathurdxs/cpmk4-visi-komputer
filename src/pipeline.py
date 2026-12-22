"""Pipeline lengkap Track M: matte -> penempatan -> harmonization -> compositing.

Dipakai bersama oleh demo.py (live demo) dan run_all.py (semua eksperimen).
"""
import time
from dataclasses import dataclass, asdict

import cv2
import numpy as np

from . import compositing as comp
from .acuan import posisi_dari_acuan, selaraskan
from .harmonize import harmonisasi_lab, harmonisasi_latar, statistik_latar_asal
from .io_utils import baca_gray, baca_rgb
from .matting import closed_form_matte, estimasi_foreground, rapikan_trimap, trimap_dari_mask

METODE = ["feather", "feather+harm", "feather+harm_latar",
          "alpha_cf", "alpha_cf+harm", "alpha_cf+harm_latar",
          "poisson", "poisson+harm", "poisson+harm_latar"]


@dataclass
class Param:
    max_side: int = 800        # sisi terpanjang citra kerja (closed-form berat untuk citra besar)
    band: int = 10             # lebar band unknown jika trimap dibuat dari mask
    epsilon: float = 1e-7      # regularisasi matting Laplacian
    radius: int = 1            # jari-jari jendela matting (1 -> 3x3)
    pos_x: float = 0.5         # posisi tengah-bawah objek di latar (pecahan lebar)
    pos_y: float = 0.95        # posisi tengah-bawah objek di latar (pecahan tinggi)
    tinggi: float = 0.5        # tinggi objek (pecahan tinggi latar)
    sigma: float = 3.0         # sigma Gaussian feathering (baseline)
    poisson_dilate: int = 5    # pelebaran mask Poisson (piksel)
    harm_kekuatan: float = 1.0 # 0..1 kekuatan harmonization Lab
    harm_acuan: str = "cincin" # 'cincin' atau 'global'

    def dict(self):
        return asdict(self)


def siapkan_trimap(img, trimap_path=None, mask_path=None, band=10):
    """Trimap buatan sendiri diutamakan; jika hanya ada mask, trimap dibuat dari mask."""
    hw = img.shape[:2]
    if trimap_path:
        return rapikan_trimap(baca_gray(trimap_path, hw))
    if mask_path:
        return trimap_dari_mask(baca_gray(mask_path, hw), band)
    raise ValueError("Butuh --trimap atau --mask.")


def ekstrak_matte(img, trimap, p: Param):
    """Closed-form matte + estimasi warna foreground. Mengembalikan dict + waktu."""
    alpha, t_alpha = closed_form_matte(img, trimap, p.epsilon, p.radius)
    t0 = time.perf_counter()
    F = estimasi_foreground(img, alpha)
    return {"alpha": alpha, "F": F, "t_matting": t_alpha, "t_foreground": time.perf_counter() - t0}


def komposit_semua(img, matte, bg, p: Param, metode=METODE):
    """Jalankan semua metode compositing. Mengembalikan (lapisan, {metode: citra}, {metode: detik})."""
    lap = comp.tempatkan(img, matte["F"], matte["alpha"], bg, p.pos_x, p.pos_y, p.tinggi)
    A = lap["alpha"]
    hasil, waktu = {}, {}

    def ukur(nama, fn):
        t0 = time.perf_counter()
        hasil[nama] = np.clip(fn(), 0, 1)
        waktu[nama] = time.perf_counter() - t0

    def harm(x):
        return harmonisasi_lab(x, A, bg, p.harm_kekuatan, p.harm_acuan)

    stat_asal = statistik_latar_asal(img, matte["alpha"]) if any(m.endswith("harm_latar") for m in metode) else None

    def harm_latar(x):
        return harmonisasi_latar(x, A, bg, stat_asal, p.harm_kekuatan)

    if "feather" in metode:
        ukur("feather", lambda: comp.feather_blend(lap["raw"], A, bg, p.sigma))
    if "feather+harm" in metode:
        ukur("feather+harm", lambda: comp.feather_blend(harm(lap["raw"]), A, bg, p.sigma))
    if "alpha_cf" in metode:
        ukur("alpha_cf", lambda: comp.alpha_composite(lap["F"], A, bg))
    if "alpha_cf+harm" in metode:
        ukur("alpha_cf+harm", lambda: comp.alpha_composite(harm(lap["F"]), A, bg))
    if "poisson" in metode:
        ukur("poisson", lambda: comp.poisson_blend(lap["raw"], A, bg, p.poisson_dilate, cv2.NORMAL_CLONE))
    if "poisson+harm" in metode:
        ukur("poisson+harm", lambda: comp.poisson_blend(harm(lap["raw"]), A, bg, p.poisson_dilate,
                                                        cv2.NORMAL_CLONE))
    if "feather+harm_latar" in metode:
        ukur("feather+harm_latar", lambda: comp.feather_blend(harm_latar(lap["raw"]), A, bg, p.sigma))
    if "alpha_cf+harm_latar" in metode:
        ukur("alpha_cf+harm_latar", lambda: comp.alpha_composite(harm_latar(lap["F"]), A, bg))
    if "poisson+harm_latar" in metode:
        ukur("poisson+harm_latar", lambda: comp.poisson_blend(harm_latar(lap["raw"]), A, bg, p.poisson_dilate,
                                                              cv2.NORMAL_CLONE))
    return lap, hasil, waktu


def baca_scene(fg, bg, p: Param, trimap=None, mask=None, ref=None, posisi_dari_ref=False):
    """Baca semua berkas satu scene pada ukuran kerja yang sama.

    Foto acuan diselaraskan ke latar (homography). Jika posisi_dari_ref=True,
    pos_x/pos_y/tinggi pada p diisi dari letak objek di foto acuan, supaya
    komposit dan acuan bisa dibandingkan piksel demi piksel.
    Mengembalikan (img, latar, trimap, acuan, info_acuan).
    """
    img = baca_rgb(fg, p.max_side)
    latar = baca_rgb(bg, p.max_side)
    tri = siapkan_trimap(img, trimap, mask, p.band)
    acuan, info = None, {}
    if ref:
        acuan = baca_rgb(ref)
        acuan = cv2.resize(acuan, (latar.shape[1], latar.shape[0]), interpolation=cv2.INTER_AREA)
        acuan, info = selaraskan(acuan, latar)
        if posisi_dari_ref:
            p.pos_x, p.pos_y, p.tinggi, info["box_acuan"] = posisi_dari_acuan(acuan, latar)
    return img, latar, tri, acuan, info
