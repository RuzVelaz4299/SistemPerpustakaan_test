from flask import Flask, jsonify
from routes.denda import denda_bp
from routes.anggota import anggota_bp
from routes.buku import buku_bp
from routes.peminjaman import peminjaman_bp


def create_app():
    app = Flask(__name__)

    # Registrasi seluruh blueprint
    app.register_blueprint(anggota_bp)
    app.register_blueprint(buku_bp)
    app.register_blueprint(peminjaman_bp)
    app.register_blueprint(denda_bp)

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