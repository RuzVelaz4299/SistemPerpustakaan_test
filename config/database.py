"""Koneksi MySQL menggunakan connection pool dan variabel .env."""

import os
from pathlib import Path

from dotenv import load_dotenv
from mysql.connector.pooling import MySQLConnectionPool

# Memastikan .env dibaca dari folder utama proyek, bukan bergantung
# pada folder tempat perintah Python dijalankan.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

required_vars = ["DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD"]
missing_vars = [name for name in required_vars if not os.getenv(name)]
if missing_vars:
    raise RuntimeError(
        "Variabel berikut belum diatur pada file .env: " + ", ".join(missing_vars)
    )

try:
    pool_size = int(os.getenv("DB_POOL_SIZE", "5"))
    if not 1 <= pool_size <= 32:
        raise ValueError("DB_POOL_SIZE harus berada pada rentang 1 sampai 32.")
except ValueError as exc:
    raise RuntimeError(f"Konfigurasi DB_POOL_SIZE tidak valid: {exc}") from exc

_db_config = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "charset": "utf8mb4",
    "autocommit": False,
    "connection_timeout": 10,
}

try:
    connection_pool = MySQLConnectionPool(
        pool_name="perpustakaan_pool",
        pool_size=pool_size,
        pool_reset_session=True,
        **_db_config,
    )
except Exception as exc:
    # Jangan tampilkan konfigurasi atau password ke log.
    raise RuntimeError(
        "Pool koneksi MySQL gagal dibuat. Periksa layanan MySQL dan konfigurasi .env."
    ) from exc


def get_db_connection():
    """Ambil satu koneksi dari pool. Panggil conn.close() setelah selesai.

    Pada koneksi pooled, close() mengembalikan koneksi ke pool.
    """
    return connection_pool.get_connection()
