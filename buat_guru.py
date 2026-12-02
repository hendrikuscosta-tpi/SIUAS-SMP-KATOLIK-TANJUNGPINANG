from werkzeug.security import generate_password_hash
from app import app
from models import db, Pengguna

with app.app_context():
    if Pengguna.query.filter_by(username="guru1").first():
        print("guru1 sudah ada.")
    else:
        db.session.add(Pengguna(
            nama="Guru Contoh",
            username="guru1",
            password_hash=generate_password_hash("guru123"),
            peran="guru",
        ))
        db.session.commit()
        print("guru1 berhasil dibuat.")