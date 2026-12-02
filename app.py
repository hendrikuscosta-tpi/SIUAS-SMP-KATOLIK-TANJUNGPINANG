import secrets
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template
from models import db, Siswa, Ujian, Sesi, Soal, Opsi, Jawaban
import os
from staf import staf

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ujian.db"
app.secret_key = os.environ.get("SECRET_KEY", "kunci-sementara-ganti-nanti")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # maksimal 2 MB
app.register_blueprint(staf)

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

def sesi_aktif():
    """Kembalikan (sesi, None) kalau sesi boleh dipakai, atau (None, respons_error)."""
    sesi = sesi_dari_header()
    if sesi is None:
        return None, (jsonify(sukses=False, pesan="Sesi tidak valid, silakan login ulang"), 401)
    if sesi.selesai:
        return None, (jsonify(sukses=False, pesan="Ujian sudah diselesaikan"), 403)
    if hitung_sisa_detik(sesi) == 0:
        return None, (jsonify(sukses=False, pesan="Waktu ujian sudah habis"), 403)
    return sesi, None

@app.route("/")
def halaman_login():
    return render_template("login.html")


@app.route("/ujian")
def halaman_ujian():
    return render_template("ujian.html")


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

@app.route("/api/soal")
def ambil_soal():
    sesi, error = sesi_aktif()
    if error:
        return error

    daftar_soal = []
    for soal in sesi.ujian.soal:
        daftar_soal.append({
            "id": soal.id,
            "nomor": soal.nomor,
            "jenis": soal.jenis,
            "teks": soal.teks,
            "gambar": soal.gambar,
            # PENTING: kolom "benar" sengaja tidak dikirim ke siswa
            "opsi": [{"id": o.id, "teks": o.teks} for o in soal.opsi],
        })

    # Jawaban yang sudah tersimpan, supaya bisa dilanjutkan kalau login ulang
    tersimpan = {
        j.soal_id: j.opsi_id
        for j in Jawaban.query.filter_by(siswa_id=sesi.siswa_id, ujian_id=sesi.ujian_id)
    }
    return jsonify(
        sukses=True,
        sisa_detik=hitung_sisa_detik(sesi),
        soal=daftar_soal,
        jawaban=tersimpan,
    )


@app.route("/api/jawaban", methods=["POST"])
def simpan_jawaban():
    sesi, error = sesi_aktif()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    soal_id = data.get("soal_id")
    opsi_id = data.get("opsi_id")

    soal = db.session.get(Soal, soal_id) if isinstance(soal_id, int) else None
    if soal is None or soal.ujian_id != sesi.ujian_id:
        return jsonify(sukses=False, pesan="Soal tidak ditemukan"), 404
    if soal.jenis == "uraian":
        return jsonify(sukses=False, pesan="Soal uraian dijawab di kertas"), 400

    opsi = db.session.get(Opsi, opsi_id) if isinstance(opsi_id, int) else None
    if opsi is None or opsi.soal_id != soal.id:
        return jsonify(sukses=False, pesan="Pilihan tidak valid"), 400

    jawaban = Jawaban.query.filter_by(siswa_id=sesi.siswa_id, soal_id=soal.id).first()
    if jawaban is None:
        jawaban = Jawaban(
            siswa_id=sesi.siswa_id, ujian_id=sesi.ujian_id, soal_id=soal.id, opsi_id=opsi.id
        )
        db.session.add(jawaban)
    else:
        # Siswa boleh mengganti jawabannya
        jawaban.opsi_id = opsi.id
        jawaban.waktu = datetime.now()
    db.session.commit()
    return jsonify(sukses=True)

@app.route("/api/selesai", methods=["POST"])
def selesai_ujian():
    sesi = sesi_dari_header()
    if sesi is None:
        return jsonify(sukses=False, pesan="Sesi tidak valid, silakan login ulang"), 401
    sesi.selesai = True
    db.session.commit()
    return jsonify(sukses=True, pesan="Jawabanmu sudah dikirim. Terima kasih!")

@app.route("/terima-kasih")
def halaman_terima_kasih():
    return render_template("terima_kasih.html")

if __name__ == "__main__":
    app.run(debug=True)