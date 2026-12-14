# Hipotesis: Tugas CPMK 4 (Track M)
Muhammad Fathur Aziz, 5054241043

> **Wajib ditulis sendiri dan di-commit SEBELUM `run_all.py` dijalankan pada data asli.** Tanggal commit menjadi bukti.
> Perbandingan hipotesis vs. hasil juga wajib ditulis sendiri (kebijakan AI pada ketentuan tugas).

Tanggal ditulis: 

## H1: Matting (closed-form vs. mask biner/feathering)
Pada wilayah unknown (rambut/daun/bulu), metode mana yang SAD/MSE-nya lebih kecil? Kapan closed-form bisa gagal (petunjuk: asumsi color line model, warna FG ≈ BG)?

## H2: Blending (feathering vs. alpha compositing vs. Poisson NORMAL_CLONE)
Metode mana yang paling realistis (PSNR/SSIM/LPIPS terhadap foto acuan dan survei)? Pada kondisi apa Poisson unggul atau gagal (petunjuk: beda pencahayaan besar, latar bertekstur di sekitar tepi mask)?

## H3: Harmonization Lab
Apakah selisih mean/std Lab mengecil setelah harmonization? Apakah hasilnya selalu tampak lebih realistis?

## H4: Ablation (tulis prediksi bentuk grafiknya)
- epsilon 1e-7 → 1e-3: 
- lebar band trimap 3 → 40 px: 
- sigma feathering 0 → 25: 
- kekuatan harmonization 0 → 1: 

---

## Hipotesis vs. hasil (diisi SETELAH eksperimen, ditulis sendiri)

| Hipotesis | Prediksi | Hasil (angka dari results/) | Benar/salah | Mengapa |
|---|---|---|---|---|
| H1 | | | | |
| H2 | | | | |
| H3 | | | | |
| H4 | | | | |
