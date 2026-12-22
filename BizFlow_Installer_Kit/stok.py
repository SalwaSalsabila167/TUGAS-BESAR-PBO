
from functools import wraps

from flask import Blueprint, jsonify, request, session
from database import db

stok_bp = Blueprint("stok", __name__)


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
                message="Akses ditolak. Fitur ini khusus administrator."
            ), 403

        return function(*args, **kwargs)

    return decorated_function


@stok_bp.route("/api/mutasi-stok", methods=["GET"])
@admin_required
def daftar_mutasi():
    data = db.fetch_all(
        """
        SELECT m.*, p.nama_produk, u.nama AS nama_user
        FROM mutasi_stok m
        JOIN produk p ON m.id_produk=p.id_produk
        JOIN users u ON m.id_user=u.id_user
        ORDER BY m.tanggal_mutasi DESC
        """
    )

    return jsonify(success=True, data=data)


@stok_bp.route("/api/mutasi-stok", methods=["POST"])
@admin_required
def tambah_mutasi():
    data = request.get_json(silent=True) or {}

    try:
        id_produk = int(data.get("id_produk"))
        jumlah = int(data.get("jumlah"))
    except (ValueError, TypeError):
        return jsonify(
            success=False,
            message="Produk dan jumlah harus valid."
        ), 400

    jenis = data.get("jenis_mutasi")
    keterangan = data.get("keterangan", "").strip()

    if jenis not in ("masuk", "keluar") or jumlah <= 0:
        return jsonify(
            success=False,
            message="Jenis dan jumlah mutasi tidak valid."
        ), 400

    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT stok FROM produk WHERE id_produk=%s FOR UPDATE",
            (id_produk,)
        )
        produk = cursor.fetchone()

        if not produk:
            raise ValueError("Produk tidak ditemukan.")

        sebelum = produk["stok"]
        sesudah = sebelum + jumlah if jenis == "masuk" else sebelum - jumlah

        if sesudah < 0:
            raise ValueError("Stok tidak mencukupi untuk pengurangan.")

        cursor.execute(
            "UPDATE produk SET stok=%s WHERE id_produk=%s",
            (sesudah, id_produk)
        )

        cursor.execute(
            """
            INSERT INTO mutasi_stok
            (id_produk, id_user, id_penjualan, tanggal_mutasi,
             jenis_mutasi, jumlah, stok_sebelum, stok_sesudah, keterangan)
            VALUES (%s,%s,NULL,NOW(),%s,%s,%s,%s,%s)
            """,
            (
                id_produk, session["user_id"], jenis,
                jumlah, sebelum, sesudah, keterangan
            )
        )

        connection.commit()
        return jsonify(
            success=True,
            message="Mutasi stok berhasil disimpan."
        )

    except Exception as error:
        connection.rollback()
        return jsonify(success=False, message=str(error)), 400

    finally:
        cursor.close()
        connection.close()
