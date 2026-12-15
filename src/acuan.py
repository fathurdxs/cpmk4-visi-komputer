"""Penyiapan foto acuan (objek yang benar-benar dipotret di lokasi latar).

Foto latar kosong dan foto acuan diambil dengan HP genggam, jadi posisi kamera
bisa bergeser beberapa piksel. Tanpa penyelarasan, PSNR/SSIM menghukum geseran
kamera, bukan kualitas compositing. Karena itu acuan di-warp ke latar dengan
homography (ORB + RANSAC). RANSAC membuang titik pada objek baru karena titik
itu tidak cocok dengan latar kosong.
"""
import cv2
import numpy as np

from .io_utils import ke_u8


def selaraskan(acuan, latar, n_fitur=5000):
    """Warp acuan agar sejajar dengan latar. Mengembalikan (acuan_sejajar, info)."""
    ga = cv2.cvtColor(ke_u8(acuan), cv2.COLOR_RGB2GRAY)
    gl = cv2.cvtColor(ke_u8(latar), cv2.COLOR_RGB2GRAY)
    orb = cv2.ORB_create(n_fitur)
    ka, da = orb.detectAndCompute(ga, None)
    kl, dl = orb.detectAndCompute(gl, None)
    if da is None or dl is None:
        return acuan, {"inlier": 0, "geser_px": float("nan")}
    cocok = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, dl)
    if len(cocok) < 20:
        return acuan, {"inlier": len(cocok), "geser_px": float("nan")}
    pa = np.float32([ka[m.queryIdx].pt for m in cocok])
    pl = np.float32([kl[m.trainIdx].pt for m in cocok])
    H, inl = cv2.findHomography(pa, pl, cv2.RANSAC, 3.0)
    if H is None:
        return acuan, {"inlier": 0, "geser_px": float("nan")}
    h, w = latar.shape[:2]
    if inl.sum() < 15:  # terlalu sedikit titik cocok -> homography tidak dipercaya
        return acuan, {"inlier": int(inl.sum()), "geser_px": float("nan")}
    out = cv2.warpPerspective(acuan, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # rata-rata perpindahan sudut citra = ukuran seberapa jauh kamera bergeser
    sudut = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
    geser = np.linalg.norm(cv2.perspectiveTransform(sudut, H) - sudut, axis=2).mean()
    if geser > 0.05 * np.hypot(w, h):  # geser > 5% diagonal: kemungkinan salah cocok, jangan di-warp
        return acuan, {"inlier": int(inl.sum()), "geser_px": float(geser), "catatan": "tidak diselaraskan"}
    return out.astype(np.float32), {"inlier": int(inl.sum()), "geser_px": float(geser)}


def posisi_dari_acuan(acuan, latar, ambang=0.12):
    """Cari objek di acuan = daerah yang berbeda jauh dari latar kosong.

    Mengembalikan (pos_x, pos_y, tinggi, box) dalam format Param: titik
    tengah-bawah dan tinggi objek sebagai pecahan ukuran latar.
    """
    d = np.abs(acuan - latar).max(axis=2)
    d = cv2.GaussianBlur(d, (0, 0), 2)
    m = (d > ambang).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    if n < 2:
        raise ValueError("Objek tidak terdeteksi di foto acuan.")
    i = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    x, y, w, h = stats[i, :4]
    H, W = latar.shape[:2]
    return float((x + w / 2) / W), float((y + h) / H), float(h / H), (int(x), int(y), int(x + w), int(y + h))
