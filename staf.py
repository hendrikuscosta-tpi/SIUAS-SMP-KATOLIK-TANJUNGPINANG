from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from models import db, Pengguna, Mapel, Ujian

staf = Blueprint("staf", __name__)


def harus_peran(*peran_diizinkan):
    """Pasang di atas halaman. Tanpa argumen: semua yang sudah login boleh.
    Dengan argumen, misalnya harus_peran("admin"): hanya peran itu yang boleh."""
    def dekorator(fungsi):
        @wraps(fungsi)
        def pembungkus(*args, **kwargs):
            if "pengguna_id" not in session:
                return redirect(url_for("staf.masuk"))
            if peran_diizinkan and session.get("peran") not in peran_diizinkan:
                return "Kamu tidak punya akses ke halaman ini.", 403
            return fungsi(*args, **kwargs)
        return pembungkus
    return dekorator


@staf.route("/masuk", methods=["GET", "POST"])
def masuk():
    pesan = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        pengguna = Pengguna.query.filter_by(username=username).first()

        # Pesan sengaja sama untuk username salah maupun password salah
        if pengguna and check_password_hash(pengguna.password_hash, password):
            session.clear()
            session["pengguna_id"] = pengguna.id
            session["nama"] = pengguna.nama
            session["peran"] = pengguna.peran
            return redirect(url_for("staf.beranda"))
        pesan = "Username atau password salah"
    return render_template("staf_login.html", pesan=pesan)


@staf.route("/keluar", methods=["POST"])
def keluar():
    session.clear()
    return redirect(url_for("staf.masuk"))


@staf.route("/staf")
@harus_peran()
def beranda():
    return render_template("staf_beranda.html")


# Halaman uji sementara, akan kita hapus nanti
@staf.route("/staf/uji-admin")
@harus_peran("admin")
def uji_admin():
    return "Halaman khusus admin."

@staf.route("/staf/mapel")
@harus_peran("admin")
def daftar_mapel():
    semua = Mapel.query.order_by(Mapel.nama).all()
    return render_template("staf_mapel.html", semua=semua)


@staf.route("/staf/mapel/tambah", methods=["POST"])
@harus_peran("admin")
def tambah_mapel():
    nama = request.form.get("nama", "").strip()
    if not nama:
        flash("Nama mapel wajib diisi.", "galat")
    elif Mapel.query.filter(db.func.lower(Mapel.nama) == nama.lower()).first():
        flash("Mapel itu sudah ada.", "galat")
    else:
        db.session.add(Mapel(nama=nama))
        db.session.commit()
        flash("Mapel " + nama + " ditambahkan.", "sukses")
    return redirect(url_for("staf.daftar_mapel"))


@staf.route("/staf/mapel/<int:mapel_id>/hapus", methods=["POST"])
@harus_peran("admin")
def hapus_mapel(mapel_id):
    mapel = db.session.get(Mapel, mapel_id)
    if mapel is None:
        flash("Mapel tidak ditemukan.", "galat")
    elif Ujian.query.filter_by(mapel_id=mapel.id).first():
        flash("Mapel tidak bisa dihapus karena sudah dipakai di ujian.", "galat")
    else:
        db.session.delete(mapel)
        db.session.commit()
        flash("Mapel dihapus.", "sukses")
    return redirect(url_for("staf.daftar_mapel"))