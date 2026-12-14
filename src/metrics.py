"""Metrik evaluasi kuantitatif.

- SAD, MSE alpha matte di wilayah unknown trimap (vs. anotasi manual)
- PSNR, SSIM, LPIPS citra komposit (vs. foto acuan objek yang benar-benar dipotret di lokasi)
- Selisih statistik warna Lab FG vs. BG (sebelum/sesudah harmonization)
"""
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from .harmonize import ke_lab, mask_cincin, statistik

_LPIPS = None


def sad_mse(alpha, alpha_gt, wilayah):
    """SAD = sum |alpha - gt| ; MSE = mean (alpha - gt)^2, hanya pada wilayah (bool)."""
    d = alpha[wilayah] - alpha_gt[wilayah]
    if d.size == 0:
        return float("nan"), float("nan")
    return float(np.abs(d).sum()), float((d**2).mean())


def psnr_ssim(a, b):
    """PSNR (dB) dan SSIM dua citra RGB float [0,1]."""
    psnr = peak_signal_noise_ratio(b, a, data_range=1.0)
    ssim = structural_similarity(b, a, channel_axis=2, data_range=1.0)
    return float(psnr), float(ssim)


def lpips_dist(a, b):
    """LPIPS (AlexNet). Lebih kecil = lebih mirip secara persepsi.

    Bobot jaringan diunduh otomatis oleh paket lpips/torchvision pada
    pemakaian pertama (tidak di-commit ke repositori).
    """
    global _LPIPS
    import torch

    if _LPIPS is None:
        import lpips

        _LPIPS = lpips.LPIPS(net="alex", verbose=False).eval()

    def t(x):  # HWC [0,1] -> 1CHW [-1,1]
        return torch.from_numpy(x.transpose(2, 0, 1)).unsqueeze(0).float() * 2 - 1

    with torch.no_grad():
        return float(_LPIPS(t(a), t(b)).item())


def metrik_citra(hasil, acuan, box=None):
    """PSNR/SSIM/LPIPS pada seluruh citra dan (jika box diberikan) di sekitar objek."""
    out = {}
    psnr, ssim = psnr_ssim(hasil, acuan)
    out.update(psnr=psnr, ssim=ssim, lpips=lpips_dist(hasil, acuan))
    if box is not None:
        x0, y0, x1, y1 = box
        a, b = hasil[y0:y1, x0:x1], acuan[y0:y1, x0:x1]
        if min(a.shape[:2]) >= 7:  # SSIM butuh jendela 7x7
            p, s = psnr_ssim(a, b)
            out.update(psnr_obj=p, ssim_obj=s, lpips_obj=lpips_dist(a, b))
    return out


def selisih_lab(komposit, alpha, lebar_cincin=40):
    """|mean_FG - mean_BG| dan |std_FG - std_BG| per kanal L, a, b.

    FG = piksel objek (alpha > 0.5) pada komposit, BG = cincin latar di sekitarnya.
    Semakin kecil -> statistik warna objek makin mirip latar di sekitarnya.
    """
    lab = ke_lab(komposit)
    mu_f, sd_f = statistik(lab, alpha > 0.5)
    mu_b, sd_b = statistik(lab, mask_cincin(alpha, lebar_cincin))
    out = {}
    for i, c in enumerate("Lab"):
        out[f"dmean_{c}"] = float(abs(mu_f[i] - mu_b[i]))
        out[f"dstd_{c}"] = float(abs(sd_f[i] - sd_b[i]))
    return out
