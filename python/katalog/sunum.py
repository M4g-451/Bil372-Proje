import ast
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
import pyodbc
from .web import baglan

KOK = Path(__file__).resolve().parents[2]
PY = KOK/"python"
bp = Blueprint("sunum", __name__, template_folder="sablonlar", static_folder="statik", static_url_path="/sunum/statik")

yerel = threading.local()
gecmis = []
kilit = threading.Lock()
dosyalar = {}
araliklar = {}
meta = {}
asil_connect = pyodbc.connect

def proje_dosyasi(ad):
    if ad not in dosyalar:
        yol = None
        if ad and ad.endswith(".py") and not ad.startswith("<"):
            p = Path(ad).resolve()
            if (KOK/"app" in p.parents or PY/"katalog" in p.parents) and p.name != "sunum.py":
                yol = p.relative_to(KOK).as_posix()
        dosyalar[ad] = yol
    return dosyalar[ad]

def sahip(yol):
    return "Kullanıcı ve proje" if yol.startswith("app/") else "Katalog ve tarama"

def izle(frame, olay, arg):
    kayit = getattr(yerel, "kayit", None)
    if kayit is None:
        return None
    yol = proje_dosyasi(frame.f_code.co_filename)
    if yol is None:
        return None
    if olay == "call" and not frame.f_code.co_name.startswith("<"):
        derinlik, f = 0, frame.f_back
        while f is not None:
            if proje_dosyasi(f.f_code.co_filename):
                derinlik += 1
            f = f.f_back
        son = kayit["cagri"][-1] if kayit["cagri"] else None
        yeni = {"dosya":yol,"fonk":frame.f_code.co_name,"satir":frame.f_code.co_firstlineno,"derinlik":derinlik}
        if son != yeni:
            kayit["cagri"].append(yeni)
    kayit["satirlar"].setdefault(yol, set()).add(frame.f_lineno)
    return izle

class Imlec:
    def __init__(self, cur):
        object.__setattr__(self, "_c", cur)
    def __getattr__(self, ad):
        return getattr(self._c, ad)
    def __setattr__(self, ad, deger):
        setattr(self._c, ad, deger)
    def __iter__(self):
        return iter(self._c)
    def execute(self, sql, *args):
        t, hata = time.perf_counter(), None
        try:
            self._c.execute(sql, *args)
            return self
        except Exception as e:
            hata = str(e)
            raise
        finally:
            sql_yaz(sql, args[0] if len(args) == 1 and isinstance(args[0], (tuple, list)) else args, t, hata, self._c)
    def executemany(self, sql, satirlar):
        t = time.perf_counter()
        self._c.executemany(sql, satirlar)
        sql_yaz(sql, ["%d satır" % len(satirlar)], t, None, self._c)

class Baglanti:
    def __init__(self, cn):
        object.__setattr__(self, "_c", cn)
    def __getattr__(self, ad):
        return getattr(self._c, ad)
    def __setattr__(self, ad, deger):
        setattr(self._c, ad, deger)
    def cursor(self):
        return Imlec(self._c.cursor())
    def commit(self):
        sql_yaz("COMMIT", (), time.perf_counter(), None, None)
        self._c.commit()
    def rollback(self):
        sql_yaz("ROLLBACK", (), time.perf_counter(), None, None)
        self._c.rollback()

def izli_connect(*args, **kwargs):
    cn = asil_connect(*args, **kwargs)
    return Baglanti(cn) if getattr(yerel, "kayit", None) is not None else cn

def metadata():
    if meta:
        return meta
    db = baglan()
    try:
        meta["tetik"] = db.rows("""SELECT TRIGGER_NAME AS ad,EVENT_OBJECT_TABLE AS tablo,EVENT_MANIPULATION AS olay,
            ACTION_TIMING AS zaman,ACTION_STATEMENT AS govde FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()""")
        meta["yordam"] = {r["ad"]:r["govde"] for r in db.rows("""SELECT ROUTINE_NAME AS ad,ROUTINE_DEFINITION AS govde
            FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE()""")}
        meta["gorunum"] = [r["ad"] for r in db.rows("SELECT TABLE_NAME AS ad FROM information_schema.VIEWS WHERE TABLE_SCHEMA=DATABASE()")]
    finally:
        db.connection.close()
    return meta

def hedefler(sql):
    out = []
    for m in re.finditer(r"\b(INSERT\s+(?:IGNORE\s+)?INTO|UPDATE|DELETE\s+(?:\w+\s+)?FROM)\s+`?(\w+)", sql, re.I):
        olay = m.group(1).split()[0].upper()
        out.append((m.group(2).lower(), olay))
    return out

def tetikleyiciler(sql):
    m = meta.get("tetik") or []
    hedef = hedefler(sql)
    yordam = re.match(r"\s*CALL\s+(\w+)", sql, re.I)
    if yordam:
        hedef += hedefler(meta.get("yordam", {}).get(yordam.group(1)) or "")
    return sorted({t["ad"] for t in m for tablo, olay in hedef if t["tablo"].lower() == tablo and t["olay"] == olay})

def sql_yaz(sql, args, t, hata, cur):
    kayit = getattr(yerel, "kayit", None)
    if kayit is None:
        return
    metin = " ".join(str(sql).split())
    yordam = re.match(r"\s*CALL\s+(\w+)", metin, re.I)
    satir = None
    if cur is not None and re.match(r"\s*(INSERT|UPDATE|DELETE)", metin, re.I):
        try:
            satir = cur.rowcount
        except Exception:
            pass
    kayit["sql"].append({"sql":metin[:1500], "args":[str(a)[:60] for a in list(args)[:12]], "ms":round((time.perf_counter()-t)*1000, 2),
        "hata":hata and re.sub(r"\[[^\]]*\]", "", hata).split("(SQLExec")[0].strip(), "satir":satir,
        "tetik":tetikleyiciler(metin), "yordam":yordam.group(1) if yordam else None,
        "gorunum":[v for v in meta.get("gorunum", []) if re.search(r"\b"+v+r"\b", metin)]})

def kod_parcasi(yol, ilk, calisan):
    if yol not in araliklar:
        metin = (KOK/yol).read_text(encoding="utf-8")
        son = {}
        for n in ast.walk(ast.parse(metin)):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for bas in [n.lineno]+[d.lineno for d in n.decorator_list]:
                    son[bas] = n.end_lineno
        araliklar[yol] = (metin.splitlines(), son)
    satirlar, son = araliklar[yol]
    bas = ilk
    while bas > 1 and satirlar[bas-2].lstrip().startswith("@"):
        bas -= 1
    bit = son.get(ilk, min(ilk+20, len(satirlar)))
    return [[n, satirlar[n-1], n in calisan] for n in range(bas, bit+1)]

def basla():
    if request.endpoint in (None, "static") or (request.endpoint or "").startswith("sunum."):
        return
    try:
        metadata()
    except Exception:
        pass
    yerel.kayit = {"yontem":request.method, "yol":request.path, "endpoint":request.endpoint, "t":time.perf_counter(),
                   "cagri":[], "satirlar":{}, "sql":[]}
    sys.settrace(izle)

def bitir(resp):
    kayit = getattr(yerel, "kayit", None)
    sys.settrace(None)
    yerel.kayit = None
    if kayit is None:
        return resp
    gorulen, kod = set(), []
    for c in kayit["cagri"]:
        anahtar = (c["dosya"], c["satir"])
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        kod.append({"dosya":c["dosya"], "fonk":c["fonk"], "sahip":sahip(c["dosya"]),
                    "satirlar":kod_parcasi(c["dosya"], c["satir"], kayit["satirlar"].get(c["dosya"], set()))})
    ilk = kayit["cagri"][0]["dosya"] if kayit["cagri"] else ""
    ozet = {"yontem":kayit["yontem"], "yol":kayit["yol"], "endpoint":kayit["endpoint"], "durum":resp.status_code,
            "ms":round((time.perf_counter()-kayit["t"])*1000, 1), "sahip":sahip(ilk) if ilk else "",
            "cagri":[{**c, "sahip":sahip(c["dosya"])} for c in kayit["cagri"]], "kod":kod, "sql":kayit["sql"],
            "yonlendirme":resp.headers.get("Location")}
    with kilit:
        gecmis.append(ozet)
        del gecmis[:-12]
    if resp.mimetype == "text/html" and not resp.direct_passthrough and "</body>" in resp.get_data(as_text=True):
        veri = json.dumps(list(reversed(gecmis[-6:])), ensure_ascii=False, default=str).replace("</", "<\\/")
        ek = ('<link rel="stylesheet" href="%s"><div id="sunum-kok"></div><script id="sunum-veri" type="application/json">%s</script>'
              '<script src="%s"></script>') % (url_for("sunum.static", filename="sunum.css"), veri, url_for("sunum.static", filename="sunum.js"))
        resp.set_data(resp.get_data(as_text=True).replace("</body>", ek+"</body>", 1))
    return resp

def temizle(hata=None):
    sys.settrace(None)
    yerel.kayit = None

def kur(app):
    pyodbc.connect = izli_connect
    app.before_request(basla)
    app.after_request(bitir)
    app.teardown_request(temizle)
    app.register_blueprint(bp)

def sorgular():
    out = {}
    metin = (KOK/"sql"/"öas_06_analitik_sorgular.sql").read_text(encoding="utf-8")
    metin = "\n".join(l for l in metin.splitlines() if not l.strip().startswith("--"))
    secim = [s.strip() for s in metin.split(";") if s.strip().upper().startswith("SELECT")]
    for no, s in zip(("1","2"), secim):
        out[no] = {"dosya":"sql/öas_06_analitik_sorgular.sql", "sql":s, "sahip":"Kullanıcı ve proje"}
    for no in ("3","3-kisit","4","5"):
        out[no] = {"dosya":"python/sql/"+no+".sql", "sql":(PY/"sql"/(no+".sql")).read_text(encoding="utf-8").strip().rstrip(";"), "sahip":"Katalog ve tarama"}
    return out

def durum():
    db = baglan()
    try:
        bilgi = db.rows("SELECT VERSION() AS surum, DATABASE() AS veritabani, CURRENT_USER() AS kullanici")[0]
        tablolar = ["kullanici","abonelik","proje","proje_repo","repo","soy_agaci","model_dataset","tarama_istegi","tarama","bulgu","kullanici_log","degisiklik_gecmisi"]
        sayilar = [{"tablo":t, "sayi":db.rows("SELECT COUNT(*) AS n FROM "+t)[0]["n"]} for t in tablolar]
        nesne = db.rows("""SELECT 'tetikleyici' AS tur,COUNT(*) AS n FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()
            UNION ALL SELECT 'görünüm',COUNT(*) FROM information_schema.VIEWS WHERE TABLE_SCHEMA=DATABASE()
            UNION ALL SELECT 'saklı yordam',COUNT(*) FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE()
            UNION ALL SELECT 'indeks',COUNT(DISTINCT TABLE_NAME,INDEX_NAME) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND INDEX_NAME<>'PRIMARY'""")
        tetik = db.rows("""SELECT TRIGGER_NAME AS ad,EVENT_OBJECT_TABLE AS tablo,ACTION_TIMING AS zaman,EVENT_MANIPULATION AS olay
            FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() ORDER BY EVENT_OBJECT_TABLE,TRIGGER_NAME""")
        try:
            roller = [r["ad"] for r in db.rows("SELECT DISTINCT FROM_USER AS ad FROM mysql.role_edges ORDER BY 1")]
        except Exception:
            roller = []
    finally:
        db.connection.close()
    return {"bilgi":bilgi, "sayilar":sayilar, "nesne":nesne, "tetik":tetik, "roller":roller}

@bp.before_request
def giris():
    if request.endpoint != "sunum.static" and not session.get("user"):
        flash("Bu sayfayı görüntülemek için lütfen giriş yapınız.","warning")
        return redirect(url_for("auth.login"))

@bp.route("/sunum")
def sayfa():
    try:
        d = durum()
    except Exception as e:
        d = {"hata":str(e)}
    return render_template("sunum.html", d=d, sorgular=sorgular(), sonuc=None)

@bp.route("/sunum/sorgu/<no>", methods=["POST"])
def sorgu(no):
    s = sorgular().get(no)
    if not s:
        return redirect(url_for("sunum.sayfa"))
    db = baglan()
    try:
        t = time.perf_counter()
        satirlar = db.rows(s["sql"])
        ms = round((time.perf_counter()-t)*1000, 1)
        plan = "\n".join(r[next(iter(r))] for r in db.rows("EXPLAIN ANALYZE "+s["sql"])) if request.form.get("plan") else None
    except Exception as e:
        flash("Sorgu çalışmadı: "+str(e), "danger")
        return redirect(url_for("sunum.sayfa"))
    finally:
        db.connection.close()
    sonuc = {"no":no, "dosya":s["dosya"], "sql":s["sql"], "satirlar":satirlar[:30], "toplam":len(satirlar), "ms":ms, "plan":plan}
    return render_template("sunum.html", d=durum(), sorgular=sorgular(), sonuc=sonuc)

@bp.route("/sunum/test", methods=["POST"])
def test():
    isler = [("Kullanıcı ve proje: scripts/test_e2e.py", [sys.executable, str(KOK/"scripts"/"test_e2e.py")], KOK),
             ("Katalog ve tarama: test_katalog, test_sorgular", [sys.executable, "-m", "unittest", "test_katalog", "test_sorgular"], PY),
             ("Ortak akış: test_birlesik", [sys.executable, "-m", "unittest", "test_birlesik"], PY)]
    sonuclar = []
    for ad, komut, yer in isler:
        t = time.perf_counter()
        try:
            r = subprocess.run(komut, cwd=str(yer), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            cikti, basari = (r.stdout+r.stderr).strip(), r.returncode == 0
        except subprocess.TimeoutExpired:
            cikti, basari = "Süre doldu.", False
        sonuclar.append({"ad":ad, "basari":basari, "cikti":cikti[-4000:], "sn":round(time.perf_counter()-t, 1)})
    return render_template("sunum.html", d=durum(), sorgular=sorgular(), sonuc=None, testler=sonuclar)
