from flask import Blueprint, jsonify, request, session
from database import db, Error

penjualan_bp = Blueprint("penjualan", __name__)


def wajib_login():
    return "user_id" in session


@penjualan_bp.route("/api/penjualan", methods=["GET"])
def daftar_penjualan():
    if not wajib_login():
        return jsonify(success=False), 401

    data = db.fetch_all(
        """
        SELECT p.*, pl.nama_pelanggan, u.nama AS nama_user
        FROM penjualan p
        LEFT JOIN pelanggan pl ON p.id_pelanggan=pl.id_pelanggan
        JOIN users u ON p.id_user=u.id_user
        ORDER BY p.tanggal_penjualan DESC
        """
    )
    return jsonify(success=True, data=data)


@penjualan_bp.route("/api/penjualan", methods=["POST"])
def buat_penjualan():
    if not wajib_login():
        return jsonify(success=False), 401

    data = request.get_json(silent=True) or {}
    items = data.get("items", [])
    id_pelanggan = data.get("id_pelanggan") or None
    metode = data.get("metode_pembayaran")
    jumlah_bayar = data.get("jumlah_bayar", 0)

    if not items:
        return jsonify(success=False, message="Keranjang masih kosong."), 400

    if metode not in ("tunai", "transfer"):
        return jsonify(success=False, message="Metode pembayaran tidak valid."), 400

    try:
        jumlah_bayar = float(jumlah_bayar)
        if jumlah_bayar < 0:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify(success=False, message="Jumlah pembayaran tidak valid."), 400

    connection = db.get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        total = 0
        rincian = []

        for item in items:
            id_produk = int(item["id_produk"])
            jumlah = int(item["jumlah"])

            if jumlah <= 0:
                raise ValueError("Jumlah produk harus lebih dari nol.")

            cursor.execute(
                """
                SELECT id_produk, nama_produk, harga_jual, stok
                FROM produk
                WHERE id_produk=%s AND status='aktif'
                FOR UPDATE
                """,
                (id_produk,)
            )
            produk = cursor.fetchone()

            if not produk:
                raise ValueError("Produk tidak ditemukan atau tidak aktif.")

            if produk["stok"] < jumlah:
                raise ValueError(
                    f"Stok {produk['nama_produk']} tidak mencukupi."
                )

            harga = float(produk["harga_jual"])
            subtotal = harga * jumlah
            total += subtotal

            rincian.append({
                "id_produk": id_produk,
                "jumlah": jumlah,
                "harga_jual": harga,
                "subtotal": subtotal,
                "stok_sebelum": produk["stok"],
                "nama_produk": produk["nama_produk"]
            })

        if jumlah_bayar < total:
            raise ValueError("Jumlah pembayaran kurang dari total transaksi.")

        kembalian = jumlah_bayar - total

        if metode == "transfer":
            kembalian = 0
            jumlah_bayar = total

        nomor = "BF" + __import__("datetime").datetime.now().strftime("%Y%m%d%H%M%S%f")

        cursor.execute(
            """
            INSERT INTO penjualan
            (nomor_penjualan, tanggal_penjualan, id_pelanggan, id_user,
             total_penjualan, metode_pembayaran, jumlah_bayar, kembalian, status)
            VALUES (%s,NOW(),%s,%s,%s,%s,%s,%s,'selesai')
            """,
            (
                nomor, id_pelanggan, session["user_id"],
                total, metode, jumlah_bayar, kembalian
            )
        )

        id_penjualan = cursor.lastrowid

        for item in rincian:
            cursor.execute(
                """
                INSERT INTO detail_penjualan
                (id_penjualan, id_produk, jumlah, harga_jual, subtotal)
                VALUES (%s,%s,%s,%s,%s)
                """,
                (
                    id_penjualan, item["id_produk"], item["jumlah"],
                    item["harga_jual"], item["subtotal"]
                )
            )

            stok_sesudah = item["stok_sebelum"] - item["jumlah"]

            cursor.execute(
                "UPDATE produk SET stok=%s WHERE id_produk=%s",
                (stok_sesudah, item["id_produk"])
            )

            cursor.execute(
                """
                INSERT INTO mutasi_stok
                (id_produk, id_user, id_penjualan, tanggal_mutasi,
                 jenis_mutasi, jumlah, stok_sebelum, stok_sesudah, keterangan)
                VALUES (%s,%s,%s,NOW(),'keluar',%s,%s,%s,%s)
                """,
                (
                    item["id_produk"], session["user_id"], id_penjualan,
                    item["jumlah"], item["stok_sebelum"], stok_sesudah,
                    f"Penjualan {nomor}"
                )
            )

        connection.commit()

        return jsonify(
            success=True,
            message="Transaksi berhasil disimpan.",
            data={
                "nomor_penjualan": nomor,
                "total_penjualan": total,
                "jumlah_bayar": jumlah_bayar,
                "kembalian": kembalian
            }
        )

    except (Error, ValueError, KeyError, TypeError) as error:
        connection.rollback()
        return jsonify(success=False, message=str(error)), 400

    finally:
        cursor.close()
        connection.close()