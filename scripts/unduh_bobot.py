"""Unduh bobot pretrained yang dipakai evaluasi (tidak di-commit ke repositori).

Closed-form matting TIDAK memakai bobot pretrained. Satu-satunya jaringan adalah
LPIPS (AlexNet + lapisan linear) untuk metrik persepsi. Jalankan sekali sebelum
demo supaya tidak perlu internet saat demo:
    python scripts/unduh_bobot.py
"""
import torch  # noqa: F401  (Windows: import torch lebih dulu)
import lpips

if __name__ == "__main__":
    lpips.LPIPS(net="alex", verbose=True)
    print("Bobot LPIPS/AlexNet siap di cache torch hub.")
