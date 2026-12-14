from datetime import date, datetime, timedelta
from decimal import Decimal
import mysql.connector

from config.database import get_db_connection


# Konfigurasi aturan bisnis peminjaman (dapat disepakati ulang bersama kelompok)
DEFAULT_LAMA_PINJAM_HARI = 7
MAX_BUKU_AKTIF_PER_ANGGOTA = 5
VALID_STATUS_PEMINJAMAN = ("berjalan", "selesai")


# ==============================================================================
# Custom Exceptions untuk memetakan error bisnis ke HTTP Status Code yang tepat
# ==============================================================================
class ServiceError(Exception):
    def __init__(self, message, status_code=500, details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details


class ValidationError(ServiceError):
    def __init__(self, message, details=None):
        super().__init__(message, status_code=400, details=details)


class NotFoundError(ServiceError):
    def __init__(self, message, details=None):
        super().__init__(message, status_code=404, details=details)


class ConflictError(ServiceError):
    def __init__(self, message, details=None):
        super().__init__(message, status_code=409, details=details)


# ==============================================================================
# Helper Functions
# ==============================================================================
def _serialize_value(val):
    """Mengubah tipe data MySQL (date, datetime, Decimal) agar aman di-serialize ke JSON."""
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val) if val % 1 != 0 else int(val)
    return val


def _serialize_row(row):
    if row is None:
        return None
    return {k: _serialize_value(v) for k, v in row.items()}


def _parse_date(value, field_name):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise ValidationError(
                f"Format {field_name} tidak valid. Gunakan format YYYY-MM-DD."
            )
    raise ValidationError(f"Field {field_name} harus berupa string tanggal YYYY-MM-DD.")


def _extract_buku_ids(payload):
    """
    Mendukung dua format payload agar fleksibel saat diuji di Postman:
    1. Format utama sesuai skema 1 baris = 1 judul buku:
       {"buku_ids": [1, 2]}
    2. Format alternatif:
       {"items": [{"id_buku": 1}, {"id_buku": 2}]}
    """
    raw_buku_ids = payload.get("buku_ids")
    raw_items = payload.get("items")

    if raw_buku_ids is not None and raw_items is not None:
        raise ValidationError("Gunakan salah satu saja: 'buku_ids' atau 'items'.")

    buku_ids = []

    if raw_buku_ids is not None:
        if not isinstance(raw_buku_ids, list) or len(raw_buku_ids) == 0:
            raise ValidationError("Field 'buku_ids' wajib berupa list berisi minimal 1 ID buku.")
        for idx, id_buku in enumerate(raw_buku_ids):
            if not isinstance(id_buku, int) or isinstance(id_buku, bool) or id_buku <= 0:
                raise ValidationError(
                    f"buku_ids[{idx}] harus berupa bilangan bulat positif."
                )
            buku_ids.append(id_buku)
    elif raw_items is not None:
        if not isinstance(raw_items, list) or len(raw_items) == 0:
            raise ValidationError("Field 'items' wajib berupa list berisi minimal 1 buku.")
        for idx, item in enumerate(raw_items):
            if not isinstance(item, dict):
                raise ValidationError(f"Item ke-{idx + 1} harus berupa JSON object.")
            id_buku = item.get("id_buku")
            jumlah = item.get("jumlah", 1)
            if not isinstance(id_buku, int) or isinstance(id_buku, bool) or id_buku <= 0:
                raise ValidationError(
                    f"Item ke-{idx + 1}: 'id_buku' harus bilangan bulat positif."
                )
            if jumlah != 1:
                raise ValidationError(
                    f"Item ke-{idx + 1}: sesuai struktur detail_peminjaman, "
                    f"setiap transaksi hanya meminjam 1 eksemplar per judul buku."
                )
            buku_ids.append(id_buku)
    else:
        raise ValidationError(
            "Request wajib menyertakan field 'buku_ids' (contoh: [1, 2])."
        )

    # Mencegah duplikasi id_buku (sesuai UNIQUE KEY uq_peminjaman_buku)
    seen = set()
    for id_buku in buku_ids:
        if id_buku in seen:
            raise ValidationError(
                f"Buku dengan ID {id_buku} duplikat dalam satu transaksi. "
                f"Setiap judul buku hanya dapat dipinjam sekali per transaksi."
            )
        seen.add(id_buku)

    return buku_ids


def _trigger_hitung_denda(cursor, id_detail, tanggal_jatuh_tempo, tanggal_kembali):
    """
    Integrasi dengan modul Anggota 4 (services/denda_service.py).
    Meneruskan cursor transaksi aktif agar penyimpanan denda ikut COMMIT/ROLLBACK
    secara atomik bersama proses pengembalian.
    """
    hari_terlambat = max(0, (tanggal_kembali - tanggal_jatuh_tempo).days)

    try:
        # Kontrak fungsi yang disepakati bersama Anggota 4:
        # hitung_dan_simpan_denda(cursor, id_detail, tanggal_jatuh_tempo, tanggal_kembali)
        from services.denda_service import hitung_dan_simpan_denda

        return hitung_dan_simpan_denda(
            cursor=cursor,
            id_detail=id_detail,
            tanggal_jatuh_tempo=tanggal_jatuh_tempo,
            tanggal_kembali=tanggal_kembali,
        )
    except ImportError:
        # Fallback sementara jika modul Anggota 4 belum digabungkan ke branch ini
        return {
            "id_detail": id_detail,
            "hari_terlambat": hari_terlambat,
            "tarif_per_hari": 0,
            "total_denda": 0,
            "status_integrasi": "menunggu_modul_anggota_4",
        }


# ==============================================================================
# Read Operations (GET)
# ==============================================================================
def get_all_peminjaman(status_filter=None, id_anggota_filter=None):
    """Mengambil daftar seluruh transaksi peminjaman beserta ringkasan buku."""
    if status_filter is not None and status_filter not in VALID_STATUS_PEMINJAMAN:
        raise ValidationError(
            f"Filter 'status' tidak valid. Gunakan salah satu dari: {', '.join(VALID_STATUS_PEMINJAMAN)}."
        )

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                p.id_peminjaman,
                p.id_anggota,
                a.nama AS nama_anggota,
                p.tanggal_pinjam,
                p.tanggal_jatuh_tempo,
                p.status,
                COUNT(dp.id_detail) AS jumlah_buku,
                COALESCE(SUM(CASE WHEN dp.status = 'dikembalikan' THEN 1 ELSE 0 END), 0) AS jumlah_dikembalikan
            FROM peminjaman p
            JOIN anggota a ON p.id_anggota = a.id_anggota
            LEFT JOIN detail_peminjaman dp ON p.id_peminjaman = dp.id_peminjaman
            WHERE 1 = 1
        """
        params = []

        if status_filter:
            query += " AND p.status = %s"
            params.append(status_filter)

        if id_anggota_filter is not None:
            query += " AND p.id_anggota = %s"
            params.append(id_anggota_filter)

        query += """
            GROUP BY
                p.id_peminjaman,
                p.id_anggota,
                a.nama,
                p.tanggal_pinjam,
                p.tanggal_jatuh_tempo,
                p.status
            ORDER BY p.id_peminjaman DESC
        """

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [_serialize_row(row) for row in rows]

    except ServiceError:
        raise
    except mysql.connector.Error as err:
        raise ServiceError(
            f"Kesalahan database saat mengambil data peminjaman: {err.msg}", 500
        )
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_peminjaman_by_id(id_peminjaman):
    """Mengambil detail satu transaksi peminjaman lengkap dengan daftar buku dan dendanya."""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                p.id_peminjaman,
                p.id_anggota,
                a.nama AS nama_anggota,
                a.email AS email_anggota,
                p.tanggal_pinjam,
                p.tanggal_jatuh_tempo,
                p.status
            FROM peminjaman p
            JOIN anggota a ON p.id_anggota = a.id_anggota
            WHERE p.id_peminjaman = %s
            """,
            (id_peminjaman,),
        )
        header = cursor.fetchone()
        if not header:
            raise NotFoundError(
                f"Transaksi peminjaman dengan ID {id_peminjaman} tidak ditemukan."
            )

        cursor.execute(
            """
            SELECT
                dp.id_detail,
                dp.id_buku,
                b.isbn,
                b.judul AS judul_buku,
                dp.tanggal_kembali,
                dp.status,
                d.id_denda,
                d.hari_terlambat,
                d.tarif_per_hari,
                d.total_denda,
                d.status_pembayaran,
                d.tanggal_bayar
            FROM detail_peminjaman dp
            JOIN buku b ON dp.id_buku = b.id_buku
            LEFT JOIN denda d ON dp.id_detail = d.id_detail
            WHERE dp.id_peminjaman = %s
            ORDER BY dp.id_detail ASC
            """,
            (id_peminjaman,),
        )
        details = cursor.fetchall()

        result = _serialize_row(header)
        result["detail_peminjaman"] = [_serialize_row(item) for item in details]
        return result

    except ServiceError:
        raise
    except mysql.connector.Error as err:
        raise ServiceError(
            f"Kesalahan database saat mengambil detail peminjaman: {err.msg}", 500
        )
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# ==============================================================================
# Transactional Write Operations (POST)
# ==============================================================================
def create_peminjaman(payload):
    """
    Membuat transaksi peminjaman lintas tabel secara atomik:
    1. Validasi anggota & aturan batas pinjaman aktif.
    2. Insert record header ke tabel peminjaman (status = 'berjalan').
    3. Cek keberadaan buku & stok_tersedia (FOR UPDATE), insert ke detail_peminjaman,
       dan kurangi stok_tersedia pada tabel buku.
    4. COMMIT jika semua berhasil; ROLLBACK jika ada langkah yang gagal.
    """
    if not isinstance(payload, dict):
        raise ValidationError("Body request harus berupa JSON object.")

    id_anggota = payload.get("id_anggota")
    if not isinstance(id_anggota, int) or isinstance(id_anggota, bool) or id_anggota <= 0:
        raise ValidationError("Field 'id_anggota' wajib berupa bilangan bulat positif.")

    buku_ids = _extract_buku_ids(payload)

    tanggal_pinjam = (
        _parse_date(payload["tanggal_pinjam"], "tanggal_pinjam")
        if payload.get("tanggal_pinjam")
        else date.today()
    )
    tanggal_jatuh_tempo = (
        _parse_date(payload["tanggal_jatuh_tempo"], "tanggal_jatuh_tempo")
        if payload.get("tanggal_jatuh_tempo")
        else tanggal_pinjam + timedelta(days=DEFAULT_LAMA_PINJAM_HARI)
    )

    if tanggal_jatuh_tempo < tanggal_pinjam:
        raise ValidationError(
            "tanggal_jatuh_tempo tidak boleh lebih awal dari tanggal_pinjam."
        )

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        conn.autocommit = False
        cursor = conn.cursor(dictionary=True)

        # Langkah 1: Validasi anggota dan aturan peminjaman
        cursor.execute(
            "SELECT id_anggota, nama, status FROM anggota WHERE id_anggota = %s",
            (id_anggota,),
        )
        anggota = cursor.fetchone()
        if not anggota:
            raise NotFoundError(f"Anggota dengan ID {id_anggota} tidak ditemukan.")

        if str(anggota["status"]).lower() != "aktif":
            raise ConflictError(
                f"Anggota '{anggota['nama']}' berstatus '{anggota['status']}' "
                f"dan tidak dapat meminjam buku."
            )

        cursor.execute(
            """
            SELECT COUNT(dp.id_detail) AS total_aktif
            FROM detail_peminjaman dp
            JOIN peminjaman p ON dp.id_peminjaman = p.id_peminjaman
            WHERE p.id_anggota = %s AND dp.status = %s
            """,
            (id_anggota, "dipinjam"),
        )
        total_aktif = int(cursor.fetchone()["total_aktif"])
        if total_aktif + len(buku_ids) > MAX_BUKU_AKTIF_PER_ANGGOTA:
            raise ConflictError(
                f"Batas maksimal peminjaman terlampaui. "
                f"Sedang dipinjam: {total_aktif}, diminta: {len(buku_ids)}, "
                f"maksimal: {MAX_BUKU_AKTIF_PER_ANGGOTA} buku."
            )

        # Langkah 2 (Mulai perubahan data): Insert header ke tabel peminjaman
        cursor.execute(
            """
            INSERT INTO peminjaman (id_anggota, tanggal_pinjam, tanggal_jatuh_tempo, status)
            VALUES (%s, %s, %s, %s)
            """,
            (id_anggota, tanggal_pinjam, tanggal_jatuh_tempo, "berjalan"),
        )
        id_peminjaman = cursor.lastrowid

        # Langkah 3, 4, 5: Validasi buku & stok_tersedia (FOR UPDATE), insert detail, kurangi stok
        # Catatan ROLLBACK: Jika buku ke-2 gagal (stok_tersedia == 0 atau id_buku tidak ada),
        # maka INSERT peminjaman serta INSERT detail & UPDATE stok_tersedia buku ke-1
        # yang sudah dieksekusi akan dibatalkan seluruhnya oleh conn.rollback().
        created_details = []
        for id_buku in buku_ids:
            cursor.execute(
                """
                SELECT id_buku, judul, stok_total, stok_tersedia
                FROM buku
                WHERE id_buku = %s
                FOR UPDATE
                """,
                (id_buku,),
            )
            buku = cursor.fetchone()
            if not buku:
                raise NotFoundError(
                    f"Buku dengan ID {id_buku} tidak ditemukan. "
                    f"Seluruh transaksi dibatalkan (ROLLBACK)."
                )

            if buku["stok_tersedia"] < 1:
                raise ConflictError(
                    f"Stok buku '{buku['judul']}' (ID {buku['id_buku']}) habis "
                    f"(stok_tersedia: {buku['stok_tersedia']}). "
                    f"Seluruh transaksi dibatalkan (ROLLBACK)."
                )

            cursor.execute(
                """
                INSERT INTO detail_peminjaman (id_peminjaman, id_buku, status)
                VALUES (%s, %s, %s)
                """,
                (id_peminjaman, id_buku, "dipinjam"),
            )
            id_detail = cursor.lastrowid

            cursor.execute(
                "UPDATE buku SET stok_tersedia = stok_tersedia - 1 WHERE id_buku = %s",
                (id_buku,),
            )

            created_details.append(
                {
                    "id_detail": id_detail,
                    "id_buku": buku["id_buku"],
                    "judul_buku": buku["judul"],
                    "stok_tersedia_setelah_pinjam": buku["stok_tersedia"] - 1,
                    "status": "dipinjam",
                }
            )

        # Langkah 6: Semua query berhasil -> COMMIT
        conn.commit()

        return {
            "id_peminjaman": id_peminjaman,
            "id_anggota": id_anggota,
            "nama_anggota": anggota["nama"],
            "tanggal_pinjam": tanggal_pinjam.isoformat(),
            "tanggal_jatuh_tempo": tanggal_jatuh_tempo.isoformat(),
            "status": "berjalan",
            "detail_peminjaman": created_details,
        }

    except ServiceError:
        if conn is not None:
            conn.rollback()
        raise
    except mysql.connector.Error as err:
        if conn is not None:
            conn.rollback()
        raise ServiceError(
            f"Transaksi peminjaman gagal dan di-rollback: {err.msg}", 500
        )
    except Exception:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def proses_pengembalian(id_peminjaman, payload=None):
    """
    Memproses pengembalian buku (seluruh transaksi atau sebagian id_detail):
    1. Pastikan transaksi & detail ditemukan dan belum dikembalikan.
    2. Update status & tanggal_kembali pada detail_peminjaman.
    3. Kembalikan stok_tersedia pada tabel buku (+1 per detail).
    4. Panggil modul Anggota 4 untuk menghitung denda bila terlambat.
    5. Update status header peminjaman menjadi 'selesai' jika semua buku sudah kembali
       (tetap 'berjalan' jika masih ada buku yang dipinjam).
    6. COMMIT atau ROLLBACK agar seluruh perubahan konsisten.
    """
    payload = payload or {}
    if not isinstance(payload, dict):
        raise ValidationError("Body request harus berupa JSON object.")

    tanggal_kembali = (
        _parse_date(payload["tanggal_kembali"], "tanggal_kembali")
        if payload.get("tanggal_kembali")
        else date.today()
    )

    id_detail_list = payload.get("id_detail_list")
    if id_detail_list is not None:
        if (
            not isinstance(id_detail_list, list)
            or len(id_detail_list) == 0
            or not all(
                isinstance(x, int) and not isinstance(x, bool) and x > 0
                for x in id_detail_list
            )
        ):
            raise ValidationError(
                "Field 'id_detail_list' harus berupa list berisi ID detail bilangan bulat positif."
            )
        id_detail_list = list(dict.fromkeys(id_detail_list))

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        conn.autocommit = False
        cursor = conn.cursor(dictionary=True)

        # Langkah 1a: Kunci dan periksa header peminjaman
        cursor.execute(
            """
            SELECT id_peminjaman, id_anggota, tanggal_pinjam, tanggal_jatuh_tempo, status
            FROM peminjaman
            WHERE id_peminjaman = %s
            FOR UPDATE
            """,
            (id_peminjaman,),
        )
        peminjaman = cursor.fetchone()
        if not peminjaman:
            raise NotFoundError(
                f"Transaksi peminjaman dengan ID {id_peminjaman} tidak ditemukan."
            )

        if tanggal_kembali < peminjaman["tanggal_pinjam"]:
            raise ValidationError(
                "tanggal_kembali tidak boleh lebih awal dari tanggal_pinjam."
            )

        # Langkah 1b: Ambil detail yang akan dikembalikan
        if id_detail_list is not None:
            placeholders = ", ".join(["%s"] * len(id_detail_list))
            query = f"""
                SELECT dp.id_detail, dp.id_buku, b.judul, dp.status
                FROM detail_peminjaman dp
                JOIN buku b ON dp.id_buku = b.id_buku
                WHERE dp.id_peminjaman = %s AND dp.id_detail IN ({placeholders})
                FOR UPDATE
            """
            cursor.execute(query, tuple([id_peminjaman] + id_detail_list))
            target_details = cursor.fetchall()

            found_ids = {row["id_detail"] for row in target_details}
            missing_ids = [d_id for d_id in id_detail_list if d_id not in found_ids]
            if missing_ids:
                raise NotFoundError(
                    f"Detail peminjaman dengan ID {missing_ids} tidak ditemukan "
                    f"pada transaksi {id_peminjaman}."
                )
        else:
            cursor.execute(
                """
                SELECT dp.id_detail, dp.id_buku, b.judul, dp.status
                FROM detail_peminjaman dp
                JOIN buku b ON dp.id_buku = b.id_buku
                WHERE dp.id_peminjaman = %s AND dp.status != %s
                FOR UPDATE
                """,
                (id_peminjaman, "dikembalikan"),
            )
            target_details = cursor.fetchall()

            if not target_details:
                raise ConflictError(
                    f"Semua buku pada transaksi peminjaman ID {id_peminjaman} sudah dikembalikan."
                )

        # Langkah 2, 3, 4: Proses setiap buku yang dikembalikan
        # Catatan ROLLBACK: Jika salah satu detail dalam id_detail_list sudah
        # dikembalikan (atau modul denda melempar error), seluruh update detail
        # dan stok_tersedia sebelumnya akan dibatalkan oleh conn.rollback().
        returned_items = []
        for detail in target_details:
            if str(detail["status"]).lower() == "dikembalikan":
                raise ConflictError(
                    f"Buku '{detail['judul']}' (id_detail: {detail['id_detail']}) "
                    f"sudah pernah dikembalikan. Proses dibatalkan (ROLLBACK)."
                )

            cursor.execute(
                """
                UPDATE detail_peminjaman
                SET status = %s, tanggal_kembali = %s
                WHERE id_detail = %s
                """,
                ("dikembalikan", tanggal_kembali, detail["id_detail"]),
            )

            cursor.execute(
                """
                SELECT stok_total, stok_tersedia
                FROM buku
                WHERE id_buku = %s
                FOR UPDATE
                """,
                (detail["id_buku"],),
            )
            buku_stok = cursor.fetchone()
            if buku_stok["stok_tersedia"] >= buku_stok["stok_total"]:
                raise ConflictError(
                    f"Stok tersedia buku '{detail['judul']}' sudah mencapai stok_total "
                    f"({buku_stok['stok_total']}). Proses dibatalkan (ROLLBACK)."
                )

            cursor.execute(
                "UPDATE buku SET stok_tersedia = stok_tersedia + 1 WHERE id_buku = %s",
                (detail["id_buku"],),
            )

            info_denda = _trigger_hitung_denda(
                cursor=cursor,
                id_detail=detail["id_detail"],
                tanggal_jatuh_tempo=peminjaman["tanggal_jatuh_tempo"],
                tanggal_kembali=tanggal_kembali,
            )

            returned_items.append(
                {
                    "id_detail": detail["id_detail"],
                    "id_buku": detail["id_buku"],
                    "judul_buku": detail["judul"],
                    "tanggal_kembali": tanggal_kembali.isoformat(),
                    "status": "dikembalikan",
                    "stok_tersedia_setelah_kembali": buku_stok["stok_tersedia"] + 1,
                    "denda": info_denda,
                }
            )

        # Langkah 5: Update status header peminjaman sesuai ENUM('berjalan', 'selesai')
        cursor.execute(
            """
            SELECT COUNT(*) AS sisa_belum_kembali
            FROM detail_peminjaman
            WHERE id_peminjaman = %s AND status != %s
            """,
            (id_peminjaman, "dikembalikan"),
        )
        sisa = int(cursor.fetchone()["sisa_belum_kembali"])
        status_transaksi_baru = "selesai" if sisa == 0 else "berjalan"

        cursor.execute(
            "UPDATE peminjaman SET status = %s WHERE id_peminjaman = %s",
            (status_transaksi_baru, id_peminjaman),
        )

        # Langkah 6: Semua langkah konsisten -> COMMIT
        conn.commit()

        return {
            "id_peminjaman": id_peminjaman,
            "status_transaksi": status_transaksi_baru,
            "sisa_belum_kembali": sisa,
            "tanggal_jatuh_tempo": peminjaman["tanggal_jatuh_tempo"].isoformat(),
            "tanggal_kembali": tanggal_kembali.isoformat(),
            "buku_dikembalikan": returned_items,
        }

    except ServiceError:
        if conn is not None:
            conn.rollback()
        raise
    except mysql.connector.Error as err:
        if conn is not None:
            conn.rollback()
        raise ServiceError(
            f"Transaksi pengembalian gagal dan di-rollback: {err.msg}", 500
        )
    except Exception:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
