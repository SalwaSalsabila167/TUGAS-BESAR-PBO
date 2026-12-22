from getpass import getpass
from werkzeug.security import generate_password_hash
from database import db, IntegrityError, Error


def buat_admin():
    print("=" * 45)
    print("       BIZFLOW - PEMBUATAN ADMIN")
    print("=" * 45)

    try:
        if not db.test_connection():
            print("Koneksi database gagal.")
            print("Pastikan Laragon dan MySQL sudah aktif.")
            return

        jumlah = db.fetch_one(
            "SELECT COUNT(*) AS total FROM users"
        )["total"]

        if jumlah > 0:
            print("Akun pengguna sudah tersedia.")
            print("Pembuatan admin pertama dibatalkan.")
            return

        nama = input("Nama admin       : ").strip()
        username = input("Username         : ").strip()
        password = getpass("Password         : ")
        konfirmasi = getpass("Ulangi password : ")

        if not nama or not username or not password:
            print("Semua data wajib diisi.")
            return

        if len(password) < 6:
            print("Password minimal 6 karakter.")
            return

        if password != konfirmasi:
            print("Konfirmasi password tidak cocok.")
            return

        password_hash = generate_password_hash(password)

        db.execute(
            """
            INSERT INTO users
                (nama, username, password_hash, status)
            VALUES
                (%s, %s, %s, 'aktif')
            """,
            (nama, username, password_hash)
        )

        print("\nAdmin berhasil dibuat.")
        print(f"Username: {username}")
        print("Silakan jalankan aplikasi BizFlow dan login.")

    except IntegrityError:
        print("Username sudah digunakan.")

    except Error as error:
        print(f"Kesalahan database: {error}")

    except Exception as error:
        print(f"Terjadi kesalahan: {error}")


if __name__ == "__main__":
    buat_admin()