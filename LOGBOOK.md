# Logbook: Tugas CPMK 4 (Matting & Compositing)
Muhammad Fathur Aziz, 5054241043

Isi setiap kali bekerja, termasuk percobaan yang gagal. Ketentuan: harus ada progres di minggu ke-16 (minggu depan).

| Tanggal | Apa yang dicoba | Hasil singkat | Keputusan berikutnya |
|---|---|---|---|
| 2026-12-14 | Membaca ketentuan dan menghitung penugasan NRP: D1 = 3 → Track M, D2 = 4 → Poisson NORMAL_CLONE, D3 = 0 → closed-form matting + trimap sendiri. Menyiapkan kerangka kode dengan bantuan AI (Claude), lihat AI_DECLARATION.md | Pipeline (`demo.py`, `run_all.py`) berjalan pada citra **sintetis** uji (bukan data tugas): closed-form ±4 s untuk citra 640×480 di CPU | Menulis HIPOTESIS.md dan commit sebelum eksperimen; memotret 10 foto + frame NRP |
| 2026-12-16 | Memotret skenario mawar dan kreatin di kos (00.39–01.18). Percobaan pertama pasangan latar/acuan mawar gagal: acuan pakai lensa 0.5×, latar pakai 1× → sudut pandang beda. Diulang dengan lensa 1× dan HP diam | Foto diunduh dari Google Drive (HEIC asli, EXIF + GPS utuh). Geseran kamera latar vs. acuan: mawar ±5 px, kreatin ±7 px (pada 600×800). Kreatin: kecerahan kamar dan lorong hampir sama (L* 62 vs 61) | Foto lama dipindah ke `data/raw/_lama/`. Ditambahkan penyelarasan acuan (homography ORB + RANSAC) dan posisi objek otomatis dari acuan, supaya PSNR/SSIM tidak menghukum geseran kamera. Dibuat alat gambar trimap. Berikutnya: menulis HIPOTESIS.md, menggambar trimap s01 & s02, anotasi 2 crop GT, memotret boneka (siang → malam) |
|  |  |  |  |

## Kasus gagal (minimal 3, ditulis sendiri)

### Kasus 1
- Gambar + zoom: `results/...`
- Penyebab (rujuk teori, misalnya ghosting, color bleeding, color line model):
- Usulan perbaikan:

### Kasus 2
- Gambar + zoom:
- Penyebab:
- Usulan perbaikan:

### Kasus 3
- Gambar + zoom:
- Penyebab:
- Usulan perbaikan:
