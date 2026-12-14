"""Helper bersama untuk modul CRUD Buku dan Anggota (Anggota 2)."""

from datetime import date, datetime
import re

from flask import current_app, jsonify, request

# Disediakan oleh Anggota 1. Fungsi ini harus mengembalikan koneksi MySQL.
from config.database import get_db_connection


MAX_UNSIGNED_INT = 4_294_967_295
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def api_success(message, data=None, status=200):
    body = {"success": True, "message": message}
    if data is not None:
        body["data"] = data
    return jsonify(body), status


def api_error(message, status, errors=None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status


def get_json_object():
    """Ambil object JSON; kembalikan (data, error_response)."""
    if not request.is_json:
        return None, api_error("Content-Type harus application/json.", 400)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, api_error("Body request harus berupa object JSON yang valid.", 400)

    return payload, None


def open_db():
    """Membuka koneksi dan dictionary cursor dari helper Anggota 1."""
    connection = get_db_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        return connection, cursor
    except Exception:
        connection.close()
        raise


def close_db(connection, cursor):
    """Menutup cursor dan mengembalikan koneksi ke pool."""
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            current_app.logger.exception("Gagal menutup cursor MySQL.")

    if connection is not None:
        try:
            # Pada pooled connection mysql-connector, close() mengembalikan
            # koneksi ke pool, bukan mematikan pool secara keseluruhan.
            connection.close()
        except Exception:
            current_app.logger.exception("Gagal mengembalikan koneksi MySQL ke pool.")


def rollback_quietly(connection):
    if connection is not None:
        try:
            connection.rollback()
        except Exception:
            current_app.logger.exception("Rollback database gagal.")


def serialize_row(row):
    """Ubah date/datetime menjadi ISO-8601 agar JSON konsisten."""
    if row is None:
        return None

    result = {}
    for key, value in row.items():
        if isinstance(value, (datetime, date)):
            result[key] = value.isoformat()
        else:
            result[key] = value
    return result


def mysql_error_response(exc, resource_name):
    """Petakan error MySQL umum ke HTTP status tanpa membocorkan detail DB."""
    errno = getattr(exc, "errno", None)
    if errno is None and getattr(exc, "args", None):
        if isinstance(exc.args[0], int):
            errno = exc.args[0]

    if errno == 1062:
        unique_field = "ISBN" if resource_name == "buku" else "Email"
        return api_error(f"{unique_field} sudah digunakan.", 409)

    if errno == 1451:
        return api_error(
            f"Data {resource_name} tidak dapat dihapus karena masih digunakan oleh data transaksi.",
            409,
        )

    if errno == 1452:
        return api_error("Operasi ditolak karena referensi data tidak ditemukan.", 409)

    current_app.logger.exception("Kesalahan database pada modul %s.", resource_name)
    return api_error("Terjadi kesalahan pada database.", 500)


def positive_path_id(raw_id):
    """ID dari converter Flask sudah integer; pastikan nilainya positif."""
    if isinstance(raw_id, bool) or raw_id <= 0:
        return None
    return raw_id


def _text_value(payload, field, max_length, errors, required=False):
    if field not in payload:
        if required:
            errors[field] = "Field wajib diisi."
        return None

    value = payload[field]
    if value is None:
        if required:
            errors[field] = "Field tidak boleh null."
        return None

    if not isinstance(value, str):
        errors[field] = "Field harus berupa string."
        return None

    value = value.strip()
    if not value:
        if required:
            errors[field] = "Field tidak boleh kosong."
            return None
        return None

    if len(value) > max_length:
        errors[field] = f"Maksimal {max_length} karakter."
        return None

    return value


def _unsigned_int_value(value, field, errors):
    if isinstance(value, bool):
        errors[field] = "Field harus berupa bilangan bulat non-negatif."
        return None

    try:
        # Terima integer JSON atau string digit; tolak float seperti 2.5.
        if isinstance(value, str):
            if not value.strip().isdigit():
                raise ValueError
            number = int(value.strip())
        elif isinstance(value, int):
            number = value
        else:
            raise ValueError
    except (TypeError, ValueError):
        errors[field] = "Field harus berupa bilangan bulat non-negatif."
        return None

    if number < 0 or number > MAX_UNSIGNED_INT:
        errors[field] = f"Nilai harus berada pada rentang 0 sampai {MAX_UNSIGNED_INT}."
        return None
    return number


def _year_value(value, field, errors):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        errors[field] = "Tahun harus berupa angka antara 1901 dan 2155."
        return None
    try:
        if isinstance(value, str):
            if not value.strip().isdigit():
                raise ValueError
            year = int(value.strip())
        elif isinstance(value, int):
            year = value
        else:
            raise ValueError
    except (TypeError, ValueError):
        errors[field] = "Tahun harus berupa angka antara 1901 dan 2155."
        return None
    if year < 1901 or year > 2155:
        errors[field] = "Tahun harus berada pada rentang 1901 sampai 2155."
        return None
    return year


def _date_value(value, field, errors):
    if not isinstance(value, str):
        errors[field] = "Tanggal harus menggunakan format YYYY-MM-DD."
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date().isoformat()
    except ValueError:
        errors[field] = "Tanggal tidak valid; gunakan format YYYY-MM-DD."
        return None


def validate_book_payload(payload, creating=False):
    allowed = {
        "isbn", "judul", "penulis", "penerbit", "tahun_terbit",
        "kategori", "stok_total", "stok_tersedia",
    }
    errors = {}
    unknown = sorted(set(payload) - allowed)
    if unknown:
        errors["field_tidak_dikenal"] = f"Field tidak dikenali: {', '.join(unknown)}."

    if not creating and not payload:
        errors["body"] = "Minimal satu field harus dikirim untuk memperbarui buku."

    cleaned = {}
    text_fields = {
        "isbn": (20, False),
        "judul": (150, True),
        "penulis": (100, True),
        "penerbit": (100, False),
        "kategori": (60, False),
    }

    for field, (max_length, required) in text_fields.items():
        if creating or field in payload:
            value = _text_value(payload, field, max_length, errors, required=required)
            if creating or field in payload:
                cleaned[field] = value

    if creating or "tahun_terbit" in payload:
        cleaned["tahun_terbit"] = _year_value(payload.get("tahun_terbit"), "tahun_terbit", errors)

    for field in ("stok_total", "stok_tersedia"):
        if creating or field in payload:
            default_value = 0
            value = payload.get(field, default_value)
            cleaned[field] = _unsigned_int_value(value, field, errors)

    if creating and "stok_tersedia" not in payload:
        # Saat buku baru ditambahkan, seluruh stok awal dianggap tersedia.
        cleaned["stok_tersedia"] = cleaned.get("stok_total", 0)

    if creating and cleaned.get("stok_tersedia") is not None and cleaned.get("stok_total") is not None:
        if cleaned["stok_tersedia"] > cleaned["stok_total"]:
            errors["stok_tersedia"] = "Stok tersedia tidak boleh melebihi stok total."

    return cleaned, errors


def validate_anggota_payload(payload, creating=False):
    allowed = {
        "nama", "email", "no_hp", "alamat", "tanggal_daftar", "status",
    }
    errors = {}
    unknown = sorted(set(payload) - allowed)
    if unknown:
        errors["field_tidak_dikenal"] = f"Field tidak dikenali: {', '.join(unknown)}."

    if not creating and not payload:
        errors["body"] = "Minimal satu field harus dikirim untuk memperbarui anggota."

    cleaned = {}

    if creating or "nama" in payload:
        cleaned["nama"] = _text_value(payload, "nama", 100, errors, required=True)

    if creating or "email" in payload:
        email = _text_value(payload, "email", 120, errors, required=True)
        if email is not None:
            email = email.lower()
            if not EMAIL_PATTERN.match(email):
                errors["email"] = "Format email tidak valid."
        cleaned["email"] = email

    for field, max_length in (("no_hp", 20), ("alamat", 255)):
        if creating or field in payload:
            cleaned[field] = _text_value(payload, field, max_length, errors)

    if creating or "status" in payload:
        status = payload.get("status", "aktif")
        if not isinstance(status, str) or status not in {"aktif", "nonaktif"}:
            errors["status"] = "Status harus bernilai 'aktif' atau 'nonaktif'."
        else:
            cleaned["status"] = status

    if "tanggal_daftar" in payload:
        cleaned["tanggal_daftar"] = _date_value(payload["tanggal_daftar"], "tanggal_daftar", errors)

    return cleaned, errors
