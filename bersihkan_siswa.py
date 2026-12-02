from app import app
from models import db, Siswa, Sesi

with app.app_context():
    punya_sesi = {sid for (sid,) in db.session.query(Sesi.siswa_id)}
    hapus = [s for s in Siswa.query.all() if s.id not in punya_sesi]

    print("Siswa di database:", Siswa.query.count())
    print("Akan dihapus:", len(hapus), "(yang belum pernah ikut ujian)")

    jawab = input("Ketik YA untuk melanjutkan: ")
    if jawab.strip().upper() == "YA":
        for s in hapus:
            db.session.delete(s)
        db.session.commit()
        print("Selesai. Sisa siswa:", Siswa.query.count())
    else:
        print("Dibatalkan, tidak ada yang dihapus.")