# Tugas CPMK 4: Matting & Compositing (Track M)

**Muhammad Fathur Aziz, 5054241043** · EA234503 Visi Komputer · Tenggat 23 Desember 2026, 23.59 WIB

## Penugasan NRP

NRP 505424**1043** → tiga digit terakhir D3 = 0, D2 = 4, D1 = 3

| Digit | Aturan | Nilai | Yang dikerjakan |
|---|---|---|---|
| D1 = 3 | ganjil → Track M | Track M | Ekstraksi alpha matte, alpha blending (feathering) sebagai baseline, harmonization (mean & std per kanal Lab) |
| D2 = 4 | 4 mod 3 = 1 | Poisson | Metode blending kedua: Poisson blending `cv2.seamlessClone(..., cv2.NORMAL_CLONE)` |
| D3 = 0 | 0 mod 2 = 0 | Closed-form | Closed-form matting (pymatting, Levin dkk. 2008) dengan **trimap buatan sendiri** |

Jadi yang dibandingkan: **feathering vs. alpha compositing (matte closed-form) vs. Poisson NORMAL_CLONE**, masing-masing dengan dan tanpa harmonization Lab.

## Cara menjalankan

```powershell
pip install -r requirements.txt
python scripts/unduh_bobot.py      # sekali saja: bobot LPIPS (AlexNet), supaya demo tidak butuh internet
python run_all.py                  # mereproduksi SEMUA tabel & gambar dari data/raw/ -> results/
```

Live demo (citra dan mask/trimap baru dari dosen):

```powershell
python demo.py --fg citra.jpg --mask mask.png --bg latar.jpg
python demo.py --fg citra.jpg --trimap trimap.png --bg latar.jpg --epsilon 1e-5 --sigma 10 --harm-kekuatan 0.5
```

Parameter yang bisa diubah saat demo (semua ada di `src/pipeline.py`, kelas `Param`):

| Argumen | Default | Pengaruh |
|---|---|---|
| `--band` | 10 | lebar band unknown jika trimap dibuat dari `--mask` |
| `--epsilon` | 1e-7 | regularisasi matting Laplacian: makin besar, alpha makin halus dan kabur |
| `--radius` | 1 | jendela lokal matting (1 berarti 3×3) |
| `--sigma` | 3 | sigma Gaussian feathering (baseline) |
| `--poisson-dilate` | 5 | pelebaran mask Poisson (piksel) |
| `--harm-kekuatan` | 1.0 | 0 = tanpa harmonization, 1 = statistik Lab objek disamakan penuh dengan latar |
| `--harm-acuan` | cincin | `cincin` = latar di sekitar objek, `global` = seluruh latar |
| `--pos-x --pos-y --tinggi` | 0.5 0.95 0.5 | posisi tengah-bawah dan tinggi objek di latar (pecahan) |
| `--max-side` | 800 | ukuran kerja; closed-form makin lambat untuk citra besar |
| `--ref` | – | foto acuan, untuk menghitung PSNR/SSIM/LPIPS |

Keluaran demo ada di `results/demo/`: `grid_komposit.png` (semua metode + zoom), `grid_matte.png`, `alpha.png`, dan `ringkasan.json`.

## Struktur repositori

```
run_all.py            satu perintah untuk semua eksperimen (seed 4043)
demo.py               pipeline CLI untuk live demo
src/matting.py        trimap, closed-form matting, estimasi foreground
src/compositing.py    penempatan objek, feathering, persamaan compositing, Poisson NORMAL_CLONE
src/harmonize.py      transfer mean/std per kanal Lab (Reinhard)
src/metrics.py        SAD/MSE alpha, PSNR/SSIM/LPIPS, selisih statistik Lab
src/viz.py, exif.py   grid + zoom, grafik ablation, tabel EXIF, kolase
scripts/              siapkan_data.py (ukuran kerja, crop GT, cek trimap), unduh_bobot.py
data/raw/             foto asli + frame NRP (EXIF utuh, bukan lewat aplikasi pesan)
data/anotasi/         trimap/mask buatan sendiri, crop alpha GT, gt_alpha.csv
data/scenes.csv       daftar skenario compositing
data/survei_suara.csv suara responden survei subjektif
results/              tabel, gambar, RINGKASAN.md (dibuat ulang oleh run_all.py)
HIPOTESIS.md  LOGBOOK.md  AI_DECLARATION.md
```

## Alur kerja data

1. Salin foto asli (dari kabel/AirDrop/Google Drive "original", **bukan** WhatsApp) ke `data/raw/`. Frame NRP diberi nama `<nama>_nrp.<ext>`.
2. `python scripts/siapkan_data.py kerja` → `data/kerja/*.png` pada ukuran kerja (800 px). Gambar trimap di atasnya (GIMP/Krita/Photopea): hitam = BG, abu-abu 128 = unknown, putih = FG. Simpan di `data/anotasi/trimap_XX.png`. Jika ada, simpan juga mask biner `mask_XX.png` (untuk ablation band).
3. `python scripts/siapkan_data.py cek raw/foto_01.jpg anotasi/trimap_01.png` → persentase dan overlay trimap.
4. Ground truth alpha (minimal 2 crop 200×200): `python scripts/siapkan_data.py crop raw/foto_01.jpg X Y`, lalu anotasi alpha di crop tersebut dengan teliti dan simpan sebagai `data/anotasi/gt_foto_01_X_Y.png`. Tambahkan barisnya di `data/anotasi/gt_alpha.csv`.
5. Isi `data/scenes.csv`, lalu jalankan `python run_all.py`.
6. Survei: kirim `results/survei/<scene>_A/B/C.jpg` ke minimal 5 responden (urutan sudah diacak; **jangan** tunjukkan `kunci_JANGAN_DITUNJUKKAN.csv`). Catat jawaban di `data/survei_suara.csv`, lalu jalankan `run_all.py` lagi.

## Data personal

Ketentuan Track M: minimal 10 foto, masing-masing dengan 1 frame NRP (kertas NRP + tanggal, di lokasi yang sama).

| No | Berkas | Isi | Lokasi | Kondisi sulit |
|---|---|---|---|---|
| 1 | | | | tepi halus |
| 2 | | | | tepi halus |
| 3 | | | | beda cahaya (dalam ruangan) |
| 4 | | | | beda cahaya (luar ruangan) |
| 5 | | latar acuan tanpa objek | | – |
| 6 | | acuan: objek di lokasi yang sama, posisi kamera sama | | – |
| … | | | | |

## Pernyataan izin

> (Isi sendiri.) Contoh: Semua foto dipotret sendiri oleh saya pada tanggal … di … . Tidak ada orang lain yang tampak di foto. / Orang yang tampak di foto X, yaitu …, telah memberi izin untuk fotonya dipakai dalam tugas ini pada tanggal … .

Catatan privasi: EXIF asli dari HP dapat berisi koordinat GPS. Ketentuan tugas meminta EXIF utuh, jadi sebaiknya repositori dibuat **privat** dan dosen ditambahkan sebagai kolaborator. `results/tables/exif.csv` hanya mencatat ada/tidaknya GPS, tanpa koordinat.

## Data eksternal

Data dari internet, dataset publik, atau AI hanya dipakai sebagai pembanding dan namanya diawali `ext_`.
