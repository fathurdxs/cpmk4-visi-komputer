# Tugas CPMK 4: Matting & Compositing (Track M)

**Muhammad Fathur Aziz, 5054241043** · EA234503 Visi Komputer · Tenggat 23 Desember 2026, 23.59 WIB

## Penugasan NRP

NRP 505424**1043** → tiga digit terakhir D3 = 0, D2 = 4, D1 = 3

| Digit | Aturan | Nilai | Yang dikerjakan |
|---|---|---|---|
| D1 = 3 | ganjil → Track M | Track M | Ekstraksi alpha matte, alpha blending (feathering) sebagai baseline, harmonization (mean & std per kanal Lab) |
| D2 = 4 | 4 mod 3 = 1 | Poisson | Metode blending kedua: Poisson blending `cv2.seamlessClone(..., cv2.NORMAL_CLONE)` |
| D3 = 0 | 0 mod 2 = 0 | Closed-form | Closed-form matting (pymatting, Levin dkk. 2008) dengan **trimap buatan sendiri** |

Jadi yang dibandingkan: **feathering vs. alpha compositing (matte closed-form) vs. Poisson NORMAL_CLONE**, masing-masing tanpa harmonization, dengan harmonization Lab `+harm` (statistik objek disamakan dengan latar di sekitarnya, sesuai rumus Reinhard pada ketentuan), dan dengan varian `+harm_latar` (statistik latar asal di foto FG dipindahkan ke latar baru, sehingga warna asli objek dipertahankan). Total 9 metode.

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
| `--harm-kekuatan` | 1.0 | 0 = tanpa harmonization, 1 = penuh (berlaku untuk `+harm` dan `+harm_latar`) |
| `--harm-acuan` | cincin | `cincin` = latar di sekitar objek, `global` = seluruh latar |
| `--pos-x --pos-y --tinggi` | 0.5 0.95 0.5 | posisi tengah-bawah dan tinggi objek di latar (pecahan) |
| `--max-side` | 800 | ukuran kerja; closed-form makin lambat untuk citra besar |
| `--ref` | – | foto acuan, untuk menghitung PSNR/SSIM/LPIPS |

Keluaran demo ada di `results/demo/`: `grid_komposit.png` (semua metode + zoom), `grid_matte.png`, `alpha.png`, dan `ringkasan.json`.

## Struktur repositori

```
run_all.py            satu perintah untuk semua eksperimen (seed 4043)
demo.py               pipeline CLI untuk live demo
main.ipynb            notebook live demo + hasil, hipotesis, dan kasus gagal (memakai fungsi di src/)
src/matting.py        trimap, closed-form matting, estimasi foreground
src/compositing.py    penempatan objek, feathering, persamaan compositing, Poisson NORMAL_CLONE
src/harmonize.py      transfer mean/std per kanal Lab (Reinhard): objek -> latar (+harm) dan latar asal -> latar baru (+harm_latar)
src/metrics.py        SAD/MSE alpha, PSNR/SSIM/LPIPS, selisih statistik Lab
src/viz.py, exif.py   grid + zoom, grafik ablation, tabel EXIF, kolase
scripts/              gambar_trimap.py (trimap), anotasi_gt.py (GT alpha manual), siapkan_data.py (ukuran kerja, cek trimap), buat_form_survei.py (Google Form survei), unduh_bobot.py
data/raw/             foto asli + frame NRP (EXIF utuh, bukan lewat aplikasi pesan)
data/anotasi/         trimap/mask buatan sendiri, crop alpha GT, gt_alpha.csv
data/scenes.csv       daftar skenario compositing
data/survei_suara.csv suara responden survei subjektif
results/              tabel, gambar, RINGKASAN.md (dibuat ulang oleh run_all.py)
HIPOTESIS.md  LOGBOOK.md  AI_DECLARATION.md
```

## Alur kerja data

1. Salin foto asli ke `data/raw/` lewat Google Drive (file asli HEIC) atau kabel/AirDrop, **bukan** WhatsApp. Nama berkas asli iPhone (`IMG_xxxx`) dipertahankan; pasangan foto dan frame NRP dicatat di tabel *Data personal*. Foto lama yang diganti disimpan di `data/raw/_lama/` (diabaikan pipeline dan Git).
2. Gambar trimap sendiri dengan mouse:
   `python scripts/gambar_trimap.py raw/IMG_5386.HEIC anotasi/trimap_5386.png`
   (1 = FG putih, 2 = unknown abu-abu, 3 = BG hitam, klik kanan = isi area, `[` `]` ukuran kuas, `z` undo, `s` simpan). Bagian bening/transparan dan tepi halus diberi abu-abu.
3. Cek trimap: `python scripts/siapkan_data.py cek raw/IMG_5386.HEIC anotasi/trimap_5386.png` → persentase dan overlay.
4. Ground truth alpha (minimal 2 crop 200×200), dianotasi manual: `python scripts/anotasi_gt.py s03_boneka` → pilih kotak dengan mouse (kuning = wilayah unknown tempat SAD/MSE dihitung), lalu cat alpha pada crop yang diperbesar 4× (`0`–`4` = alpha 0/0,25/0,5/0,75/1, `h` kuas lembut untuk bulu, `v` ganti tampilan, `s` simpan). Nilai awalnya diambil dari trimap, bukan dari hasil closed-form, supaya GT tidak berasal dari metode yang dinilai. Alat ini otomatis menyimpan `data/anotasi/gt_*.png` dan mencatat barisnya di `gt_alpha.csv`.
5. Tulis dan commit `HIPOTESIS.md`, **baru** jalankan `python run_all.py`. Scene yang trimap-nya belum ada dilewati otomatis.
6. Survei: kirim `results/survei/<scene>_A/B/C.jpg` ke minimal 5 responden (urutan sudah diacak; **jangan** tunjukkan `kunci_JANGAN_DITUNJUKKAN.csv`). `python scripts/buat_form_survei.py` membuat skrip Google Apps Script (`form_survei.gs`) yang menyusun Google Form-nya dan mengambil jawabannya. Catat jawaban di `data/survei_suara.csv`, lalu jalankan `run_all.py` lagi.

Foto latar dan foto acuan dipotret dengan HP genggam, jadi `run_all.py` menyelaraskan acuan ke latar dengan homography (ORB + RANSAC, `src/acuan.py`) sebelum PSNR/SSIM/LPIPS dihitung. Jika `pos_x` di `scenes.csv` dikosongkan, posisi dan tinggi objek diambil dari letak objek di foto acuan. Besar geseran kamera dicatat di `results/tables/penyelarasan_acuan.csv`.

## Data personal

Ketentuan Track M: minimal 10 foto, masing-masing dengan 1 frame NRP (kertas NRP + tanggal, di lokasi yang sama). Total 12 foto utama (4 skenario × objek/latar/acuan) + 13 frame NRP = 25 berkas HEIC. Semua foto: iPhone 16, lensa utama 1× (kecuali IMG_5389, IMG_5531–5533 yang 0.5×; latar dan acuan setiap skenario selalu 1× dari posisi HP yang sama). s01–s02 dipotret 16 Desember 2026, s03–s04 dipotret 21 Desember 2026. Kolase: `results/figures/kolase_data.png`, EXIF: `results/tables/exif.csv`.

| Scene | Peran | Foto | Frame NRP | Isi | Lokasi / cahaya |
|---|---|---|---|---|---|
| s01_mawar | objek (FG) | IMG_5386 | IMG_5410 | bunga kain dalam gelas plastik bening | kamar, lampu redup (ISO 2500), rata-rata L* ≈ 44 |
| s01_mawar | latar (BG) | IMG_5400 | IMG_5402 | meja marmer kosong | ruang tengah, lampu terang, L* ≈ 63 |
| s01_mawar | acuan | IMG_5399 | IMG_5401 | bunga yang sama di meja marmer, posisi HP sama | ruang tengah |
| s02_kreatin | objek (FG) | IMG_5403 | IMG_5389 | toples kreatin | meja kamar, L* ≈ 62 |
| s02_kreatin | latar (BG) | IMG_5407 | IMG_5409 | pagar/railing kosong | lorong kos, L* ≈ 61 |
| s02_kreatin | acuan | IMG_5406 | IMG_5408 | toples yang sama di pagar, posisi HP sama | lorong kos |
| s03_boneka | objek (FG) | IMG_5529 | IMG_5530 | boneka naga berbulu | meja kamar, latar layar monitor, L* ≈ 51, b* ≈ 12 (lebih hangat) |
| s03_boneka | latar (BG) | IMG_5526 | IMG_5528 | rak putih tanpa boneka | rak kamar, L* ≈ 61, b* ≈ 3 |
| s03_boneka | acuan | IMG_5525 | IMG_5527 | boneka yang sama di rak, posisi HP sama | rak kamar |
| s04_cup | objek (FG) | IMG_5531 | IMG_5532, IMG_5533 | cup takar beras plastik bening | meja kamar (lensa 0.5×), L* ≈ 60 |
| s04_cup | latar (BG) | IMG_5536 | IMG_5537 | kotak keyboard kosong | L* ≈ 58 |
| s04_cup | acuan | IMG_5534 | IMG_5535 | cup yang sama di atas kotak, posisi HP sama | |

Penyelarasan latar ↔ acuan (ORB + RANSAC, ukuran 600×800): s03 2242 inlier, geser 0,5 px; s04 1181 inlier, geser 2,5 px.

Status kondisi sulit (wajib Track M):
- Tepi halus ≥ 2: kelopak + tangkai bunga (s01) ✔, bulu boneka (s03) ✔.
- Objek transparan / kasus gagal yang disengaja: cup bening (s04) dan gelas plastik pada s01.
- Pasangan beda cahaya nyata ≥ 2: s01 (L* 44 → 63) dan s03 (L* 51 → 61, b* 12 → 3) beda kecerahan dan warna, tetapi keempatnya foto dalam ruangan malam dengan lampu. s02 dan s04 cahayanya hampir sama (kasus kontrol). **Belum ada** pasangan dalam vs. luar atau siang vs. malam seperti contoh di ketentuan.

## Pernyataan izin

> (Isi sendiri.) Contoh: Semua foto dipotret sendiri oleh saya pada tanggal … di … . Tidak ada orang lain yang tampak di foto. / Orang yang tampak di foto X, yaitu …, telah memberi izin untuk fotonya dipakai dalam tugas ini pada tanggal … .

Catatan privasi: EXIF asli dari HP dapat berisi koordinat GPS. Ketentuan tugas meminta EXIF utuh, jadi sebaiknya repositori dibuat **privat** dan dosen ditambahkan sebagai kolaborator. `results/tables/exif.csv` hanya mencatat ada/tidaknya GPS, tanpa koordinat.

## Data eksternal

Data dari internet, dataset publik, atau AI hanya dipakai sebagai pembanding dan namanya diawali `ext_`.
