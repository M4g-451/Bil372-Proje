"""Kullanıcı kimlik doğrulama ve profil özeti Veri Erişim Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal.db import db_cursor, fetch_one_dict


def get_user_by_email(email: str) -> dict[str, Any] | None:
    sql = """
        SELECT
            k.kullanici_id,
            k.email,
            k.ad_soyad,
            k.meslek,
            k.kayit_tarihi,
            CASE WHEN m.kullanici_id IS NOT NULL THEN 'moderator' ELSE 'kullanici' END AS rol,
            m.uzmanlik AS moderator_uzmanlik
        FROM kullanici k
        LEFT JOIN moderator m ON m.kullanici_id = k.kullanici_id
        WHERE k.email = ?
    """
    with db_cursor() as cur:
        cur.execute(sql, (email.strip().lower(),))
        return fetch_one_dict(cur)


def get_user_summary(kullanici_id: int) -> dict[str, Any] | None:
    sql = "SELECT * FROM vw_kullanici_proje_ozeti WHERE kullanici_id = ?"
    with db_cursor() as cur:
        cur.execute(sql, (kullanici_id,))
        return fetch_one_dict(cur)


def register_user_sp(email: str, ad_soyad: str, meslek: str) -> int:
    with db_cursor(commit=True) as cur:
        cur.execute("SET @yeni_kullanici_id = 0")
        cur.execute(
            "CALL sp_kullanici_kayit(?, ?, ?, @yeni_kullanici_id)",
            (email.strip().lower(), ad_soyad.strip(), meslek),
        )
        cur.execute("SELECT @yeni_kullanici_id")
        return int(cur.fetchone()[0])


def log_user_login(kullanici_id: int) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih) VALUES (?, NULL, 'giris', NOW())",
            (kullanici_id,),
        )
