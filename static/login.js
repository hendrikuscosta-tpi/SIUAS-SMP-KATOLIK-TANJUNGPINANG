const inputNis = document.getElementById("nis");
const inputToken = document.getElementById("token");
const tombol = document.getElementById("tombol-masuk");
const pesan = document.getElementById("pesan");

async function masuk() {
  const nis = inputNis.value.trim();
  const token = inputToken.value.trim();

  if (!nis || !token) {
    pesan.textContent = "NIS dan token wajib diisi.";
    return;
  }

  tombol.disabled = true;
  pesan.textContent = "";

  try {
    const respons = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nis: nis, token: token }),
    });
    const data = await respons.json();

    if (data.sukses) {
      sessionStorage.setItem("kode_sesi", data.kode_sesi);
      sessionStorage.setItem("nama", data.siswa.nama);
      window.location.href = "/ujian";
    } else {
      pesan.textContent = data.pesan;
    }
  } catch (error) {
    pesan.textContent = "Tidak bisa terhubung ke server. Periksa koneksi internetmu.";
  }

  tombol.disabled = false;
}

tombol.addEventListener("click", masuk);
inputToken.addEventListener("keydown", function (e) {
  if (e.key === "Enter") masuk();
});