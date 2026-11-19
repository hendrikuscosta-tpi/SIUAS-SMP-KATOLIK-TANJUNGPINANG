import secrets
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from models import db, Siswa, Ujian, Sesi

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ujian.db"

db.init_app(app)

with app.app_context():
    db.create_all()


def hitung_sisa_detik(sesi):
    """Sisa waktu siswa: dihitung dari waktu mulai dia, tapi tidak melewati batas ujian."""
    batas = sesi.waktu_mulai + timedelta(minutes=sesi.ujian.durasi_menit)
    if sesi.ujian.waktu_selesai and sesi.ujian.waktu_selesai < batas:
        batas = sesi.ujian.waktu_selesai
    return max(0, int((batas - datetime.now()).total_seconds()))


def sesi_dari_header():
    """Baca kode sesi dari header 'Authorization: Bearer <kode>'."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    kode = header[7:].strip()
    return Sesi.query.filter_by(kode=kode).first()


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

    sesi = Sesi.query.filter_by(siswa_id=siswa.id, ujian_id=ujian.id).first()
    if sesi and sesi.selesai:
        return jsonify(sukses=False, pesan="Kamu sudah menyelesaikan ujian ini"), 403

    if sesi is None:
        sesi = Sesi(siswa_id=siswa.id, ujian_id=ujian.id, kode=secrets.token_urlsafe(32))
        db.session.add(sesi)
    else:
        # Login ulang: kode baru, kode lama otomatis tidak berlaku
        sesi.kode = secrets.token_urlsafe(32)
    db.session.commit()

    sisa = hitung_sisa_detik(sesi)
    if sisa == 0:
        return jsonify(sukses=False, pesan="Waktu ujianmu sudah habis"), 403

    return jsonify(
        sukses=True,
        kode_sesi=sesi.kode,
        sisa_detik=sisa,
        siswa={"id": siswa.id, "nama": siswa.nama, "kelas": siswa.kelas},
        ujian={"id": ujian.id, "judul": ujian.judul, "durasi_menit": ujian.durasi_menit},
    )


@app.route("/api/status")
def status():
    """Endpoint uji: memastikan kode sesi berfungsi."""
    sesi = sesi_dari_header()
    if sesi is None:
        return jsonify(sukses=False, pesan="Sesi tidak valid, silakan login ulang"), 401
    return jsonify(
        sukses=True,
        siswa=sesi.siswa.nama,
        ujian=sesi.ujian.judul,
        sisa_detik=hitung_sisa_detik(sesi),
    )


if __name__ == "__main__":
    app.run(debug=True)