from datetime import date, datetime
from decimal import Decimal

from flask import Blueprint, jsonify
from config.database import get_db_connection
from service.denda_service import hitung_dan_simpan_denda

denda_bp = Blueprint("denda", __name__, url_prefix="/api/denda")


def serialize(row):
    if row is None:
        return None

    result = dict(row)

    for key, value in result.items():
        if isinstance(value, (date, datetime)):
            result[key] = value.isoformat()
        elif isinstance(value, Decimal):
            result[key] = float(value)

    return result


@denda_bp.route("", methods=["GET"])
def list_denda():
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT d.*, dp.id_peminjaman, dp.id_buku
            FROM denda d
            JOIN detail_peminjaman dp
                ON d.id_detail = dp.id_detail
            ORDER BY d.id_denda DESC
        """)

        data = [serialize(row) for row in cursor.fetchall()]
        return jsonify({
            "status": "success",
            "data": data
        }), 200

    except Exception:
        if conn:
            conn.rollback()
        return jsonify({"status": "error", "message": "Gagal mengambil data denda."}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@denda_bp.route("/<int:id_denda>", methods=["GET"])
def detail_denda(id_denda):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT d.*, dp.id_peminjaman, dp.id_buku
            FROM denda d
            JOIN detail_peminjaman dp
                ON d.id_detail = dp.id_detail
            WHERE d.id_denda = %s
        """, (id_denda,))

        row = cursor.fetchone()

        if not row:
            return jsonify({
                "status": "error",
                "message": "Data denda tidak ditemukan."
            }), 404

        return jsonify({
            "status": "success",
            "data": serialize(row)
        }), 200

    except Exception:
        if conn:
            conn.rollback()
        return jsonify({"status": "error", "message": "Gagal mengambil detail denda."}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@denda_bp.route("/hitung/<int:id_detail>", methods=["POST"])
def hitung_denda(id_detail):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT p.tanggal_jatuh_tempo, dp.tanggal_kembali
            FROM detail_peminjaman dp
            JOIN peminjaman p
                ON dp.id_peminjaman = p.id_peminjaman
            WHERE dp.id_detail = %s
        """, (id_detail,))

        row = cursor.fetchone()

        if not row:
            return jsonify({
                "status": "error",
                "message": "Detail peminjaman tidak ditemukan."
            }), 404

        if row["tanggal_kembali"] is None:
            return jsonify({
                "status": "error",
                "message": "Buku belum dikembalikan."
            }), 409

        hasil = hitung_dan_simpan_denda(
            cursor,
            id_detail,
            row["tanggal_jatuh_tempo"],
            row["tanggal_kembali"]
        )

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Perhitungan denda selesai.",
            "data": hasil
        }), 200

    except Exception:
        if conn:
            conn.rollback()
        return jsonify({"status": "error", "message": "Gagal menghitung denda."}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@denda_bp.route("/<int:id_denda>/bayar", methods=["PUT"])
def bayar_denda(id_denda):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            UPDATE denda
            SET status_pembayaran = 'lunas',
                tanggal_bayar = CURRENT_TIMESTAMP
            WHERE id_denda = %s
              AND status_pembayaran = 'belum_bayar'
        """, (id_denda,))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT status_pembayaran FROM denda WHERE id_denda = %s",
                (id_denda,)
            )
            row = cursor.fetchone()

            if not row:
                return jsonify({
                    "status": "error",
                    "message": "Data denda tidak ditemukan."
                }), 404

            return jsonify({
                "status": "error",
                "message": "Denda sudah dibayar."
            }), 409

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Pembayaran denda berhasil."
        }), 200

    except Exception:
        if conn:
            conn.rollback()
        return jsonify({"status": "error", "message": "Gagal membayar denda."}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()