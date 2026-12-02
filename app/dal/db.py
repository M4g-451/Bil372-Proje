"""
Veri Erişim Katmanı (DAL) - Saf pyodbc Bağlantı Yöneticisi (bilProje)
ORM kullanılmaz; tüm sorgular cursor.execute() ve CALL sp_... ile çalıştırılır.
"""

from __future__ import annotations

import os
import re
from contextlib import contextmanager
from typing import Any, Iterator

import pyodbc


class DatabaseError(Exception):
    def __init__(self, message: str, sqlstate: str | None = None, raw: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.sqlstate = sqlstate
        self.raw = raw


def _build_connection_string(db_role: str = "default") -> str:
    driver = os.getenv("DB_DRIVER", "MySQL ODBC 8.4 Unicode Driver")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "bilProje")

    role_creds = {
        "kullanici": (os.getenv("DB_USER_KULLANICI"), os.getenv("DB_PASS_KULLANICI")),
        "moderator": (os.getenv("DB_USER_MODERATOR"), os.getenv("DB_PASS_MODERATOR")),
        "admin": (os.getenv("DB_USER_ADMIN"), os.getenv("DB_PASS_ADMIN")),
    }
    user, password = role_creds.get(db_role, (None, None))
    if not user:
        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")

    return (
        f"DRIVER={{{driver}}};"
        f"SERVER={host};"
        f"PORT={port};"
        f"DATABASE={db_name};"
        f"UID={user};"
        f"PWD={password or ''};"
        "CHARSET=utf8mb4;"
    )


def get_connection(db_role: str = "default") -> pyodbc.Connection:
    return pyodbc.connect(_build_connection_string(db_role), autocommit=False)


def parse_pyodbc_error(exc: pyodbc.Error) -> DatabaseError:
    sqlstate = exc.args[0] if exc.args else None
    raw = str(exc)

    cleaned = re.sub(r"\[MySQL\]\[ODBC [^\]]+\]\[mysqld-[^\]]+\]", "", raw).strip()
    cleaned = re.sub(r"\(\d+\)\s*\(SQLExecDirectW\)$", "", cleaned).strip()

    if "1062" in raw or "Duplicate entry" in raw:
        if "email" in raw:
            return DatabaseError("Bu e-posta adresi ile zaten kayıtlı bir hesap bulunuyor.", sqlstate, raw)
        if "proje_repo" in raw or "PRIMARY" in raw:
            return DatabaseError("Bu repo seçili projeye zaten eklenmiş (aynı repo iki kez eklenemez).", sqlstate, raw)
        return DatabaseError("Aynı kayıt zaten mevcut (benzersizlik kısıtı ihlali).", sqlstate, raw)

    if "45000" in raw or "1644" in raw:
        match = re.search(r"\]\s*([^\(\[]+?)(?:\s*\(\d+\)|$)", raw)
        msg = match.group(1).strip() if match else cleaned
        return DatabaseError(msg, "45000", raw)

    if "1451" in raw:
        return DatabaseError("Bu kayıt başka tablolar tarafından referans alındığı için silinemez.", sqlstate, raw)

    if "1452" in raw:
        return DatabaseError("Geçersiz referans (yabancı anahtar kısıtı ihlali).", sqlstate, raw)

    return DatabaseError(f"Veritabanı işlemi başarısız: {cleaned}", sqlstate, raw)


@contextmanager
def db_cursor(db_role: str = "default", commit: bool = False) -> Iterator[pyodbc.Cursor]:
    conn = get_connection(db_role)
    cursor = conn.cursor()
    try:
        yield cursor
        if commit:
            conn.commit()
    except pyodbc.Error as exc:
        conn.rollback()
        raise parse_pyodbc_error(exc) from exc
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def fetch_all_dicts(cursor: pyodbc.Cursor) -> list[dict[str, Any]]:
    columns = [col[0] for col in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def fetch_one_dict(cursor: pyodbc.Cursor) -> dict[str, Any] | None:
    columns = [col[0] for col in cursor.description] if cursor.description else []
    row = cursor.fetchone()
    return dict(zip(columns, row)) if row else None
