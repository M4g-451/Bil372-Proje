"""Moderasyon, Öneri Kuyruğu ve Değişiklik Geçmişi Veri Erişim Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal.db import db_cursor, fetch_all_dicts


def create_suggestion(kullanici_id: int, repo_id: int, tur: str, aciklama: str) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO oneri (kullanici_id, repo_id, moderator_id, tur, aciklama, durum, tarih)
            VALUES (?, ?, NULL, ?, ?, 'bekliyor', NOW())
            """,
            (kullanici_id, repo_id, tur, aciklama.strip()),
        )
        cur.execute(
            "INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih) VALUES (?, ?, 'oneri_gonder', NOW())",
            (kullanici_id, repo_id),
        )


def list_user_suggestions(kullanici_id: int) -> list[dict[str, Any]]:
    sql = """
        SELECT
            o.oneri_id,
            o.tur,
            o.aciklama,
            o.durum,
            o.tarih,
            r.ad AS repo_adi,
            r.lisans_kodu AS mevcut_lisans,
            mk.ad_soyad AS moderator_adi
        FROM oneri o
        JOIN repo r ON r.repo_id = o.repo_id
        LEFT JOIN kullanici mk ON mk.kullanici_id = o.moderator_id
        WHERE o.kullanici_id = ?
        ORDER BY o.tarih DESC
        LIMIT 50
    """
    with db_cursor() as cur:
        cur.execute(sql, (kullanici_id,))
        return fetch_all_dicts(cur)


def list_moderator_queue() -> list[dict[str, Any]]:
    sql = "SELECT * FROM vw_moderator_oneri_kuyrugu ORDER BY oneri_tarihi ASC LIMIT 100"
    with db_cursor() as cur:
        cur.execute(sql)
        return fetch_all_dicts(cur)


def list_all_licenses() -> list[dict[str, Any]]:
    sql = "SELECT lisans_kodu, ad, ticari_kullanim FROM lisans ORDER BY lisans_kodu ASC"
    with db_cursor() as cur:
        cur.execute(sql)
        return fetch_all_dicts(cur)


def evaluate_suggestion_sp(
    oneri_id: int,
    moderator_id: int,
    karar: str,
    yeni_lisans_kodu: str | None = None,
) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute(
            "CALL sp_oneri_degerlendir(?, ?, ?, ?)",
            (oneri_id, moderator_id, karar, yeni_lisans_kodu or None),
        )


def list_recent_changes() -> list[dict[str, Any]]:
    sql = """
        SELECT
            dg.degisiklik_id,
            r.ad AS repo_adi,
            dg.oneri_id,
            dg.alan,
            dg.eski_deger,
            dg.yeni_deger,
            dg.kaynak,
            dg.tarih
        FROM degisiklik_gecmisi dg
        JOIN repo r ON r.repo_id = dg.repo_id
        ORDER BY dg.tarih DESC
        LIMIT 25
    """
    with db_cursor() as cur:
        cur.execute(sql)
        return fetch_all_dicts(cur)
