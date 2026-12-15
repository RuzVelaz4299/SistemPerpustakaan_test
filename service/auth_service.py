import re
import bcrypt

from config.database import get_db_connection


class AuthError(Exception):
    def __init__(self, message, status_code=400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _public_user(row):
    """Mengembalikan data akun tanpa password hash."""
    return {
        "id_user": row["id_user"],
        "id_anggota": row["id_anggota"],
        "nama": row["nama"],
        "email": row["email"],
        "role": row["role"],
        "status": row["status"],
    }


def register_user(nama, email, password):
    if not all(isinstance(v, str) for v in (nama, email, password)):
        raise AuthError("Seluruh field wajib berupa teks.")

    nama = nama.strip()
    email = email.strip().lower()

    if not nama or not email or not password:
        raise AuthError("Nama, email, dan password wajib diisi.")

    if len(nama) > 100:
        raise AuthError("Nama maksimal 100 karakter.")

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise AuthError("Format email tidak valid.")

    password_bytes = password.encode("utf-8")

    if len(password_bytes) < 8:
        raise AuthError("Password minimal 8 karakter.")

    if len(password_bytes) > 72:
        raise AuthError("Password terlalu panjang. Maksimal 72 byte.")

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Pastikan anggota sudah terdaftar dan aktif.
        cursor.execute(
            """
            SELECT id_anggota, nama, email
            FROM anggota
            WHERE LOWER(email) = %s
              AND LOWER(nama) = %s
              AND status = 'aktif'
            """,
            (email, nama.lower())
        )

        anggota = cursor.fetchone()

        if not anggota:
            raise AuthError(
                "Data anggota aktif tidak ditemukan. "
                "Pastikan nama dan email sesuai database.",
                404
            )

        # Satu anggota hanya boleh memiliki satu akun.
        cursor.execute(
            """
            SELECT id_user
            FROM users
            WHERE id_anggota = %s OR LOWER(email) = %s
            """,
            (anggota["id_anggota"], email)
        )

        if cursor.fetchone():
            raise AuthError(
                "Anggota atau email sudah memiliki akun.",
                409
            )

        password_hash = bcrypt.hashpw(
            password_bytes,
            bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

        cursor.execute(
            """
            INSERT INTO users (
                id_anggota,
                nama,
                email,
                password_hash,
                role,
                status
            )
            VALUES (%s, %s, %s, %s, 'anggota', 'aktif')
            """,
            (
                anggota["id_anggota"],
                anggota["nama"],
                email,
                password_hash
            )
        )

        user_id = cursor.lastrowid
        conn.commit()

        return {
            "id_user": user_id,
            "id_anggota": anggota["id_anggota"],
            "nama": anggota["nama"],
            "email": email,
            "role": "anggota",
            "status": "aktif"
        }

    except AuthError:
        if conn:
            conn.rollback()
        raise

    except Exception as err:
        if conn:
            conn.rollback()

        if getattr(err, "errno", None) == 1062:
            raise AuthError(
                "Email atau anggota sudah memiliki akun.",
                409
            )

        raise

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def authenticate_user(email, password):
    if not isinstance(email, str) or not isinstance(password, str):
        raise AuthError("Email dan password wajib diisi.")

    email = email.strip().lower()
    password_bytes = password.encode("utf-8")

    if not email or not password:
        raise AuthError("Email dan password wajib diisi.")

    if len(password_bytes) > 72:
        raise AuthError("Kredensial tidak valid.", 401)

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                id_user,
                id_anggota,
                nama,
                email,
                password_hash,
                role,
                status
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )

        user = cursor.fetchone()

        # Pesan dibuat sama untuk mencegah enumerasi akun.
        if not user:
            raise AuthError(
                "Email atau password salah.",
                401
            )

        if user["status"] != "aktif":
            raise AuthError(
                "Akun tidak aktif.",
                403
            )

        stored_hash = user["password_hash"].encode("utf-8")

        if not bcrypt.checkpw(password_bytes, stored_hash):
            raise AuthError(
                "Email atau password salah.",
                401
            )

        return _public_user(user)

    except AuthError:
        raise

    except Exception:
        raise

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def get_user_by_id(user_id):
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                id_user,
                id_anggota,
                nama,
                email,
                role,
                status
            FROM users
            WHERE id_user = %s
            LIMIT 1
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user or user["status"] != "aktif":
            return None

        return _public_user(user)

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()