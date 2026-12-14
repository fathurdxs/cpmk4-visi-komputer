"""Bantuan menyiapkan anotasi (trimap, mask, crop GT) pada ukuran kerja pipeline.

1) Ekspor foto ke ukuran kerja (sisi terpanjang 800 px, orientasi EXIF sudah dibetulkan)
   supaya trimap digambar di atas citra yang ukurannya sama dengan yang diproses:
       python scripts/siapkan_data.py kerja
   -> data/kerja/<nama>.png   (buka di GIMP/Krita/Photopea, gambar trimap di layer baru:
      hitam = BG, abu-abu 128 = unknown, putih = FG; simpan ke data/anotasi/)

2) Potong crop 200x200 untuk anotasi alpha ground truth:
       python scripts/siapkan_data.py crop raw/foto_03.jpg 310 120
   -> data/anotasi/crop_foto_03_310_120.png  (citra yang dianotasi)
   Anotasi alpha GT disimpan sebagai data/anotasi/gt_foto_03_310_120.png (grayscale,
   putih = objek penuh, abu-abu = transparan sebagian), lalu tambahkan baris di
   data/anotasi/gt_alpha.csv:  scene,file,x,y

3) Cek trimap: tampilkan persentase BG/unknown/FG dan overlay-nya:
       python scripts/siapkan_data.py cek raw/foto_03.jpg anotasi/trimap_03.png
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from src.exif import daftar_foto  # noqa: E402
from src.io_utils import baca_gray, baca_rgb, simpan  # noqa: E402
from src.matting import rapikan_trimap  # noqa: E402
from src.pipeline import Param  # noqa: E402

DATA = ROOT / "data"
MAX_SIDE = Param().max_side


def kerja():
    for p in daftar_foto(DATA / "raw"):
        img = baca_rgb(p, MAX_SIDE)
        out = DATA / "kerja" / (p.stem + ".png")
        simpan(out, img)
        print(f"{p.name} -> {out.relative_to(ROOT)} ({img.shape[1]}x{img.shape[0]})")


def crop(rel, x, y, s=200):
    img = baca_rgb(DATA / rel, MAX_SIDE)
    x, y = int(x), int(y)
    c = img[y : y + s, x : x + s]
    assert c.shape[:2] == (s, s), f"crop keluar citra (ukuran kerja {img.shape[1]}x{img.shape[0]})"
    out = DATA / "anotasi" / f"crop_{Path(rel).stem}_{x}_{y}.png"
    simpan(out, c)
    print(f"crop -> {out.relative_to(ROOT)}; GT simpan sebagai gt_{Path(rel).stem}_{x}_{y}.png")


def cek(rel_img, rel_tri):
    img = baca_rgb(DATA / rel_img, MAX_SIDE)
    tri = rapikan_trimap(baca_gray(DATA / rel_tri, img.shape[:2]))
    for nama, v in (("BG", 0.0), ("unknown", 0.5), ("FG", 1.0)):
        print(f"{nama:8s} {np.mean(tri == v) * 100:5.1f}%")
    warna = np.zeros_like(img)
    warna[tri == 1.0] = (0, 1, 0)
    warna[tri == 0.5] = (1, 1, 0)
    out = DATA / "kerja" / f"cek_{Path(rel_tri).stem}.png"
    simpan(out, 0.6 * img + 0.4 * warna)
    print(f"overlay -> {out.relative_to(ROOT)} (hijau = FG, kuning = unknown)")


if __name__ == "__main__":
    perintah = {"kerja": kerja, "crop": crop, "cek": cek}
    if len(sys.argv) < 2 or sys.argv[1] not in perintah:
        print(__doc__)
        sys.exit(1)
    perintah[sys.argv[1]](*sys.argv[2:])
