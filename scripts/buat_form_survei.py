"""Membuat results/survei/form_survei.gs: skrip Google Apps Script yang membuat Google Form survei.

    python scripts/buat_form_survei.py

Gambar results/survei/<scene>_A/B/C.jpg ditanam (base64) di dalam skrip, jadi tidak perlu diunggah.
Tempel isinya di https://script.google.com, lalu jalankan:
  buatForm    : membuat form dan menampilkan tautannya di log
  ambilSuara  : menampilkan jawaban dalam format data/survei_suara.csv
Kunci metode (kunci_JANGAN_DITUNJUKKAN.csv) sengaja tidak dibaca dan tidak ikut masuk ke form.
"""
import base64
import json
import sys
from pathlib import Path

SURVEI = Path(__file__).resolve().parents[1] / "results" / "survei"

GS = r"""
function buatForm() {
  var form = FormApp.create('Survei: gambar mana yang paling realistis?');
  form.setDescription(
    'Survei tugas kuliah Visi Komputer (sekitar 2 menit).\n\n' +
    'Setiap bagian menampilkan 3 gambar (A, B, C) dari objek yang sama yang ditempel ke latar baru. ' +
    'Pilih satu yang paling terlihat seperti foto asli. Perhatikan tepi objek, warna, dan pencahayaannya.\n\n' +
    'Tidak ada jawaban benar atau salah. Nama dan email tidak diminta.');
  form.setCollectEmail(false);
  form.setProgressBar(true);
  SCENES.forEach(function (s, i) {
    if (i > 0) form.addPageBreakItem().setTitle('Bagian ' + (i + 1) + ' dari ' + SCENES.length);
    s.gambar.forEach(function (g) {
      var blob = Utilities.newBlob(Utilities.base64Decode(g.data), 'image/jpeg', 'gambar_' + (i + 1) + g.huruf + '.jpg');
      form.addImageItem().setTitle((i + 1) + '. Gambar ' + g.huruf).setImage(blob).setWidth(600);
    });
    form.addMultipleChoiceItem()
      .setTitle((i + 1) + '. Gambar mana yang paling realistis?')
      .setChoiceValues(s.gambar.map(function (g) { return 'Gambar ' + g.huruf; }))
      .setRequired(true);
  });
  PropertiesService.getScriptProperties().setProperty('FORM_ID', form.getId());
  Logger.log('Tautan untuk RESPONDEN: ' + form.getPublishedUrl());
  Logger.log('Tautan untuk EDIT (jangan disebar): ' + form.getEditUrl());
}

function ambilSuara() {
  var id = PropertiesService.getScriptProperties().getProperty('FORM_ID');
  if (!id) throw new Error('Jalankan buatForm dulu.');
  var form = FormApp.openById(id);
  var soal = form.getItems(FormApp.ItemType.MULTIPLE_CHOICE);
  var baris = ['scene,responden,pilihan'];
  form.getResponses().forEach(function (r, n) {
    soal.forEach(function (item, i) {
      var j = r.getResponseForItem(item);
      if (j) baris.push(SCENES[i].scene + ',R' + (n + 1) + ',' + String(j.getResponse()).replace('Gambar ', ''));
    });
  });
  Logger.log('Jumlah responden: ' + form.getResponses().length);
  Logger.log('\n' + baris.join('\n'));
}
"""


def main():
    scenes = {}
    for f in sorted(SURVEI.glob("*_[A-G].jpg")):
        scene, huruf = f.stem.rsplit("_", 1)
        scenes.setdefault(scene, []).append({"huruf": huruf, "data": base64.b64encode(f.read_bytes()).decode()})
    if not scenes:
        sys.exit("Belum ada gambar di results/survei/. Jalankan run_all.py dulu.")
    data = json.dumps([{"scene": s, "gambar": g} for s, g in scenes.items()], indent=1)
    out = SURVEI / "form_survei.gs"
    out.write_text(GS.strip() + "\n\nvar SCENES = " + data + ";\n", encoding="ascii", newline="\n")
    print(f"{out} ({out.stat().st_size / 1024:.0f} KB, {len(scenes)} pertanyaan)")


if __name__ == "__main__":
    main()
