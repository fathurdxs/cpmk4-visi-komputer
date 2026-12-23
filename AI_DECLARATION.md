# AI Usage Declaration: Tugas CPMK 4
Muhammad Fathur Aziz, 5054241043

| Kolom | Isi |
|---|---|
| Alat | Claude Opus 5.5 dan Opus 5.6 (Anthropic), lewat Claude Code (aplikasi desktop) |
| Tujuan | Membaca PDF ketentuan, menghitung penugasan NRP, menulis kerangka kode pipeline Track M (matting, compositing, harmonization, metrik, ablation, run_all, demo) dan templat dokumen, menguji kode pada citra sintetis, membuat Google Form survei, menulis catatan logbook, dan menyusun PPT |
| Prompt utama | "lihat folder Tugas-4 disitu ada ketentuan penugasan, bisakah kamu bantu"; "aku udah nambahkan nrp yang kurang dan skenario yang kreatin, sepertinya itu dulu untuk progress minggu ini, bisakah kamu kerjakan" |
| Bagian dari AI | `src/*.py` (termasuk `src/acuan.py`: penyelarasan foto acuan), `demo.py`, `main.ipynb`, `run_all.py`, `scripts/*.py` (termasuk alat `gambar_trimap.py`, `anotasi_gt.py`, dan `buat_form_survei.py`; trimap dan GT tetap saya gambar sendiri), `requirements.txt`, kerangka `README.md`, templat `LOGBOOK.md` dan `HIPOTESIS.md` (hanya judul dan pertanyaan pemandu), entri kegiatan di `LOGBOOK.md`, serta susunan, teks, dan catatan pembicara PPT di `presentasi/` (kecuali slide 10–12: hipotesis vs. hasil dan kasus gagal) |
| Yang saya ubah | Ketentuan trimap yang keliru dari model AI saya |

Bagian yang **tidak** dibuat AI: semua foto data, trimap dan anotasi alpha GT, isi HIPOTESIS.md, analisis kasus gagal, perbandingan hipotesis vs. hasil, dan jawaban responden survei.

