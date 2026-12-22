
const $ = id => document.getElementById(id);

const rupiah = angka =>
    new Intl.NumberFormat("id-ID", {
        style: "currency",
        currency: "IDR",
        maximumFractionDigits: 0
    }).format(Number(angka || 0));

const safe = nilai =>
    String(nilai ?? "").replace(/[&<>"']/g, karakter => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[karakter]);

async function api(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        },
        ...options
    });

    const result = await response.json();

    if (response.status === 401) {
        if (!location.pathname.includes("login")) {
            location.href = "/";
        }
        throw new Error(result.message || "Silakan login kembali.");
    }

    if (!response.ok || result.success === false) {
        throw new Error(result.message || "Terjadi kesalahan.");
    }

    return result;
}

function pesan(teks, tipe = "success") {
    let target = $("pesan");

    if (!target) {
        target = document.createElement("div");
        target.id = "pesan";
        target.className = "form-message";
        document.body.appendChild(target);
    }

    target.textContent = teks;
    target.className = `form-message ${tipe}`;
    target.style.display = "block";

    if (target._timer) {
        clearTimeout(target._timer);
    }

    target._timer = setTimeout(() => {
        target.style.display = "none";
    }, 3500);
}

function kosong(teks = "Belum ada data.") {
    return `<tr><td colspan="10" class="empty">${safe(teks)}</td></tr>`;
}

/* PENCARIAN UMUM BIZFLOW */

function pasangPencarianTabel(inputId, tabelId) {
    const input = $(inputId);
    const tabel = $(tabelId);

    if (!input || !tabel) return;

    input.addEventListener("input", function () {
        const kata = this.value.trim().toLowerCase();

        tabel.querySelectorAll(".search-empty-row").forEach(row => {
            row.remove();
        });

        const semuaBaris = Array.from(
            tabel.querySelectorAll("tr")
        );

        let jumlahDitemukan = 0;

        semuaBaris.forEach(baris => {
            if (baris.querySelector(".empty")) {
                baris.style.display = kata ? "none" : "";
                return;
            }

            const cocok = baris.textContent
                .toLowerCase()
                .includes(kata);

            baris.style.display = cocok ? "" : "none";

            if (cocok) {
                jumlahDitemukan++;
            }
        });

        if (kata && jumlahDitemukan === 0) {
            const jumlahKolom = tabel.closest("table")
                ?.querySelectorAll("thead th").length || 1;

            const barisKosong = document.createElement("tr");
            barisKosong.className = "search-empty-row";

            const sel = document.createElement("td");
            sel.colSpan = jumlahKolom;
            sel.className = "empty";
            sel.textContent = "Data tidak ditemukan.";

            barisKosong.appendChild(sel);
            tabel.appendChild(barisKosong);
        }
    });
}

function tanggal(nilai) {
    if (!nilai) return "-";
    return new Date(nilai).toLocaleString("id-ID");
}


async function cekLogin() {
    try {
        const hasil = await api("/api/session");
        const user = hasil.user;
        const role = user.role;

        if ($("userName")) {
            $("userName").textContent = user.nama;
        }

        // Menu khusus Admin
        const menuAdmin = [
            "/pengguna",
            "/stok",
            "/laporan"
        ];

        document.querySelectorAll(".sidebar a").forEach(link => {
            if (menuAdmin.includes(link.getAttribute("href"))) {
                link.style.display =
                    role === "admin" ? "flex" : "none";
            }
        });

        return true;

    } catch {
        return false;
    }
}


async function keluar() {
    try {
        await api("/api/logout", { method: "POST" });
        location.href = "/";
    } catch (error) {
        pesan(error.message, "error");
    }
}

function pasangLogout() {
    $("logoutButton")?.addEventListener("click", keluar);
}

/* LOGIN */

function pasangLogin() {
    const form = $("loginForm");
    if (!form) return;

    form.addEventListener("submit", async event => {
        event.preventDefault();

        try {
            const hasil = await api("/api/login", {
                method: "POST",
                body: JSON.stringify({
                    username: $("username").value,
                    password: $("password").value
                })
            });

            pesan(hasil.message);
            location.href = "/dashboard";
        } catch (error) {
            pesan(error.message, "error");
        }
    });
}

/* DASHBOARD */

async function muatDashboard() {
    const hasil = await api("/api/dashboard");
    const data = hasil.data;

    if ($("statSales")) $("statSales").textContent = rupiah(data.total_penjualan);
    if ($("statTransactions")) $("statTransactions").textContent = data.jumlah_transaksi;
    if ($("statProducts")) $("statProducts").textContent = data.jumlah_produk;
    if ($("statLowStock")) $("statLowStock").textContent = data.stok_menipis;

    if ($("recentTransactions")) {
        $("recentTransactions").innerHTML =
            data.transaksi_terbaru.length
                ? data.transaksi_terbaru.map(row => `
                    <tr>
                        <td>${safe(row.nomor_penjualan)}</td>
                        <td>${safe(row.nama_pelanggan || "Umum")}</td>
                        <td>${tanggal(row.tanggal_penjualan)}</td>
                        <td>${rupiah(row.total_penjualan)}</td>
                    </tr>
                `).join("")
                : kosong("Belum ada transaksi.");
    }
}

/* KATEGORI */

let semuaKategori = [];

function tampilkanKategori(data) {
    const tabel = $("kategoriTable");

    if (!tabel) return;

    tabel.innerHTML = data.length
        ? data.map(row => `
            <tr>
                <td>${row.id_kategori}</td>
                <td>${safe(row.nama_kategori)}</td>
                <td>${safe(row.deskripsi || "-")}</td>
                <td>
                    <button
                        type="button"
                        data-action="edit-kategori"
                        data-id="${row.id_kategori}">
                        Edit
                    </button>

                    <button
                        type="button"
                        data-action="hapus-kategori"
                        data-id="${row.id_kategori}">
                        Hapus
                    </button>
                </td>
            </tr>
        `).join("")
        : kosong("Kategori tidak ditemukan.");
}

async function muatKategori() {
    try {
        const hasil = await api("/api/kategori");

        semuaKategori = hasil.data || [];

        tampilkanKategori(semuaKategori);

        const pencarian = $("cariKategori");

        if (pencarian) {
            pencarian.oninput = function () {
                const kata = this.value.trim().toLowerCase();

                const hasilFilter = semuaKategori.filter(row =>
                    String(row.id_kategori).includes(kata) ||
                    String(row.nama_kategori || "").toLowerCase().includes(kata) ||
                    String(row.deskripsi || "").toLowerCase().includes(kata)
                );

                tampilkanKategori(hasilFilter);
            };
        }

        const tabel = $("kategoriTable");

        if (tabel) {
            tabel.onclick = function (event) {
                const tombol = event.target.closest("button[data-action]");

                if (!tombol) return;

                const id = Number(tombol.dataset.id);

                if (tombol.dataset.action === "edit-kategori") {
                    const row = semuaKategori.find(
                        item => Number(item.id_kategori) === id
                    );

                    if (row) {
                        editKategori(
                            id,
                            row.nama_kategori,
                            row.deskripsi || ""
                        );
                    }
                }

                if (tombol.dataset.action === "hapus-kategori") {
                    hapusKategori(id);
                }
            };
        }

    } catch (error) {
        pesan(error.message, "error");
    }
}

/* SIMPAN, EDIT, DAN HAPUS KATEGORI */

async function simpanKategori(event) {
    event.preventDefault();

    const id = $("kategoriId")?.value || "";
    const data = {
        nama_kategori: $("kategoriNama")?.value.trim() || "",
        deskripsi: $("kategoriDeskripsi")?.value.trim() || ""
    };

    if (!data.nama_kategori) {
        pesan("Nama kategori wajib diisi.", "error");
        return;
    }

    try {
        const url = id
            ? `/api/kategori/${id}`
            : "/api/kategori";

        await api(url, {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(data)
        });

        $("kategoriForm")?.reset();

        if ($("kategoriId")) {
            $("kategoriId").value = "";
        }

        await muatKategori();
        pesan("Kategori berhasil disimpan.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

function editKategori(id, nama, deskripsi) {
    if ($("kategoriId")) {
        $("kategoriId").value = id;
    }

    if ($("kategoriNama")) {
        $("kategoriNama").value = nama;
    }

    if ($("kategoriDeskripsi")) {
        $("kategoriDeskripsi").value = deskripsi || "";
    }
}

async function hapusKategori(id) {
    if (!confirm("Apakah kamu yakin ingin menghapus kategori ini?")) {
        return;
    }

    try {
        await api(`/api/kategori/${id}`, {
            method: "DELETE"
        });

        await muatKategori();
        pesan("Kategori berhasil dihapus.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

function resetKategori() {
    $("kategoriForm")?.reset();

    if ($("kategoriId")) {
        $("kategoriId").value = "";
    }
}

/* PRODUK */

async function muatProduk() {
    const [produk, kategori] = await Promise.all([
        api("/api/produk"),
        api("/api/kategori")
    ]);

    const tabel = $("produkTable");
    if (!tabel) return;

    if ($("produkKategori")) {
        $("produkKategori").innerHTML =
            `<option value="">Pilih kategori</option>` +
            kategori.data.map(k =>
                `<option value="${k.id_kategori}">${safe(k.nama_kategori)}</option>`
            ).join("");
    }

    tabel.innerHTML = produk.data.length
        ? produk.data.map(row => `
            <tr>
                <td>${safe(row.kode_produk)}</td>
                <td>${safe(row.nama_produk)}</td>
                <td>${safe(row.nama_kategori || "-")}</td>
                <td>${rupiah(row.harga_beli)}</td>
                <td>${rupiah(row.harga_jual)}</td>
                <td>${row.stok}</td>
                <td>${row.stok_minimum}</td>
                <td><span class="badge" data-v="${safe(row.status)}">${safe(row.status)}</span></td>
                <td>
                    <button onclick="editProduk(${row.id_produk})">Edit</button>
                    <button onclick="hapusProduk(${row.id_produk})">Hapus</button>
                </td>
            </tr>
        `).join("")
        : kosong();
}

async function editProduk(id) {
    const hasil = await api("/api/produk");
    const row = hasil.data.find(item => item.id_produk === id);
    if (!row) return;

    $("produkId").value = row.id_produk;
    $("produkKode").value = row.kode_produk;
    $("produkNama").value = row.nama_produk;
    $("produkKategori").value = row.id_kategori;
    $("produkBeli").value = row.harga_beli;
    $("produkJual").value = row.harga_jual;
    $("produkStok").value = row.stok;
    $("produkMinimum").value = row.stok_minimum;
    $("produkStatus").value = row.status;
}

async function simpanProduk(event) {
    event.preventDefault();

    const id = $("produkId").value;
    const data = {
        kode_produk: $("produkKode").value,
        nama_produk: $("produkNama").value,
        id_kategori: $("produkKategori").value,
        harga_beli: $("produkBeli").value,
        harga_jual: $("produkJual").value,
        stok: $("produkStok").value,
        stok_minimum: $("produkMinimum").value,
        status: $("produkStatus").value
    };

    try {
        await api(id ? `/api/produk/${id}` : "/api/produk", {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(data)
        });

        $("produkForm").reset();
        $("produkId").value = "";
        await muatProduk();
        pesan("Data produk berhasil disimpan.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

async function hapusProduk(id) {
    if (!confirm("Hapus produk ini?")) return;

    try {
        await api(`/api/produk/${id}`, { method: "DELETE" });
        await muatProduk();
        pesan("Produk berhasil dihapus.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

/* PELANGGAN */

async function muatPelanggan() {
    const hasil = await api("/api/pelanggan");
    const tabel = $("pelangganTable");
    if (!tabel) return;

    tabel.innerHTML = hasil.data.length
        ? hasil.data.map(row => `
            <tr>
                <td>${row.id_pelanggan}</td>
                <td>${safe(row.nama_pelanggan)}</td>
                <td>${safe(row.nomor_telepon || "-")}</td>
                <td>${safe(row.alamat || "-")}</td>
                <td>
                    <button onclick="editPelanggan(${row.id_pelanggan})">Edit</button>
                    <button onclick="hapusPelanggan(${row.id_pelanggan})">Hapus</button>
                </td>
            </tr>
        `).join("")
        : kosong();
}

async function editPelanggan(id) {
    const hasil = await api("/api/pelanggan");
    const row = hasil.data.find(item => item.id_pelanggan === id);
    if (!row) return;

    $("pelangganId").value = row.id_pelanggan;
    $("pelangganNama").value = row.nama_pelanggan;
    $("pelangganTelepon").value = row.nomor_telepon || "";
    $("pelangganAlamat").value = row.alamat || "";
}

async function simpanPelanggan(event) {
    event.preventDefault();

    const id = $("pelangganId").value;
    const data = {
        nama_pelanggan: $("pelangganNama").value,
        nomor_telepon: $("pelangganTelepon").value,
        alamat: $("pelangganAlamat").value
    };

    try {
        await api(id ? `/api/pelanggan/${id}` : "/api/pelanggan", {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(data)
        });

        $("pelangganForm").reset();
        $("pelangganId").value = "";
        await muatPelanggan();
        pesan("Data pelanggan berhasil disimpan.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

async function hapusPelanggan(id) {
    if (!confirm("Hapus pelanggan ini?")) return;

    try {
        await api(`/api/pelanggan/${id}`, { method: "DELETE" });
        await muatPelanggan();
        pesan("Pelanggan berhasil dihapus.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

/* PENGGUNA */

async function muatPengguna() {
    const hasil = await api("/api/pengguna");
    const tabel = $("penggunaTable");
    if (!tabel) return;

    tabel.innerHTML = hasil.data.length
        ? hasil.data.map(row => `
            <tr>
                <td>${row.id_user}</td>
                <td>${safe(row.nama)}</td>
                <td>${safe(row.username)}</td>
                <td><span class="badge" data-v="${safe(row.status)}">${safe(row.status)}</span></td>
                <td>
                    <button onclick="editPengguna(${row.id_user})">Edit</button>
                    <button onclick="hapusPengguna(${row.id_user})">Hapus</button>
                </td>
            </tr>
        `).join("")
        : kosong();
}

async function editPengguna(id) {
    const hasil = await api("/api/pengguna");
    const row = hasil.data.find(item => item.id_user === id);
    if (!row) return;

    $("penggunaId").value = row.id_user;
    $("penggunaNama").value = row.nama;
    $("penggunaUsername").value = row.username;
    $("penggunaPassword").value = "";
    $("penggunaStatus").value = row.status;
}

async function simpanPengguna(event) {
    event.preventDefault();

    const id = $("penggunaId").value;
    const data = {
        nama: $("penggunaNama").value,
        username: $("penggunaUsername").value,
        password: $("penggunaPassword").value,
        status: $("penggunaStatus").value
    };

    try {
        await api(id ? `/api/pengguna/${id}` : "/api/pengguna", {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(data)
        });

        $("penggunaForm").reset();
        $("penggunaId").value = "";
        await muatPengguna();
        pesan("Data pengguna berhasil disimpan.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

async function hapusPengguna(id) {
    if (!confirm("Hapus pengguna ini?")) return;

    try {
        await api(`/api/pengguna/${id}`, { method: "DELETE" });
        await muatPengguna();
        pesan("Pengguna berhasil dihapus.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

/* PENJUALAN */

let keranjang = [];
let daftarProdukPenjualan = [];

async function muatPenjualan() {
    const [penjualan, pelanggan, produk] = await Promise.all([
        api("/api/penjualan"),
        api("/api/pelanggan"),
        api("/api/produk")
    ]);

    daftarProdukPenjualan = produk.data || [];

    if ($("jualPelanggan")) {
        $("jualPelanggan").innerHTML =
            `<option value="">Pelanggan umum</option>` +
            pelanggan.data.map(row =>
                `<option value="${row.id_pelanggan}">${safe(row.nama_pelanggan)}</option>`
            ).join("");
    }

    if ($("jualProduk")) {
        $("jualProduk").innerHTML =
            `<option value="">Pilih produk</option>` +
            daftarProdukPenjualan
                .filter(row => row.status === "aktif" && Number(row.stok) > 0)
                .map(row => `
                    <option value="${row.id_produk}">
                        ${safe(row.nama_produk)} - ${rupiah(row.harga_jual)} (Stok: ${row.stok})
                    </option>
                `).join("");
    }

    const tabel = $("penjualanTable");

    if (tabel) {
        tabel.innerHTML = penjualan.data.length
            ? penjualan.data.map(row => `
                <tr>
                    <td>${safe(row.nomor_penjualan)}</td>
                    <td>${tanggal(row.tanggal_penjualan)}</td>
                    <td>${safe(row.nama_pelanggan || "Umum")}</td>
                    <td>${rupiah(row.total_penjualan)}</td>
                    <td>${safe(row.metode_pembayaran)}</td>
                    <td><span class="badge" data-v="${safe(row.status)}">${safe(row.status)}</span></td>
                </tr>
            `).join("")
            : kosong();
    }

    tampilkanKeranjang();
}

function tambahKeranjang() {
    const id = Number($("jualProduk")?.value);
    const jumlah = Number($("jualJumlah")?.value);

    const produk = daftarProdukPenjualan.find(
        row => Number(row.id_produk) === id
    );

    if (!produk || !Number.isInteger(jumlah) || jumlah < 1) {
        pesan("Pilih produk dan masukkan jumlah yang benar.", "error");
        return;
    }

    const ada = keranjang.find(item => item.id_produk === id);
    const jumlahBaru = (ada ? ada.jumlah : 0) + jumlah;

    if (jumlahBaru > Number(produk.stok)) {
        pesan("Jumlah melebihi stok produk yang tersedia.", "error");
        return;
    }

    if (ada) {
        ada.jumlah = jumlahBaru;
    } else {
        keranjang.push({
            id_produk: id,
            nama_produk: produk.nama_produk,
            harga_jual: Number(produk.harga_jual),
            jumlah: jumlah
        });
    }

    tampilkanKeranjang();
}

function tampilkanKeranjang() {
    const tabel = $("cartTable");
    if (!tabel) return;

    tabel.innerHTML = keranjang.length
        ? keranjang.map((item, index) => `
            <tr>
                <td>${safe(item.nama_produk)}</td>
                <td>${rupiah(item.harga_jual)}</td>
                <td>${item.jumlah}</td>
                <td>${rupiah(item.harga_jual * item.jumlah)}</td>
                <td>
                    <button
                        type="button"
                        onclick="hapusDariKeranjang(${index})">
                        Hapus
                    </button>
                </td>
            </tr>
        `).join("")
        : kosong("Keranjang masih kosong.");

    const total = keranjang.reduce(
        (sum, item) => sum + Number(item.harga_jual) * Number(item.jumlah),
        0
    );

    if ($("cartTotal")) {
        $("cartTotal").textContent = "Total: " + rupiah(total);
    }
}

function hapusDariKeranjang(index) {
    keranjang.splice(index, 1);
    tampilkanKeranjang();
}

function tampilkanBuktiTransaksi(data) {
    const lama = document.getElementById("buktiTransaksi");
    if (lama) lama.remove();

    const modal = document.createElement("div");
    modal.id = "buktiTransaksi";

    modal.style.cssText = `
        position: fixed;
        inset: 0;
        background: rgba(0,0,0,0.55);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 99999;
        padding: 20px;
    `;

    modal.innerHTML = `
        <div style="
            background: #fff;
            color: #252A30;
            width: 100%;
            max-width: 430px;
            padding: 28px;
            border-radius: 16px;
            box-shadow: 0 15px 45px rgba(0,0,0,0.2);
        ">
            <div style="text-align:center; margin-bottom:24px;">
                <div style="font-size:42px; color:#3F8065;">✓</div>
                <h2 style="margin:8px 0;">Transaksi Berhasil!</h2>
                <p style="color:#92979B; margin:0;">
                    Pembayaran telah berhasil disimpan.
                </p>
            </div>

            <div style="
                border-top:1px dashed #D8D3C9;
                border-bottom:1px dashed #D8D3C9;
                padding:18px 0;
            ">
                <p style="margin:5px 0; color:#737A80;">Nomor Transaksi</p>
                <strong>${safe(data.nomor_penjualan)}</strong>

                <div style="display:flex; justify-content:space-between; margin-top:20px;">
                    <span>Total Belanja</span>
                    <strong>${rupiah(data.total_penjualan)}</strong>
                </div>

                <div style="display:flex; justify-content:space-between; margin-top:12px;">
                    <span>Jumlah Dibayar</span>
                    <strong>${rupiah(data.jumlah_bayar)}</strong>
                </div>
            </div>

            <div style="
                background:#F5F2EB;
                padding:18px;
                border-radius:10px;
                margin-top:18px;
                text-align:center;
            ">
                <p style="margin:0 0 8px; color:#737A80;">
                    KEMBALIAN
                </p>
                <h1 style="margin:0; color:#3F8065; font-size:30px;">
                    ${rupiah(data.kembalian)}
                </h1>
            </div>

            <button id="tutupBuktiTransaksi" style="
                width:100%;
                margin-top:22px;
                padding:13px;
                border:0;
                border-radius:9px;
                background:#20252B;
                color:white;
                font-weight:600;
                cursor:pointer;
            ">
                Tutup
            </button>
        </div>
    `;

    document.body.appendChild(modal);

    document.getElementById("tutupBuktiTransaksi")
        .addEventListener("click", () => modal.remove());
}


async function checkout() {
    if (!keranjang.length) {
        pesan("Keranjang masih kosong.", "error");
        return;
    }

    const data = {
        id_pelanggan: $("jualPelanggan")?.value || null,
        metode_pembayaran: $("jualMetode")?.value,
        jumlah_bayar: $("jualBayar")?.value,
        items: keranjang.map(item => ({
            id_produk: item.id_produk,
            jumlah: item.jumlah
        }))
    };

    try {
        const hasil = await api("/api/penjualan", {
            method: "POST",
            body: JSON.stringify(data)
        });

        // Kosongkan keranjang setelah transaksi berhasil
        keranjang = [];
        tampilkanKeranjang();

        if ($("jualBayar")) {
            $("jualBayar").value = "";
        }

        // Tampilkan bukti pembayaran
        tampilkanBuktiTransaksi(hasil.data);

        // Perbarui riwayat dan stok produk
        try {
            await muatPenjualan();
        } catch (error) {
            console.error("Gagal memperbarui tampilan:", error);
        }

    } catch (error) {
        pesan(error.message, "error");
    }
}

/* STOK */

async function muatStok() {
    const [mutasi, produk] = await Promise.all([
        api("/api/mutasi-stok"),
        api("/api/produk")
    ]);

    if ($("stokProduk")) {
        $("stokProduk").innerHTML =
            `<option value="">Pilih produk</option>` +
            produk.data.map(row =>
                `<option value="${row.id_produk}">${safe(row.nama_produk)} (Stok: ${row.stok})</option>`
            ).join("");
    }

    const tabel = $("stokTable");
    if (!tabel) return;

    tabel.innerHTML = mutasi.data.length
        ? mutasi.data.map(row => `
            <tr>
                <td>${tanggal(row.tanggal_mutasi)}</td>
                <td>${safe(row.nama_produk)}</td>
                <td><span class="badge" data-v="${safe(row.jenis_mutasi)}">${safe(row.jenis_mutasi)}</span></td>
                <td>${row.jumlah}</td>
                <td>${row.stok_sebelum}</td>
                <td>${row.stok_sesudah}</td>
                <td>${safe(row.nama_user)}</td>
                <td>${safe(row.keterangan || "-")}</td>
            </tr>
        `).join("")
        : kosong();
}

async function simpanStok(event) {
    event.preventDefault();

    const data = {
        id_produk: $("stokProduk").value,
        jenis_mutasi: $("stokJenis").value,
        jumlah: $("stokJumlah").value,
        keterangan: $("stokKeterangan").value
    };

    try {
        await api("/api/mutasi-stok", {
            method: "POST",
            body: JSON.stringify(data)
        });

        $("stokForm").reset();
        await muatStok();
        pesan("Mutasi stok berhasil disimpan.");
    } catch (error) {
        pesan(error.message, "error");
    }
}

/* LAPORAN */

function tanggalInput(date) {
    const tahun = date.getFullYear();
    const bulan = String(date.getMonth() + 1).padStart(2, "0");
    const hari = String(date.getDate()).padStart(2, "0");

    return `${tahun}-${bulan}-${hari}`;
}

function pilihPeriodeLaporan(periode) {
    const sekarang = new Date();
    const mulai = new Date(sekarang);
    const selesai = new Date(sekarang);

    if (periode === "hari") {
        // Hari ini
    } else if (periode === "7hari") {
        mulai.setDate(sekarang.getDate() - 6);
    } else if (periode === "bulan") {
        mulai.setDate(1);
    } else if (periode === "lalu") {
        mulai.setMonth(sekarang.getMonth() - 1);
        mulai.setDate(1);
        selesai.setDate(0);
    } else if (periode === "tahun") {
        mulai.setMonth(0, 1);
    } else if (periode === "semua") {
        mulai.setFullYear(2000, 0, 1);
    }

    $("laporanMulai").value = tanggalInput(mulai);
    $("laporanSelesai").value = tanggalInput(selesai);

    cariLaporan();
}

async function cariLaporan() {
    const mulai = $("laporanMulai")?.value;
    const selesai = $("laporanSelesai")?.value;

    if (!mulai || !selesai) {
        pesan("Tanggal awal dan akhir wajib diisi.", "error");
        return;
    }

    if (mulai > selesai) {
        pesan("Tanggal awal tidak boleh melewati tanggal akhir.", "error");
        return;
    }

    try {
        const hasil = await api(
            `/api/laporan/penjualan?mulai=${encodeURIComponent(mulai)}&selesai=${encodeURIComponent(selesai)}`
        );

        if ($("judulHasilLaporan")) {
            $("judulHasilLaporan").textContent = "Hasil Laporan Penjualan";
        }

        if ($("laporanHead")) {
            $("laporanHead").innerHTML = `
                <tr>
                    <th>Nomor Transaksi</th>
                    <th>Tanggal</th>
                    <th>Pelanggan</th>
                    <th>Kasir</th>
                    <th>Total</th>
                    <th>Pembayaran</th>
                    <th>Status</th>
                </tr>
            `;
        }

        if ($("laporanRingkasan")) {
            $("laporanRingkasan").innerHTML = `
                <div class="stat-card">
                    <span>Total Penjualan</span>
                    <strong>${rupiah(hasil.ringkasan.total_penjualan)}</strong>
                </div>
                <div class="stat-card">
                    <span>Jumlah Transaksi</span>
                    <strong>${hasil.ringkasan.jumlah_transaksi}</strong>
                </div>
            `;
        }

        if ($("laporanTable")) {
            $("laporanTable").innerHTML = hasil.data.length
                ? hasil.data.map(row => `
                    <tr>
                        <td>${safe(row.nomor_penjualan)}</td>
                        <td>${tanggal(row.tanggal_penjualan)}</td>
                        <td>${safe(row.nama_pelanggan || "Umum")}</td>
                        <td>${safe(row.nama_user)}</td>
                        <td>${rupiah(row.total_penjualan)}</td>
                        <td>${safe(row.metode_pembayaran)}</td>
                        <td><span class="badge" data-v="${safe(row.status)}">${safe(row.status)}</span></td>
                    </tr>
                `).join("")
                : kosong();
        }

    } catch (error) {
        pesan(error.message, "error");
    }
}

async function tampilkanLaporanStok() {
    try {
        const hasil = await api("/api/laporan/stok");

        if ($("judulHasilLaporan")) {
            $("judulHasilLaporan").textContent = "Hasil Laporan Stok";
        }

        if ($("laporanHead")) {
            $("laporanHead").innerHTML = `
                <tr>
                    <th>Kode</th>
                    <th>Produk</th>
                    <th>Kategori</th>
                    <th>Stok</th>
                    <th>Stok Minimum</th>
                    <th>Kondisi</th>
                </tr>
            `;
        }

        if ($("laporanTable")) {
            $("laporanTable").innerHTML = hasil.data.length
                ? hasil.data.map(row => `
                    <tr>
                        <td>${safe(row.kode_produk)}</td>
                        <td>${safe(row.nama_produk)}</td>
                        <td>${safe(row.nama_kategori || "-")}</td>
                        <td>${row.stok}</td>
                        <td>${row.stok_minimum}</td>
                        <td><span class="badge" data-v="${safe(row.kondisi_stok)}">${safe(row.kondisi_stok)}</span></td>
                    </tr>
                `).join("")
                : kosong();
        }

        if ($("laporanRingkasan")) {
            $("laporanRingkasan").innerHTML = "";
        }

    } catch (error) {
        pesan(error.message, "error");
    }
}

/* INISIALISASI */

async function mulai() {
    pasangLogin();

    const halaman = location.pathname.replace("/", "") || "index";

    if (halaman === "index") return;

    const berhasil = await cekLogin();
    if (!berhasil) return;

    pasangLogout();

    try {
        if (halaman === "dashboard") {
            await muatDashboard();

            pasangPencarianTabel(
                "cariDashboard",
                "recentTransactions"
            );
        }

        if (halaman === "kategori") {
            await muatKategori();

            pasangPencarianTabel(
                "cariKategori",
                "kategoriTable"
            );

            $("kategoriForm")?.addEventListener(
                "submit",
                simpanKategori
            );
        }

        if (halaman === "produk") {
            await muatProduk();

            pasangPencarianTabel(
                "cariProduk",
                "produkTable"
            );

            $("produkForm")?.addEventListener(
                "submit",
                simpanProduk
            );
        }

        if (halaman === "pelanggan") {
            await muatPelanggan();

            pasangPencarianTabel(
                "cariPelanggan",
                "pelangganTable"
            );

            $("pelangganForm")?.addEventListener(
                "submit",
                simpanPelanggan
            );
        }

        if (halaman === "pengguna") {
            await muatPengguna();

            pasangPencarianTabel(
                "cariPengguna",
                "penggunaTable"
            );

            $("penggunaForm")?.addEventListener(
                "submit",
                simpanPengguna
            );
        }

        if (halaman === "penjualan") {
            await muatPenjualan();

            pasangPencarianTabel(
                "cariPenjualan",
                "penjualanTable"
            );

            $("addCartButton")?.addEventListener(
                "click",
                tambahKeranjang
            );

            $("checkoutButton")?.addEventListener(
                "click",
                checkout
            );
        }

        if (halaman === "stok") {
            await muatStok();

            pasangPencarianTabel(
                "cariStok",
                "stokTable"
            );

            $("stokForm")?.addEventListener(
                "submit",
                simpanStok
            );
        }

        if (halaman === "laporan") {
            $("cariLaporan")?.addEventListener(
                "click",
                cariLaporan
            );

            $("laporanStokButton")?.addEventListener(
                "click",
                tampilkanLaporanStok
            );

            document.querySelectorAll("[data-periode]").forEach(button => {
                button.addEventListener("click", () => {
                    pilihPeriodeLaporan(button.dataset.periode);
                });
            });

            pasangPencarianTabel(
                "cariLaporanTabel",
                "laporanTable"
            );

            // Periode awal: semua transaksi
            pilihPeriodeLaporan("semua");
        }

    } catch (error) {
        pesan(error.message, "error");
    }
}

document.addEventListener("DOMContentLoaded", mulai);
