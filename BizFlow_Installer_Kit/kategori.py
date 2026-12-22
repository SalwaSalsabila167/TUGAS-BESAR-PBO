
from functools import wraps
from flask import Blueprint, jsonify, request, session
from database import db

kategori_bp = Blueprint("kategori", __name__)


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


# ==========================================
# DAFTAR KATEGORI - ADMIN DAN KASIR
# ==========================================

@kategori_bp.route("/api/kategori", methods=["GET"])
def daftar_kategori():
    if not wajib_login():
        return jsonify(
            success=False,
            message="Silakan login."
        ), 401

    data = db.fetch_all(
        "SELECT * FROM kategori ORDER BY nama_kategori ASC"
    )

    return jsonify(success=True, data=data)


# ==========================================
# TAMBAH KATEGORI - ADMIN SAJA
# ==========================================

@kategori_bp.route("/api/kategori", methods=["POST"])
@admin_required
def tambah_kategori():
    data = request.get_json(silent=True) or {}

    nama = str(data.get("nama_kategori", "")).strip()
    deskripsi = data.get("deskripsi", "")

    if not nama:
        return jsonify(
            success=False,
            message="Nama kategori wajib diisi."
        ), 400

    db.execute(
        """
        INSERT INTO kategori (nama_kategori, deskripsi)
        VALUES (%s, %s)
        """,
        (nama, deskripsi)
    )

    return jsonify(
        success=True,
        message="Kategori berhasil ditambahkan."
    )


# ==========================================
# EDIT KATEGORI - ADMIN SAJA
# ==========================================

@kategori_bp.route("/api/kategori/<int:id_kategori>", methods=["PUT"])
@admin_required
def ubah_kategori(id_kategori):
    data = request.get_json(silent=True) or {}

    nama = str(data.get("nama_kategori", "")).strip()
    deskripsi = data.get("deskripsi", "")

    if not nama:
        return jsonify(
            success=False,
            message="Nama kategori wajib diisi."
        ), 400

    db.execute(
        """
        UPDATE kategori
        SET nama_kategori = %s,
            deskripsi = %s
        WHERE id_kategori = %s
        """,
        (nama, deskripsi, id_kategori)
    )

    return jsonify(
        success=True,
        message="Kategori berhasil diperbarui."
    )


# ==========================================
# HAPUS KATEGORI - ADMIN SAJA
# ==========================================

@kategori_bp.route("/api/kategori/<int:id_kategori>", methods=["DELETE"])
@admin_required
def hapus_kategori(id_kategori):
    jumlah = db.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM produk
        WHERE id_kategori = %s
        """,
        (id_kategori,)
    )["total"]

    if jumlah:
        return jsonify(
            success=False,
            message="Kategori tidak dapat dihapus karena masih digunakan produk."
        ), 400

    db.execute(
        "DELETE FROM kategori WHERE id_kategori = %s",
        (id_kategori,)
    )

    return jsonify(
        success=True,
        message="Kategori berhasil dihapus."
    )
