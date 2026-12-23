# AI Usage Declaration: Tugas CPMK 4
Muhammad Fathur Aziz, 5054241043

| Kolom | Isi |
|---|---|
| Alat | Claude Opus 5.5 dan Opus 5.6 (Anthropic), lewat Claude Code (aplikasi desktop) |
| Tujuan | Membaca PDF ketentuan, menghitung penugasan NRP, menulis kerangka kode pipeline Track M (matting, compositing, harmonization, metrik, ablation, run_all, demo) dan templat dokumen, menguji kode pada citra sintetis, membuat Google Form survei, menulis catatan logbook, dan menyusun PPT |
| Prompt utama | "lihat folder Tugas-4 disitu ada ketentuan penugasan, bisakah kamu bantu"; "aku udah nambahkan nrp yang kurang dan skenario yang kreatin, sepertinya itu dulu untuk progress minggu ini, bisakah kamu kerjakan" |
| Bagian dari AI | `src/*.py` (termasuk `src/acuan.py`: penyelarasan foto acuan), `demo.py`, `main.ipynb`, `run_all.py`, `scripts/*.py` (termasuk alat `gambar_trimap.py`, `anotasi_gt.py`, dan `buat_form_survei.py`; trimap dan GT tetap saya gambar sendiri), `requirements.txt`, kerangka `README.md`, templat `LOGBOOK.md` dan `HIPOTESIS.md` (hanya judul dan pertanyaan pemandu), entri kegiatan di `LOGBOOK.md`, serta susunan, teks, dan catatan pembicara PPT di `presentasi/` (kecuali slide 10–12: hipotesis vs. hasil dan kasus gagal) |
| Yang saya ubah | (isi sendiri: apa yang diperbaiki/ditulis ulang dan alasannya) |

Bagian yang **tidak** dibuat AI: semua foto data, trimap dan anotasi alpha GT, isi HIPOTESIS.md, analisis kasus gagal, perbandingan hipotesis vs. hasil, dan jawaban responden survei.

## Contoh saran AI yang salah dan cara memperbaikinya

### Kasus 1: `run_all.py` crash karena urutan import (terjadi 2026-12-14)
- **Kode AI**: `torch` baru di-import di dalam fungsi `set_seed()`, setelah `cv2`, `pymatting` (numba), dan `scikit-image` dimuat.
- **Gejala**: `OSError: [WinError 1114] A dynamic link library (DLL) initialization routine failed ... c10.dll`, padahal `demo.py` (yang memuat torch belakangan, hanya untuk LPIPS) tidak pernah sampai ke baris itu sehingga tidak error.
- **Cara mendeteksi**: menjalankan `run_all.py` pada data uji sintetis sebelum dipakai untuk data asli.
- **Perbaikan**: `import torch` dipindah ke baris paling atas `run_all.py` dan `demo.py` (sebelum cv2/numba), dengan komentar penjelasan. Masalah yang sama pernah terjadi di Tugas 3.

### Kasus 2: foto arsip ikut terhitung sebagai data (terjadi 2026-12-16)
- **Kode AI**: `daftar_foto()` di `src/exif.py` mencari foto secara rekursif di `data/raw/`, sehingga foto lama di `data/raw/_lama/` (yang sudah diganti) ikut diproses.
- **Gejala**: `siapkan_data.py kerja` mengekspor IMG_5392–5394 yang seharusnya tidak dipakai. Jika tidak ketahuan, tabel EXIF dan kolase "10 foto + frame NRP" akan berisi foto yang tidak valid.
- **Cara mendeteksi**: membaca daftar keluaran skrip dan membandingkannya dengan isi folder.
- **Perbaikan**: subfolder berawalan `_` dilewati, dan `data/raw/_lama/` dimasukkan ke `.gitignore`.

### Kasus 3: harmonization mengubah warna asli objek (terjadi 2026-12-21)
- **Kode AI**: `harmonisasi_lab()` di `src/harmonize.py` menyamakan mean/std Lab *objek* dengan mean/std *latar di sekitarnya*. AI menganggap ini sudah benar karena sesuai rumus pada ketentuan.
- **Gejala**: setelah `run_all.py` pertama kali dijalankan pada data asli, mawar merah berubah menjadi putih/abu-abu dan boneka oranye menjadi abu-abu (`results/figures/grid_s01_mawar.png`, `grid_s03_boneka.png`). PSNR semua metode `+harm` justru turun ±0,6–1,0 dB dibanding tanpa harmonization.
- **Cara mendeteksi**: melihat grid hasil, bukan hanya tabel selisih Lab (tabel Lab justru terlihat "berhasil" karena selisihnya hampir 0).
- **Perbaikan**: ditambahkan varian `harmonisasi_latar()` (`+harm_latar`) yang hanya memindahkan perubahan cahaya dari latar asal ke latar baru. Versi lama tetap dipertahankan sebagai pembanding.
