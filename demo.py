"""Live demo: jalankan pipeline Track M pada citra + mask/trimap baru.

Contoh:
  python demo.py --fg foto.jpg --mask mask.png --bg latar.jpg
  python demo.py --fg foto.jpg --trimap trimap.png --bg latar.jpg --sigma 10 --epsilon 1e-5
  python demo.py --fg foto.jpg --mask mask.png --bg latar.jpg --ref acuan.jpg --tinggi 0.4

Keluaran disimpan di folder --out (default results/demo/).
"""
# Windows: torch harus di-import SEBELUM cv2/numba, jika tidak c10.dll gagal dimuat (WinError 1114)
import torch  # noqa: F401
import argparse
import json
import time
from pathlib import Path

import numpy as np

from src.io_utils import simpan
from src.metrics import metrik_citra, selisih_lab
from src.pipeline import METODE, Param, baca_scene, ekstrak_matte, komposit_semua
from src.viz import grid, zoom_otomatis


def argumen():
    d = Param()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fg", required=True, help="foto berisi objek (foreground)")
    ap.add_argument("--bg", required=True, help="foto latar baru")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--trimap", help="trimap: hitam=BG, abu-abu=unknown, putih=FG")
    g.add_argument("--mask", help="mask biner objek; trimap dibuat otomatis dengan --band")
    ap.add_argument("--ref", help="(opsional) foto acuan objek asli di lokasi latar -> PSNR/SSIM/LPIPS")
    ap.add_argument("--posisi-dari-acuan", action="store_true",
                    help="letakkan objek di posisi objek pada --ref (abaikan --pos-x/--pos-y/--tinggi)")
    ap.add_argument("--out", default="results/demo")
    for k, v in d.dict().items():
        ap.add_argument("--" + k.replace("_", "-"), type=type(v), default=v)
    return ap.parse_args()


def main():
    a = argumen()
    p = Param(**{k: getattr(a, k) for k in Param().dict()})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print("Parameter:", p.dict())

    t0 = time.perf_counter()
    img, bg, tri, ref, info = baca_scene(a.fg, a.bg, p, a.trimap, a.mask, a.ref, a.posisi_dari_acuan)
    if info:
        print("Acuan diselaraskan ke latar:", info, "| posisi dipakai:",
              dict(pos_x=round(p.pos_x, 3), pos_y=round(p.pos_y, 3), tinggi=round(p.tinggi, 3)))
    matte = ekstrak_matte(img, tri, p)
    lap, hasil, waktu = komposit_semua(img, matte, bg, p)
    total = time.perf_counter() - t0

    print(f"Ukuran kerja FG {img.shape[1]}x{img.shape[0]}, BG {bg.shape[1]}x{bg.shape[0]}")
    print(f"Unknown trimap: {np.mean(tri == 0.5) * 100:.1f}% piksel")
    print(f"Waktu matting {matte['t_matting']:.2f} s, estimasi F {matte['t_foreground']:.2f} s, total {total:.2f} s")

    ringkas = {}
    for m in METODE:
        r = {"detik": waktu[m], **selisih_lab(hasil[m], lap["alpha"])}
        if ref is not None:
            r.update(metrik_citra(hasil[m], ref, lap["box"]))
        ringkas[m] = r
        simpan(out / f"{m.replace('+', '_')}.png", hasil[m])
        isi = ", ".join(f"{k}={v:.4g}" for k, v in r.items())
        print(f"  {m:14s} {isi}")
    sebelum = selisih_lab(bg * (1 - lap["alpha"][..., None]) + lap["raw"] * lap["alpha"][..., None], lap["alpha"])
    print("  Lab sebelum harmonization:", {k: round(v, 2) for k, v in sebelum.items()})

    simpan(out / "alpha.png", matte["alpha"])
    simpan(out / "trimap.png", tri)
    zoom = zoom_otomatis(lap["alpha"])
    daftar = [("FG masukan", img), ("trimap", tri), ("alpha closed-form", matte["alpha"]), ("latar", bg)]
    grid(daftar, out / "grid_matte.png", kolom=4, zoom=zoom_otomatis(matte["alpha"]))
    daftar = [(m, hasil[m]) for m in METODE] + ([("acuan", ref)] if ref is not None else [])
    grid(daftar, out / "grid_komposit.png", kolom=4 if ref is not None else 3, zoom=zoom)
    with open(out / "ringkasan.json", "w") as f:
        json.dump({"param": p.dict(), "metrik": ringkas, "lab_sebelum": sebelum,
                   "waktu_matting": matte["t_matting"], "waktu_total": total}, f, indent=2)
    print(f"Hasil tersimpan di {out.resolve()}")


if __name__ == "__main__":
    main()
