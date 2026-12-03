from contextlib import contextmanager
from pathlib import Path
import os
import pyodbc

ROOT = Path(__file__).resolve().parent.parent

class DB:
    def __init__(self, connection):
        self.connection = connection
        self.log = []
        self.depth = 0

    def execute(self, sql, args=()):
        self.log.append({"sql": sql.strip(), "args": list(args)})
        return self.connection.cursor().execute(sql, tuple(args))

    def rows(self, sql, args=()):
        cur = self.execute(sql, args)
        names = [col[0] for col in cur.description]
        try:
            return [dict(zip(names, row)) for row in cur.fetchall()]
        finally:
            cur.close()

    def write(self, sql, args=()):
        cur = self.execute(sql, args)
        count = cur.rowcount
        cur.close()
        return count

    def last_id(self):
        return self.rows("SELECT LAST_INSERT_ID() AS id")[0]["id"]

    @contextmanager
    def transaction(self):
        if self.depth:
            self.depth += 1
            try:
                yield
            finally:
                self.depth -= 1
            return
        self.write("START TRANSACTION")
        self.depth = 1
        try:
            yield
        except BaseException:
            self.depth = 0
            self.rollback()
            raise
        self.depth = 0
        try:
            self.write("COMMIT")
        except BaseException:
            self.rollback()
            raise

    def rollback(self):
        try:
            self.write("ROLLBACK")
        except Exception:
            pass

    def lock_catalog(self, writing=False):
        suffix = "FOR UPDATE" if writing else "FOR SHARE"
        self.rows("SELECT id FROM katalog_kilit WHERE id=1 " + suffix)

def ayarlar():
    ayar = dict(os.environ)
    env = ROOT.parent / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                ayar.setdefault(k.strip(), v.strip())
    return ayar

def env_dsn(veritabani=None):
    ayar = ayarlar()
    if not ayar.get("DB_USER"):
        return None
    dsn = "DRIVER={%s};SERVER=%s;PORT=%s;UID=%s;PWD=%s;CHARSET=utf8mb4" % (
        ayar.get("DB_DRIVER", "MySQL ODBC 8.4 Unicode Driver"), ayar.get("DB_HOST", "127.0.0.1"),
        ayar.get("DB_PORT", "3306"), ayar["DB_USER"], ayar.get("DB_PASSWORD", ""))
    if veritabani:
        dsn += ";DATABASE=" + veritabani
    return dsn

def connect(dsn=None):
    if dsn is None:
        dsn = os.environ.get("KATALOG_ODBC") or env_dsn(ayarlar().get("DB_NAME", "bilProje"))
    if not dsn:
        raise RuntimeError("MySQL bağlantı bilgisi yok: .env dosyasını ya da KATALOG_ODBC'yi ayarlayın.")
    return DB(pyodbc.connect(dsn, autocommit=True))
