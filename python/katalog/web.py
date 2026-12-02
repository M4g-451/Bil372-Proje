import os
from urllib.error import HTTPError, URLError
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from .db import connect
from .katalog import ara, detay, filtre_secenekleri, sonuc
from .senkron import kart_getir, uygula
from .tarama import tara

bp = Blueprint("katalog", __name__, template_folder="sablonlar")

def baglan():
    dsn = os.environ.get("KATALOG_ODBC")
    if not dsn:
        dsn = "DRIVER={%s};SERVER=%s;PORT=%s;DATABASE=%s;UID=%s;PWD=%s;CHARSET=utf8mb4" % (
            os.getenv("DB_DRIVER","MySQL ODBC 8.4 Unicode Driver"), os.getenv("DB_HOST","127.0.0.1"), os.getenv("DB_PORT","3306"),
            os.getenv("DB_NAME","bilProje"), os.getenv("DB_USER","root"), os.getenv("DB_PASSWORD",""))
    return connect(dsn=dsn)

@bp.before_request
def giris():
    if not session.get("user"):
        flash("Bu sayfayı görüntülemek için lütfen giriş yapınız.","warning")
        return redirect(url_for("auth.login"))

def kullanici():
    return session["user"]["kullanici_id"]

@bp.route("/katalog")
def katalog():
    db = baglan()
    try:
        secim = {k:request.args.get(k,"").strip() for k in ("ad","tur","gorev","lisans")}
        return render_template("katalog_ara.html", sonuclar=ara(db,**secim), secim=secim, secenekler=filtre_secenekleri(db))
    finally:
        db.connection.close()

@bp.route("/katalog/<int(signed=True):rid>")
def repo(rid):
    db = baglan()
    try:
        return render_template("katalog_detay.html", d=detay(db,rid))
    except ValueError as e:
        flash(str(e),"danger")
        return redirect(url_for("katalog.katalog"))
    finally:
        db.connection.close()

@bp.route("/katalog/ekle", methods=["POST"])
def hf_ekle():
    tur, ad = request.form.get("tur","model"), request.form.get("ad","").strip()
    try:
        kart = kart_getir(tur,ad)
    except ValueError as e:
        flash(str(e),"danger")
        return redirect(url_for("katalog.katalog"))
    except HTTPError as e:
        flash("Hugging Face'te bu adla erişilebilen bir "+tur+" bulunamadı." if e.code in (401,403,404) else "Hugging Face isteği başarısız oldu ("+str(e.code)+").","danger")
        return redirect(url_for("katalog.katalog"))
    except (URLError, OSError):
        flash("Hugging Face'e ulaşılamadı, internet bağlantısını kontrol edin.","danger")
        return redirect(url_for("katalog.katalog"))
    db = baglan()
    try:
        rid = uygula(db,tur,ad,kart)
    except ValueError as e:
        flash(str(e),"danger")
        return redirect(url_for("katalog.katalog"))
    finally:
        db.connection.close()
    flash(ad+" Hugging Face'ten okundu ve kataloğa eklendi. Projelerine ekleyip tarayabilirsin.","success")
    return redirect(url_for("katalog.repo",rid=rid))

@bp.route("/tarama")
def projeler():
    db = baglan()
    try:
        rows = db.rows("""SELECT p.proje_id,p.ad,p.kullanim_amaci,p.risk_durumu,
            (SELECT COUNT(*) FROM proje_repo pr WHERE pr.proje_id=p.proje_id) AS repo_sayisi,
            (SELECT COUNT(*) FROM tarama_istegi ti WHERE ti.proje_id=p.proje_id AND ti.durum='bekliyor') AS bekleyen,
            (SELECT MAX(t.tarama_id) FROM tarama t WHERE t.proje_id=p.proje_id AND t.bitis IS NOT NULL) AS son_tarama
            FROM proje p WHERE p.kullanici_id=? ORDER BY p.olusturma_tarihi DESC""",(kullanici(),))
        return render_template("tarama.html", projeler=rows)
    finally:
        db.connection.close()

@bp.route("/tarama/<int(signed=True):pid>", methods=["POST"])
def baslat(pid):
    db = baglan()
    try:
        with db.transaction():
            sid = tara(db,pid,kullanici())
            for r in db.rows("SELECT repo_id FROM proje_repo WHERE proje_id=?",(pid,)):
                db.write("INSERT INTO kullanici_log(kullanici_id,repo_id,islem) VALUES(?,?,'tarama_baslatma')",(kullanici(),r["repo_id"]))
    except ValueError as e:
        flash(str(e),"danger")
        return redirect(url_for("katalog.projeler"))
    finally:
        db.connection.close()
    return redirect(url_for("katalog.sonuc_sayfasi",sid=sid))

@bp.route("/tarama/sonuc/<int(signed=True):sid>")
def sonuc_sayfasi(sid):
    db = baglan()
    try:
        s = sonuc(db,sid,kullanici())
        proje = db.rows("SELECT proje_id,ad,kullanim_amaci FROM proje WHERE proje_id=?",(s["tarama"]["proje_id"],))[0]
        return render_template("tarama_sonuc.html", s=s, proje=proje)
    except ValueError as e:
        flash(str(e),"danger")
        return redirect(url_for("katalog.projeler"))
    finally:
        db.connection.close()
