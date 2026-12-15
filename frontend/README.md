# RuangBaca Frontend (React + Vite)

Frontend scaffold untuk proyek `perpustakaanril`.

## Instalasi
1. Salin folder `frontend` ini ke root repository `perpustakaanril`.
2. Dari PowerShell:
   ```powershell
   cd frontend
   npm install
   Copy-Item .env.example .env
   npm run dev
   ```
3. Pastikan backend Flask aktif di `http://127.0.0.1:5000`.
4. Buka `http://localhost:5173`.

Vite mem-proxy `/api` ke backend Flask lokal. Untuk akses dari perangkat lain, jalankan backend dengan host `0.0.0.0`, atur firewall, dan sesuaikan target proxy dengan alamat host backend yang dapat dijangkau perangkat tersebut. Jangan mengekspos server development ke internet publik.

## Integrasi yang sudah disiapkan
- Landing page publik dan katalog dari `GET /api/buku`.
- Cover berbasis ISBN melalui Open Library Covers API, dengan placeholder apabila tidak tersedia.
- CRUD buku dan anggota.
- Daftar/pembuatan peminjaman menggunakan payload asumsi `id_anggota`, `buku_ids`, `tanggal_pinjam`, `tanggal_jatuh_tempo`.
- Daftar pengembalian aktif dan permintaan pengembalian penuh.
- Daftar dan pembayaran denda.
- Layout dashboard dengan sidebar desktop dan bottom navigation mobile.

## Batas integrasi yang wajib diperhatikan
1. Prompt/proyek sebelumnya belum menunjukkan endpoint autentikasi. Halaman login/daftar memanggil `/api/auth/login`, `/api/auth/register`, `/api/auth/me`, dan `/api/auth/logout`, tetapi frontend tidak membuat autentikasi palsu. Endpoint tersebut harus dibuat di Flask menggunakan password hash dan sesi cookie HttpOnly sebelum dashboard bisa digunakan.
2. Payload peminjaman di atas adalah asumsi awal dari dokumentasi proyek. Cocokkan dengan fungsi `create_peminjaman()` sebelum dipakai pada data nyata.
3. Pengembalian yang tersedia di UI memanggil endpoint pengembalian penuh dengan body `{}`. Gunakan hanya untuk transaksi uji karena backend mendefinisikan body kosong sebagai pengembalian semua item yang belum kembali.
4. Periksa format respons aktual tiap route. Helper `dataOf` menangani respons `{data: ...}` atau array langsung; sesuaikan bila bentuk respons berbeda.
5. Aplikasi menggunakan data backend, bukan seed data statis. Jika backend gagal, pesan error ditampilkan.

## Catatan responsif
Layout menggunakan CSS responsive breakpoint. Untuk uji perangkat lain, perangkat harus berada pada jaringan yang sama dan dapat menjangkau host backend. URL `127.0.0.1` pada perangkat lain menunjuk perangkat itu sendiri, bukan komputer server.
