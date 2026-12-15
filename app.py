import os
from datetime import timedelta
from dotenv import load_dotenv
from routes.auth import auth_bp

from flask import Flask, jsonify
from routes.denda import denda_bp
from routes.anggota import anggota_bp
from routes.buku import buku_bp
from routes.peminjaman import peminjaman_bp

load_dotenv()

def create_app():
    app = Flask(__name__)

    secret_key = os.getenv("SECRET_KEY")

    if not secret_key:
        raise RuntimeError("SECRET_KEY belum diatur dalam .env")

    app.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=(
            os.getenv("COOKIE_SECURE", "false").lower() == "true"
        ),
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )

    # Registrasi seluruh blueprint
    app.register_blueprint(anggota_bp)
    app.register_blueprint(buku_bp)
    app.register_blueprint(peminjaman_bp)
    app.register_blueprint(denda_bp)
    app.register_blueprint(auth_bp)

    @app.route("/", methods=["GET"])
    def home():
        return jsonify({
            "status": "success",
            "message": "API Perpustakaan berhasil dijalankan"
        }), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)