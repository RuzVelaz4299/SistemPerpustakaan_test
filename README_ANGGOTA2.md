# Modul Anggota 2 — CRUD Master Data (Buku & Anggota)

Modul ini berisi endpoint REST API untuk pengelolaan data master **Buku** dan **Anggota** perpustakaan, menyesuaikan struktur paket dari Anggota 1 (`config/database.py`).

## Struktur File
- `routes/__init__.py`
- `routes/buku.py` (Endpoint CRUD `/api/buku`)
- `routes/anggota.py` (Endpoint CRUD `/api/anggota`)
- `requirements-member2.txt` (Dependensi Flask untuk modul Anggota 2)

## Daftar Endpoint

### 1. Master Buku (`/api/buku`)
| Method | Endpoint | Keterangan | Status Sukses |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/buku` | Menampilkan semua buku (mendukung `?kategori=` & `?search=`) | `200 OK` |
| `GET` | `/api/buku/<id>` | Menampilkan detail satu buku | `200 OK` |
| `POST` | `/api/buku` | Menambahkan buku baru | `201 Created` |
| `PUT` | `/api/buku/<id>` | Memperbarui data buku | `200 OK` |
| `DELETE` | `/api/buku/<id>` | Menghapus buku (ditolak `409` jika pernah dipinjam) | `204 No Content` |

### 2. Master Anggota (`/api/anggota`)
| Method | Endpoint | Keterangan | Status Sukses |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/anggota` | Menampilkan semua anggota (mendukung `?status=` & `?search=`) | `200 OK` |
| `GET` | `/api/anggota/<id>` | Menampilkan detail satu anggota | `200 OK` |
| `POST` | `/api/anggota` | Menambahkan anggota baru | `201 Created` |
| `PUT` | `/api/anggota/<id>` | Memperbarui data anggota | `200 OK` |
| `DELETE` | `/api/anggota/<id>` | Menghapus anggota (ditolak `409` jika punya peminjaman) | `204 No Content` |

## Cara Integrasi di `app.py`
Pastikan fungsi koneksi pada `config/database.py` bernama `get_db_connection()` (sesuaikan nama import jika berbeda), lalu daftarkan blueprint pada `app.py`:

```python
from flask import Flask
from routes.buku import buku_bp
from routes.anggota import anggota_bp

app = Flask(__name__)
app.register_blueprint(buku_bp)
app.register_blueprint(anggota_bp)

if __name__ == "__main__":
    app.run(debug=True)
```
