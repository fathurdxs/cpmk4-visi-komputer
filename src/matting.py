"""Ekstraksi alpha matte: trimap + closed-form matting (Levin dkk., 2008).

Persamaan compositing:  I = alpha * F + (1 - alpha) * B
Closed-form matting mengasumsikan F dan B *lokal* (jendela 3x3) berada pada
sebuah garis warna (color line model). Dari asumsi itu alpha di setiap jendela
adalah fungsi affine dari warna:  alpha_i ~ a^T I_i + b. Dengan mengeliminasi
a dan b diperoleh energi kuadratik  J(alpha) = alpha^T L alpha  (L = matting
Laplacian), yang diminimalkan dengan batasan alpha = 1 di FG dan 0 di BG trimap.
Solusinya adalah satu sistem linear sparse -> diselesaikan dengan conjugate
gradient (pymatting).
"""
import time

import cv2
import numpy as np
from pymatting import estimate_alpha_cf, estimate_foreground_ml

# Nilai trimap: 0 = background pasti, 0.5 = unknown, 1 = foreground pasti
BG, UNKNOWN, FG = 0.0, 0.5, 1.0


def rapikan_trimap(trimap):
    """Paksa trimap buatan tangan (yang mungkin berisi abu-abu acak akibat
    antialias kuas) menjadi tepat tiga nilai."""
    t = np.full_like(trimap, UNKNOWN)
    t[trimap <= 0.1] = BG
    t[trimap >= 0.9] = FG
    return t


def trimap_dari_mask(mask, band):
    """Buat trimap dari mask biner kasar.

    Area unknown = dilasi(mask) - erosi(mask), dengan lebar total ~2*band piksel.
    band adalah parameter yang memengaruhi kualitas matte: terlalu sempit ->
    rambut di luar band dianggap BG pasti; terlalu lebar -> soal makin sulit.
    """
    m = (mask > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1, 2 * band + 1))
    fg_pasti = cv2.erode(m, k)
    mungkin = cv2.dilate(m, k)
    t = np.full(mask.shape, BG, np.float32)
    t[mungkin == 1] = UNKNOWN
    t[fg_pasti == 1] = FG
    return t


def closed_form_matte(img, trimap, epsilon=1e-7, radius=1):
    """Hitung alpha dengan closed-form matting.

    epsilon: regularisasi pada matting Laplacian (semakin besar -> alpha lebih
             halus/blur, color line model makin dilonggarkan).
    radius : jari-jari jendela lokal (1 -> jendela 3x3).
    Mengembalikan (alpha, waktu_detik).
    """
    t0 = time.perf_counter()
    img64 = img.astype(np.float64)
    tri64 = rapikan_trimap(trimap).astype(np.float64)
    alpha = estimate_alpha_cf(
        img64, tri64, laplacian_kwargs={"epsilon": epsilon, "radius": radius}
    )
    alpha = np.clip(alpha, 0, 1).astype(np.float32)
    return alpha, time.perf_counter() - t0


def estimasi_foreground(img, alpha):
    """Estimasi warna F murni (tanpa campuran warna latar lama).

    Tanpa langkah ini, piksel tepi (alpha 0..1) masih membawa warna latar lama
    -> muncul 'color bleeding'/halo saat dipindah ke latar baru.
    """
    f = estimate_foreground_ml(img.astype(np.float64), alpha.astype(np.float64))
    return np.clip(f, 0, 1).astype(np.float32)
