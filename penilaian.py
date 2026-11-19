from models import db, Soal, Jawaban, Opsi


def hitung_nilai(siswa_id, ujian_id):
    """Kembalikan (skor, skor_maksimal) untuk soal yang dikoreksi otomatis.
    Soal uraian tidak dihitung di sini karena dinilai manual oleh guru."""
    skor = 0.0
    maksimal = 0.0

    soal_otomatis = Soal.query.filter(
        Soal.ujian_id == ujian_id, Soal.jenis != "uraian"
    ).all()

    for soal in soal_otomatis:
        maksimal += soal.bobot
        jawaban = Jawaban.query.filter_by(siswa_id=siswa_id, soal_id=soal.id).first()
        if jawaban and jawaban.opsi_id:
            opsi = db.session.get(Opsi, jawaban.opsi_id)
            if opsi and opsi.benar:
                skor += soal.bobot

    return skor, maksimal