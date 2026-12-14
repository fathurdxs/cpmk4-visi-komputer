"""Penempatan objek ke latar baru + tiga metode compositing:

1. feather_blend  : baseline alpha blending dengan mask biner yang di-blur (feathering)
2. alpha_composite: persamaan compositing  C = alpha*F + (1-alpha)*B  dengan matte closed-form
3. poisson_blend  : Poisson blending cv2.seamlessClone(..., cv2.NORMAL_CLONE)  [D2 mod 3 = 1]
"""
import cv2
import numpy as np

from .io_utils import dari_u8, ke_u8


def tempatkan(img, fg_est, alpha, bg, pos_x, pos_y, tinggi, margin=0.15):
    """Potong objek dari foto FG, skalakan, lalu letakkan di kanvas seukuran BG.

    pos_x, pos_y : posisi titik *tengah-bawah* objek, sebagai pecahan lebar/tinggi BG (0..1)
    tinggi       : tinggi objek sebagai pecahan tinggi BG
    margin       : potongan diberi tepi tambahan (pecahan ukuran objek) supaya
                   feathering masih punya piksel asli di sekitar objek.

    Mengembalikan dict berisi lapisan seukuran BG:
      raw   : piksel asli foto FG (di luar potongan diisi BG)
      F     : warna foreground hasil estimasi (dipakai alpha_composite)
      alpha : alpha matte (0 di luar objek)
      box   : (x0, y0, x1, y1) daerah objek di kanvas
    """
    H, W = bg.shape[:2]
    ys, xs = np.where(alpha > 0.01)
    if len(ys) == 0:
        raise ValueError("Alpha kosong: periksa trimap/mask.")
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    my, mx = int((y1 - y0) * margin), int((x1 - x0) * margin)
    y0c, y1c = max(0, y0 - my), min(img.shape[0], y1 + my)
    x0c, x1c = max(0, x0 - mx), min(img.shape[1], x1 + mx)

    s = tinggi * H / (y1 - y0)  # faktor skala berdasarkan tinggi objek (bukan potongan)
    nw, nh = max(1, round((x1c - x0c) * s)), max(1, round((y1c - y0c) * s))

    def skala(a, interp):
        return cv2.resize(a[y0c:y1c, x0c:x1c], (nw, nh), interpolation=interp)

    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR
    raw_c, f_c, a_c = skala(img, interp), skala(fg_est, interp), skala(alpha, interp)

    # titik tengah-bawah objek (bukan potongan) di kanvas -> sudut kiri-atas potongan
    cx, by = pos_x * W, pos_y * H
    obj_cx_in_crop = ((x0 + x1) / 2 - x0c) * s
    obj_by_in_crop = (y1 - y0c) * s
    tx, ty = round(cx - obj_cx_in_crop), round(by - obj_by_in_crop)

    raw = bg.copy()
    F = bg.copy()
    A = np.zeros((H, W), np.float32)
    # potong bagian yang keluar kanvas
    sx0, sy0 = max(0, -tx), max(0, -ty)
    dx0, dy0 = max(0, tx), max(0, ty)
    dx1, dy1 = min(W, tx + nw), min(H, ty + nh)
    if dx1 <= dx0 or dy1 <= dy0:
        raise ValueError("Objek berada di luar kanvas: periksa pos_x/pos_y/tinggi.")
    sx1, sy1 = sx0 + (dx1 - dx0), sy0 + (dy1 - dy0)
    raw[dy0:dy1, dx0:dx1] = raw_c[sy0:sy1, sx0:sx1]
    F[dy0:dy1, dx0:dx1] = f_c[sy0:sy1, sx0:sx1]
    A[dy0:dy1, dx0:dx1] = a_c[sy0:sy1, sx0:sx1]

    ys, xs = np.where(A > 0.01)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return {"raw": raw, "F": F, "alpha": A, "box": box}


def alpha_composite(F, alpha, B):
    """Persamaan compositing (Porter-Duff 'over'):  C = alpha*F + (1-alpha)*B."""
    a = alpha[..., None]
    return a * F + (1 - a) * B


def mask_feather(alpha, sigma):
    """Mask biner (alpha > 0.5) yang tepinya di-blur Gaussian dengan simpangan baku sigma."""
    m = (alpha > 0.5).astype(np.float32)
    if sigma <= 0:
        return m
    return cv2.GaussianBlur(m, (0, 0), sigmaX=sigma)


def feather_blend(raw, alpha, B, sigma=3.0):
    """Baseline: alpha blending dengan mask feathering.

    Tidak memakai matte halus, hanya mask biner yang diperhalus. Akibatnya
    rambut/bulu tipis hilang atau membawa warna latar lama (ghosting/halo).
    """
    return alpha_composite(raw, mask_feather(alpha, sigma), B)


def poisson_blend(raw, alpha, B, dilate=5, mode=cv2.NORMAL_CLONE):
    """Poisson blending (Perez dkk., 2003) memakai cv2.seamlessClone.

    Di dalam mask Omega dicari f yang gradiennya paling mirip gradien sumber g
    (min ||grad f - grad g||^2), dengan syarat batas f = B pada tepi Omega.
    Hasilnya persamaan Poisson  Laplace(f) = div(grad g).
    NORMAL_CLONE memakai gradien sumber apa adanya -> warna objek ikut bergeser
    mengikuti latar di tepi mask (bisa jadi 'harmonisasi' otomatis, tetapi juga
    bisa memudarkan/menggelapkan objek bila latar sangat berbeda).
    """
    m = (alpha > 0.5).astype(np.uint8) * 255
    if dilate > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * dilate + 1, 2 * dilate + 1))
        m = cv2.dilate(m, k)
    # seamlessClone gagal jika mask menyentuh tepi citra -> kosongkan 2 piksel tepi
    m[:2, :], m[-2:, :], m[:, :2], m[:, -2:] = 0, 0, 0, 0
    x, y, w, h = cv2.boundingRect(m)
    # OpenCV menaruh ROI mask dengan sudut kiri-atas = center - (w//2, h//2)
    center = (x + w // 2, y + h // 2)
    out = cv2.seamlessClone(ke_u8(raw), ke_u8(B), m, center, mode)
    return dari_u8(out)
