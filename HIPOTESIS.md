# Hipotesis: Tugas CPMK 4 (Track M)
Muhammad Fathur Aziz, 5054241043

> **Wajib ditulis sendiri dan di-commit SEBELUM `run_all.py` dijalankan pada data asli.** Tanggal commit menjadi bukti.
> Perbandingan hipotesis vs. hasil juga wajib ditulis sendiri (kebijakan AI pada ketentuan tugas).

Tanggal ditulis: 21 Desember 2026

## H1: Matting (closed-form vs. mask biner/feathering)
Menurut saya, closed-form matting akan menghasilkan potongan gambar yang lebih bagus karena bisa mengikuti bentuk rambut, daun, dan bulu dengan lebih detail.

Mask biner mungkin menghasilkan pinggiran yang kasar, sedangkan feathering membuat pinggiran lebih halus tetapi terkadang terlihat blur.

Closed-form juga bisa gagal kalau warna objek dan background hampir sama, karena komputer akan sulit membedakan keduanya.

## H2: Blending (feathering vs. alpha compositing vs. Poisson NORMAL_CLONE)
Menurut saya, Poisson blending akan menghasilkan gambar yang paling terlihat nyata karena bisa menyesuaikan warna dan cahaya objek dengan background.

Namun, Poisson bisa gagal kalau background memiliki banyak tekstur atau pola yang rumit.

Alpha compositing bagus untuk menjaga warna asli objek, sedangkan feathering bagus untuk membuat pinggiran objek terlihat lebih halus.

## H3: Harmonization Lab
Menurut saya, setelah harmonization dilakukan, warna objek dan background akan menjadi lebih mirip.

Perbedaan mean dan std Lab juga akan menjadi lebih kecil.

Tetapi, kalau harmonization terlalu kuat, warna asli objek bisa berubah dan malah membuat gambar terlihat aneh.

Jadi, harmonization yang sedang mungkin akan menghasilkan gambar yang paling bagus.

## H4: Ablation (tulis prediksi bentuk grafiknya)
- epsilon 1e-7 → 1e-3: Menurut saya, epsilon yang terlalu kecil bisa membuat hasil kurang stabil. Kalau terlalu besar, detail gambar bisa hilang. Jadi, nilai epsilon di tengah mungkin menghasilkan hasil terbaik.

Prediksi grafik: Berbentuk huruf U.

- lebar band trimap 3 → 40 px: Menurut saya, trimap yang terlalu kecil akan membuat rambut atau bagian pinggir objek sulit terdeteksi. Kalau terlalu besar, komputer bisa salah menebak bagian objek.

Jadi, ukuran trimap sedang mungkin paling bagus.
- sigma feathering 0 → 25: Menurut saya, sigma kecil membuat pinggiran gambar masih terlihat kasar. Kalau sigma terlalu besar, gambar akan menjadi terlalu blur.

Jadi, sigma sedang mungkin menghasilkan gambar paling bagus.

- kekuatan harmonization 0 → 1: Menurut saya, semakin besar kekuatan harmonization, warna objek dan background akan jadi semakin mirip.

Tetapi, kalau terlalu kuat, warna asli objek bisa berubah terlalu banyak.

Jadi, kekuatan harmonization sedang mungkin paling bagus.

---

## Hipotesis vs. hasil (diisi SETELAH eksperimen, ditulis sendiri)

| Hipotesis | Prediksi | Hasil (angka dari results/) | Benar/salah | Mengapa |
|---|---|---|---|---|
| H1 | Closed-form lebih detail daripada mask biner dan feathering | SAD closed-form 551, feather 768, mask biner 636. Tapi MSE closed-form 0,0368, sedikit lebih tinggi dari feather 0,0364. | Sebagian benar | Closed-form menghasilkan SAD paling kecil, tetapi tidak unggul pada semua metrik. |
| H2 | Poisson terlihat paling nyata | Survei: feather 16 suara, Poisson 7 suara, CF +harm 5 suara. | Salah | Feather justru paling sering dipilih responden sebagai hasil paling realistis. |
| H3 | Selisih Lab mengecil; kekuatan sedang paling bagus | Selisih Lab turun dari 32,5; 10,5; 13,4 menjadi 0,6; 0,1; 0,1 pada +harm. Kekuatan 0,25 menghasilkan PSNR tertinggi untuk +harm, yaitu sekitar 19,98 dB. | Sebagian benar | Selisih Lab mengecil, tapi kekuatan harmonization yang terlalu besar justru menurunkan kualitas hasil. |
| H4 | Nilai tengah paling bagus; grafik epsilon berbentuk U | Epsilon relatif stabil sampai 1e-4 lalu SAD naik di 1e-3. PSNR feather naik seiring sigma, sedangkan LPIPS terbaik pada sigma 7. +harm terbaik pada 0,25, sementara +harm_latar mendekati terbaik pada 0,75. | Sebagian benar | Nilai tengah tidak selalu terbaik. Hasilnya bergantung pada parameter dan metrik yang digunakan. |
