
import hashlib
import hmac
from datetime import date, datetime
from decimal import Decimal
from functools import wraps

from flask import (
    Blueprint,
    jsonify,
    render_template,
    request,
    session,
    redirect
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import db


dashboard_bp = Blueprint("dashboard", __name__)


# =========================================
# PEMERIKSAAN HAK AKSES
# =========================================

def login_required():
    return "user_id" in session


def admin_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):

        if not login_required():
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
# KONVERSI DATA MYSQL KE JSON
# =========================================

def konversi_json(nilai):

    if isinstance(nilai, Decimal):
        return float(nilai)

    if isinstance(nilai, (datetime, date)):
        return nilai.isoformat()

    if isinstance(nilai, dict):
        return {
            key: konversi_json(value)
            for key, value in nilai.items()
        }

    if isinstance(nilai, (list, tuple)):
        return [
            konversi_json(item)
            for item in nilai
        ]

    return nilai


# =========================================
# VERIFIKASI PASSWORD
# =========================================

def verifikasi_password(password, password_hash):

    if not password or not password_hash:
        return False

    # Format lama BizFlow: salt$hash
    try:
        salt, hash_asli = password_hash.split("$")

        if len(salt) == 32 and len(hash_asli) == 64:

            hasil = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                600000
            )

            return hmac.compare_digest(
                hasil.hex(),
                hash_asli
            )

    except (ValueError, TypeError):
        pass

    # Format Werkzeug
    try:
        return check_password_hash(
            password_hash,
            password
        )
    except (ValueError, TypeError):
        return False


# =========================================
# HALAMAN WEBSITE
# =========================================

@dashboard_bp.route("/")
def index():

    if login_required():
        return redirect("/dashboard")

    return render_template("index.html")

@dashboard_bp.route("/dashboard")
@dashboard_bp.route("/kategori")
@dashboard_bp.route("/produk")
@dashboard_bp.route("/pelanggan")
@dashboard_bp.route("/pengguna")
@dashboard_bp.route("/penjualan")
@dashboard_bp.route("/stok")
@dashboard_bp.route("/laporan")
def halaman():

    if not login_required():
        return redirect("/")

    nama_halaman = request.path.strip("/") or "dashboard"

    # Halaman khusus administrator
    halaman_admin = ("pengguna", "stok", "laporan")

    if (
        nama_halaman in halaman_admin
        and session.get("role") != "admin"
    ):
        return redirect("/dashboard")

    return render_template(
        f"{nama_halaman}.html"
    )



# =========================================
# LOGIN
# =========================================

@dashboard_bp.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify(
            success=False,
            message="Username dan password wajib diisi."
        ), 400

    user = db.fetch_one(
        """
        SELECT *
        FROM users
        WHERE username = %s
          AND status = 'aktif'
        """,
        (username,)
    )

    if not user:
        return jsonify(
            success=False,
            message="Username atau password salah."
        ), 401

    if not verifikasi_password(
        password,
        user["password_hash"]
    ):
        return jsonify(
            success=False,
            message="Username atau password salah."
        ), 401

    session.clear()

    session["user_id"] = user["id_user"]
    session["nama"] = user["nama"]
    session["username"] = user["username"]
    session["role"] = user["role"]

    return jsonify(
        success=True,
        message="Login berhasil.",
        user={
            "id_user": user["id_user"],
            "nama": user["nama"],
            "username": user["username"],
            "role": user["role"]
        }
    )


# =========================================
# CEK SESSION
# =========================================

@dashboard_bp.route("/api/session")
def cek_session():

    if not login_required():
        return jsonify(
            success=False,
            message="Belum login."
        ), 401

    return jsonify(
        success=True,
        user={
            "id_user": session["user_id"],
            "nama": session["nama"],
            "username": session["username"],
            "role": session["role"]
        }
    )


# =========================================
# LOGOUT
# =========================================

@dashboard_bp.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify(
        success=True,
        message="Berhasil logout."
    )


# =========================================
# PEMBUATAN ADMIN PERTAMA
# =========================================

@dashboard_bp.route("/api/setup-admin", methods=["POST"])
def setup_admin():

    jumlah_data = db.fetch_one(
        "SELECT COUNT(*) AS total FROM users"
    )

    jumlah = jumlah_data["total"]

    if jumlah > 0:
        return jsonify(
            success=False,
            message="Admin sudah dibuat."
        ), 403

    data = request.get_json(silent=True) or {}

    nama = data.get("nama", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not nama or not username or len(password) < 6:
        return jsonify(
            success=False,
            message=(
                "Lengkapi nama, username, dan "
                "password minimal 6 karakter."
            )
        ), 400

    db.execute(
        """
        INSERT INTO users
            (nama, username, password_hash, role, status)
        VALUES
            (%s, %s, %s, 'admin', 'aktif')
        """,
        (
            nama,
            username,
            generate_password_hash(password)
        )
    )

    return jsonify(
        success=True,
        message="Admin berhasil dibuat."
    )


# =========================================
# DATA DASHBOARD
# =========================================


@dashboard_bp.route("/api/dashboard")
def data_dashboard():

    if not login_required():
        return jsonify(
            success=False,
            message="Silakan login."
        ), 401

    # Ringkasan penjualan hari ini
    ringkasan = db.fetch_one(
        """
        SELECT
            COALESCE(SUM(total_penjualan), 0) AS total_penjualan,
            COUNT(*) AS jumlah_transaksi
        FROM penjualan
        WHERE status = 'selesai'
          AND DATE(tanggal_penjualan) = DATE('now','localtime')
        """
    )

    # Jumlah produk aktif
    jumlah_produk_data = db.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM produk
        WHERE status = 'aktif'
        """
    )

    # Produk dengan stok menipis
    stok_menipis_data = db.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM produk
        WHERE status = 'aktif'
          AND stok <= stok_minimum
        """
    )

    # Transaksi terbaru
    transaksi = db.fetch_all(
        """
        SELECT
            p.nomor_penjualan,
            p.tanggal_penjualan,
            p.total_penjualan,
            p.metode_pembayaran,
            pl.nama_pelanggan
        FROM penjualan p
        LEFT JOIN pelanggan pl
            ON p.id_pelanggan = pl.id_pelanggan
        WHERE p.status = 'selesai'
        ORDER BY p.tanggal_penjualan DESC
        LIMIT 8
        """
    )

    # Grafik penjualan 7 hari terakhir
    grafik = db.fetch_all(
        """
        SELECT
            DATE(tanggal_penjualan) AS tanggal,
            COALESCE(SUM(total_penjualan), 0) AS total
        FROM penjualan
        WHERE status = 'selesai'
          AND tanggal_penjualan >=
              DATE('now','localtime','-6 day')
          AND tanggal_penjualan < DATE('now','localtime','+1 day')
        GROUP BY DATE(tanggal_penjualan)
        ORDER BY tanggal ASC
        """
    )

    # Produk terlaris berdasarkan jumlah unit terjual
    produk_terlaris = db.fetch_all(
        """
        SELECT
            pr.nama_produk,
            SUM(dp.jumlah) AS jumlah_terjual,
            SUM(dp.subtotal) AS total_penjualan
        FROM detail_penjualan dp
        JOIN penjualan p
            ON dp.id_penjualan = p.id_penjualan
        JOIN produk pr
            ON dp.id_produk = pr.id_produk
        WHERE p.status = 'selesai'
        GROUP BY pr.id_produk, pr.nama_produk
        ORDER BY jumlah_terjual DESC
        LIMIT 5
        """
    )

    data_dashboard = {
        "total_penjualan": float(
            ringkasan["total_penjualan"] or 0
        ),

        "jumlah_transaksi": int(
            ringkasan["jumlah_transaksi"] or 0
        ),

        "jumlah_produk": int(
            jumlah_produk_data["total"] or 0
        ),

        "stok_menipis": int(
            stok_menipis_data["total"] or 0
        ),

        "transaksi_terbaru": konversi_json(
            transaksi or []
        ),

        "grafik_penjualan": konversi_json(
            grafik or []
        ),

        "produk_terlaris": konversi_json(
            produk_terlaris or []
        )
    }

    return jsonify(
        success=True,
        data=data_dashboard
    )
