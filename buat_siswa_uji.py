from app import app
from models import db, Siswa

with app.app_context():
    kelas_list = ["7A", "7B", "8A", "8B", "9A", "9B"]
    ada = {nis for (nis,) in db.session.query(Siswa.nis)}
    tambah = 0
    for i in range(1, 121):
        nis = str(9000 + i)
        if nis in ada:
            continue
        nama = "Siswa Uji " + str(i).zfill(3)
        db.session.add(Siswa(nis=nis, nama=nama, kelas=kelas_list[i % len(kelas_list)]))
        tambah += 1
    db.session.commit()
    print("Siswa uji ditambahkan:", tambah)