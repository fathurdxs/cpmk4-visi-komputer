# Logbook: Tugas CPMK 4 (Matting & Compositing)
Muhammad Fathur Aziz, 5054241043

Isi setiap kali bekerja, termasuk percobaan yang gagal. Ketentuan: harus ada progres di minggu ke-16 (minggu depan).

| Tanggal | Apa yang dicoba | Hasil singkat | Keputusan berikutnya |
|---|---|---|---|
| 2026-12-14 | Membaca ketentuan dan menghitung penugasan NRP: D1 = 3 → Track M, D2 = 4 → Poisson NORMAL_CLONE, D3 = 0 → closed-form matting + trimap sendiri. Menyiapkan kerangka kode dengan bantuan AI (Claude), lihat AI_DECLARATION.md | Pipeline (`demo.py`, `run_all.py`) berjalan pada citra **sintetis** uji (bukan data tugas): closed-form ±4 s untuk citra 640×480 di CPU | Menulis HIPOTESIS.md dan commit sebelum eksperimen; memotret 10 foto + frame NRP |
| 2026-12-16 | Memotret skenario mawar dan kreatin di kos (00.39–01.18). Percobaan pertama pasangan latar/acuan mawar gagal: acuan pakai lensa 0.5×, latar pakai 1× → sudut pandang beda. Diulang dengan lensa 1× dan HP diam | Foto diunduh dari Google Drive (HEIC asli, EXIF + GPS utuh). Geseran kamera latar vs. acuan: mawar ±5 px, kreatin ±7 px (pada 600×800). Kreatin: kecerahan kamar dan lorong hampir sama (L* 62 vs 61) | Foto lama dipindah ke `data/raw/_lama/`. Ditambahkan penyelarasan acuan (homography ORB + RANSAC) dan posisi objek otomatis dari acuan, supaya PSNR/SSIM tidak menghukum geseran kamera. Dibuat alat gambar trimap. Berikutnya: menulis HIPOTESIS.md, menggambar trimap s01 & s02, anotasi 2 crop GT, memotret boneka (siang → malam) |
| 2026-12-21 | Menulis dan commit HIPOTESIS.md (21.29) sebelum eksperimen. Memotret skenario boneka berbulu (s03) dan cup beras bening (s04) di kamar kos (21.38–21.42), masing-masing objek/latar/acuan + frame NRP | 13 foto baru dari Google Drive (zip berisi duplikat "(1)" yang identik, tidak dipakai). Penyelarasan latar ↔ acuan sangat baik: s03 geser 0,5 px, s04 geser 2,5 px. Total sekarang 12 foto utama + 13 frame NRP | Menggambar trimap s01–s04, anotasi 2 crop GT, lalu menjalankan `run_all.py`. Pasangan beda cahaya masih semuanya dalam ruangan malam |
| 2026-12-21 | Menggambar trimap s01–s04 sendiri dengan `scripts/gambar_trimap.py` (unknown 3–5%), lalu menjalankan `run_all.py` pertama kali pada data asli | Selesai 143 s; closed-form rata-rata 0,43 s per foto. Poisson PSNR tertinggi (20,03 dB). Harmonization `+harm` membuat mawar dan boneka berubah warna menjadi putih/abu-abu dan menurunkan PSNR. Cup bening membawa tekstur kayu meja asal | Menambahkan varian harmonization `+harm_latar` (latar asal → latar baru); hasilnya PSNR tertinggi (20,31 dB) dan warna objek lebih terjaga (mawar tetap merah, tapi lebih kecokelatan). Berikutnya: anotasi 2 crop GT (SAD/MSE + ablasi epsilon), survei, analisis kasus gagal |
| 2026-12-22 | Anotasi GT alpha manual 2 crop 200×200 dengan `scripts/anotasi_gt.py` (alat dibuat dengan bantuan AI, dicat sendiri): boneka di (187, 235) dan mawar di (146, 170). Menjalankan ulang `run_all.py`. Membuat Google Form survei dengan bantuan AI (4 pertanyaan, urutan metode diacak) dan mulai menyebarkannya | **Percobaan pertama gagal**: nilai alpha di pita tepi banyak yang terbalik (sisi dalam 0,25, sisi luar 0,75), sehingga SAD closed-form 2420, lebih buruk dari feather 1921. Setelah GT dicat ulang: SAD rata-rata closed-form 609, mask biner 708, feather σ=3 789; MSE rata-rata feather 0,040, closed-form 0,046, mask biner 0,073. Ablasi epsilon hampir datar dari 1e-7 sampai 1e-4, SAD naik di 1e-3 | Kesalahan GT ketahuan saat dicek dengan bantuan AI (komposit di atas hijau dan sebaran nilai alpha); mulai sekarang GT dicek dulu sebelum angkanya dipakai; hasil dengan GT pertama dibuang. Di form, gambar sempat tidak muncul di browser seorang teman, normal setelah di-refresh. Berikutnya: mengumpulkan ≥5 responden, menulis kasus gagal dan tabel hipotesis vs hasil, PPT, video |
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
