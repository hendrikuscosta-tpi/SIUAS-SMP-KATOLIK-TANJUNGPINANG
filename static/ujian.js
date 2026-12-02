const kode = sessionStorage.getItem("kode_sesi");
if (!kode) {
  window.location.href = "/";
}

const header = { Authorization: "Bearer " + kode };

const elNama = document.getElementById("nama-siswa");
const elTimer = document.getElementById("timer");
const elNomorGrid = document.getElementById("nomor-grid");
const elTeks = document.getElementById("teks-soal");
const elOpsi = document.getElementById("daftar-opsi");
const elCatatan = document.getElementById("catatan-uraian");
const elPesan = document.getElementById("pesan");
const elSebelumnya = document.getElementById("tombol-sebelumnya");
const elBerikutnya = document.getElementById("tombol-berikutnya");
const elSelesai = document.getElementById("tombol-selesai");

let daftarSoal = [];
let jawaban = {};          // soal_id -> opsi_id yang dipilih
let indeks = 0;            // soal yang sedang tampil
let waktuBerakhir = 0;     // dalam milidetik
let sudahSelesai = false;
let sedangKirim = false;
const antrian = {};        // jawaban yang belum berhasil terkirim ke server


function keLogin() {
  sessionStorage.clear();
  window.location.href = "/";
}


async function muat() {
  try {
    const respons = await fetch("/api/soal", { headers: header });
    const data = await respons.json();
    if (!data.sukses) {
      keLogin();
      return;
    }
    daftarSoal = data.soal;
    jawaban = data.jawaban;
    waktuBerakhir = Date.now() + data.sisa_detik * 1000;
    elNama.textContent = sessionStorage.getItem("nama") || "";

    buatNomor();
    tampilkanSoal();
    perbaruiTimer();
    setInterval(perbaruiTimer, 1000);
    setInterval(kirimAntrian, 5000);
  } catch (error) {
    elPesan.textContent = "Tidak bisa memuat soal. Periksa koneksi, lalu muat ulang halaman.";
  }
}


function buatNomor() {
  elNomorGrid.innerHTML = "";
  daftarSoal.forEach(function (soal, i) {
    const tombol = document.createElement("button");
    tombol.textContent = soal.nomor;
    tombol.addEventListener("click", function () {
      indeks = i;
      tampilkanSoal();
    });
    elNomorGrid.appendChild(tombol);
  });
}


function perbaruiNomor() {
  daftarSoal.forEach(function (soal, i) {
    let kelas = "";
    if (jawaban[soal.id]) kelas += " terjawab";
    if (i === indeks) kelas += " aktif";
    elNomorGrid.children[i].className = kelas.trim();
  });
}


function tampilkanSoal() {
  const soal = daftarSoal[indeks];
  elTeks.textContent = soal.nomor + ". " + soal.teks;
  elCatatan.hidden = soal.jenis !== "uraian";

  elOpsi.innerHTML = "";
  soal.opsi.forEach(function (opsi) {
    const tombol = document.createElement("button");
    tombol.className = "opsi" + (jawaban[soal.id] === opsi.id ? " dipilih" : "");
    tombol.textContent = opsi.teks;
    tombol.addEventListener("click", function () {
      pilih(soal, opsi);
    });
    elOpsi.appendChild(tombol);
  });

  elSebelumnya.disabled = indeks === 0;
  elBerikutnya.disabled = indeks === daftarSoal.length - 1;
  perbaruiNomor();
}


function pilih(soal, opsi) {
  jawaban[soal.id] = opsi.id;
  antrian[soal.id] = opsi.id;
  tampilkanSoal();
  kirimAntrian();
}


async function kirimAntrian() {
  if (sedangKirim) return;
  sedangKirim = true;
  try {
    for (const soalId of Object.keys(antrian)) {
      const opsiId = antrian[soalId];
      const respons = await fetch("/api/jawaban", {
        method: "POST",
        headers: Object.assign({ "Content-Type": "application/json" }, header),
        body: JSON.stringify({ soal_id: Number(soalId), opsi_id: opsiId }),
      });
      await respons.json();
      // Hapus dari antrian kalau server menjawab (berhasil atau ditolak).
      // Pilihan siswa yang lebih baru tidak ikut terhapus.
      if (respons.status < 500 && antrian[soalId] === opsiId) {
        delete antrian[soalId];
      }
    }
    elPesan.textContent = "";
  } catch (error) {
    elPesan.textContent = "Koneksi bermasalah. Jawabanmu aman di HP dan akan dikirim ulang otomatis.";
  }
  sedangKirim = false;
}


function perbaruiTimer() {
  const sisa = Math.max(0, Math.round((waktuBerakhir - Date.now()) / 1000));
  const menit = String(Math.floor(sisa / 60)).padStart(2, "0");
  const detik = String(sisa % 60).padStart(2, "0");
  elTimer.textContent = menit + ":" + detik;
  elTimer.classList.toggle("habis-sebentar", sisa <= 300);

  if (sisa === 0 && !sudahSelesai) {
    selesai(true);
  }
}


async function selesai(otomatis) {
  if (sudahSelesai) return;

  if (!otomatis) {
    const belum = daftarSoal.filter(function (s) {
      return s.jenis !== "uraian" && !jawaban[s.id];
    }).length;
    const teks = belum > 0
      ? "Masih ada " + belum + " soal yang belum dijawab. Yakin ingin menyelesaikan ujian?"
      : "Yakin ingin menyelesaikan ujian? Jawaban tidak bisa diubah lagi.";
    if (!confirm(teks)) return;
  }

  sudahSelesai = true;
  elSelesai.disabled = true;
  elPesan.textContent = "Mengirim jawaban...";

  // Tunggu pengiriman yang sedang berjalan, lalu kirim sisa antrian
  while (sedangKirim) {
    await new Promise(function (ok) { setTimeout(ok, 200); });
  }
  await kirimAntrian();

  try {
    const respons = await fetch("/api/selesai", { method: "POST", headers: header });
    const data = await respons.json();
    if (data.sukses) {
      sessionStorage.clear();
      window.location.href = "/terima-kasih";
      return;
    }
  } catch (error) {
    // jatuh ke pesan gagal di bawah
  }

  sudahSelesai = false;
  elSelesai.disabled = false;
  elPesan.textContent = "Gagal mengirim. Periksa koneksi, lalu tekan Selesai lagi.";
}


elSebelumnya.addEventListener("click", function () {
  if (indeks > 0) {
    indeks--;
    tampilkanSoal();
  }
});

elBerikutnya.addEventListener("click", function () {
  if (indeks < daftarSoal.length - 1) {
    indeks++;
    tampilkanSoal();
  }
});

elSelesai.addEventListener("click", function () {
  selesai(false);
});

if (kode) muat();