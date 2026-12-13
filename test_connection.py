"""Tes koneksi database memakai akun aplikasi, bukan akun root."""

from config.database import get_db_connection


def main() -> None:
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DATABASE(), CURRENT_USER(), VERSION()")
        database_name, current_user, mysql_version = cursor.fetchone()

        print("KONEKSI MYSQL BERHASIL")
        print(f"Database   : {database_name}")
        print(f"User aktif : {current_user}")
        print(f"Versi MySQL: {mysql_version}")
    except Exception as exc:
        print("KONEKSI MYSQL GAGAL")
        print(f"Detail error: {exc}")
        raise SystemExit(1) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
