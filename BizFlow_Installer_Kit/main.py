import threading
import time
import sys
from pathlib import Path
import webview

from flask import Flask
from werkzeug.serving import make_server

from config import APP_CONFIG
from database import db

from dashboard import dashboard_bp
from kategori import kategori_bp
from produk import produk_bp
from pelanggan import pelanggan_bp
from pengguna import pengguna_bp
from penjualan import penjualan_bp
from stok import stok_bp
from laporan import laporan_bp


BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
FRONTEND_DIR = BASE_DIR / "frontend"

app = Flask(
    __name__,
    template_folder=str(FRONTEND_DIR),
    static_folder=str(FRONTEND_DIR),
    static_url_path="/static"
)

app.secret_key = APP_CONFIG["secret_key"]

blueprints = [
    dashboard_bp,
    kategori_bp,
    produk_bp,
    pelanggan_bp,
    pengguna_bp,
    penjualan_bp,
    stok_bp,
    laporan_bp
]

for blueprint in blueprints:
    app.register_blueprint(blueprint)


class FlaskServer(threading.Thread):
    def __init__(self, flask_app):
        threading.Thread.__init__(self)
        self.server = make_server(
            APP_CONFIG["host"],
            APP_CONFIG["port"],
            flask_app
        )
        self.context = flask_app.app_context()
        self.context.push()
        self.daemon = True

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()


if __name__ == "__main__":
    if not db.test_connection():
        print("Tidak dapat membuka database BizFlow.")
        print("Periksa file database BizFlow dan coba jalankan kembali aplikasi.")
        raise SystemExit(1)

    print("Database lokal BizFlow berhasil dibuka.")

    server = FlaskServer(app)
    server.start()

    time.sleep(1)

    try:
        webview.create_window(
            "BizFlow - Business Management System",
            f"http://{APP_CONFIG['host']}:{APP_CONFIG['port']}",
            width=1366,
            height=850,
            min_size=(1100, 700)
        )
        webview.start()
    finally:
        server.shutdown()