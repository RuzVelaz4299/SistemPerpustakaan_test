from flask import Blueprint, jsonify, request
from services.peminjaman_service import (
    ServiceError,
    ValidationError,
    create_peminjaman,
    get_all_peminjaman,
    get_peminjaman_by_id,
    proses_pengembalian,
)

peminjaman_bp = Blueprint("peminjaman", __name__, url_prefix="/api/peminjaman")


def _success_response(data, message, status_code=200):
    return jsonify({"status": "success", "message": message, "data": data}), status_code


def _error_response(message, status_code=500, details=None):
    body = {"status": "error", "message": message}
    if details is not None:
        body["details"] = details
    return jsonify(body), status_code


@peminjaman_bp.route("", methods=["GET"])
def list_peminjaman():
    """GET /api/peminjaman - Menampilkan daftar transaksi peminjaman."""
    try:
        status_filter = request.args.get("status")
        id_anggota_raw = request.args.get("id_anggota")

        id_anggota_filter = None
        if id_anggota_raw is not None:
            try:
                id_anggota_filter = int(id_anggota_raw)
            except ValueError:
                raise ValidationError("Query parameter 'id_anggota' harus berupa angka.")

        data = get_all_peminjaman(
            status_filter=status_filter,
            id_anggota_filter=id_anggota_filter,
        )
        return _success_response(
            data, "Daftar transaksi peminjaman berhasil diambil.", 200
        )
    except ServiceError as err:
        return _error_response(err.message, err.status_code, err.details)
    except Exception:
        return _error_response("Terjadi kesalahan internal pada server.", 500)


@peminjaman_bp.route("/<int:id_peminjaman>", methods=["GET"])
def detail_peminjaman(id_peminjaman):
    """GET /api/peminjaman/{id} - Menampilkan detail satu transaksi peminjaman."""
    try:
        data = get_peminjaman_by_id(id_peminjaman)
        return _success_response(
            data, "Detail transaksi peminjaman berhasil diambil.", 200
        )
    except ServiceError as err:
        return _error_response(err.message, err.status_code, err.details)
    except Exception:
        return _error_response("Terjadi kesalahan internal pada server.", 500)


@peminjaman_bp.route("", methods=["POST"])
def tambah_peminjaman():
    """POST /api/peminjaman - Membuat transaksi peminjaman baru."""
    try:
        payload = request.get_json(silent=True)
        if payload is None:
            raise ValidationError("Body request wajib berupa JSON yang valid.")

        data = create_peminjaman(payload)
        return _success_response(data, "Transaksi peminjaman berhasil dibuat.", 201)
    except ServiceError as err:
        return _error_response(err.message, err.status_code, err.details)
    except Exception:
        return _error_response("Terjadi kesalahan internal pada server.", 500)


@peminjaman_bp.route("/<int:id_peminjaman>/kembali", methods=["POST"])
def kembalikan_peminjaman(id_peminjaman):
    """POST /api/peminjaman/{id}/kembali - Memproses pengembalian buku/transaksi."""
    try:
        # Body bersifat opsional (jika kosong, mengembalikan semua buku dengan tanggal hari ini)
        payload = request.get_json(silent=True) if request.data else {}
        if request.data and payload is None:
            raise ValidationError(
                "Body request tidak valid. Pastikan format JSON benar."
            )

        data = proses_pengembalian(id_peminjaman, payload)
        return _success_response(data, "Proses pengembalian berhasil dicatat.", 200)
    except ServiceError as err:
        return _error_response(err.message, err.status_code, err.details)
    except Exception:
        return _error_response("Terjadi kesalahan internal pada server.", 500)
