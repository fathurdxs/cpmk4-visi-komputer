"""Alat sederhana untuk MENGGAMBAR TRIMAP SENDIRI dengan mouse (jendela OpenCV).

    python scripts/gambar_trimap.py raw/IMG_5386.HEIC anotasi/trimap_5386.png

Citra ditampilkan pada ukuran kerja pipeline (sisi terpanjang 800 px), jadi trimap
langsung cocok dengan yang diproses run_all.py / demo.py.

Mouse
  kiri + geser   : mengecat dengan label aktif
  kanan (klik)   : isi area (flood fill) yang terhubung dengan label aktif
Keyboard
  1 = FG (putih)   2 = UNKNOWN (abu-abu)   3 = BG (hitam)
  [ / ]  = kuas lebih kecil / besar        z = undo
  o      = tampilkan/sembunyikan overlay   s = simpan   q / Esc = keluar

Cara cepat yang disarankan:
  1. Awal: semua BG (hitam).
  2. Tekan 2, kuas besar, cat pita abu-abu menyusuri SELURUH tepi objek
     (rambut/daun/bulu harus masuk pita; bagian transparan juga abu-abu).
  3. Tekan 1, klik kanan di dalam objek -> bagian dalam terisi putih.
  4. Rapikan, tekan s untuk simpan.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from src.io_utils import baca_gray, baca_rgb, ke_u8  # noqa: E402
from src.pipeline import Param  # noqa: E402

LABEL = {ord("1"): (255, "FG"), ord("2"): (128, "UNKNOWN"), ord("3"): (0, "BG")}
WARNA = {255: (0, 255, 0), 128: (0, 255, 255), 0: (0, 0, 0)}  # BGR overlay: hijau FG, kuning unknown


class Penggambar:
    def __init__(self, img_rgb, trimap=None):
        self.img = cv2.cvtColor(ke_u8(img_rgb), cv2.COLOR_RGB2BGR)
        h, w = self.img.shape[:2]
        self.tri = np.zeros((h, w), np.uint8) if trimap is None else trimap.copy()
        self.nilai, self.nama = 128, "UNKNOWN"
        self.kuas = 15
        self.overlay = True
        self.riwayat = []
        self.menggambar = False

    def simpan_riwayat(self):
        self.riwayat.append(self.tri.copy())
        self.riwayat = self.riwayat[-30:]

    def cat(self, x, y):
        cv2.circle(self.tri, (x, y), self.kuas, int(self.nilai), -1)

    def isi(self, x, y):
        self.simpan_riwayat()
        m = np.zeros((self.tri.shape[0] + 2, self.tri.shape[1] + 2), np.uint8)
        cv2.floodFill(self.tri, m, (x, y), int(self.nilai))

    def undo(self):
        if self.riwayat:
            self.tri = self.riwayat.pop()

    def mouse(self, ev, x, y, flags, _):
        if ev == cv2.EVENT_LBUTTONDOWN:
            self.simpan_riwayat()
            self.menggambar = True
            self.cat(x, y)
        elif ev == cv2.EVENT_MOUSEMOVE and self.menggambar:
            self.cat(x, y)
        elif ev == cv2.EVENT_LBUTTONUP:
            self.menggambar = False
        elif ev == cv2.EVENT_RBUTTONDOWN:
            self.isi(x, y)

    def render(self):
        if self.overlay:
            warna = np.zeros_like(self.img)
            for v, c in WARNA.items():
                warna[self.tri == v] = c
            vis = cv2.addWeighted(self.img, 0.6, warna, 0.4, 0)
            vis[self.tri == 0] = (self.img[self.tri == 0] * 0.45).astype(np.uint8)  # BG digelapkan
        else:
            vis = self.img.copy()
        teks = f"label: {self.nama} | kuas: {self.kuas} | 1 FG 2 UNK 3 BG  [ ] kuas  z undo  o overlay  s simpan  q keluar"
        cv2.putText(vis, teks, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
        cv2.putText(vis, teks, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        return vis


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    data = ROOT / "data"
    img = baca_rgb(data / sys.argv[1], Param().max_side)
    out = data / sys.argv[2]
    lama = None
    if out.exists():  # lanjutkan trimap yang sudah ada
        lama = (baca_gray(out, img.shape[:2]) * 255).round().astype(np.uint8)
        print(f"Melanjutkan {out.relative_to(ROOT)}")
    g = Penggambar(img, lama)
    jendela = "trimap - " + Path(sys.argv[1]).name
    cv2.namedWindow(jendela, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(jendela, g.mouse)
    while True:
        cv2.imshow(jendela, g.render())
        k = cv2.waitKey(20) & 0xFF
        if k in LABEL:
            g.nilai, g.nama = LABEL[k]
        elif k == ord("["):
            g.kuas = max(1, g.kuas - 2)
        elif k == ord("]"):
            g.kuas = min(80, g.kuas + 2)
        elif k == ord("z"):
            g.undo()
        elif k == ord("o"):
            g.overlay = not g.overlay
        elif k == ord("s"):
            out.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(out), g.tri)
            p = {n: np.mean(g.tri == v) * 100 for v, n in ((255, "FG"), (128, "UNKNOWN"), (0, "BG"))}
            print(f"Tersimpan {out.relative_to(ROOT)}  " + "  ".join(f"{n} {v:.1f}%" for n, v in p.items()))
        elif k in (ord("q"), 27) or cv2.getWindowProperty(jendela, cv2.WND_PROP_VISIBLE) < 1:
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
