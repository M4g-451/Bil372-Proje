"""Projeler, Proje-Repo İlişkileri ve Tarama İstekleri Veri Erişim Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal.db import db_cursor, fetch_all_dicts, fetch_one_dict


def list_user_projects(kullanici_id: int) -> list[dict[str, Any]]:
    sql = """
        SELECT
            p.proje_id,
            p.ad,
            p.kullanim_amaci,
            p.risk_durumu,
            p.olusturma_tarihi,
            COUNT(DISTINCT pr.repo_id) AS repo_sayisi,
            COUNT(DISTINCT CASE WHEN ti.durum = 'bekliyor' THEN ti.istek_id END) AS bekleyen_istek_sayisi
        FROM proje p
        LEFT JOIN proje_repo pr ON pr.proje_id = p.proje_id
        LEFT JOIN tarama_istegi ti ON ti.proje_id = p.proje_id
        WHERE p.kullanici_id = ?
        GROUP BY p.proje_id, p.ad, p.kullanim_amaci, p.risk_durumu, p.olusturma_tarihi
        ORDER BY p.olusturma_tarihi DESC
    """
    with db_cursor() as cur:
        cur.execute(sql, (kullanici_id,))
        return fetch_all_dicts(cur)


def get_project_by_id(proje_id: int, kullanici_id: int) -> dict[str, Any] | None:
    sql = """
        SELECT proje_id, kullanici_id, ad, kullanim_amaci, risk_durumu, olusturma_tarihi
        FROM proje
        WHERE proje_id = ? AND kullanici_id = ?
    """
    with db_cursor() as cur:
        cur.execute(sql, (proje_id, kullanici_id))
        return fetch_one_dict(cur)


def create_project_sp(kullanici_id: int, ad: str, kullanim_amaci: str) -> int:
    with db_cursor(commit=True) as cur:
        cur.execute("SET @yeni_proje_id = 0")
        cur.execute(
            "CALL sp_proje_olustur(?, ?, ?, @yeni_proje_id)",
            (kullanici_id, ad.strip(), kullanim_amaci),
        )
        cur.execute("SELECT @yeni_proje_id")
        return int(cur.fetchone()[0])


def update_project_purpose(proje_id: int, kullanici_id: int, yeni_amac: str) -> int:
    sql = "UPDATE proje SET kullanim_amaci = ? WHERE proje_id = ? AND kullanici_id = ?"
    with db_cursor(commit=True) as cur:
        cur.execute(sql, (yeni_amac, proje_id, kullanici_id))
        return cur.rowcount


def delete_project(proje_id: int, kullanici_id: int) -> int:
    sql = "DELETE FROM proje WHERE proje_id = ? AND kullanici_id = ?"
    with db_cursor(commit=True) as cur:
        cur.execute(sql, (proje_id, kullanici_id))
        return cur.rowcount


def list_project_repos(proje_id: int) -> list[dict[str, Any]]:
    sql = """
        SELECT
            r.repo_id,
            r.ad,
            r.tur,
            r.versiyon,
            r.indirme_sayisi,
            r.lisans_kodu,
            l.ad AS lisans_adi,
            l.ticari_kullanim,
            l.atif_zorunlu,
            y.ad AS yayinci_adi,
            g.ad AS gorev_adi,
            pr.eklenme_tarihi
        FROM proje_repo pr
        JOIN repo r ON r.repo_id = pr.repo_id
        LEFT JOIN lisans l ON l.lisans_kodu = r.lisans_kodu
        LEFT JOIN yayinci y ON y.yayinci_id = r.yayinci_id
        LEFT JOIN gorev g ON g.gorev_id = r.gorev_id
        WHERE pr.proje_id = ?
        ORDER BY pr.eklenme_tarihi DESC
    """
    with db_cursor() as cur:
        cur.execute(sql, (proje_id,))
        return fetch_all_dicts(cur)


def list_catalog_repos() -> list[dict[str, Any]]:
    sql = """
        SELECT
            r.repo_id,
            r.ad,
            r.tur,
            r.lisans_kodu,
            l.ticari_kullanim,
            y.ad AS yayinci_adi,
            g.ad AS gorev_adi
        FROM repo r
        LEFT JOIN lisans l ON l.lisans_kodu = r.lisans_kodu
        LEFT JOIN yayinci y ON y.yayinci_id = r.yayinci_id
        LEFT JOIN gorev g ON g.gorev_id = r.gorev_id
        WHERE r.durum = 'aktif'
        ORDER BY r.tur ASC, r.indirme_sayisi DESC
    """
    with db_cursor() as cur:
        cur.execute(sql)
        return fetch_all_dicts(cur)


def add_repo_to_project_sp(proje_id: int, repo_id: int, kullanici_id: int) -> None:
    with db_cursor(commit=True) as cur:
        cur.execute("CALL sp_projeye_repo_ekle(?, ?, ?)", (proje_id, repo_id, kullanici_id))


def remove_repo_from_project(proje_id: int, repo_id: int, kullanici_id: int) -> int:
    with db_cursor(commit=True) as cur:
        cur.execute(
            """
            DELETE pr
            FROM proje_repo pr
            JOIN proje p ON p.proje_id = pr.proje_id
            WHERE pr.proje_id = ? AND pr.repo_id = ? AND p.kullanici_id = ?
            """,
            (proje_id, repo_id, kullanici_id),
        )
        deleted = cur.rowcount
        if deleted > 0:
            cur.execute(
                "INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih) VALUES (?, ?, 'projeden_cikar', NOW())",
                (kullanici_id, repo_id),
            )
        return deleted


def list_project_scan_requests(proje_id: int) -> list[dict[str, Any]]:
    sql = """
        SELECT
            ti.istek_id,
            ti.sebep,
            ti.aciklama,
            ti.olusturan,
            ti.tarih,
            ti.durum,
            r.ad AS repo_adi
        FROM tarama_istegi ti
        JOIN repo r ON r.repo_id = ti.repo_id
        WHERE ti.proje_id = ?
        ORDER BY ti.tarih DESC
        LIMIT 30
    """
    with db_cursor() as cur:
        cur.execute(sql, (proje_id,))
        return fetch_all_dicts(cur)


def list_user_pending_scan_requests(kullanici_id: int) -> list[dict[str, Any]]:
    sql = """
        SELECT
            ti.istek_id,
            ti.proje_id,
            p.ad AS proje_adi,
            p.kullanim_amaci,
            ti.sebep,
            ti.aciklama,
            ti.olusturan,
            ti.tarih,
            ti.durum,
            r.ad AS repo_adi
        FROM tarama_istegi ti
        JOIN proje p ON p.proje_id = ti.proje_id
        JOIN repo r ON r.repo_id = ti.repo_id
        WHERE p.kullanici_id = ?
          AND ti.durum = 'bekliyor'
        ORDER BY ti.tarih DESC
        LIMIT 30
    """
    with db_cursor() as cur:
        cur.execute(sql, (kullanici_id,))
        return fetch_all_dicts(cur)
