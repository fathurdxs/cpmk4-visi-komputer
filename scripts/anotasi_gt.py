"""Alat ANOTASI MANUAL alpha ground truth pada crop 200x200 (jendela OpenCV).

    python scripts/anotasi_gt.py s03_boneka            # pilih lokasi crop dengan mouse
    python scripts/anotasi_gt.py s03_boneka 250 300    # langsung ke crop di (x, y)

Foto dan trimap diambil dari data/scenes.csv. Koordinat (x, y) = sudut kiri-atas crop
pada ukuran kerja pipeline (sisi terpanjang 800 px), sama dengan yang dipakai run_all.py.

Tahap 1: pilih crop
  Geser mouse: kotak 200x200 mengikuti kursor. Kuning = wilayah unknown trimap
  (SAD/MSE hanya dihitung di sini, jadi pilih kotak yang banyak kuningnya).
  Klik kiri = pilih, q / Esc = batal.

Tahap 2: cat alpha (crop diperbesar 4x)
  Nilai awal diambil dari TRIMAP-mu sendiri (FG = 1, BG = 0, unknown = 0,5), BUKAN dari
  hasil closed-form, supaya GT tidak berasal dari metode yang dinilai.
  Mouse
    kiri + geser : mengecat nilai alpha aktif
  Keyboard
    0 1 2 3 4 = alpha 0 / 0,25 / 0,5 / 0,75 / 1
    h         = kuas keras <-> kuas lembut (lembut: tepi kuas memudar, untuk bulu/rambut)
    [ / ]     = kuas lebih kecil / besar      z = undo
    v         = ganti tampilan: komposit di atas hijau / alpha abu-abu / foto asli
    t         = tampilkan/sembunyikan garis wilayah unknown
    s         = simpan (gt_*.png + crop_*.png + baris di gt_alpha.csv)   q / Esc = keluar
  Bilah status menunjukkan berapa piksel unknown yang belum dicat.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.io_utils import baca_gray, baca_rgb, dari_u8, ke_u8, simpan  # noqa: E402
from src.matting import UNKNOWN, rapikan_trimap  # noqa: E402
from src.pipeline import Param  # noqa: E402

DATA = ROOT / "data"
UKURAN, SKALA = 200, 4
NILAI = {ord("0"): 0.0, ord("1"): 0.25, ord("2"): 0.5, ord("3"): 0.75, ord("4"): 1.0}
TAMPILAN = ["komposit hijau", "alpha", "foto"]


def baca_scene(scene):
    df = pd.read_csv(DATA / "scenes.csv", comment="#")
    baris = df[df.scene == scene]
    if baris.empty:
        sys.exit(f"Scene '{scene}' tidak ada di data/scenes.csv. Pilihan: {', '.join(df.scene)}")
    r = baris.iloc[0]
    img = baca_rgb(DATA / r.fg, Param().max_side)
    tri = rapikan_trimap(baca_gray(DATA / r.trimap, img.shape[:2]))
    return r.fg, img, tri


def batasi(x, y, w, h):
    """Sudut kiri-atas crop supaya kotak 200x200 tetap di dalam citra."""
    return int(np.clip(x, 0, w - UKURAN)), int(np.clip(y, 0, h - UKURAN))


def pilih_crop(img, tri, jendela):
    """Tahap 1: pengguna memilih lokasi crop dengan mouse. Mengembalikan (x, y) atau None."""
    h, w = tri.shape
    dasar = cv2.cvtColor(ke_u8(img), cv2.COLOR_RGB2BGR)
    unk = tri == UNKNOWN
    dasar[unk] = (0.5 * dasar[unk] + 0.5 * np.array([0, 255, 255])).astype(np.uint8)
    st = {"pos": (0, 0), "pilih": None}

    def mouse(ev, x, y, *_):
        st["pos"] = batasi(x - UKURAN // 2, y - UKURAN // 2, w, h)
        if ev == cv2.EVENT_LBUTTONDOWN:
            st["pilih"] = st["pos"]

    cv2.namedWindow(jendela)
    cv2.setMouseCallback(jendela, mouse)
    while st["pilih"] is None:
        x, y = st["pos"]
        vis = dasar.copy()
        cv2.rectangle(vis, (x, y), (x + UKURAN, y + UKURAN), (0, 0, 255), 2)
        n = int(unk[y : y + UKURAN, x : x + UKURAN].sum())
        tulis(vis, f"crop ({x}, {y}) | unknown di kotak: {n} px | klik = pilih, q = batal")
        cv2.imshow(jendela, vis)
        k = cv2.waitKey(20) & 0xFF
        if k in (ord("q"), 27):
            return None
    return st["pilih"]


def tulis(vis, teks, y=20):
    cv2.putText(vis, teks, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
    cv2.putText(vis, teks, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)


class Anotator:
    """Tahap 2: mengecat alpha pada crop. Semua koordinat internal dalam piksel crop (200x200)."""

    def __init__(self, crop_rgb, tri_crop, alpha_awal=None):
        self.crop = crop_rgb.astype(np.float32)
        self.unk = tri_crop == UNKNOWN
        self.alpha = tri_crop.astype(np.float32).copy() if alpha_awal is None else alpha_awal.astype(np.float32)
        self.dicat = np.zeros(self.alpha.shape, bool) if alpha_awal is None else np.ones(self.alpha.shape, bool)
        self.nilai, self.kuas, self.lembut = 1.0, 4, False
        self.tampilan, self.garis = 0, True
        self.riwayat, self.menggambar = [], False

    def simpan_riwayat(self):
        self.riwayat.append((self.alpha.copy(), self.dicat.copy()))
        self.riwayat = self.riwayat[-40:]

    def undo(self):
        if self.riwayat:
            self.alpha, self.dicat = self.riwayat.pop()

    def cat(self, cx, cy):
        """Cat lingkaran berpusat (cx, cy) piksel crop (boleh pecahan)."""
        h, w = self.alpha.shape
        r = self.kuas
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        if self.lembut:
            bobot = np.clip(1 - d / (r + 1e-6), 0, 1) ** 2 * 0.5  # memudar ke tepi, bertahap per sapuan
        else:
            bobot = (d <= r).astype(np.float32)
        m = bobot > 0
        self.alpha[m] = (1 - bobot[m]) * self.alpha[m] + bobot[m] * self.nilai
        self.dicat |= m

    def mouse(self, ev, x, y, flags, _):
        cx, cy = x / SKALA, y / SKALA
        if ev == cv2.EVENT_LBUTTONDOWN:
            self.simpan_riwayat()
            self.menggambar = True
            self.cat(cx, cy)
        elif ev == cv2.EVENT_MOUSEMOVE and self.menggambar:
            self.cat(cx, cy)
        elif ev == cv2.EVENT_LBUTTONUP:
            self.menggambar = False

    def belum_dicat(self):
        return int((self.unk & ~self.dicat).sum())

    def render(self):
        a = self.alpha[..., None]
        mode = TAMPILAN[self.tampilan]
        if mode == "komposit hijau":
            vis = a * self.crop + (1 - a) * np.array([0.0, 1.0, 0.0], np.float32)
        elif mode == "alpha":
            vis = np.repeat(a, 3, axis=2)
        else:
            vis = self.crop
        vis = cv2.cvtColor(ke_u8(vis), cv2.COLOR_RGB2BGR)
        vis = cv2.resize(vis, None, fx=SKALA, fy=SKALA, interpolation=cv2.INTER_NEAREST)
        if self.garis:
            besar = cv2.resize(self.unk.astype(np.uint8), None, fx=SKALA, fy=SKALA, interpolation=cv2.INTER_NEAREST)
            kontur, _ = cv2.findContours(besar, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(vis, kontur, -1, (0, 255, 255), 1)
        kuas = "lembut" if self.lembut else "keras"
        tulis(vis, f"alpha {self.nilai:.2f} | kuas {self.kuas}px {kuas} | tampilan: {mode} | "
                   f"unknown belum dicat: {self.belum_dicat()} px")
        tulis(vis, "0-4 nilai  h lembut  [ ] kuas  z undo  v tampilan  t garis  s simpan  q keluar", 40)
        return vis


def simpan_gt(scene, fg_rel, x, y, crop, alpha):
    stem = Path(fg_rel).stem
    nama = f"gt_{stem}_{x}_{y}.png"
    simpan(DATA / "anotasi" / nama, alpha)
    simpan(DATA / "anotasi" / f"crop_{stem}_{x}_{y}.png", crop)
    f = DATA / "anotasi" / "gt_alpha.csv"
    df = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["scene", "file", "x", "y"])
    df = df[df.file != nama]
    df = pd.concat([df, pd.DataFrame([{"scene": scene, "file": nama, "x": x, "y": y}])], ignore_index=True)
    df.to_csv(f, index=False, lineterminator="\n")
    return nama


def main():
    if len(sys.argv) not in (2, 4):
        print(__doc__)
        sys.exit(1)
    scene = sys.argv[1]
    fg_rel, img, tri = baca_scene(scene)
    h, w = tri.shape
    jendela = f"GT alpha - {scene}"
    if len(sys.argv) == 4:
        x, y = batasi(int(sys.argv[2]), int(sys.argv[3]), w, h)
    else:
        xy = pilih_crop(img, tri, jendela)
        if xy is None:
            cv2.destroyAllWindows()
            return
        x, y = xy
    crop = img[y : y + UKURAN, x : x + UKURAN]
    tri_c = tri[y : y + UKURAN, x : x + UKURAN]

    f_gt = DATA / "anotasi" / f"gt_{Path(fg_rel).stem}_{x}_{y}.png"
    awal = dari_u8(cv2.imread(str(f_gt), cv2.IMREAD_GRAYSCALE)) if f_gt.exists() else None
    if awal is not None:
        print(f"melanjutkan {f_gt.name}")
    an = Anotator(crop, tri_c, awal)
    print(f"crop ({x}, {y}) | piksel unknown: {int(an.unk.sum())}")

    cv2.namedWindow(jendela)
    cv2.setMouseCallback(jendela, an.mouse)
    while True:
        cv2.imshow(jendela, an.render())
        k = cv2.waitKey(20) & 0xFF
        if k in NILAI:
            an.nilai = NILAI[k]
        elif k == ord("h"):
            an.lembut = not an.lembut
        elif k == ord("["):
            an.kuas = max(1, an.kuas - 1)
        elif k == ord("]"):
            an.kuas = min(40, an.kuas + 1)
        elif k == ord("z"):
            an.undo()
        elif k == ord("v"):
            an.tampilan = (an.tampilan + 1) % len(TAMPILAN)
        elif k == ord("t"):
            an.garis = not an.garis
        elif k == ord("s"):
            nama = simpan_gt(scene, fg_rel, x, y, crop, an.alpha)
            sisa = an.belum_dicat()
            print(f"tersimpan data/anotasi/{nama}" + (f"  (PERINGATAN: {sisa} px unknown belum dicat)" if sisa else ""))
        elif k in (ord("q"), 27):
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
