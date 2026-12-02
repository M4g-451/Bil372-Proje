from contextlib import contextmanager
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent
SQLITE_SURUM = 2

class DB:
    def __init__(self, connection, mysql=False):
        self.connection = connection
        self.mysql = mysql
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
        stmt = "SELECT LAST_INSERT_ID() AS id" if self.mysql else "SELECT last_insert_rowid() AS id"
        return self.rows(stmt)[0]["id"]

    @contextmanager
    def transaction(self):
        if self.depth:
            self.depth += 1
            try:
                yield
            finally:
                self.depth -= 1
            return
        self.write("START TRANSACTION" if self.mysql else "BEGIN IMMEDIATE")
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
        if self.mysql:
            suffix = "FOR UPDATE" if writing else "FOR SHARE"
            self.rows("SELECT id FROM katalog_kilit WHERE id=1 " + suffix)

def connect(path=None, dsn=None):
    if dsn is None:
        dsn = os.environ.get("KATALOG_ODBC")
    if dsn:
        import pyodbc
        return DB(pyodbc.connect(dsn, autocommit=True), True)
    import sqlite3
    cn = sqlite3.connect(str(path or ROOT / "kisisel-demo.sqlite"), isolation_level=None, timeout=15)
    cn.execute("PRAGMA foreign_keys=ON")
    return DB(cn)

def init_demo(db):
    if db.mysql:
        return
    db.connection.executescript((ROOT / "sql/demo.sqlite.sql").read_text(encoding="utf-8"))

def sqlite_hazirla(path):
    import sqlite3
    path = Path(path)
    if path.exists():
        cn = sqlite3.connect(str(path))
        version = cn.execute("PRAGMA user_version").fetchone()[0]
        cn.close()
        if version < SQLITE_SURUM:
            path.replace(path.with_name(path.stem + ".eski" + path.suffix))
    db = connect(path, dsn="")
    try:
        init_demo(db)
    finally:
        db.connection.close()
