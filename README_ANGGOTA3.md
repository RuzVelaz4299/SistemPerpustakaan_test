# Panduan Anggota 3: Peminjaman & Pengembalian

Dokumen ini sudah diselaraskan 100% dengan `config/database.py` dan `database/perpustakaan.sql` dari Anggota 1.

## 1. Kesesuaian Kontrak dengan Anggota 1 & Anggota 4

### A. Koneksi Database (`config/database.py`)

* Menggunakan fungsi `get_db_connection()` dari `config.database`.
* Setiap operasi menutup `cursor` dan memanggil `conn.close()` di blok `finally` agar koneksi kembali ke pool `perpustakaan_pool`.

### B. Struktur Kolom Database (`perpustakaan_db`)

| Tabel | Kolom yang Digunakan | Catatan Penting |
| --- | --- | --- |
| `anggota` | `id_anggota`, `nama`, `email`, `status` | `ENUM('aktif', 'nonaktif')` |
| `buku` | `id_buku`, `isbn`, `judul`, `stok_total`, `stok_tersedia` | `CHECK (stok_tersedia <= stok_total)` |
| `peminjaman` | `id_peminjaman`, `id_anggota`, `tanggal_pinjam`, `tanggal_jatuh_tempo`, `status` | `ENUM('berjalan', 'selesai')` |
| `detail_peminjaman` | `id_detail`, `id_peminjaman`, `id_buku`, `tanggal_kembali`, `status` | `ENUM('dipinjam', 'dikembalikan')`; 1 baris = 1 eksemplar buku; `UNIQUE(id_peminjaman, id_buku)` |
| `denda` | `id_denda`, `id_detail`, `hari_terlambat`, `tarif_per_hari`, `total_denda`, `status_pembayaran`, `tanggal_bayar` | `UNIQUE(id_detail)` mencegah denda ganda |

### C. Registrasi Blueprint di `app.py`

Pastikan file utama Flask (`app.py`) mendaftarkan blueprint Anggota 3:

```python
from flask import Flask
from routes.peminjaman import peminjaman_bp

app = Flask(__name__)
app.register_blueprint(peminjaman_bp)
```

### D. Kontrak Integrasi Denda dengan Anggota 4

Minta Anggota 4 menyediakan fungsi berikut di `services/denda_service.py`:

```python
def hitung_dan_simpan_denda(cursor, id_detail, tanggal_jatuh_tempo, tanggal_kembali):
    # Gunakan cursor yang diteruskan agar penyimpanan denda ikut satu transaksi COMMIT/ROLLBACK
    # Kembalikan dict berisi: id_denda, id_detail, hari_terlambat, tarif_per_hari, total_denda, status_pembayaran
    ...
```

> Selama Anggota 4 belum menggabungkan `services/denda_service.py`, modul Anda tetap dapat dijalankan dan diuji berkat fallback `ImportError`.

---

## 2. Daftar Bukti Pengujian (Postman + MySQL)

Data awal dari `perpustakaan.sql` memiliki **5 buku** (`id_buku` 1–5) dan **3 anggota aktif** (`id_anggota` 1–3). Gunakan skenario berikut untuk mengumpulkan seluruh bukti tugas Anggota 3.

### Skenario 1: Peminjaman Berhasil (`COMMIT`)

**Tujuan:** Membuktikan transaksi lintas tabel (`peminjaman`, `detail_peminjaman`, dan pengurangan `stok_tersedia` pada `buku`) berhasil di-`COMMIT`.

1. **Cek stok awal di MySQL (Screenshot Sebelum):**

   ```sql
   SELECT id_buku, judul, stok_total, stok_tersedia
   FROM buku
   WHERE id_buku IN (1, 2);
   ```

2. **Kirim Request di Postman:**

   * **Method & URL:** `POST http://localhost:5000/api/peminjaman`
   * **Body (JSON):**

     ```json
     {
       "id_anggota": 1,
       "tanggal_pinjam": "2026-12-13",
       "tanggal_jatuh_tempo": "2026-12-20",
       "buku_ids": [1, 2]
     }
     ```

   * **Hasil yang diharapkan:** HTTP `201 Created` (ambil screenshot Postman).

3. **Verifikasi di MySQL (Screenshot Sesudah):**

   ```sql
   SELECT * FROM peminjaman ORDER BY id_peminjaman DESC LIMIT 3;
   SELECT * FROM detail_peminjaman ORDER BY id_detail DESC LIMIT 5;
   SELECT id_buku, judul, stok_total, stok_tersedia FROM buku WHERE id_buku IN (1, 2);
   ```

   Pastikan `peminjaman.status = 'berjalan'`, tercatat 2 baris di `detail_peminjaman`, dan `stok_tersedia` buku ID 1 & 2 masing-masing berkurang 1.

---

### Skenario 2: Pengembalian Berhasil (`COMMIT`)

**Tujuan:** Membuktikan status `detail_peminjaman` berubah ke `'dikembalikan'`, `peminjaman.status` menjadi `'selesai'`, `stok_tersedia` kembali seperti semula, dan integrasi denda terpanggil.

1. **Kirim Request di Postman (ganti `{id}` dengan `id_peminjaman` dari Skenario 1):**

   * **Method & URL:** `POST http://localhost:5000/api/peminjaman/{id}/kembali`
   * **Body (JSON) — contoh pengembalian terlambat 2 hari:**

     ```json
     {
       "tanggal_kembali": "2026-12-22"
     }
     ```

   * *(Catatan: untuk menguji pengembalian sebagian 1 buku saja, tambahkan `"id_detail_list": [1]`; status header `peminjaman` akan tetap `'berjalan'` sampai seluruh buku kembali.)*
   * **Hasil yang diharapkan:** HTTP `200 OK` (ambil screenshot Postman).

2. **Verifikasi di MySQL (Screenshot Sesudah):**

   ```sql
   SELECT * FROM peminjaman WHERE id_peminjaman = {id};
   SELECT * FROM detail_peminjaman WHERE id_peminjaman = {id};
   SELECT id_buku, judul, stok_total, stok_tersedia FROM buku WHERE id_buku IN (1, 2);
   SELECT * FROM denda;
   ```

   Pastikan `detail_peminjaman.status = 'dikembalikan'`, `peminjaman.status = 'selesai'`, dan `stok_tersedia` kembali sama dengan `stok_total`.

---

### Skenario 3: Pengujian `ROLLBACK` yang Sah (WAJIB!)

**Mengapa skenario ini sah sesuai catatan jobdesk?**
Di dalam transaksi MySQL, **Buku pertama (`id_buku = 1`) valid**, sehingga sistem sudah mengeksekusi 3 query perubahan data sebelum gagal pada buku kedua:
1. `INSERT INTO peminjaman` (sudah jalan)
2. `INSERT INTO detail_peminjaman` untuk buku ID 1 (sudah jalan)
3. `UPDATE buku SET stok_tersedia = stok_tersedia - 1` untuk buku ID 1 (sudah jalan)

Lalu saat memproses buku kedua, terjadi kegagalan di tengah transaksi dan `conn.rollback()` membatalkan ketiga perubahan tadi.

Anda bisa memilih salah satu dari dua cara uji di bawah (Cara A paling cepat; Cara B sekaligus menguji kondisi stok habis `409 Conflict`):

#### Cara A — Buku kedua tidak ada (`404 Not Found` di tengah transaksi)
1. **Catat kondisi database SEBELUM request (Screenshot):**

   ```sql
   SELECT COUNT(*) AS total_peminjaman FROM peminjaman;
   SELECT COUNT(*) AS total_detail FROM detail_peminjaman;
   SELECT id_buku, judul, stok_tersedia FROM buku WHERE id_buku = 1;
   ```

2. **Kirim Request di Postman:**
   * **Method & URL:** `POST http://localhost:5000/api/peminjaman`
   * **Body (JSON):**

     ```json
     {
       "id_anggota": 1,
       "buku_ids": [1, 9999]
     }
     ```

   * **Hasil yang diharapkan:** HTTP `404 Not Found` dengan pesan seluruh transaksi dibatalkan (`ROLLBACK`).

#### Cara B — Buku kedua stoknya habis (`409 Conflict` di tengah transaksi)
1. Habiskan dulu stok buku ID 4 (`Atomic Habits`, `stok_total = 2`) dengan meminjamnya lewat 2 transaksi anggota berbeda (misalnya `id_anggota: 2` dan `id_anggota: 3` dengan `"buku_ids": [4]`), sehingga `stok_tersedia` buku ID 4 menjadi `0`.
2. **Catat kondisi database SEBELUM request (Screenshot):**

   ```sql
   SELECT COUNT(*) AS total_peminjaman FROM peminjaman;
   SELECT COUNT(*) AS total_detail FROM detail_peminjaman;
   SELECT id_buku, judul, stok_tersedia FROM buku WHERE id_buku IN (1, 4);
   ```

3. **Kirim Request di Postman:**
   * **Method & URL:** `POST http://localhost:5000/api/peminjaman`
   * **Body (JSON):**

     ```json
     {
       "id_anggota": 1,
       "buku_ids": [1, 4]
     }
     ```

   * **Hasil yang diharapkan:** HTTP `409 Conflict` dengan pesan stok buku habis dan transaksi dibatalkan (`ROLLBACK`).

4. **Verifikasi database SETELAH request untuk Cara A atau Cara B (Screenshot Bukti ROLLBACK):**

   ```sql
   SELECT COUNT(*) AS total_peminjaman FROM peminjaman;
   SELECT COUNT(*) AS total_detail FROM detail_peminjaman;
   SELECT id_buku, judul, stok_tersedia FROM buku WHERE id_buku IN (1, 4);
   ```

   **Bukti valid:** `total_peminjaman`, `total_detail`, dan **`stok_tersedia` buku ID 1 tidak berubah sama sekali**—membuktikan bahwa `INSERT` dan `UPDATE` yang sempat berjalan sebelum error benar-benar dibatalkan oleh `ROLLBACK`.

---

### Skenario 4: Endpoint `GET` Daftar & Detail

1. `GET http://localhost:5000/api/peminjaman` (atau dengan filter `?status=berjalan` / `?id_anggota=1`) → `200 OK`.
2. `GET http://localhost:5000/api/peminjaman/{id}` → `200 OK`.
3. `GET http://localhost:5000/api/peminjaman/99999` → `404 Not Found`.
