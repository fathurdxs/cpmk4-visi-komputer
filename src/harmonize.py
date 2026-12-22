"""Harmonization: cocokkan mean dan deviasi standar per kanal Lab (Reinhard dkk., 2001).

Untuk setiap kanal c di ruang Lab:
    F'_c = (F_c - mu_F,c) * (sigma_B,c / sigma_F,c) + mu_B,c
Lab dipakai karena kanalnya hampir tidak berkorelasi (L = kecerahan,
a = hijau-merah, b = biru-kuning), sehingga tiap kanal bisa diubah terpisah.

Dua varian:
  harmonisasi_lab   (+harm)       : statistik objek -> statistik latar baru di sekitarnya
  harmonisasi_latar (+harm_latar) : statistik latar asal -> latar baru (warna objek dipertahankan)
"""
import cv2
import numpy as np


def ke_lab(rgb):
    """float RGB [0,1] -> Lab float (L 0..100, a/b sekitar -128..127)."""
    return cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)


def dari_lab(lab):
    return np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


def statistik(lab, mask):
    """mean dan std per kanal Lab pada piksel mask == True."""
    px = lab[mask]
    return px.mean(0), px.std(0) + 1e-6


def mask_cincin(alpha, lebar=40, celah=3):
    """Daerah latar di sekitar objek (cincin selebar `lebar` piksel).

    Dipakai sebagai acuan warna lokal: warna latar tepat di sekitar objek lebih
    relevan daripada rata-rata seluruh foto (mis. langit yang jauh).
    """
    obj = (alpha > 0.5).astype(np.uint8)
    k1 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * lebar + 1, 2 * lebar + 1))
    k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * celah + 1, 2 * celah + 1))
    return (cv2.dilate(obj, k1) > 0) & ~(cv2.dilate(obj, k2) > 0)


def harmonisasi_lab(F, alpha, B, kekuatan=1.0, acuan="cincin", lebar_cincin=40):
    """Transfer statistik warna Lab dari latar B ke foreground F.

    kekuatan: 0 = tanpa perubahan, 1 = statistik FG = statistik latar penuh.
    acuan   : 'cincin' (latar di sekitar objek) atau 'global' (seluruh latar).
    """
    lab_f, lab_b = ke_lab(F), ke_lab(B)
    obj = alpha > 0.5
    ref = mask_cincin(alpha, lebar_cincin) if acuan == "cincin" else ~obj
    mu_f, sd_f = statistik(lab_f, obj)
    mu_b, sd_b = statistik(lab_b, ref)
    lab_baru = (lab_f - mu_f) * (sd_b / sd_f) + mu_b
    lab_out = kekuatan * lab_baru + (1 - kekuatan) * lab_f
    return dari_lab(lab_out)


def statistik_latar_asal(img, alpha, lebar_cincin=40):
    """mean/std Lab latar di sekitar objek pada foto ASAL (sebelum dipindah)."""
    return statistik(ke_lab(img), _cincin_aman(alpha, lebar_cincin))


def _cincin_aman(alpha, lebar):
    """Cincin latar; jika terlalu kecil (objek menempel tepi foto) pakai seluruh latar."""
    m = mask_cincin(alpha, lebar)
    return m if m.sum() >= 100 else ~(alpha > 0.5)


def harmonisasi_latar(F, alpha, B, stat_asal, kekuatan=1.0, lebar_cincin=40, batas_rasio=(0.5, 2.0)):
    """Varian: pindahkan PERUBAHAN CAHAYA latar asal -> latar baru, bukan warna latar.

    Versi harmonisasi_lab menyamakan statistik objek dengan statistik latar, sehingga
    objek yang memang berbeda warna dari latarnya (mawar merah di meja putih) ikut
    berubah warna. Di sini objek dianggap disinari cahaya yang sama dengan latar
    asalnya, jadi yang ditransfer hanya selisih latar asal -> latar baru:

        F'_c = (F_c - mu_asal,c) * (sigma_baru,c / sigma_asal,c) + mu_baru,c

    mu/sigma_asal: cincin latar di foto FG asli; mu/sigma_baru: cincin latar di BG
    tempat objek diletakkan. Rasio sigma dibatasi `batas_rasio` supaya latar asal
    yang sangat polos (sigma kecil) tidak memperbesar kontras objek berlebihan.
    """
    mu_s, sd_s = stat_asal
    mu_t, sd_t = statistik(ke_lab(B), _cincin_aman(alpha, lebar_cincin))
    rasio = np.clip(sd_t / sd_s, *batas_rasio)
    lab_f = ke_lab(F)
    lab_baru = (lab_f - mu_s) * rasio + mu_t
    lab_out = kekuatan * lab_baru + (1 - kekuatan) * lab_f
    return dari_lab(lab_out)
