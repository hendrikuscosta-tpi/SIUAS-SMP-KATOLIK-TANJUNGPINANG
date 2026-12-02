const kode = sessionStorage.getItem("kode_sesi");

async function muat() {
  const respons = await fetch("/api/status", {
    headers: { Authorization: "Bearer " + kode },
  });
  const data = await respons.json();

  if (data.sukses) {
    const menit = Math.floor(data.sisa_detik / 60);
    document.getElementById("sapaan").textContent =
      "Halo, " + data.siswa + ". Sisa waktu: " + menit + " menit.";
  } else {
    sessionStorage.clear();
    window.location.href = "/";
  }
}

if (!kode) {
  window.location.href = "/";
} else {
  muat();
}