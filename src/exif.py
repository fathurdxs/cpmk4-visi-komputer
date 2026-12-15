"""Bukti data personal: tabel EXIF dan kolase seluruh foto di data/raw/."""
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from .io_utils import EKSTENSI_CITRA, baca_rgb, ubah_ukuran_maks
from .viz import grid

TAG = {271: "Make", 272: "Model", 306: "DateTime", 36867: "DateTimeOriginal", 37386: "FocalLength",
       33434: "ExposureTime", 34855: "ISO"}


def daftar_foto(folder):
    """Semua foto di folder (rekursif), kecuali subfolder berawalan '_' (mis. _lama/ = arsip foto yang tidak dipakai)."""
    folder = Path(folder)
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in EKSTENSI_CITRA
                  and not any(b.startswith("_") for b in p.relative_to(folder).parts[:-1]))


def tabel_exif(folder):
    """Satu baris per berkas. GPS hanya dilaporkan ada/tidak (koordinat tidak ditulis)."""
    rows = []
    for p in daftar_foto(folder):
        img = Image.open(p)
        ex = img.getexif()
        sub = ex.get_ifd(0x8769)  # Exif sub-IFD: DateTimeOriginal, ISO, dll.
        r = {"file": str(p.relative_to(folder)).replace("\\", "/"), "lebar": img.width, "tinggi": img.height,
             "ada_exif": len(ex) > 0, "ada_gps": len(ex.get_ifd(0x8825)) > 0}
        for k, nama in TAG.items():
            v = sub.get(k, ex.get(k))
            r[nama] = str(v) if v is not None else ""
        rows.append(r)
    return pd.DataFrame(rows)


def kolase(folder, path, kolom=6):
    """Kolase thumbnail semua foto (data + frame NRP) untuk slide 'Data personal'."""
    daftar = [(p.stem, baca_rgb(p, 400)) for p in daftar_foto(folder)]
    # samakan ukuran thumbnail supaya grid rapi
    daftar = [(t, _pad_kotak(im, 400)) for t, im in daftar]
    grid(daftar, path, kolom=kolom, lebar=2.6)


def _pad_kotak(im, s):
    im = ubah_ukuran_maks(im, s)
    out = np.ones((s, s, 3), np.float32)
    h, w = im.shape[:2]
    y, x = (s - h) // 2, (s - w) // 2
    out[y : y + h, x : x + w] = im
    return out
