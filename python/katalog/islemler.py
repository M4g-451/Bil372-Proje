import os
import sys
from .db import ROOT
from .katalog import ara, detay, sonuc, lisans_duzenle, filtre_secenekleri
from .tarama import tara, yollar

def durum(db, owner, pid):
    p=db.rows("SELECT * FROM proje WHERE proje_id=? AND kullanici_id=?",(pid,owner))
    if not p:raise ValueError("Proje bulunamadı.")
    zincir = []
    for root in db.rows("SELECT repo_id FROM proje_repo WHERE proje_id=? ORDER BY repo_id", (pid,)):
        for repo, role, path in yollar(db, root["repo_id"]):
            zincir.append({"ad": repo["ad"], "tur": repo["tur"], "lisans": repo["lisans_kodu"],
                           "role": {"kendi":"Projeye eklenen kaynak", "ata":"Ata model", "egitim":"Eğitim verisi"}[role],
                           "ticari": repo["ticari_kullanim"], "yol": path})
    kosullar = {"amac": p[0]["kullanim_amaci"]}
    if not db.mysql:
        demo = db.rows("SELECT ticari_kullanim,atif_zorunlu FROM lisans WHERE lisans_kodu='DEMO-NC'")[0]
        kosullar.update(izin={None:"bilinmiyor", 0:"hayir", 1:"evet"}[demo["ticari_kullanim"]], atif=bool(demo["atif_zorunlu"]))
    sayilar = db.rows("""SELECT COUNT(DISTINCT t.tarama_id) AS tarama_adedi, COUNT(b.bulgu_no) AS bulgu_adedi
                         FROM tarama t LEFT JOIN bulgu b ON b.tarama_id=t.tarama_id WHERE t.proje_id=?""", (pid,))[0]
    return {"proje": p[0], "zincir": zincir, "kosullar": kosullar, **sayilar,
            "taramalar":db.rows("SELECT tarama_id,tur,sonuc,bitis FROM tarama WHERE proje_id=? ORDER BY bitis DESC,tarama_id DESC LIMIT 25",(pid,)),
            "bekleyen":db.rows("SELECT COUNT(*) AS n FROM tarama_istegi WHERE proje_id=? AND durum='bekliyor'",(pid,))[0]["n"]}

def calistir(db, payload, owner=-1, pid=-1):
    action=payload.get("action","durum")
    trace=[]
    ticari_kontroller = []
    kural_satirlari = {}
    def watch(frame,event,arg):
        name=frame.f_code.co_filename.replace("\\","/")
        if event=="line" and "/katalog/" in name and len(trace)<5000:
            item=[name.split("/")[-1],frame.f_code.co_name,frame.f_lineno]
            trace.append(item)
        if frame.f_code.co_name == "ticari_bulgu" and name.endswith("/katalog/tarama.py") and len(ticari_kontroller) < 100:
            if event == "line":
                kural_satirlari.setdefault(id(frame), []).append(frame.f_lineno)
            elif event == "return":
                kaynak = frame.f_locals["kaynak"]
                ticari_kontroller.append({"ad": kaynak["ad"], "izin": kaynak["ticari_kullanim"],
                    "rol": frame.f_locals["rol"], "bulgu": arg[0] if arg else None,
                    "satirlar": kural_satirlari.pop(id(frame), [])})
        return watch
    db.log.clear()
    previous=sys.gettrace()
    output={}
    error=None
    sys.settrace(watch)
    try:
        if action=="test":
            import unittest, io, test_katalog, test_sorgular
            report=io.StringIO()
            suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(m) for m in (test_katalog,test_sorgular)])
            sys.settrace(previous)
            result=unittest.TextTestRunner(stream=report,verbosity=2).run(suite)
            output={"testler":report.getvalue(), "basarili":result.wasSuccessful()}
        elif action in ("tara","rollback"):
            if action=="rollback" and db.mysql:raise ValueError("Hata deneyi yalnızca kişisel deneme verisinde açık.")
            sid=tara(db,pid,owner,fail=action=="rollback")
            output=sonuc(db,sid,owner)
        elif action=="katalog":
            output={"kayitlar":ara(db, payload.get("q",""),payload.get("tur",""),payload.get("gorev",""),payload.get("lisans",""),payload.get("sayfa",0)),
                    "secenekler":filtre_secenekleri(db)}
        elif action=="detay":output=detay(db,int(payload["id"]))
        elif action=="sonuc":output=sonuc(db,int(payload["id"]),owner)
        elif action=="senaryo":
            if db.mysql:raise ValueError("Senaryo değişiklikleri yalnızca SQLite denemesinde açık.")
            purpose=payload["amac"]
            value=payload["izin"]
            if purpose not in ("akademik","ticari","kisisel") or value not in ("bilinmiyor","evet","hayir"):
                raise ValueError("Geçersiz senaryo.")
            with db.transaction():
                db.write("UPDATE proje SET kullanim_amaci=? WHERE proje_id=? AND kullanici_id=?",(purpose,pid,owner))
            lisans_duzenle(db,"DEMO-NC",dict(ticari_kullanim={"bilinmiyor":None,"evet":1,"hayir":0}[value],turev_izni=1,atif_zorunlu=int(bool(payload.get("atif"))),ayni_lisansla_paylas=0))
        elif action=="rapor":
            no=str(payload["no"])
            if no not in ("3","3-kisit","4","5"):raise ValueError("Sorgu bulunamadı.")
            query=(ROOT/"sql"/(no+".sql")).read_text(encoding="utf-8")
            output={"satirlar":db.rows(query)}
            if payload.get("plan"):
                if db.mysql:
                    index=db.rows("SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='bulgu' AND index_name='ix_bulgu_sorun_kaynak' LIMIT 1")
                    if index:
                        before=query.replace("FROM bulgu b","FROM bulgu b IGNORE INDEX (ix_bulgu_sorun_kaynak)",1)
                        output["indeks_haric"]=db.rows("EXPLAIN ANALYZE "+before)
                    output["indeks_acik" if index else "indeks_yok"]=db.rows("EXPLAIN ANALYZE "+query)
                else:output["sqlite_plani"]=db.rows("EXPLAIN QUERY PLAN "+query)
        elif action=="esitle":
            if not db.mysql:raise ValueError("Canlı Hub eşitleme yerel MySQL modunda açık.")
            from .senkron import kart_getir,uygula
            kind,name=payload["tur"],payload["ad"]
            output=detay(db,uygula(db,kind,name,kart_getir(kind,name)))
        elif action!="durum":raise ValueError("Bilinmeyen işlem.")
    except Exception as ex:
        error=str(ex)
    finally:
        sys.settrace(previous)
    log=db.log[:]
    state=durum(db,owner,pid)
    return {"ok":error is None,"hata":error,"veri":output,"durum":state,"ticari_kontroller":ticari_kontroller,"iz":trace,"sql":log,"mysql":db.mysql}
