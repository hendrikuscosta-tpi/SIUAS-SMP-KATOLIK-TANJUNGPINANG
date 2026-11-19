from app import app
from models import db, Ujian, Soal, Opsi

JODOH = ["Mancis", "Sendok", "Gelas", "Tisu", "Piring"]


def jodoh(kunci):
    return [(teks, teks == kunci) for teks in JODOH]


# (nomor, jenis, teks soal, [(teks opsi, benar?), ...])
DAFTAR = [
    (1, "pilihan_ganda", "Ibu kota Indonesia adalah ...",
     [("Jakarta", True), ("Bandung", False), ("Surabaya", False), ("Medan", False)]),
    (2, "benar_salah", "Python adalah bahasa pemrograman.",
     [("Benar", True), ("Salah", False)]),
    (3, "menjodohkan", "Alat untuk makan adalah ...", jodoh("Sendok")),
    (4, "menjodohkan", "Alat untuk menyalakan api adalah ...", jodoh("Mancis")),
    (5, "uraian", "Jelaskan apa yang dimaksud dengan algoritma!", []),
]

with app.app_context():
    ujian = Ujian.query.filter_by(token="ABC123").first()
    if ujian is None:
        print("Ujian contoh tidak ditemukan. Jalankan seed.py dulu.")
    elif Soal.query.filter_by(ujian_id=ujian.id).first():
        print("Soal contoh sudah ada, tidak ditambah lagi.")
    else:
        for nomor, jenis, teks, daftar_opsi in DAFTAR:
            soal = Soal(ujian_id=ujian.id, nomor=nomor, jenis=jenis, teks=teks, bobot=1)
            for teks_opsi, benar in daftar_opsi:
                soal.opsi.append(Opsi(teks=teks_opsi, benar=benar))
            db.session.add(soal)
        db.session.commit()
        print("Soal contoh berhasil ditambahkan:", Soal.query.count(), "soal")