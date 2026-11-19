from app import app
from models import Sesi
from penilaian import hitung_nilai

with app.app_context():
    for sesi in Sesi.query.all():
        skor, maksimal = hitung_nilai(sesi.siswa_id, sesi.ujian_id)
        status = "selesai" if sesi.selesai else "belum selesai"
        print(f"{sesi.siswa.nis} {sesi.siswa.nama} | {sesi.ujian.judul} | {skor:g}/{maksimal:g} | {status}")