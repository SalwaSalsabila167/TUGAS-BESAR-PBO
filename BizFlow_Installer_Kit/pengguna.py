from functools import wraps

from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash

from database import db


pengguna_bp = Blueprint("pengguna", __name__)


# =========================================
# PEMERIKSAAN HAK AKSES ADMIN
# =========================================

def admin_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            return jsonify(
                success=False,
                message="Silakan login terlebih dahulu."
            ), 401

        if session.get("role") != "admin":
            return jsonify(
                success=False,
                message="Akses ditolak. Khusus administrator."
            ), 403

        return function(*args, **kwargs)

    return decorated_function


# =========================================
# DAFTAR PENGGUNA
# =========================================

@pengguna_bp.route("/api/pengguna", methods=["GET"])
@admin_required
def daftar_pengguna():

    data = db.fetch_all(
        """
        SELECT id_user, nama, username, role, status
        FROM users
        ORDER BY nama ASC
        """
    )

    return jsonify(
        success=True,
        data=data
    )


# =========================================
# TAMBAH PENGGUNA
# =========================================

@pengguna_bp.route("/api/pengguna", methods=["POST"])
@admin_required
def tambah_pengguna():

    data = request.get_json(silent=True) or {}

    nama = data.get("nama", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    status = data.get("status", "aktif")

    if not nama or not username or len(password) < 6:
        return jsonify(
            success=False,
            message="Nama, username, dan password minimal 6 karakter wajib diisi."
        ), 400

    if status not in ("aktif", "nonaktif"):
        return jsonify(
            success=False,
            message="Status tidak valid."
        ), 400

    db.execute(
        """
        INSERT INTO users
            (nama, username, password_hash, role, status)
        VALUES
            (%s, %s, %s, 'kasir', %s)
        """,
        (
            nama,
            username,
            generate_password_hash(password),
            status
        )
    )

    return jsonify(
        success=True,
        message="Pengguna berhasil ditambahkan."
    )


# =========================================
# UBAH DATA PENGGUNA
# =========================================

@pengguna_bp.route("/api/pengguna/<int:id_user>", methods=["PUT"])
@admin_required
def ubah_pengguna(id_user):

    data = request.get_json(silent=True) or {}

    nama = data.get("nama", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    status = data.get("status", "aktif")

    if not nama or not username:
        return jsonify(
            success=False,
            message="Nama dan username wajib diisi."
        ), 400

    if status not in ("aktif", "nonaktif"):
        return jsonify(
            success=False,
            message="Status tidak valid."
        ), 400

    # Admin tidak boleh menonaktifkan akunnya sendiri
    if (
        id_user == session["user_id"]
        and status == "nonaktif"
    ):
        return jsonify(
            success=False,
            message="Akun admin yang sedang digunakan tidak dapat dinonaktifkan."
        ), 400

    if password:

        if len(password) < 6:
            return jsonify(
                success=False,
                message="Password minimal 6 karakter."
            ), 400

        db.execute(
            """
            UPDATE users
            SET
                nama = %s,
                username = %s,
                password_hash = %s,
                status = %s
            WHERE id_user = %s
            """,
            (
                nama,
                username,
                generate_password_hash(password),
                status,
                id_user
            )
        )

    else:

        db.execute(
            """
            UPDATE users
            SET
                nama = %s,
                username = %s,
                status = %s
            WHERE id_user = %s
            """,
            (
                nama,
                username,
                status,
                id_user
            )
        )

    return jsonify(
        success=True,
        message="Pengguna berhasil diperbarui."
    )


# =========================================
# HAPUS PENGGUNA
# =========================================

@pengguna_bp.route("/api/pengguna/<int:id_user>", methods=["DELETE"])
@admin_required
def hapus_pengguna(id_user):

    if id_user == session["user_id"]:
        return jsonify(
            success=False,
            message="Akun yang sedang digunakan tidak dapat dihapus."
        ), 400

    pengguna = db.fetch_one(
        """
        SELECT role
        FROM users
        WHERE id_user = %s
        """,
        (id_user,)
    )

    if not pengguna:
        return jsonify(
            success=False,
            message="Pengguna tidak ditemukan."
        ), 404

    if pengguna["role"] == "admin":
        return jsonify(
            success=False,
            message="Akun administrator tidak dapat dihapus melalui menu ini."
        ), 400

    jumlah = db.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM penjualan
        WHERE id_user = %s
        """,
        (id_user,)
    )["total"]

    if jumlah:
        return jsonify(
            success=False,
            message="Pengguna memiliki riwayat transaksi dan tidak dapat dihapus."
        ), 400

    db.execute(
        "DELETE FROM users WHERE id_user = %s",
        (id_user,)
    )

    return jsonify(
        success=True,
        message="Pengguna berhasil dihapus."
    )