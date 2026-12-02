"""Paketler ve Abonelik Veri Erişim Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal.db import db_cursor, fetch_all_dicts


def list_all_packages() -> list[dict[str, Any]]:
    sql = """
        SELECT paket_id, ad, tur, proje_limiti, otomatik_tarama, aylik_fiyat
        FROM paket
        ORDER BY tur ASC, aylik_fiyat ASC, paket_id ASC
    """
    with db_cursor() as cur:
        cur.execute(sql)
        return fetch_all_dicts(cur)


def list_user_subscriptions(kullanici_id: int) -> list[dict[str, Any]]:
    sql = """
        SELECT
            a.kullanici_id,
            a.paket_id,
            p.ad AS paket_adi,
            p.tur AS paket_turu,
            p.proje_limiti,
            p.otomatik_tarama,
            p.aylik_fiyat,
            a.baslangic,
            a.bitis,
            CASE WHEN a.bitis IS NULL OR a.bitis > CURDATE() THEN 1 ELSE 0 END AS aktif_mi
        FROM abonelik a
        JOIN paket p ON p.paket_id = a.paket_id
        WHERE a.kullanici_id = ?
        ORDER BY a.baslangic DESC, a.paket_id DESC
    """
    with db_cursor() as cur:
        cur.execute(sql, (kullanici_id,))
        return fetch_all_dicts(cur)


def purchase_package_sp(kullanici_id: int, yeni_paket_id: int, sure_gun: int = 30) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute("CALL sp_paket_satin_al(?, ?, ?)", (kullanici_id, yeni_paket_id, sure_gun))
