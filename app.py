from datetime import datetime
from flask import Flask, request, jsonify
from models import db, Siswa, Ujian

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ujian.db"

db.init_app(app)

with app.app_context():
    db.create_all()


@app.route("/")
def beranda():
    return "Sistem ujian berjalan!"


@app.route("/api/login", methods=["POST"])
def login_siswa():
    data = request.get_json(silent=True) or {}
    nis = str(data.get("nis", "")).strip()
    token = str(data.get("token", "")).strip().upper()

    if not nis or not token:
        return jsonify(sukses=False, pesan="NIS dan token wajib diisi"), 400

    siswa = Siswa.query.filter_by(nis=nis).first()
    ujian = Ujian.query.filter_by(token=token).first()

    # Pesan sengaja dibuat sama, supaya orang tidak bisa menebak mana yang salah
    if siswa is None or ujian is None:
        return jsonify(sukses=False, pesan="NIS atau token salah"), 401

    sekarang = datetime.now()
    if ujian.waktu_mulai and sekarang < ujian.waktu_mulai:
        return jsonify(sukses=False, pesan="Ujian belum dimulai"), 403
    if ujian.waktu_selesai and sekarang > ujian.waktu_selesai:
        return jsonify(sukses=False, pesan="Ujian sudah berakhir"), 403

    return jsonify(
        sukses=True,
        siswa={"id": siswa.id, "nama": siswa.nama, "kelas": siswa.kelas},
        ujian={"id": ujian.id, "judul": ujian.judul, "durasi_menit": ujian.durasi_menit},
    )


if __name__ == "__main__":
    app.run(debug=True)