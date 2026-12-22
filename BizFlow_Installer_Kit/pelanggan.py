from flask import Blueprint, jsonify, request, session
from database import db

pelanggan_bp = Blueprint("pelanggan", __name__)


def wajib_login():
    return "user_id" in session


@pelanggan_bp.route("/api/pelanggan", methods=["GET"])
def daftar_pelanggan():
    if not wajib_login():
        return jsonify(success=False), 401

    data = db.fetch_all(
        "SELECT * FROM pelanggan ORDER BY nama_pelanggan ASC"
    )
    return jsonify(success=True, data=data)


@pelanggan_bp.route("/api/pelanggan", methods=["POST"])
def tambah_pelanggan():
    if not wajib_login():
        return jsonify(success=False), 401

    data = request.get_json(silent=True) or {}
    nama = data.get("nama_pelanggan", "").strip()
    telepon = data.get("nomor_telepon", "")
    alamat = data.get("alamat", "")

    if not nama:
        return jsonify(success=False, message="Nama pelanggan wajib diisi."), 400

    db.execute(
        """
        INSERT INTO pelanggan (nama_pelanggan, nomor_telepon, alamat)
        VALUES (%s,%s,%s)
        """,
        (nama, telepon, alamat)
    )
    return jsonify(success=True, message="Pelanggan berhasil ditambahkan.")


@pelanggan_bp.route("/api/pelanggan/<int:id_pelanggan>", methods=["PUT"])
def ubah_pelanggan(id_pelanggan):
    if not wajib_login():
        return jsonify(success=False), 401

    data = request.get_json(silent=True) or {}
    nama = data.get("nama_pelanggan", "").strip()
    telepon = data.get("nomor_telepon", "")
    alamat = data.get("alamat", "")

    if not nama:
        return jsonify(success=False, message="Nama pelanggan wajib diisi."), 400

    db.execute(
        """
        UPDATE pelanggan
        SET nama_pelanggan=%s, nomor_telepon=%s, alamat=%s
        WHERE id_pelanggan=%s
        """,
        (nama, telepon, alamat, id_pelanggan)
    )
    return jsonify(success=True, message="Pelanggan berhasil diperbarui.")


@pelanggan_bp.route("/api/pelanggan/<int:id_pelanggan>", methods=["DELETE"])
def hapus_pelanggan(id_pelanggan):
    if not wajib_login():
        return jsonify(success=False), 401

    jumlah = db.fetch_one(
        "SELECT COUNT(*) AS total FROM penjualan WHERE id_pelanggan=%s",
        (id_pelanggan,)
    )["total"]

    if jumlah:
        return jsonify(
            success=False,
            message="Pelanggan memiliki riwayat transaksi dan tidak dapat dihapus."
        ), 400

    db.execute(
        "DELETE FROM pelanggan WHERE id_pelanggan=%s",
        (id_pelanggan,)
    )
    return jsonify(success=True, message="Pelanggan berhasil dihapus.")