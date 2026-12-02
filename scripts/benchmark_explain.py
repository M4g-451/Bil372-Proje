"""
BIL372 - İndeks Performans Karşılaştırma Betiği (bilProje - EXPLAIN ANALYZE)
Çıktı: docs/indeks_performans_raporu.md

Kullanım:
    python scripts/benchmark_explain.py
"""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
load_dotenv(ROOT_DIR / ".env")

CUSTOM_INDEXES = [
    ("kullanici_log", "idx_kullanici_log_islem_tarih_kul_repo",
     "CREATE INDEX idx_kullanici_log_islem_tarih_kul_repo ON kullanici_log (islem, tarih, kullanici_id, repo_id)"),
    ("kullanici_log", "idx_kullanici_log_kul_repo_islem_tarih",
     "CREATE INDEX idx_kullanici_log_kul_repo_islem_tarih ON kullanici_log (kullanici_id, repo_id, islem, tarih)"),
    ("proje", "idx_proje_kul_amac",
     "CREATE INDEX idx_proje_kul_amac ON proje (kullanici_id, kullanim_amaci, proje_id)"),
    ("tarama_istegi", "idx_tarama_istegi_durum_tarih_proje",
     "CREATE INDEX idx_tarama_istegi_durum_tarih_proje ON tarama_istegi (durum, tarih, proje_id)"),
    ("abonelik", "idx_abonelik_kul_bitis_paket",
     "CREATE INDEX idx_abonelik_kul_bitis_paket ON abonelik (kullanici_id, bitis, paket_id)"),
]

QUERY_1 = """
SELECT
    k.kullanici_id,
    k.ad_soyad,
    k.meslek,
    p.kullanim_amaci,
    COUNT(DISTINCT p.proje_id) AS proje_sayisi,
    COUNT(DISTINCT r.repo_id)  AS kullanilan_benzersiz_repo,
    COUNT(DISTINCT kl.log_id)  AS ilgili_log_sayisi,
    ROUND(AVG(r.indirme_sayisi), 0) AS ort_repo_indirme,
    RANK() OVER (
        PARTITION BY p.kullanim_amaci
        ORDER BY COUNT(DISTINCT kl.log_id) DESC, COUNT(DISTINCT r.repo_id) DESC
    ) AS amac_ici_aktivite_sirasi,
    SUM(COUNT(DISTINCT kl.log_id)) OVER (
        PARTITION BY p.kullanim_amaci
    ) AS amac_grubu_toplam_log
FROM kullanici k
JOIN proje p
  ON p.kullanici_id = k.kullanici_id
JOIN proje_repo pr
  ON pr.proje_id = p.proje_id
JOIN repo r
  ON r.repo_id = pr.repo_id
JOIN kullanici_log kl
  ON kl.kullanici_id = k.kullanici_id
 AND kl.repo_id = r.repo_id
WHERE kl.islem IN ('tarama_baslatma', 'projeye_ekle', 'repo_goruntule')
  AND kl.tarih >= DATE_SUB(NOW(), INTERVAL 180 DAY)
GROUP BY
    k.kullanici_id,
    k.ad_soyad,
    k.meslek,
    p.kullanim_amaci
HAVING COUNT(DISTINCT kl.log_id) > (
    SELECT AVG(kul_log_sayisi)
    FROM (
        SELECT
            kl2.kullanici_id,
            COUNT(*) AS kul_log_sayisi
        FROM kullanici_log kl2
        WHERE kl2.islem IN ('tarama_baslatma', 'projeye_ekle', 'repo_goruntule')
          AND kl2.tarih >= DATE_SUB(NOW(), INTERVAL 180 DAY)
        GROUP BY kl2.kullanici_id
    ) AS ort_aktivite
) * 0.05
ORDER BY
    p.kullanim_amaci,
    amac_ici_aktivite_sirasi ASC
LIMIT 30
"""

QUERY_2 = """
SELECT
    pk.paket_id,
    pk.ad AS paket_adi,
    pk.otomatik_tarama,
    p.kullanim_amaci,
    k.kullanici_id,
    k.ad_soyad,
    COUNT(DISTINCT p.proje_id) AS bekleyen_proje_sayisi,
    COUNT(ti.istek_id)         AS bekleyen_istek_sayisi,
    MIN(ti.tarih)              AS en_eski_istek_tarihi,
    DENSE_RANK() OVER (
        PARTITION BY pk.paket_id
        ORDER BY COUNT(ti.istek_id) DESC, MIN(ti.tarih) ASC
    ) AS paket_ici_oncelik_sirasi,
    SUM(COUNT(ti.istek_id)) OVER (
        PARTITION BY pk.paket_id
    ) AS paket_toplam_bekleyen_istek,
    COUNT(*) OVER (
        PARTITION BY pk.paket_id
    ) AS paketteki_yogun_kullanici_sayisi
FROM tarama_istegi ti
JOIN proje p
  ON p.proje_id = ti.proje_id
JOIN kullanici k
  ON k.kullanici_id = p.kullanici_id
JOIN abonelik a
  ON a.kullanici_id = k.kullanici_id
 AND (a.bitis IS NULL OR a.bitis > CURDATE())
JOIN paket pk
  ON pk.paket_id = a.paket_id
 AND pk.tur = 'abonelik'
WHERE ti.durum = 'bekliyor'
  AND ti.tarih >= DATE_SUB(NOW(), INTERVAL 120 DAY)
GROUP BY
    pk.paket_id,
    pk.ad,
    pk.otomatik_tarama,
    p.kullanim_amaci,
    k.kullanici_id,
    k.ad_soyad
HAVING COUNT(ti.istek_id) > (
    SELECT AVG(paket_kul_sayisi)
    FROM (
        SELECT
            a2.paket_id,
            p2.kullanici_id,
            COUNT(ti2.istek_id) AS paket_kul_sayisi
        FROM tarama_istegi ti2
        JOIN proje p2
          ON p2.proje_id = ti2.proje_id
        JOIN abonelik a2
          ON a2.kullanici_id = p2.kullanici_id
         AND (a2.bitis IS NULL OR a2.bitis > CURDATE())
        JOIN paket pk2
          ON pk2.paket_id = a2.paket_id
         AND pk2.tur = 'abonelik'
        WHERE ti2.durum = 'bekliyor'
          AND ti2.tarih >= DATE_SUB(NOW(), INTERVAL 120 DAY)
        GROUP BY a2.paket_id, p2.kullanici_id
    ) AS paket_ort
    WHERE paket_ort.paket_id = pk.paket_id
)
ORDER BY
    pk.paket_id,
    paket_ici_oncelik_sirasi ASC
LIMIT 30
"""


def get_connection() -> pyodbc.Connection:
    driver = os.getenv("DB_DRIVER", "MySQL ODBC 8.4 Unicode Driver")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "bilProje")
    user = os.getenv("DB_USER", "root")
    password = os.getenv("DB_PASSWORD", "")

    return pyodbc.connect(
        f"DRIVER={{{driver}}};SERVER={host};PORT={port};DATABASE={db_name};UID={user};PWD={password};CHARSET=utf8mb4;",
        autocommit=True,
    )


def index_exists(cursor: pyodbc.Cursor, table: str, index_name: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = ?
          AND index_name = ?
        """,
        (table, index_name),
    )
    return cursor.fetchone()[0] > 0


def drop_custom_indexes(cursor: pyodbc.Cursor) -> None:
    for table, idx_name, _ in CUSTOM_INDEXES:
        if index_exists(cursor, table, idx_name):
            cursor.execute(f"DROP INDEX `{idx_name}` ON `{table}`")
    cursor.execute("ANALYZE TABLE kullanici_log, proje, proje_repo, tarama_istegi, abonelik")


def create_custom_indexes(cursor: pyodbc.Cursor) -> None:
    for table, idx_name, ddl in CUSTOM_INDEXES:
        if not index_exists(cursor, table, idx_name):
            cursor.execute(ddl)
    cursor.execute("ANALYZE TABLE kullanici_log, proje, proje_repo, tarama_istegi, abonelik")


def run_explain_analyze(cursor: pyodbc.Cursor, sql: str) -> tuple[str, float]:
    t0 = time.perf_counter()
    cursor.execute(f"EXPLAIN ANALYZE {sql}")
    rows = cursor.fetchall()
    return "\n".join(str(r[0]) for r in rows), (time.perf_counter() - t0) * 1000.0


def main() -> None:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM kullanici_log")
        log_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM tarama_istegi")
        ti_count = cursor.fetchone()[0]

        drop_custom_indexes(cursor)
        q1_no_plan, q1_no_ms = run_explain_analyze(cursor, QUERY_1)
        q2_no_plan, q2_no_ms = run_explain_analyze(cursor, QUERY_2)

        create_custom_indexes(cursor)
        q1_idx_plan, q1_idx_ms = run_explain_analyze(cursor, QUERY_1)
        q2_idx_plan, q2_idx_ms = run_explain_analyze(cursor, QUERY_2)

        print(f"Sorgu 1: {q1_no_ms:.2f} ms -> {q1_idx_ms:.2f} ms ({q1_no_ms / max(q1_idx_ms, 0.01):.2f}x)")
        print(f"Sorgu 2: {q2_no_ms:.2f} ms -> {q2_idx_ms:.2f} ms ({q2_no_ms / max(q2_idx_ms, 0.01):.2f}x)")

        DOCS_DIR.mkdir(parents=True, exist_ok=True)
        report_path = DOCS_DIR / "öas_indeks_performans_raporu.md"
        report_path.write_text(
            f"""# BIL372 (ÖAS) — İndeks Performans Karşılaştırma Raporu (`bilProje`)

- **Ölçüm Tarihi:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **`kullanici_log` Satır Sayısı:** {log_count:,}
- **`tarama_istegi` Satır Sayısı:** {ti_count:,}

| Sorgu | İndekssiz (ms) | İndeksli (ms) | Hızlanma |
|---|---:|---:|---:|
| **Sorgu 1** (Proje Kullanımı & 300k Log) | {q1_no_ms:.2f} | {q1_idx_ms:.2f} | **{q1_no_ms / max(q1_idx_ms, 0.01):.2f}x** |
| **Sorgu 2** (Bekleyen Tarama İstekleri & Paketler) | {q2_no_ms:.2f} | {q2_idx_ms:.2f} | **{q2_no_ms / max(q2_idx_ms, 0.01):.2f}x** |

## Sorgu 1 — İndekssiz
```text
{q1_no_plan}
```

## Sorgu 1 — İndeksli
```text
{q1_idx_plan}
```

## Sorgu 2 — İndekssiz
```text
{q2_no_plan}
```

## Sorgu 2 — İndeksli
```text
{q2_idx_plan}
```
""",
            encoding="utf-8",
        )
        print(f"Rapor kaydedildi: {report_path}")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
