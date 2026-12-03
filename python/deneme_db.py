import os
import unittest
import pyodbc
from katalog.db import connect, env_dsn
from tools.kurulum import uygula

DOSYALAR = ["tablolar", "01_katalog", "02_demo", "05_soy_zinciri"]

def kur(ad="bilTest"):
    dsn = os.environ.get("KATALOG_ODBC_YONETICI") or env_dsn()
    if not dsn:
        raise unittest.SkipTest("MySQL bağlantısı yok, .env dosyasını ayarlayın.")
    cn = pyodbc.connect(dsn, autocommit=True)
    try:
        cn.cursor().execute("DROP DATABASE IF EXISTS `" + ad + "`")
        for dosya in DOSYALAR:
            uygula(cn, dosya, ad)
    finally:
        cn.close()
    return connect(dsn + ";DATABASE=" + ad)
