
## Isi paket
- `database/perpustakaan.sql`: membuat database, lima tabel, relasi, dan data awal.
- `database/create_app_user.sql.example`: contoh membuat user MySQL khusus aplikasi dan memberi hak akses minimum.
- `config/database.py`: koneksi MySQL menggunakan connection pool dan `.env`.
- `.env.example`: template konfigurasi. Salin menjadi `.env`, lalu isi password lokal.
- `.gitignore`: mencegah `.env` dan file lokal masuk Git.
- `test_connection.py`: menguji koneksi menggunakan user aplikasi.

## Urutan pengerjaan
1. Pastikan MySQL Server aktif.
2. Buka MySQL Workbench, masuk sebagai administrator, lalu jalankan isi `database/perpustakaan.sql`.
3. Pastikan database `perpustakaan_db` memiliki tabel `buku`, `anggota`, `peminjaman`, `detail_peminjaman`, dan `denda`.
4. Buka `database/create_app_user.sql.example`. Ganti placeholder password dengan password kuat, lalu jalankan sebagai administrator. Jangan commit file yang berisi password asli.
5. Salin `.env.example` menjadi `.env`, kemudian isi `DB_PASSWORD` dengan password yang sama. Jangan commit `.env`.
6. Buat dan aktifkan virtual environment, lalu instal dependensi:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements-member1.txt
   ```

7. Jalankan tes:

   ```powershell
   python test_connection.py
   ```

8. Jika muncul `KONEKSI MYSQL BERHASIL`, simpan screenshot hasil tes.

## Kontrak struktur data untuk anggota lain
- `buku`: `id_buku`, `isbn`, `judul`, `penulis`, `penerbit`, `tahun_terbit`, `kategori`, `stok_total`, `stok_tersedia`.
- `anggota`: `id_anggota`, `nama`, `email`, `no_hp`, `alamat`, `tanggal_daftar`, `status`.
- `peminjaman`: `id_peminjaman`, `id_anggota`, `tanggal_pinjam`, `tanggal_jatuh_tempo`, `status`.
- `detail_peminjaman`: `id_detail`, `id_peminjaman`, `id_buku`, `tanggal_kembali`, `status`.
- `denda`: `id_denda`, `id_detail`, `hari_terlambat`, `tarif_per_hari`, `total_denda`, `status_pembayaran`, `tanggal_dibuat`, `tanggal_bayar`.

Relasi:
- `anggota` 1:N `peminjaman`
- `peminjaman` 1:N `detail_peminjaman`
- `buku` 1:N `detail_peminjaman`
- `detail_peminjaman` 1:0..1 `denda`

Kesepakatan penting: tanggal jatuh tempo disimpan pada `peminjaman`. Pengembalian per buku mengacu pada `id_detail`. Modul denda mengambil tanggal jatuh tempo dari relasi `detail_peminjaman` ke `peminjaman`, lalu menyimpan maksimal satu catatan denda untuk satu `id_detail`.

## Catatan integrasi
Setiap anggota yang memakai database harus memanggil `get_db_connection()` dari `config.database`. Setelah query, tutup cursor dan panggil `conn.close()` dalam blok `finally` agar koneksi kembali ke pool. Untuk proses yang mengubah beberapa tabel, gunakan satu koneksi dan `commit()` atau `rollback()`.
