TARIF_DENDA = 2000


def hitung_dan_simpan_denda(
    cursor,
    id_detail,
    tanggal_jatuh_tempo,
    tanggal_kembali
):
    hari_terlambat = max(
        0, (tanggal_kembali - tanggal_jatuh_tempo).days
    )

    # Tidak terlambat, tidak perlu membuat catatan denda.
    if hari_terlambat == 0:
        return {
            "id_detail": id_detail,
            "hari_terlambat": 0,
            "tarif_per_hari": TARIF_DENDA,
            "total_denda": 0,
            "status": "tidak_terlambat"
        }

    # Cegah pencatatan denda ganda.
    cursor.execute(
        """
        SELECT id_denda, hari_terlambat, tarif_per_hari,
               total_denda, status_pembayaran
        FROM denda
        WHERE id_detail = %s
        """,
        (id_detail,)
    )

    existing = cursor.fetchone()

    if existing:
        return {
            "id_denda": existing["id_denda"],
            "id_detail": id_detail,
            "hari_terlambat": existing["hari_terlambat"],
            "tarif_per_hari": float(existing["tarif_per_hari"]),
            "total_denda": float(existing["total_denda"]),
            "status_pembayaran": existing["status_pembayaran"],
            "status": "sudah_tercatat"
        }

    total_denda = hari_terlambat * TARIF_DENDA

    cursor.execute(
        """
        INSERT INTO denda (
            id_detail,
            hari_terlambat,
            tarif_per_hari,
            total_denda
        )
        VALUES (%s, %s, %s, %s)
        """,
        (
            id_detail,
            hari_terlambat,
            TARIF_DENDA,
            total_denda
        )
    )

    return {
        "id_denda": cursor.lastrowid,
        "id_detail": id_detail,
        "hari_terlambat": hari_terlambat,
        "tarif_per_hari": TARIF_DENDA,
        "total_denda": total_denda,
        "status_pembayaran": "belum_bayar",
        "status": "berhasil_dicatat"
    }