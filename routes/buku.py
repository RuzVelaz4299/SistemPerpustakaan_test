"""Endpoint CRUD Buku. Prefix: /api/buku"""

from flask import Blueprint

from routes.common import (
    api_error,
    api_success,
    close_db,
    get_json_object,
    mysql_error_response,
    open_db,
    positive_path_id,
    rollback_quietly,
    serialize_row,
    validate_book_payload,
)

buku_bp = Blueprint("buku", __name__)


@buku_bp.get("/api/buku")
def list_buku():
    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute(
            """
            SELECT id_buku, isbn, judul, penulis, penerbit, tahun_terbit,
                   kategori, stok_total, stok_tersedia, created_at
            FROM buku
            ORDER BY id_buku DESC
            """
        )
        rows = [serialize_row(row) for row in cursor.fetchall()]
        return api_success("Daftar buku berhasil diambil.", rows)
    except Exception as exc:
        return mysql_error_response(exc, "buku")
    finally:
        close_db(connection, cursor)


@buku_bp.get("/api/buku/<int:id_buku>")
def get_buku(id_buku):
    if positive_path_id(id_buku) is None:
        return api_error("ID buku harus berupa bilangan positif.", 400)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute(
            """
            SELECT id_buku, isbn, judul, penulis, penerbit, tahun_terbit,
                   kategori, stok_total, stok_tersedia, created_at
            FROM buku
            WHERE id_buku = %s
            """,
            (id_buku,),
        )
        row = cursor.fetchone()
        if row is None:
            return api_error("Buku tidak ditemukan.", 404)
        return api_success("Data buku berhasil diambil.", serialize_row(row))
    except Exception as exc:
        return mysql_error_response(exc, "buku")
    finally:
        close_db(connection, cursor)


@buku_bp.post("/api/buku")
def create_buku():
    payload, payload_error = get_json_object()
    if payload_error:
        return payload_error

    cleaned, errors = validate_book_payload(payload, creating=True)
    if errors:
        return api_error("Validasi data buku gagal.", 422, errors)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute(
            """
            INSERT INTO buku
                (isbn, judul, penulis, penerbit, tahun_terbit, kategori,
                 stok_total, stok_tersedia)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                cleaned["isbn"], cleaned["judul"], cleaned["penulis"],
                cleaned["penerbit"], cleaned["tahun_terbit"], cleaned["kategori"],
                cleaned["stok_total"], cleaned["stok_tersedia"],
            ),
        )
        new_id = cursor.lastrowid

        cursor.execute(
            """
            SELECT id_buku, isbn, judul, penulis, penerbit, tahun_terbit,
                   kategori, stok_total, stok_tersedia, created_at
            FROM buku
            WHERE id_buku = %s
            """,
            (new_id,),
        )
        row = cursor.fetchone()
        connection.commit()
        return api_success("Buku berhasil ditambahkan.", serialize_row(row), 201)
    except Exception as exc:
        rollback_quietly(connection)
        return mysql_error_response(exc, "buku")
    finally:
        close_db(connection, cursor)


@buku_bp.put("/api/buku/<int:id_buku>")
def update_buku(id_buku):
    if positive_path_id(id_buku) is None:
        return api_error("ID buku harus berupa bilangan positif.", 400)

    payload, payload_error = get_json_object()
    if payload_error:
        return payload_error

    cleaned, errors = validate_book_payload(payload, creating=False)
    if errors:
        return api_error("Validasi data buku gagal.", 422, errors)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute(
            "SELECT stok_total, stok_tersedia FROM buku WHERE id_buku = %s",
            (id_buku,),
        )
        existing = cursor.fetchone()
        if existing is None:
            return api_error("Buku tidak ditemukan.", 404)

        new_total = cleaned.get("stok_total", existing["stok_total"])
        new_available = cleaned.get("stok_tersedia", existing["stok_tersedia"])
        if new_available > new_total:
            return api_error(
                "Validasi data buku gagal.",
                422,
                {"stok_tersedia": "Stok tersedia tidak boleh melebihi stok total."},
            )

        # Query UPDATE ditulis tetap; flag menentukan field mana yang diubah.
        # Semua nilai tetap dikirim melalui parameter %s.
        cursor.execute(
            """
            UPDATE buku SET
                isbn = CASE WHEN %s THEN %s ELSE isbn END,
                judul = CASE WHEN %s THEN %s ELSE judul END,
                penulis = CASE WHEN %s THEN %s ELSE penulis END,
                penerbit = CASE WHEN %s THEN %s ELSE penerbit END,
                tahun_terbit = CASE WHEN %s THEN %s ELSE tahun_terbit END,
                kategori = CASE WHEN %s THEN %s ELSE kategori END,
                stok_total = CASE WHEN %s THEN %s ELSE stok_total END,
                stok_tersedia = CASE WHEN %s THEN %s ELSE stok_tersedia END
            WHERE id_buku = %s
            """,
            (
                "isbn" in cleaned, cleaned.get("isbn"),
                "judul" in cleaned, cleaned.get("judul"),
                "penulis" in cleaned, cleaned.get("penulis"),
                "penerbit" in cleaned, cleaned.get("penerbit"),
                "tahun_terbit" in cleaned, cleaned.get("tahun_terbit"),
                "kategori" in cleaned, cleaned.get("kategori"),
                "stok_total" in cleaned, cleaned.get("stok_total"),
                "stok_tersedia" in cleaned, cleaned.get("stok_tersedia"),
                id_buku,
            ),
        )
        cursor.execute(
            """
            SELECT id_buku, isbn, judul, penulis, penerbit, tahun_terbit,
                   kategori, stok_total, stok_tersedia, created_at
            FROM buku
            WHERE id_buku = %s
            """,
            (id_buku,),
        )
        row = cursor.fetchone()
        if row is None:
            rollback_quietly(connection)
            return api_error("Buku tidak ditemukan.", 404)
        connection.commit()
        return api_success("Data buku berhasil diperbarui.", serialize_row(row))
    except Exception as exc:
        rollback_quietly(connection)
        return mysql_error_response(exc, "buku")
    finally:
        close_db(connection, cursor)


@buku_bp.delete("/api/buku/<int:id_buku>")
def delete_buku(id_buku):
    if positive_path_id(id_buku) is None:
        return api_error("ID buku harus berupa bilangan positif.", 400)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute("SELECT id_buku FROM buku WHERE id_buku = %s", (id_buku,))
        if cursor.fetchone() is None:
            return api_error("Buku tidak ditemukan.", 404)

        cursor.execute(
            "SELECT 1 FROM detail_peminjaman WHERE id_buku = %s LIMIT 1",
            (id_buku,),
        )
        if cursor.fetchone() is not None:
            return api_error(
                "Buku tidak dapat dihapus karena sudah tercatat pada detail peminjaman.",
                409,
            )

        cursor.execute("DELETE FROM buku WHERE id_buku = %s", (id_buku,))
        connection.commit()
        return "", 204
    except Exception as exc:
        rollback_quietly(connection)
        return mysql_error_response(exc, "buku")
    finally:
        close_db(connection, cursor)
