"""Endpoint CRUD Anggota. Prefix: /api/anggota"""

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
    validate_anggota_payload,
)

anggota_bp = Blueprint("anggota", __name__)


@anggota_bp.get("/api/anggota")
def list_anggota():
    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute(
            """
            SELECT id_anggota, nama, email, no_hp, alamat, tanggal_daftar,
                   status, created_at
            FROM anggota
            ORDER BY id_anggota DESC
            """
        )
        rows = [serialize_row(row) for row in cursor.fetchall()]
        return api_success("Daftar anggota berhasil diambil.", rows)
    except Exception as exc:
        return mysql_error_response(exc, "anggota")
    finally:
        close_db(connection, cursor)


@anggota_bp.get("/api/anggota/<int:id_anggota>")
def get_anggota(id_anggota):
    if positive_path_id(id_anggota) is None:
        return api_error("ID anggota harus berupa bilangan positif.", 400)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute(
            """
            SELECT id_anggota, nama, email, no_hp, alamat, tanggal_daftar,
                   status, created_at
            FROM anggota
            WHERE id_anggota = %s
            """,
            (id_anggota,),
        )
        row = cursor.fetchone()
        if row is None:
            return api_error("Anggota tidak ditemukan.", 404)
        return api_success("Data anggota berhasil diambil.", serialize_row(row))
    except Exception as exc:
        return mysql_error_response(exc, "anggota")
    finally:
        close_db(connection, cursor)


@anggota_bp.post("/api/anggota")
def create_anggota():
    payload, payload_error = get_json_object()
    if payload_error:
        return payload_error

    cleaned, errors = validate_anggota_payload(payload, creating=True)
    if errors:
        return api_error("Validasi data anggota gagal.", 422, errors)

    connection = cursor = None
    try:
        connection, cursor = open_db()

        # COALESCE memakai default tanggal database bila tanggal_daftar tidak dikirim.
        cursor.execute(
            """
            INSERT INTO anggota
                (nama, email, no_hp, alamat, status, tanggal_daftar)
            VALUES (%s, %s, %s, %s, %s, COALESCE(%s, CURRENT_DATE))
            """,
            (
                cleaned["nama"], cleaned["email"], cleaned["no_hp"],
                cleaned["alamat"], cleaned["status"], cleaned.get("tanggal_daftar"),
            ),
        )
        new_id = cursor.lastrowid

        cursor.execute(
            """
            SELECT id_anggota, nama, email, no_hp, alamat, tanggal_daftar,
                   status, created_at
            FROM anggota
            WHERE id_anggota = %s
            """,
            (new_id,),
        )
        row = cursor.fetchone()
        connection.commit()
        return api_success("Anggota berhasil ditambahkan.", serialize_row(row), 201)
    except Exception as exc:
        rollback_quietly(connection)
        return mysql_error_response(exc, "anggota")
    finally:
        close_db(connection, cursor)


@anggota_bp.put("/api/anggota/<int:id_anggota>")
def update_anggota(id_anggota):
    if positive_path_id(id_anggota) is None:
        return api_error("ID anggota harus berupa bilangan positif.", 400)

    payload, payload_error = get_json_object()
    if payload_error:
        return payload_error

    cleaned, errors = validate_anggota_payload(payload, creating=False)
    if errors:
        return api_error("Validasi data anggota gagal.", 422, errors)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute("SELECT id_anggota FROM anggota WHERE id_anggota = %s", (id_anggota,))
        if cursor.fetchone() is None:
            return api_error("Anggota tidak ditemukan.", 404)

        cursor.execute(
            """
            UPDATE anggota SET
                nama = CASE WHEN %s THEN %s ELSE nama END,
                email = CASE WHEN %s THEN %s ELSE email END,
                no_hp = CASE WHEN %s THEN %s ELSE no_hp END,
                alamat = CASE WHEN %s THEN %s ELSE alamat END,
                tanggal_daftar = CASE WHEN %s THEN %s ELSE tanggal_daftar END,
                status = CASE WHEN %s THEN %s ELSE status END
            WHERE id_anggota = %s
            """,
            (
                "nama" in cleaned, cleaned.get("nama"),
                "email" in cleaned, cleaned.get("email"),
                "no_hp" in cleaned, cleaned.get("no_hp"),
                "alamat" in cleaned, cleaned.get("alamat"),
                "tanggal_daftar" in cleaned, cleaned.get("tanggal_daftar"),
                "status" in cleaned, cleaned.get("status"),
                id_anggota,
            ),
        )
        cursor.execute(
            """
            SELECT id_anggota, nama, email, no_hp, alamat, tanggal_daftar,
                   status, created_at
            FROM anggota
            WHERE id_anggota = %s
            """,
            (id_anggota,),
        )
        row = cursor.fetchone()
        if row is None:
            rollback_quietly(connection)
            return api_error("Anggota tidak ditemukan.", 404)
        connection.commit()
        return api_success("Data anggota berhasil diperbarui.", serialize_row(row))
    except Exception as exc:
        rollback_quietly(connection)
        return mysql_error_response(exc, "anggota")
    finally:
        close_db(connection, cursor)


@anggota_bp.delete("/api/anggota/<int:id_anggota>")
def delete_anggota(id_anggota):
    if positive_path_id(id_anggota) is None:
        return api_error("ID anggota harus berupa bilangan positif.", 400)

    connection = cursor = None
    try:
        connection, cursor = open_db()
        cursor.execute("SELECT id_anggota FROM anggota WHERE id_anggota = %s", (id_anggota,))
        if cursor.fetchone() is None:
            return api_error("Anggota tidak ditemukan.", 404)

        cursor.execute(
            "SELECT 1 FROM peminjaman WHERE id_anggota = %s LIMIT 1",
            (id_anggota,),
        )
        if cursor.fetchone() is not None:
            return api_error(
                "Anggota tidak dapat dihapus karena sudah memiliki transaksi peminjaman.",
                409,
            )

        cursor.execute("DELETE FROM anggota WHERE id_anggota = %s", (id_anggota,))
        connection.commit()
        return "", 204
    except Exception as exc:
        rollback_quietly(connection)
        return mysql_error_response(exc, "anggota")
    finally:
        close_db(connection, cursor)
