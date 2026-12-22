
from functools import wraps

from flask import Blueprint, jsonify, request, session
from database import db

laporan_bp = Blueprint("laporan", __name__)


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
                message="Akses ditolak. Laporan khusus administrator."
            ), 403

        return function(*args, **kwargs)

    return decorated_function


@laporan_bp.route("/api/laporan/penjualan", methods=["GET"])
@admin_required
def laporan_penjualan():
    mulai = request.args.get("mulai")
    selesai = request.args.get("selesai")

    if not mulai or not selesai:
        return jsonify(
            success=False,
            message="Periode tanggal wajib diisi."
        ), 400

    data = db.fetch_all(
        """
        SELECT p.nomor_penjualan, p.tanggal_penjualan,
               p.total_penjualan, p.metode_pembayaran,
               p.status, pl.nama_pelanggan, u.nama AS nama_user
        FROM penjualan p
        LEFT JOIN pelanggan pl ON p.id_pelanggan=pl.id_pelanggan
        JOIN users u ON p.id_user=u.id_user
        WHERE DATE(p.tanggal_penjualan) BETWEEN %s AND %s
        ORDER BY p.tanggal_penjualan DESC
        """,
        (mulai, selesai)
    )

    ringkasan = db.fetch_one(
        """
        SELECT
            COALESCE(SUM(total_penjualan), 0) AS total_penjualan,
            COUNT(*) AS jumlah_transaksi
        FROM penjualan
        WHERE status='selesai'
          AND DATE(tanggal_penjualan) BETWEEN %s AND %s
        """,
        (mulai, selesai)
    )

    return jsonify(
        success=True,
        ringkasan={
            "total_penjualan": float(ringkasan["total_penjualan"]),
            "jumlah_transaksi": ringkasan["jumlah_transaksi"]
        },
        data=data
    )


@laporan_bp.route("/api/laporan/stok", methods=["GET"])
@admin_required
def laporan_stok():
    data = db.fetch_all(
        """
        SELECT p.kode_produk, p.nama_produk, k.nama_kategori,
               p.stok, p.stok_minimum, p.harga_beli, p.harga_jual,
               CASE
                   WHEN p.stok <= p.stok_minimum THEN 'Menipis'
                   ELSE 'Aman'
               END AS kondisi_stok
        FROM produk p
        LEFT JOIN kategori k ON p.id_kategori=k.id_kategori
        WHERE p.status='aktif'
        ORDER BY p.nama_produk ASC
        """
    )

    return jsonify(success=True, data=data)
