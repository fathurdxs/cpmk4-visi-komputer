# AI Usage Declaration: Tugas CPMK 4
Muhammad Fathur Aziz, 5054241043

| Kolom | Isi |
|---|---|
| Alat | Claude Opus 5.5 (Anthropic), lewat Claude Code (aplikasi desktop) |
| Tujuan | Membaca PDF ketentuan, menghitung penugasan NRP, menulis kerangka kode pipeline Track M (matting, compositing, harmonization, metrik, ablation, run_all, demo) dan templat dokumen, serta menguji kode pada citra sintetis |
| Prompt utama | "lihat folder Tugas-4 disitu ada ketentuan penugasan, bisakah kamu bantu" |
| Bagian dari AI | `src/*.py`, `demo.py`, `run_all.py`, `scripts/*.py`, `requirements.txt`, kerangka `README.md`, templat `LOGBOOK.md` dan `HIPOTESIS.md` (hanya judul dan pertanyaan pemandu) |
| Yang saya ubah | (isi sendiri: apa yang diperbaiki/ditulis ulang dan alasannya) |

Bagian yang **tidak** dibuat AI: semua foto data, trimap dan anotasi alpha GT, isi HIPOTESIS.md, analisis kasus gagal, perbandingan hipotesis vs. hasil, dan survei responden.

## Contoh saran AI yang salah dan cara memperbaikinya

### Kasus 1: `run_all.py` crash karena urutan import (terjadi 2026-12-14)
- **Kode AI**: `torch` baru di-import di dalam fungsi `set_seed()`, setelah `cv2`, `pymatting` (numba), dan `scikit-image` dimuat.
- **Gejala**: `OSError: [WinError 1114] A dynamic link library (DLL) initialization routine failed ... c10.dll`, padahal `demo.py` (yang memuat torch belakangan, hanya untuk LPIPS) tidak pernah sampai ke baris itu sehingga tidak error.
- **Cara mendeteksi**: menjalankan `run_all.py` pada data uji sintetis sebelum dipakai untuk data asli.
- **Perbaikan**: `import torch` dipindah ke baris paling atas `run_all.py` dan `demo.py` (sebelum cv2/numba), dengan komentar penjelasan. Masalah yang sama pernah terjadi di Tugas 3.

### Kasus 2: (tambahkan sendiri jika menemukan saran AI lain yang salah)
