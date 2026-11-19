from werkzeug.security import generate_password_hash
from app import app
from models import db, Pengguna, Mapel, Siswa, Ujian

with app.app_context():
    if Pengguna.query.first():
        print("Data contoh sudah ada, tidak ditambah lagi.")
    else:
        admin = Pengguna(
            nama="Admin Ujian",
            username="admin",
            password_hash=generate_password_hash("admin123"),
            peran="admin",
        )
        mapel = Mapel(nama="Informatika")
        siswa = [
            Siswa(nis="1001", nama="Siswa Contoh Satu", kelas="7A"),
            Siswa(nis="1002", nama="Siswa Contoh Dua", kelas="7A"),
            Siswa(nis="1003", nama="Siswa Contoh Tiga", kelas="8B"),
        ]
        ujian = Ujian(
            judul="Ujian Contoh",
            mapel=mapel,
            guru=admin,
            token="ABC123",
            durasi_menit=60,
        )
        db.session.add_all([admin, mapel, ujian] + siswa)
        db.session.commit()
        print("Data contoh berhasil ditambahkan.")

    print("Jumlah pengguna:", Pengguna.query.count())
    print("Jumlah mapel:", Mapel.query.count())
    print("Jumlah siswa:", Siswa.query.count())
    print("Jumlah ujian:", Ujian.query.count())