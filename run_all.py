"""Reproduksi SEMUA tabel dan gambar dari data/raw/ dengan satu perintah:

    python run_all.py                    # pakai data/scenes.csv
    python run_all.py --cepat            # ablation dipersingkat (uji cepat)

Masukan
  data/raw/                foto asli (+ frame NRP), EXIF utuh
  data/scenes.csv          daftar skenario compositing (lihat README)
  data/anotasi/            trimap/mask buatan sendiri, crop alpha ground truth
  data/anotasi/gt_alpha.csv daftar crop GT: scene,file,x,y
  data/survei_suara.csv    (opsional) suara responden: scene,responden,pilihan

Keluaran
  results/tables/*.csv, results/figures/*.png, results/scenes/<scene>/*, results/survei/*, results/RINGKASAN.md
"""
# Windows: torch harus di-import SEBELUM cv2/numba, jika tidak c10.dll gagal dimuat (WinError 1114)
import torch  # noqa: F401
import argparse
import platform
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.exif import kolase, tabel_exif
from src.io_utils import baca_gray, simpan
from src.matting import UNKNOWN, trimap_dari_mask
from src.compositing import mask_feather
from src.metrics import metrik_citra, sad_mse, selisih_lab
from src.pipeline import METODE, Param, baca_scene, ekstrak_matte, komposit_semua
from src.viz import grid, plot_ablasi, zoom_otomatis

SEED = 4043  # 4 digit terakhir NRP
ROOT = Path(__file__).parent
DATA, RES = ROOT / "data", ROOT / "results"

# ---- ablation: >= 4 nilai per parameter ----
ABL_EPSILON = [1e-7, 1e-6, 1e-5, 1e-4, 1e-3]   # regularisasi closed-form -> SAD/MSE
ABL_BAND = [3, 5, 10, 20, 40]                  # lebar band trimap dari mask -> SAD/MSE
ABL_SIGMA = [0, 1, 3, 7, 15, 25]               # feathering baseline -> PSNR/SSIM/LPIPS
ABL_HARM = [0.0, 0.25, 0.5, 0.75, 1.0]         # kekuatan harmonization -> selisih Lab, LPIPS
SURVEI_METODE = ["feather", "alpha_cf+harm", "poisson"]


def set_seed(s=SEED):
    random.seed(s)
    np.random.seed(s)
    try:
        import torch

        torch.manual_seed(s)
    except ImportError:
        pass


def opsional(row, k):
    v = row.get(k)
    return None if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "" else str(v).strip()


def path_data(v):
    return str(DATA / v) if v else None


def param_scene(row):
    p = Param()
    for k in ("pos_x", "pos_y", "tinggi", "sigma", "band", "epsilon", "harm_kekuatan"):
        v = opsional(row, k)
        if v is not None:
            setattr(p, k, type(getattr(p, k))(float(v)))
    return p


def crop_gt(scene):
    f = DATA / "anotasi" / "gt_alpha.csv"
    if not f.exists():
        return []
    df = pd.read_csv(f)
    return [r for _, r in df[df.scene == scene].iterrows()]


def eval_matte(alpha, tri, gts):
    """SAD/MSE alpha vs. crop GT pada wilayah unknown trimap."""
    out = []
    for g in gts:
        x, y = int(g.x), int(g.y)
        gt = baca_gray(DATA / "anotasi" / g.file)
        h, w = gt.shape
        wilayah = tri[y : y + h, x : x + w] == UNKNOWN
        sad, mse = sad_mse(alpha[y : y + h, x : x + w], gt, wilayah)
        out.append({"crop": g.file, "x": x, "y": y, "n_unknown": int(wilayah.sum()), "SAD": sad, "MSE": mse})
    return out


def main():
    global DATA, RES
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(DATA), help="folder data (default data/)")
    ap.add_argument("--out", default=str(RES), help="folder hasil (default results/)")
    ap.add_argument("--cepat", action="store_true", help="ablation hanya 4 nilai pertama")
    a = ap.parse_args()
    DATA, RES = Path(a.data), Path(a.out)
    set_seed()
    tab, fig = RES / "tables", RES / "figures"
    for d in (tab, fig, RES / "scenes", RES / "survei"):
        d.mkdir(parents=True, exist_ok=True)
    perangkat = f"{platform.system()} {platform.release()} | {platform.processor()} | CPU"
    t_mulai = time.perf_counter()

    # 1. Data personal: EXIF + kolase
    print("[1] EXIF & kolase data/raw")
    exif = tabel_exif(DATA / "raw")
    exif.to_csv(tab / "exif.csv", index=False)
    if len(exif):
        kolase(DATA / "raw", fig / "kolase_data.png")
    print(f"    {len(exif)} berkas, {int(exif.get('ada_exif', pd.Series(dtype=bool)).sum())} dengan EXIF")

    scenes = pd.read_csv(DATA / "scenes.csv", comment="#")
    if scenes.empty:
        print("data/scenes.csv belum berisi skenario; hanya EXIF & kolase yang dibuat.")
        return
    rows_lab, rows_ref, rows_t, rows_m, rows_abl = [], [], [], [], {k: [] for k in ("eps", "band", "sigma", "harm", "harm_latar")}
    gambar_survei, rows_acuan = [], []

    for _, row in scenes.iterrows():
        sc = row.scene
        p = param_scene(row)
        print(f"[2] scene {sc}")
        out = RES / "scenes" / sc
        out.mkdir(parents=True, exist_ok=True)
        tri_path, mask_path = path_data(opsional(row, "trimap")), path_data(opsional(row, "mask"))
        if not any(x and Path(x).exists() for x in (tri_path, mask_path)):
            print(f"    LEWATI: trimap/mask belum ada ({tri_path or mask_path})")
            continue
        if tri_path and not Path(tri_path).exists():
            tri_path = None
        if mask_path and not Path(mask_path).exists():
            mask_path = None
        # posisi diambil dari foto acuan jika kolom pos_x kosong
        auto_pos = opsional(row, "ref") is not None and opsional(row, "pos_x") is None
        img, bg, tri, ref, info = baca_scene(path_data(row.fg), path_data(row.bg), p, tri_path, mask_path,
                                             path_data(opsional(row, "ref")), auto_pos)
        if info:
            rows_acuan.append({"scene": sc, "inlier": info.get("inlier"), "geser_kamera_px": info.get("geser_px"),
                               "pos_x": p.pos_x, "pos_y": p.pos_y, "tinggi": p.tinggi,
                               "posisi_otomatis": auto_pos})
        matte = ekstrak_matte(img, tri, p)
        lap, hasil, waktu = komposit_semua(img, matte, bg, p)
        A = lap["alpha"]

        # simpan gambar + grid kualitatif
        simpan(out / "alpha.png", matte["alpha"])
        simpan(out / "trimap.png", tri)
        for m in METODE:
            simpan(out / f"{m.replace('+', '_')}.png", hasil[m])
        z = opsional(row, "zoom")
        zoom = tuple(int(v) for v in z.split(";")) if z else zoom_otomatis(A)
        grid([("FG masukan", img), ("trimap", tri), ("alpha closed-form", matte["alpha"]), ("latar", bg)],
             out / "grid_matte.png", kolom=4, zoom=zoom_otomatis(matte["alpha"]), judul=f"{sc}: matting")
        daftar = [("masukan (FG)", img)] + [(m, hasil[m]) for m in METODE] + ([("acuan", ref)] if ref is not None else [])
        grid(daftar, fig / f"grid_{sc}.png", kolom=4, zoom=zoom, judul=f"{sc}: {opsional(row, 'kondisi') or ''}")

        # waktu
        rows_t.append({"scene": sc, "langkah": "closed-form matting", "detik": matte["t_matting"],
                       "ukuran": f"{img.shape[1]}x{img.shape[0]}", "perangkat": perangkat})
        rows_t.append({"scene": sc, "langkah": "estimasi foreground", "detik": matte["t_foreground"],
                       "ukuran": f"{img.shape[1]}x{img.shape[0]}", "perangkat": perangkat})
        for m in METODE:
            rows_t.append({"scene": sc, "langkah": m, "detik": waktu[m],
                           "ukuran": f"{bg.shape[1]}x{bg.shape[0]}", "perangkat": perangkat})

        # Lab: sebelum harmonization = objek asli ditempel apa adanya
        sebelum = selisih_lab(lap["raw"] * A[..., None] + bg * (1 - A[..., None]), A)
        rows_lab.append({"scene": sc, "metode": "sebelum (tempel apa adanya)", **sebelum})
        for m in METODE:
            rows_lab.append({"scene": sc, "metode": m, **selisih_lab(hasil[m], A)})

        # metrik vs. acuan
        if ref is not None:
            for m in METODE:
                rows_ref.append({"scene": sc, "metode": m, **metrik_citra(hasil[m], ref, lap["box"])})

        # matte vs. GT
        gts = crop_gt(sc)
        biner = (matte["alpha"] > 0.5).astype(np.float32)
        for nama, al in (("closed-form", matte["alpha"]), ("mask biner", biner),
                         (f"feather sigma={p.sigma:g}", mask_feather(matte["alpha"], p.sigma))):
            for r in eval_matte(al, tri, gts):
                rows_m.append({"scene": sc, "alpha": nama, **r})

        # ---- ablation ----
        n = 4 if a.cepat else None
        if gts:
            for eps in ABL_EPSILON[:n]:
                q = Param(**{**p.dict(), "epsilon": eps})
                mt = ekstrak_matte(img, tri, q)
                for r in eval_matte(mt["alpha"], tri, gts):
                    rows_abl["eps"].append({"scene": sc, "epsilon": eps, "detik": mt["t_matting"], **r})
            if mask_path:
                mask = baca_gray(mask_path, img.shape[:2])
                for b in ABL_BAND[:n]:
                    t2 = trimap_dari_mask(mask, b)
                    mt = ekstrak_matte(img, t2, p)
                    # dievaluasi pada wilayah unknown band terlebar supaya wilayah sama untuk semua nilai
                    t_lebar = trimap_dari_mask(mask, max(ABL_BAND))
                    for r in eval_matte(mt["alpha"], t_lebar, gts):
                        rows_abl["band"].append({"scene": sc, "band": b, "detik": mt["t_matting"], **r})
        for s in ABL_SIGMA[:n]:
            q = Param(**{**p.dict(), "sigma": float(s)})
            _, h, _ = komposit_semua(img, matte, bg, q, metode=["feather"])
            r = {"scene": sc, "sigma": s, **selisih_lab(h["feather"], A)}
            if ref is not None:
                r.update(metrik_citra(h["feather"], ref, lap["box"]))
            rows_abl["sigma"].append(r)
        for k in ABL_HARM[:n]:
            q = Param(**{**p.dict(), "harm_kekuatan": k})
            _, h, _ = komposit_semua(img, matte, bg, q, metode=["alpha_cf+harm"])
            r = {"scene": sc, "harm_kekuatan": k, **selisih_lab(h["alpha_cf+harm"], A)}
            if ref is not None:
                r.update(metrik_citra(h["alpha_cf+harm"], ref, lap["box"]))
            rows_abl["harm"].append(r)
            _, h, _ = komposit_semua(img, matte, bg, q, metode=["alpha_cf+harm_latar"])
            r = {"scene": sc, "harm_kekuatan": k, **selisih_lab(h["alpha_cf+harm_latar"], A)}
            if ref is not None:
                r.update(metrik_citra(h["alpha_cf+harm_latar"], ref, lap["box"]))
            rows_abl["harm_latar"].append(r)

        gambar_survei.append((sc, {m: hasil[m] for m in SURVEI_METODE}))

    # 3. tabel
    print("[3] tabel & grafik")
    if not rows_t:
        print("Belum ada scene yang bisa dijalankan (trimap/mask belum dibuat).")
        return
    pd.DataFrame(rows_acuan).to_csv(tab / "penyelarasan_acuan.csv", index=False)
    pd.DataFrame(rows_lab).to_csv(tab / "lab_harmonization.csv", index=False)
    pd.DataFrame(rows_t).to_csv(tab / "waktu.csv", index=False)
    if rows_ref:
        df = pd.DataFrame(rows_ref)
        df.to_csv(tab / "komposit_vs_acuan.csv", index=False)
        df.drop(columns="scene").groupby("metode").mean().loc[METODE].to_csv(tab / "komposit_vs_acuan_rata2.csv")
    if rows_m:
        df = pd.DataFrame(rows_m)
        df.to_csv(tab / "matte_sad_mse.csv", index=False)
        df.groupby("alpha")[["SAD", "MSE"]].mean().to_csv(tab / "matte_sad_mse_rata2.csv")

    # 4. grafik ablation
    if rows_abl["eps"]:
        df = pd.DataFrame(rows_abl["eps"]).groupby(["scene", "epsilon"], as_index=False)[["SAD", "MSE", "detik"]].mean()
        df.to_csv(tab / "ablasi_epsilon.csv", index=False)
        plot_ablasi(df, "epsilon", ["SAD", "MSE", "detik"], fig / "ablasi_epsilon.png",
                    "Ablation epsilon closed-form matting (wilayah unknown)", logx=True)
    if rows_abl["band"]:
        df = pd.DataFrame(rows_abl["band"]).groupby(["scene", "band"], as_index=False)[["SAD", "MSE", "detik"]].mean()
        df.to_csv(tab / "ablasi_band.csv", index=False)
        plot_ablasi(df, "band", ["SAD", "MSE", "detik"], fig / "ablasi_band.png", "Ablation lebar band trimap")
    df = pd.DataFrame(rows_abl["sigma"])
    df.to_csv(tab / "ablasi_sigma.csv", index=False)
    ys = [c for c in ("psnr", "ssim", "lpips", "lpips_obj") if c in df] or ["dmean_L"]
    plot_ablasi(df, "sigma", ys, fig / "ablasi_sigma.png", "Ablation sigma feathering (baseline)")
    df = pd.DataFrame(rows_abl["harm"])
    df.to_csv(tab / "ablasi_harmonization.csv", index=False)
    ys = ["dmean_L", "dmean_a", "dmean_b"] + [c for c in ("lpips_obj",) if c in df]
    plot_ablasi(df, "harm_kekuatan", ys, fig / "ablasi_harmonization.png", "Ablation kekuatan harmonization Lab")
    df = pd.DataFrame(rows_abl["harm_latar"])
    df.to_csv(tab / "ablasi_harmonization_latar.csv", index=False)
    plot_ablasi(df, "harm_kekuatan", ys, fig / "ablasi_harmonization_latar.png",
                "Ablation kekuatan harmonization Lab (latar asal -> latar baru)")

    # 5. survei subjektif: urutan diacak (seed tetap), kunci disimpan terpisah
    kunci = []
    rng = random.Random(SEED)
    for sc, imgs in gambar_survei:
        urut = list(imgs)
        rng.shuffle(urut)
        for huruf, m in zip("ABCDEFG", urut):
            simpan(RES / "survei" / f"{sc}_{huruf}.jpg", imgs[m])
            kunci.append({"scene": sc, "pilihan": huruf, "metode": m})
    kunci = pd.DataFrame(kunci)
    kunci.to_csv(RES / "survei" / "kunci_JANGAN_DITUNJUKKAN.csv", index=False)
    f_suara = DATA / "survei_suara.csv"
    if f_suara.exists() and len(pd.read_csv(f_suara)):
        s = pd.read_csv(f_suara).merge(kunci, on=["scene", "pilihan"], how="left")
        rekap = s.groupby(["scene", "metode"]).size().unstack(fill_value=0)
        rekap.loc["TOTAL"] = rekap.sum()
        rekap.to_csv(tab / "survei_rekap.csv")
        print(f"    survei: {s.responden.nunique()} responden")

    ringkasan(tab, perangkat, time.perf_counter() - t_mulai)
    print(f"Selesai dalam {time.perf_counter() - t_mulai:.1f} s -> {RES.resolve()}")


def ringkasan(tab, perangkat, durasi):
    """Gabungkan tabel utama ke results/RINGKASAN.md (untuk laporan/presentasi)."""
    bag = [f"# Ringkasan hasil (dibuat otomatis oleh run_all.py)\n\nPerangkat: {perangkat}  \n"
           f"Seed: {SEED}  \nDurasi run_all: {durasi:.1f} s\n"]
    for nama, judul in [("komposit_vs_acuan_rata2", "PSNR/SSIM/LPIPS vs. foto acuan (rata-rata)"),
                        ("matte_sad_mse_rata2", "SAD/MSE alpha di wilayah unknown (rata-rata)"),
                        ("lab_harmonization", "Selisih statistik Lab FG vs. latar sekitar"),
                        ("survei_rekap", "Survei subjektif: jumlah suara 'paling realistis'"),
                        ("ablasi_epsilon", "Ablation epsilon"), ("ablasi_band", "Ablation band trimap"),
                        ("ablasi_sigma", "Ablation sigma feathering"),
                        ("ablasi_harmonization", "Ablation kekuatan harmonization (objek -> latar)"),
                        ("ablasi_harmonization_latar", "Ablation kekuatan harmonization (latar asal -> latar baru)")]:
        f = tab / f"{nama}.csv"
        if f.exists():
            df = pd.read_csv(f)
            bag.append(f"## {judul}\n\n{df.to_markdown(index=False, floatfmt='.4g')}\n")
    w = pd.read_csv(tab / "waktu.csv")
    bag.append("## Waktu proses rata-rata per citra (detik)\n\n"
               + w.groupby("langkah")["detik"].mean().to_frame().to_markdown(floatfmt=".3f") + "\n")
    (RES / "RINGKASAN.md").write_text("\n".join(bag), encoding="utf-8")


if __name__ == "__main__":
    main()
