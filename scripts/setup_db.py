"""
BIL372 - Veritabanı Kurulum Betiği (bilProje)
Ortak tablolar.sql + sql/02_triggers.sql .. sql/05_roles_grants.sql dosyalarını
sırayla MySQL 8 üzerinde pyodbc ile çalıştırır.

Kullanım:
    python scripts/setup_db.py
    python scripts/setup_db.py --reset
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT_DIR / "sql"
load_dotenv(ROOT_DIR / ".env")

SQL_PATHS = [
    ROOT_DIR / "tablolar.sql",
    SQL_DIR / "öas_02_triggers.sql",
    SQL_DIR / "öas_03_views.sql",
    SQL_DIR / "öas_04_stored_procedures.sql",
    SQL_DIR / "öas_05_roles_grants.sql",
]


def parse_sql_script(sql_text: str) -> list[str]:
    statements: list[str] = []
    delimiter = ";"
    buffer: list[str] = []

    for raw_line in sql_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("--"):
            continue
        if line.upper().startswith("DELIMITER "):
            delimiter = line.split(None, 1)[1].strip()
            continue

        buffer.append(raw_line)
        joined = "\n".join(buffer).rstrip()
        if joined.endswith(delimiter):
            stmt = joined[: -len(delimiter)].strip()
            if stmt:
                statements.append(stmt)
            buffer = []

    leftover = "\n".join(buffer).strip()
    if leftover:
        statements.append(leftover)
    return statements


def main() -> None:
    parser = argparse.ArgumentParser(description="BIL372 bilProje Veritabanı Kurulum Betiği")
    parser.add_argument("--reset", action="store_true", help="Mevcut bilProje veritabanını silip baştan oluşturur")
    args = parser.parse_args()

    driver = os.getenv("DB_DRIVER", "MySQL ODBC 8.4 Unicode Driver")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "bilProje")
    user = os.getenv("DB_USER", "root")
    password = os.getenv("DB_PASSWORD", "")

    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={host};"
        f"PORT={port};"
        f"UID={user};"
        f"PWD={password};"
        "CHARSET=utf8mb4;"
    )

    try:
        conn = pyodbc.connect(conn_str, autocommit=True)
    except pyodbc.Error as exc:
        print(f"MySQL ODBC bağlantı hatası: {exc}", file=sys.stderr)
        sys.exit(1)

    cursor = conn.cursor()
    try:
        if args.reset:
            print(f"Mevcut '{db_name}' veritabanı sıfırlanıyor...")
            cursor.execute(f"DROP DATABASE IF EXISTS `{db_name}`")

        for fpath in SQL_PATHS:
            rel = fpath.relative_to(ROOT_DIR)
            print(f"Çalıştırılıyor: {rel} ...")
            sql_text = fpath.read_text(encoding="utf-8")
            stmts = parse_sql_script(sql_text)
            for idx, stmt in enumerate(stmts, start=1):
                try:
                    cursor.execute(stmt)
                except pyodbc.Error as exc:
                    print(f"HATA ({rel} ifade #{idx}): {exc}", file=sys.stderr)
                    print(stmt[:300], file=sys.stderr)
                    sys.exit(1)
            print(f"  -> {len(stmts)} ifade başarıyla çalıştırıldı.")
        print(f"\n'{db_name}' veritabanı ve tüm nesneler (20 tablo, trigger, view, SP, roller) hazır!")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
