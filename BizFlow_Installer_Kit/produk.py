
from functools import wraps
from flask import Blueprint, jsonify, request, session
from database import db, IntegrityError, Error

produk_bp = Blueprint("produk", __name__)


def wajib_login():
    return "user_id" in session


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not wajib_login():
            return jsonify(
                success=False,
                message="Silakan login terlebih dahulu."
            ), 401

        if session.get("role") != "admin":
            return jsonify(
                success=False,
                message="Akses ditolak. Fitur ini hanya untuk Admin."
            ), 403

        return function(*args, **kwargs)

    return wrapper


def ambil_produk():
    return db.fetch_all(
        """
        SELECT p.*, k.nama_kategori
        FROM produk p
        LEFT JOIN kategori k
            ON p.id_kategori = k.id_kategori
        ORDER BY p.nama_produk ASC
        """
    )


def validasi_produk(data):
    kode = str(data.get("kode_produk", "")).strip()
    nama = str(data.get("nama_produk", "")).strip()
    kategori = data.get("id_kategori")
    status = data.get("status", "aktif")

    if not kode or not nama or not kategori:
        raise ValueError("Kode, nama, dan kategori wajib diisi.")

    if status not in ("aktif", "nonaktif"):
        raise ValueError("Status produk tidak valid.")

    try:
        kategori = int(kategori)
        beli = float(data.get("harga_beli", 0))
        jual = float(data.get("harga_jual", 0))
        stok = int(data.get("stok", 0))
        minimum = int(data.get("stok_minimum", 0))

        if kategori <= 0:
            raise ValueError()

        if beli < 0 or jual < 0 or stok < 0 or minimum < 0:
            raise ValueError()

    except (ValueError, TypeError):
        raise ValueError(
            "Kategori, harga, dan stok harus berupa angka valid dan tidak boleh negatif."
        )

    return kode, nama, kategori, beli, jual, stok, minimum, status


# ==========================================
# DAFTAR PRODUK - ADMIN DAN KASIR
# ==========================================

@produk_bp.route("/api/produk", methods=["GET"])
def daftar_produk():
    if not wajib_login():
        return jsonify(
            success=False,
            message="Silakan login terlebih dahulu."
        ), 401

    return jsonify(success=True, data=ambil_produk())


# ==========================================
# TAMBAH PRODUK - ADMIN SAJA
# ==========================================

@produk_bp.route("/api/produk", methods=["POST"])
@admin_required
def tambah_produk():
    data = request.get_json(silent=True) or {}

    try:
        nilai = validasi_produk(data)

        db.execute(
            """
            INSERT INTO produk
            (
                kode_produk,
                nama_produk,
                id_kategori,
                harga_beli,
                harga_jual,
                stok,
                stok_minimum,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            nilai
        )

        return jsonify(
            success=True,
            message="Produk berhasil ditambahkan."
        )

    except ValueError as error:
        return jsonify(success=False, message=str(error)), 400

    except IntegrityError:
        return jsonify(
            success=False,
            message="Kode produk sudah digunakan atau kategori tidak tersedia."
        ), 400

    except Error as error:
        print(f"Kesalahan tambah produk: {error}")
        return jsonify(
            success=False,
            message="Terjadi kesalahan saat menyimpan produk."
        ), 500


# ==========================================
# EDIT PRODUK - ADMIN SAJA
# ==========================================

@produk_bp.route("/api/produk/<int:id_produk>", methods=["PUT"])
@admin_required
def ubah_produk(id_produk):
    data = request.get_json(silent=True) or {}

    try:
        nilai = validasi_produk(data)

        db.execute(
            """
            UPDATE produk
            SET
                kode_produk = %s,
                nama_produk = %s,
                id_kategori = %s,
                harga_beli = %s,
                harga_jual = %s,
                stok = %s,
                stok_minimum = %s,
                status = %s
            WHERE id_produk = %s
            """,
            (*nilai, id_produk)
        )

        return jsonify(
            success=True,
            message="Produk berhasil diperbarui."
        )

    except ValueError as error:
        return jsonify(success=False, message=str(error)), 400

    except IntegrityError:
        return jsonify(
            success=False,
            message="Kode produk sudah digunakan atau kategori tidak tersedia."
        ), 400

    except Error as error:
        print(f"Kesalahan ubah produk: {error}")
        return jsonify(
            success=False,
            message="Terjadi kesalahan saat memperbarui produk."
        ), 500


# ==========================================
# HAPUS PRODUK - ADMIN SAJA
# ==========================================

@produk_bp.route("/api/produk/<int:id_produk>", methods=["DELETE"])
@admin_required
def hapus_produk(id_produk):
    try:
        produk = db.fetch_one(
            "SELECT id_produk FROM produk WHERE id_produk = %s",
            (id_produk,)
        )

        if not produk:
            return jsonify(
                success=False,
                message="Produk tidak ditemukan."
            ), 404

        jumlah = db.fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM detail_penjualan
            WHERE id_produk = %s
            """,
            (id_produk,)
        )["total"]

        if jumlah:
            return jsonify(
                success=False,
                message="Produk memiliki riwayat transaksi dan tidak dapat dihapus."
            ), 400

        db.execute(
            "DELETE FROM produk WHERE id_produk = %s",
            (id_produk,)
        )

        return jsonify(
            success=True,
            message="Produk berhasil dihapus."
        )

    except Error as error:
        print(f"Kesalahan hapus produk: {error}")
        return jsonify(
            success=False,
            message="Terjadi kesalahan saat menghapus produk."
        ), 500
