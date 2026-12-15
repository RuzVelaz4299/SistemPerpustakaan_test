-- ============================================================
-- DATABASE: perpustakaan_db
-- Dibuat untuk tugas integrasi MySQL + Python API.
-- Jalankan sebagai akun administrator MySQL.
-- ============================================================

-- CREATE DATABASE IF NOT EXISTS perpustakaan_db
--   CHARACTER SET utf8mb4
--   COLLATE utf8mb4_unicode_ci;

-- USE perpustakaan_db

-- 1. MASTER DATA BUKU
-- CREATE TABLE IF NOT EXISTS buku (
--     id_buku INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
--     isbn VARCHAR(20) NULL UNIQUE,
--     judul VARCHAR(150) NOT NULL,
--     penulis VARCHAR(100) NOT NULL,
--     penerbit VARCHAR(100) NULL,
--     tahun_terbit YEAR NULL,
--     kategori VARCHAR(60) NULL,
--     stok_total INT UNSIGNED NOT NULL DEFAULT 0,
--     stok_tersedia INT UNSIGNED NOT NULL DEFAULT 0,
--     created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
--     CONSTRAINT chk_buku_stok CHECK (stok_tersedia <= stok_total)
-- );

-- 2. MASTER DATA ANGGOTA
-- CREATE TABLE IF NOT EXISTS anggota (
--     id_anggota INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
--     nama VARCHAR(100) NOT NULL,
--     email VARCHAR(120) NOT NULL UNIQUE,
--     no_hp VARCHAR(20) NULL,
--     alamat VARCHAR(255) NULL,
--     tanggal_daftar DATE NOT NULL DEFAULT (CURRENT_DATE),
--     status ENUM('aktif', 'nonaktif') NOT NULL DEFAULT 'aktif',
--     created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
-- );

-- 3. HEADER TRANSAKSI PEMINJAMAN
-- CREATE TABLE IF NOT EXISTS peminjaman (
--     id_peminjaman INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
--     id_anggota INT UNSIGNED NOT NULL,
--     tanggal_pinjam DATE NOT NULL,
--     tanggal_jatuh_tempo DATE NOT NULL,
--     status ENUM('berjalan', 'selesai') NOT NULL DEFAULT 'berjalan',
--     created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
--     INDEX idx_peminjaman_anggota (id_anggota),
--     INDEX idx_peminjaman_status (status),
--     CONSTRAINT fk_peminjaman_anggota
--       FOREIGN KEY (id_anggota) REFERENCES anggota(id_anggota)
--       ON UPDATE CASCADE ON DELETE RESTRICT,
--     CONSTRAINT chk_tanggal_jatuh_tempo
--       CHECK (tanggal_jatuh_tempo >= tanggal_pinjam)
-- );

-- 4. DETAIL BUKU DALAM SETIAP TRANSAKSI
-- Satu baris mewakili satu judul buku yang dipinjam.
-- Tanggal jatuh tempo diambil dari tabel peminjaman.
-- CREATE TABLE IF NOT EXISTS detail_peminjaman (
--     id_detail INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
--     id_peminjaman INT UNSIGNED NOT NULL,
--     id_buku INT UNSIGNED NOT NULL,
--     tanggal_kembali DATE NULL,
--     status ENUM('dipinjam', 'dikembalikan') NOT NULL DEFAULT 'dipinjam',
--     created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
--     UNIQUE KEY uq_peminjaman_buku (id_peminjaman, id_buku),
--     INDEX idx_detail_buku (id_buku),
--     INDEX idx_detail_status (status),
--     CONSTRAINT fk_detail_peminjaman
--       FOREIGN KEY (id_peminjaman) REFERENCES peminjaman(id_peminjaman)
--       ON UPDATE CASCADE ON DELETE RESTRICT,
--     CONSTRAINT fk_detail_buku
--       FOREIGN KEY (id_buku) REFERENCES buku(id_buku)
--       ON UPDATE CASCADE ON DELETE RESTRICT
-- );

-- 5. DENDA PER ITEM BUKU YANG TERLAMBAT DIKEMBALIKAN
-- UNIQUE(id_detail) mencegah denda ganda untuk satu item pinjaman.
-- CREATE TABLE IF NOT EXISTS denda (
--     id_denda INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
--     id_detail INT UNSIGNED NOT NULL UNIQUE,
--     hari_terlambat INT UNSIGNED NOT NULL DEFAULT 0,
--     tarif_per_hari DECIMAL(10,2) NOT NULL DEFAULT 0.00,
--     total_denda DECIMAL(12,2) NOT NULL DEFAULT 0.00,
--     status_pembayaran ENUM('belum_bayar', 'lunas') NOT NULL DEFAULT 'belum_bayar',
--     tanggal_dibuat TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
--     tanggal_bayar DATETIME NULL,
--     CONSTRAINT fk_denda_detail
--       FOREIGN KEY (id_detail) REFERENCES detail_peminjaman(id_detail)
--       ON UPDATE CASCADE ON DELETE RESTRICT,
--     CONSTRAINT chk_denda_nonnegatif CHECK (tarif_per_hari >= 0 AND total_denda >= 0)
-- );


-- DATA AWAL: 5 buku. INSERT IGNORE menjaga seed tidak berulang
-- selama ISBN yang sama sudah ada.
-- INSERT IGNORE INTO buku
--   (isbn, judul, penulis, penerbit, tahun_terbit, kategori, stok_total, stok_tersedia)
-- VALUES
--   ('9786020324784', 'Laskar Pelangi', 'Andrea Hirata', 'Bentang Pustaka', 2005, 'Novel', 5, 5),
--   ('9789793062792', 'Bumi', 'Tere Liye', 'Gramedia Pustaka Utama', 2014, 'Fantasi', 4, 4),
--   ('9786020332956', 'Filosofi Teras', 'Henry Manampiring', 'Kompas', 2018, 'Pengembangan Diri', 3, 3),
--   ('9786020648294', 'Atomic Habits', 'James Clear', 'Gramedia Pustaka Utama', 2019, 'Pengembangan Diri', 2, 2),
--   ('9786020623390', 'Bicara Itu Ada Seninya', 'Oh Su Hyang', 'Bhuana Ilmu Populer', 2018, 'Komunikasi', 3, 3);

-- DATA AWAL: 3 anggota contoh.
-- INSERT IGNORE INTO anggota (nama, email, no_hp, alamat, status)
-- VALUES
--   ('Andi Pratama', 'andi.contoh@example.com', '081234567801', 'Gresik', 'aktif'),
--   ('Siti Rahma', 'siti.contoh@example.com', '081234567802', 'Sidayu', 'aktif'),
--   ('Budi Santoso', 'budi.contoh@example.com', '081234567803', 'Manyar', 'aktif');

-- Pemeriksaan setelah impor:
-- SELECT * FROM buku;
-- SELECT * FROM anggota;
-- SHOW TABLES;

-- CREATE USER 'gueh'@'localhost'
-- IDENTIFIED BY 'perpus123';

-- GRANT SELECT, INSERT, UPDATE, DELETE
-- ON perpustakaan_db.*
-- TO 'gueh'@'localhost';

