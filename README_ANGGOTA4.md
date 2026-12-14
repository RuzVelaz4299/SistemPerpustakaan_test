
# Modul Denda dan Integrasi Pengembalian — Anggota 4

## 1. Tanggung Jawab
Modul ini menangani perhitungan denda keterlambatan pengembalian buku dan proses pembayaran denda.

## 2. Tarif Denda
Tarif denda yang disepakati kelompok adalah Rp2.000 per hari.

Rumus:
total_denda = hari_terlambat × tarif_per_hari

## 3. File yang Digunakan
- `menu_denda.py` — logika perhitungan dan pembayaran denda.
- `config/database.py` — koneksi ke MySQL.
- `database/perpustakaan.sql` — struktur tabel dan relasi database.

## 4. Fungsi yang Sudah Tersedia
| Fungsi | Keterangan |
|---|---|
| `hitung_denda(id_detail)` | Menghitung dan menyimpan denda keterlambatan. |
| `bayar_denda(id_denda)` | Memperbarui status pembayaran menjadi lunas. |
| `proses_pengembalian_integrasi(id_detail)` | Memperbarui data pengembalian dan menjalankan perhitungan denda. |

## 5. Integrasi Database
Modul menggunakan fungsi `get_db_connection()` dari `config.database`.

Tabel yang digunakan:
- `denda`
- `detail_peminjaman`
- `peminjaman`
- `buku`

## 6. Catatan Integrasi API
Implementasi saat ini masih berupa CLI (program terminal), belum berupa REST API.

Fungsi bisnis perlu diintegrasikan ke router/API utama kelompok. Dokumentasi endpoint akan diperbarui setelah integrasi tersebut selesai.


## Modul Denda (Anggota 4)

Implementasi modul denda menggunakan Python dan MySQL.

File utama: `menu_denda.py`

Fungsi yang tersedia:
- `hitung_denda(id_detail)`
- `bayar_denda(id_denda)`
- `proses_pengembalian_integrasi(id_detail)`

Dokumentasi lengkap: `README_ANGGOTA4.md`.

Catatan: Modul masih dalam tahap integrasi menuju REST API. Endpoint akan dicantumkan setelah router API selesai dibuat.
