from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from openpyxl import load_workbook
from sqlalchemy import or_
from models import db, Pengguna, Mapel, Ujian, Siswa, Sesi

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

def bersihkan(nilai):
    """Ubah isi sel Excel jadi teks rapi (angka 1001.0 jadi '1001')."""
    if nilai is None:
        return ""
    if isinstance(nilai, float) and nilai.is_integer():
        nilai = int(nilai)
    return str(nilai).strip()


@staf.route("/staf/siswa")
@harus_peran("admin")
def daftar_siswa():
    kelas = request.args.get("kelas", "").strip()
    cari = request.args.get("cari", "").strip()
    halaman = request.args.get("halaman", 1, type=int)

    daftar = Siswa.query
    if kelas:
        daftar = daftar.filter_by(kelas=kelas)
    if cari:
        daftar = daftar.filter(
            or_(Siswa.nama.ilike("%" + cari + "%"), Siswa.nis.like(cari + "%"))
        )

    hasil = daftar.order_by(Siswa.kelas, Siswa.nama).paginate(
        page=halaman, per_page=50, error_out=False
    )
    daftar_kelas = [k for (k,) in db.session.query(Siswa.kelas).distinct().order_by(Siswa.kelas)]

    return render_template(
        "staf_siswa.html",
        hasil=hasil,
        daftar_kelas=daftar_kelas,
        kelas_dipilih=kelas,
        cari=cari,
        total=Siswa.query.count(),
    )


@staf.route("/staf/siswa/tambah", methods=["POST"])
@harus_peran("admin")
def tambah_siswa():
    nis = request.form.get("nis", "").strip()
    nama = request.form.get("nama", "").strip()
    kelas = request.form.get("kelas", "").strip().upper()
    if not nis or not nama or not kelas:
        flash("NIS, nama, dan kelas wajib diisi.", "galat")
    elif Siswa.query.filter_by(nis=nis).first():
        flash("NIS " + nis + " sudah terdaftar.", "galat")
    else:
        db.session.add(Siswa(nis=nis, nama=nama, kelas=kelas))
        db.session.commit()
        flash("Siswa " + nama + " ditambahkan.", "sukses")
    return redirect(url_for("staf.daftar_siswa"))


@staf.route("/staf/siswa/<int:siswa_id>/hapus", methods=["POST"])
@harus_peran("admin")
def hapus_siswa(siswa_id):
    siswa = db.session.get(Siswa, siswa_id)
    if siswa is None:
        flash("Siswa tidak ditemukan.", "galat")
    elif Sesi.query.filter_by(siswa_id=siswa.id).first():
        flash("Siswa tidak bisa dihapus karena sudah pernah mengikuti ujian.", "galat")
    else:
        db.session.delete(siswa)
        db.session.commit()
        flash("Siswa dihapus.", "sukses")
    return redirect(url_for("staf.daftar_siswa"))


@staf.route("/staf/siswa/impor", methods=["POST"])
@harus_peran("admin")
def impor_siswa():
    berkas = request.files.get("berkas")
    if berkas is None or not berkas.filename.lower().endswith(".xlsx"):
        flash("Pilih file Excel berformat .xlsx.", "galat")
        return redirect(url_for("staf.daftar_siswa"))

    try:
        buku = load_workbook(berkas, read_only=True, data_only=True)
        baris_baris = list(buku.active.iter_rows(min_row=2, values_only=True))
        buku.close()
    except Exception:
        flash("File tidak bisa dibaca. Pastikan file Excel (.xlsx) yang valid.", "galat")
        return redirect(url_for("staf.daftar_siswa"))

    nis_ada = {nis for (nis,) in db.session.query(Siswa.nis)}
    berhasil = 0
    dilewati = []

    for nomor, baris in enumerate(baris_baris, start=2):
        tiga_kolom = (list(baris[:3]) + [None, None, None])[:3]
        nis, nama, kelas = [bersihkan(sel) for sel in tiga_kolom]
        kelas = kelas.upper()

        if not nis and not nama and not kelas:
            continue  # baris kosong
        if not nis or not nama or not kelas:
            dilewati.append("baris " + str(nomor) + ": data tidak lengkap")
        elif nis in nis_ada:
            dilewati.append("baris " + str(nomor) + ": NIS " + nis + " sudah ada")
        else:
            db.session.add(Siswa(nis=nis, nama=nama, kelas=kelas))
            nis_ada.add(nis)
            berhasil += 1

    db.session.commit()
    flash(str(berhasil) + " siswa berhasil diimpor, " + str(len(dilewati)) + " dilewati.", "sukses")
    if dilewati:
        ringkas = "; ".join(dilewati[:10]) + (" ..." if len(dilewati) > 10 else "")
        flash("Dilewati: " + ringkas, "galat")
    return redirect(url_for("staf.daftar_siswa"))