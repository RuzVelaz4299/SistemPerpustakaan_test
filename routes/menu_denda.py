import sys
from datetime import datetime
from config.database import get_db_connection # On utilise le fichier de l'Anggota 1

# Tarif kesepakatan kelompok
TARIF_DENDA = 2000 # Rp 2.000 / hari

def hitung_denda(id_detail):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # 1. Cek Anti-Doublon
        cursor.execute("SELECT id_denda FROM denda WHERE id_detail = %s", (id_detail,))
        if cursor.fetchone():
            print(f"\n[ERROR] Denda untuk Detail ID {id_detail} sudah pernah dihitung!")
            return

        # 2. Ambil tanggal jatuh tempo (dari peminjaman) dan tanggal kembali (dari detail)
        query = """
            SELECT p.tanggal_jatuh_tempo, dp.tanggal_kembali 
            FROM detail_peminjaman dp
            JOIN peminjaman p ON dp.id_peminjaman = p.id_peminjaman
            WHERE dp.id_detail = %s
        """
        cursor.execute(query, (id_detail,))
        data = cursor.fetchone()
        
        if not data:
            print(f"[ERROR] Data Detail Peminjaman ID {id_detail} tidak ditemukan.")
            return
            
        if not data['tanggal_kembali']:
            print(f"[INFO] Buku belum dikembalikan, tidak bisa dihitung.")
            return

        # 3. Hitung selisih hari
        delta = data['tanggal_kembali'] - data['tanggal_jatuh_tempo']
        hari_terlambat = delta.days
        
        if hari_terlambat > 0:
            total_denda = hari_terlambat * TARIF_DENDA
            
            # 4. Simpan ke database (menggunakan kolom dari Anggota 1)
            sql = """
                INSERT INTO denda (id_detail, hari_terlambat, tarif_per_hari, total_denda, tanggal_dibuat) 
                VALUES (%s, %s, %s, %s, CURDATE())
            """
            cursor.execute(sql, (id_detail, hari_terlambat, TARIF_DENDA, total_denda))
            conn.commit()
            
            print(f"\n=== HASIL PERHITUNGAN ===")
            print(f"Status         : TERLAMBAT")
            print(f"Hari Terlambat : {hari_terlambat} hari")
            print(f"Total Denda    : Rp {total_denda}")
            print(f"Pesan          : Berhasil disimpan ke database.\n")
        else:
            print(f"\n=== HASIL PERHITUNGAN ===")
            print(f"Status         : TIDAK TERLAMBAT")
            print(f"Hari Terlambat : 0 hari")
            print(f"Total Denda    : Rp 0")
            print(f"Pesan          : Tidak ada denda yang dicatat.\n")

    except Exception as e:
        print(f"Koneksi Error: {e}")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

def bayar_denda(id_denda):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        sql = """
            UPDATE denda
            SET status_pembayaran = 'lunas',
                tanggal_bayar = CURRENT_TIMESTAMP
            WHERE id_denda = %s
              AND status_pembayaran = 'belum_bayar'
        """
        cursor.execute(sql, (id_denda,))
        conn.commit()
        
        if cursor.rowcount > 0:
            print(f"\n[SUCCESS] Denda ID {id_denda} berhasil dibayar (Lunas).\n")
        else:
            print(f"\n[ERROR] Denda ID {id_denda} tidak ditemukan.\n")
    except Exception as e:
        print(f"Koneksi Error: {e}")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

def proses_pengembalian_integrasi(id_detail):
    """Fungsi tambahan untuk membuktikan integrasi dengan modul pengembalian"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Simulasi update status buku kembali
        cursor.execute("""
    UPDATE detail_peminjaman
    SET tanggal_kembali = CURDATE(),
        status = 'dikembalikan'
    WHERE id_detail = %s
      AND tanggal_kembali IS NULL
""", (id_detail,))
        conn.commit()
        print(f"\n[INFO] Detail ID {id_detail} berhasil di-update (dikembalikan hari ini).")
        
        # 2. Panggil fungsi hitung denda secara otomatis
        print("[INFO] Menjalankan proses perhitungan denda otomatis...")
        hitung_denda(id_detail)
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error Integrasi: {e}")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

if __name__ == "__main__":
    while True:
        print("=====================================")
        print("   SISTEM DENDA PERPUSTAKAAN (CLI)   ")
        print("=====================================")
        print("1. Hitung Denda (Data Terlambat - Detail ID 1)")
        print("2. Hitung Denda (Data Tepat Waktu - Detail ID 2)")
        print("3. Bayar Denda (Denda ID 1)")
        print("4. [INTEGRASI] Simulasi Pengembalian Buku & Hitung Denda")
        print("5. Keluar")
        
        pilihan = input("Pilih menu (1-5): ")
        
        if pilihan == '1':
            hitung_denda(1)
        elif pilihan == '2':
            hitung_denda(2)
        elif pilihan == '3':
            bayar_denda(1)
        elif pilihan == '4':
            id_detail_input = input("Masukkan ID Detail yang dikembalikan: ")
            proses_pengembalian_integrasi(int(id_detail_input))
        elif pilihan == '5':
            print("Keluar dari program.")
            sys.exit()
        else:
            print("Pilihan tidak valid.")