"""Baca/tulis citra. Mendukung HEIC (iPhone) dan menghormati orientasi EXIF.

Semua citra di dalam pipeline disimpan sebagai float32 RGB dengan rentang [0, 1].
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

try:  # HEIC hanya bisa dibaca jika pillow-heif terpasang
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:  # pragma: no cover
    pass

EKSTENSI_CITRA = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".bmp", ".tif", ".tiff"}


def baca_rgb(path, max_side=None):
    """Baca citra apa pun -> float32 RGB [0,1].

    exif_transpose memutar piksel sesuai tag Orientation, supaya foto HP
    tidak tampil miring. max_side (opsional) mengecilkan sisi terpanjang.
    """
    img = Image.open(path)
    img = ImageOps.exif_transpose(img).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    if max_side:
        arr = ubah_ukuran_maks(arr, max_side)
    return arr


def baca_gray(path, size_hw=None):
    """Baca trimap/mask/alpha sebagai float32 [0,1].

    size_hw: jika diberikan, citra di-resize dengan INTER_NEAREST supaya
    nilai 0 / 0.5 / 1 pada trimap tidak tercampur oleh interpolasi.
    """
    img = Image.open(path)
    img = ImageOps.exif_transpose(img).convert("L")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    if 0 < arr.max() <= 1.5 / 255:  # mask disimpan sebagai 0/1, bukan 0/255
        arr = arr / arr.max()
    if size_hw is not None and arr.shape[:2] != tuple(size_hw):
        arr = cv2.resize(arr, (size_hw[1], size_hw[0]), interpolation=cv2.INTER_NEAREST)
    return arr


def ubah_ukuran_maks(arr, max_side):
    h, w = arr.shape[:2]
    s = max_side / max(h, w)
    if s >= 1:
        return arr
    return cv2.resize(arr, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)


def simpan(path, arr):
    """Simpan float [0,1] (RGB atau gray) sebagai PNG/JPG 8-bit."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    u8 = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(u8).save(path)


def ke_u8(arr):
    return (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)


def dari_u8(arr):
    return arr.astype(np.float32) / 255.0
