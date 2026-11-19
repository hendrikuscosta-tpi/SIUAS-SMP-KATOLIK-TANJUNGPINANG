from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Pengguna(db.Model):
    """Akun admin dan guru."""
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    peran = db.Column(db.String(10), nullable=False)  # "admin" atau "guru"


class Mapel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)


class Siswa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nis = db.Column(db.String(20), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    kelas = db.Column(db.String(10), nullable=False)  # contoh: "7A"


class Ujian(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(150), nullable=False)
    mapel_id = db.Column(db.Integer, db.ForeignKey("mapel.id"), nullable=False)
    guru_id = db.Column(db.Integer, db.ForeignKey("pengguna.id"), nullable=False)
    token = db.Column(db.String(20), nullable=False)
    durasi_menit = db.Column(db.Integer, nullable=False)
    waktu_mulai = db.Column(db.DateTime)
    waktu_selesai = db.Column(db.DateTime)

    mapel = db.relationship("Mapel")
    guru = db.relationship("Pengguna")
    soal = db.relationship("Soal", backref="ujian", order_by="Soal.nomor")


class Soal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ujian_id = db.Column(db.Integer, db.ForeignKey("ujian.id"), nullable=False)
    nomor = db.Column(db.Integer, nullable=False)
    # jenis: "pilihan_ganda", "benar_salah", "menjodohkan", "uraian"
    jenis = db.Column(db.String(20), nullable=False)
    teks = db.Column(db.Text, nullable=False)
    gambar = db.Column(db.String(255))  # nama file gambar, boleh kosong
    bobot = db.Column(db.Float, nullable=False, default=1)

    opsi = db.relationship("Opsi", backref="soal")


class Opsi(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    soal_id = db.Column(db.Integer, db.ForeignKey("soal.id"), nullable=False)
    teks = db.Column(db.Text, nullable=False)
    benar = db.Column(db.Boolean, nullable=False, default=False)


class Jawaban(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    siswa_id = db.Column(db.Integer, db.ForeignKey("siswa.id"), nullable=False)
    ujian_id = db.Column(db.Integer, db.ForeignKey("ujian.id"), nullable=False)
    soal_id = db.Column(db.Integer, db.ForeignKey("soal.id"), nullable=False)
    opsi_id = db.Column(db.Integer, db.ForeignKey("opsi.id"))  # opsi yang dipilih siswa
    waktu = db.Column(db.DateTime, default=datetime.now)


class Pelanggaran(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    siswa_id = db.Column(db.Integer, db.ForeignKey("siswa.id"), nullable=False)
    ujian_id = db.Column(db.Integer, db.ForeignKey("ujian.id"), nullable=False)
    jenis = db.Column(db.String(50), nullable=False)  # contoh: "keluar_aplikasi"
    waktu = db.Column(db.DateTime, default=datetime.now)

class Sesi(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    siswa_id = db.Column(db.Integer, db.ForeignKey("siswa.id"), nullable=False)
    ujian_id = db.Column(db.Integer, db.ForeignKey("ujian.id"), nullable=False)
    kode = db.Column(db.String(64), unique=True, nullable=False)
    waktu_mulai = db.Column(db.DateTime, nullable=False, default=datetime.now)
    selesai = db.Column(db.Boolean, nullable=False, default=False)

    siswa = db.relationship("Siswa")
    ujian = db.relationship("Ujian")

    # Satu siswa hanya boleh punya satu sesi per ujian
    __table_args__ = (db.UniqueConstraint("siswa_id", "ujian_id"),)