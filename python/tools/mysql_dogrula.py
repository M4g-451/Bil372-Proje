import argparse
import os
import platform
import re
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pyodbc
from katalog.db import DB,ROOT,connect,init_demo
from katalog.katalog import sonuc,lisans_duzenle,ara,detay
from katalog.tarama import tara
from katalog.senkron import uygula
from tools.kurulum import uygula as betik
from test_sorgular import BEKLENEN,kucuk_veri,ozet

lines=[]
def yaz(text=""):
    lines.append(text)
    print(text,flush=True)

def kontrol(name,ok,detail=""):
    yaz(("PASS " if ok else "FAIL ")+name+(" - "+str(detail) if detail!="" else ""))

def hata_kodu(f):
    try:
        f()
    except pyodbc.Error as e:
        m=re.search(r"\((\d{4})\)",str(e))
        return int(m.group(1)) if m else -1
    return None

class Kabul:
    def __init__(self,dsn,db,sorgu_db):
        self.parts={k.strip().upper():v for k,_,v in (p.partition("=") for p in dsn.split(";") if p.strip()) if k.strip().upper()!="DATABASE"}
        self.db,self.sorgu_db=db,sorgu_db
        self.password=secrets.token_urlsafe(18)+"-Aa1"

    def dsn(self,database=None,user=None):
        parts=dict(self.parts)
        if database:parts["DATABASE"]=database
        if user:parts.update(UID=user,PWD="{"+self.password+"}")
        return ";".join(k+"="+v for k,v in parts.items())

    def admin(self,database=None):
        return pyodbc.connect(self.dsn(database),autocommit=True)

    def hazirla(self):
        cn=self.admin()
        cur=cn.cursor()
        v=cur.execute("SELECT VERSION(),@@transaction_isolation").fetchone()
        yaz("Ortam - "+datetime.now().strftime("%Y-%m-%d %H:%M"))
        yaz("  MySQL "+v[0]+" - "+v[1]+" - "+cn.getinfo(pyodbc.SQL_DRIVER_NAME)+" "+cn.getinfo(pyodbc.SQL_DRIVER_VER)+" - pyodbc "+pyodbc.version+" - Python "+platform.python_version())
        for database,files in ((self.db,["tablolar","01_katalog","02_demo","03_indeks","04_demo_rol"]),(self.sorgu_db,["tablolar","01_katalog","02_demo","03_indeks"])):
            cur.execute("DROP DATABASE IF EXISTS `"+database+"`")
            for name in files:betik(cn,name,database)
        cur.execute("DROP USER IF EXISTS 'kabul_servis'@'%'")
        cur.execute("CREATE USER 'kabul_servis'@'%' IDENTIFIED BY '"+self.password+"'")
        cur.execute("GRANT 'katalog_servisi' TO 'kabul_servis'@'%'")
        cur.execute("SET DEFAULT ROLE 'katalog_servisi' TO 'kabul_servis'@'%'")
        cn.close()

    def servis(self):
        return connect(dsn=self.dsn(self.db,"kabul_servis"))

    def sema(self):
        yaz("\n[1] Şema, görünümler, tetikleyiciler")
        cn=self.admin(self.db)
        cur=cn.cursor()
        tables=[r[0] for r in cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=? AND table_type='BASE TABLE' ORDER BY 1",self.db)]
        kontrol("22 tablo (20 temel + katalog_kilit + senkron_bag)",len(tables)==22,len(tables))
        views=[r[0] for r in cur.execute("SELECT table_name FROM information_schema.views WHERE table_schema=? ORDER BY 1",self.db)]
        kontrol("v_katalog ve v_tarama_bulgusu",views==["v_katalog","v_tarama_bulgusu"],", ".join(views))
        triggers=[r[0] for r in cur.execute("SELECT trigger_name FROM information_schema.triggers WHERE trigger_schema=? ORDER BY 1",self.db)]
        kontrol("Yedi tetikleyici",len(triggers)==7,", ".join(triggers))
        lite=DB(sqlite3.connect(":memory:",isolation_level=None))
        init_demo(lite)
        diff=[t for t in tables+views if [r[0] for r in cur.execute("SELECT column_name FROM information_schema.columns WHERE table_schema=? AND table_name=? ORDER BY ordinal_position",self.db,t)]
              !=[r[1] for r in lite.connection.execute("PRAGMA table_info("+t+")")]]
        kontrol("Paneldeki SQLite şeması MySQL ile aynı sütunlarda",not diff,", ".join(diff) or "24 nesne")
        cn.close()

    def kisitlar(self):
        yaz("\n[2] Yabancı anahtar kuralları ve kısıtlar (denemeler ROLLBACK ile geri alınır)")
        db=self.servis()
        sid=tara(db,-1,-1)
        db.connection.close()
        cn=self.admin(self.db)
        cur=cn.cursor()
        one=lambda sql:cur.execute(sql).fetchone()[0]
        def dene(f):
            cur.execute("START TRANSACTION")
            try:f()
            finally:cur.execute("ROLLBACK")
        kontrol("Projede kullanılan repo silinemez (proje_repo RESTRICT)",hata_kodu(lambda:cur.execute("DELETE FROM repo WHERE repo_id=-1"))==1451)
        kontrol("Kullanılan lisans silinemez (repo -> lisans RESTRICT)",hata_kodu(lambda:cur.execute("DELETE FROM lisans WHERE lisans_kodu='DEMO-NC'"))==1451)
        kontrol("Bulgunun sebep reposu silinemez (bulgu -> repo RESTRICT)",hata_kodu(lambda:cur.execute("DELETE FROM repo WHERE repo_id=-3"))==1451)
        def proje():
            cur.execute("DELETE FROM proje WHERE proje_id=-1")
            kontrol("Proje silinince tarama, bulgu ve istekleri CASCADE ile silinir",
                    (one("SELECT COUNT(*) FROM tarama WHERE proje_id=-1"),
                     one(f"SELECT COUNT(*) FROM bulgu WHERE tarama_id={sid}"),
                     one("SELECT COUNT(*) FROM tarama_istegi WHERE proje_id=-1"))==(0,0,0))
        dene(proje)
        def yayinci():
            cur.execute("DELETE FROM yayinci WHERE yayinci_id=-1")
            kontrol("Yayıncı silinince repo kalır, yayinci_id SET NULL",one("SELECT COUNT(*) FROM repo WHERE repo_id<0 AND yayinci_id IS NULL")==4)
        dene(yayinci)
        def kod():
            cur.execute("UPDATE lisans SET lisans_kodu='DEMO-NC-2' WHERE lisans_kodu='DEMO-NC'")
            kontrol("Lisans kodu değişince repo ON UPDATE CASCADE ile güncellenir",one("SELECT lisans_kodu FROM repo WHERE repo_id=-3")=="DEMO-NC-2")
        dene(kod)
        def alternatif():
            cur.execute("DELETE FROM repo WHERE repo_id=-4")
            kontrol("Alternatif silinince bulgu kalır, alternatif SET NULL",one(f"SELECT COUNT(*) FROM bulgu WHERE tarama_id={sid} AND alternatif_repo_id IS NULL")==1)
        dene(alternatif)
        kontrol("risk_puani 0-100 (CHECK)",hata_kodu(lambda:cur.execute(f"UPDATE bulgu SET risk_puani=101 WHERE tarama_id={sid}"))==3819)
        kontrol("Soy döngüsü reddedilir",hata_kodu(lambda:cur.execute("INSERT INTO soy_agaci VALUES(-2,-1,'merge')"))==1644)
        kontrol("Dataset model alt türüne eklenemez",hata_kodu(lambda:cur.execute("INSERT INTO model(repo_id) VALUES(-3)"))==1644)
        kontrol("Repo türü değiştirilemez",hata_kodu(lambda:cur.execute("UPDATE repo SET tur='dataset' WHERE repo_id=-1"))==1644)
        cur.execute(f"DELETE FROM tarama WHERE tarama_id={sid}")
        cur.execute("UPDATE proje SET risk_durumu=NULL WHERE proje_id=-1")
        cur.execute("INSERT INTO tarama_istegi(proje_id,repo_id,sebep,olusturan) VALUES(-1,-1,'repo_eklendi','uygulama')")
        cn.close()

    def rol(self):
        yaz("\n[3] katalog_servisi rolü - izin verilen ve reddedilen işlemler, GRANT ve REVOKE")
        cn=pyodbc.connect(self.dsn(self.db,"kabul_servis"),autocommit=True)
        cur=cn.cursor()
        kontrol("Katalog görünümü okunur",cur.execute("SELECT COUNT(*) FROM v_katalog").fetchone()[0]==4)
        kontrol("Kullanıcının adı okunamaz (sütun yetkisi yok)",hata_kodu(lambda:cur.execute("SELECT ad_soyad FROM kullanici"))==1143)
        kontrol("Kullanıcı logları okunamaz",hata_kodu(lambda:cur.execute("SELECT * FROM kullanici_log"))==1142)
        kontrol("Tarama geçmişi silinemez",hata_kodu(lambda:cur.execute("DELETE FROM tarama WHERE tarama_id=0"))==1142)
        kontrol("Projenin amacı değiştirilemez",hata_kodu(lambda:cur.execute("UPDATE proje SET kullanim_amaci='akademik' WHERE proje_id=-1"))==1143)
        admin=self.admin(self.db).cursor()
        admin.execute(f"GRANT SELECT ON `{self.db}`.kullanici_log TO 'katalog_servisi'")
        cur.execute("SET ROLE DEFAULT")
        kontrol("GRANT SELECT ON kullanici_log sonrası okunur",hata_kodu(lambda:cur.execute("SELECT COUNT(*) FROM kullanici_log").fetchall()) is None)
        admin.execute(f"REVOKE SELECT ON `{self.db}`.kullanici_log FROM 'katalog_servisi'")
        cur.execute("SET ROLE DEFAULT")
        kontrol("REVOKE sonrası yine reddedilir",hata_kodu(lambda:cur.execute("SELECT COUNT(*) FROM kullanici_log").fetchall())==1142)
        admin.connection.close()
        cn.close()

    def tarama(self):
        yaz("\n[4] Tarama akışı - Python -> pyodbc -> MySQL (katalog_servisi)")
        db=self.servis()
        first=sonuc(db,tara(db,-1,-1),-1)
        f=first["bulgular"]
        kontrol("A -> B -> C: sonuç riskli, sebep C",first["tarama"]["sonuc"]=="riskli" and len(f)==1 and f[0]["kaynak"]=="demo/dataset-c",f[0]["kaynak_yolu"] if f else "")
        kontrol("Alternatif önerisi",f and f[0]["alternatif"]=="demo/alternatif")
        kontrol("Bekleyen istek taramayla kapandı",not db.rows("SELECT 1 FROM tarama_istegi WHERE proje_id=-1 AND durum='bekliyor'"))
        for name,g in (("projeyi tarayamaz",lambda:tara(db,-1,-2)),("sonucu göremez",lambda:sonuc(db,first["tarama"]["tarama_id"],-2))):
            try:
                g()
                kontrol("Başka kullanıcı "+name,False)
            except ValueError as e:
                kontrol("Başka kullanıcı "+name,True,e)
        lisans_duzenle(db,"DEMO-NC",dict(ticari_kullanim=None,turev_izni=1,atif_zorunlu=1,ayni_lisansla_paylas=0))
        req=db.rows("SELECT r.ad FROM tarama_istegi i JOIN repo r ON r.repo_id=i.repo_id WHERE i.proje_id=-1 AND i.durum='bekliyor'")
        kontrol("C'nin izni değişince projeye yeniden tarama isteği açılır",req and all(r["ad"]=="demo/dataset-c" for r in req),len(req))
        second=sonuc(db,tara(db,-1,-1),-1)
        kontrol("İzin bilinmiyor: sonuç dikkat, atıf listesinde C",second["tarama"]["sonuc"]=="dikkat" and second["atiflar"]==["demo/dataset-c"])
        kontrol("İlk taramanın sonucu geçmişte riskli kalır",sonuc(db,first["tarama"]["tarama_id"],-1)["tarama"]["sonuc"]=="riskli")
        lisans_duzenle(db,"DEMO-NC",dict(ticari_kullanim=0,turev_izni=1,atif_zorunlu=0,ayni_lisansla_paylas=0))
        card={"sha":"a"*40,"cardData":{"license":"DEMO-ACIK","base_model":["demo/model-b"],"datasets":["demo/dataset-c"]},"downloads":5}
        rid=uygula(db,"model","deneme/model",card)
        count=len(db.rows("SELECT * FROM degisiklik_gecmisi"))
        kontrol("Kart eşitleme MySQL'de çalışır ve ikinci kez değişiklik üretmez",uygula(db,"model","deneme/model",card)==rid and len(db.rows("SELECT * FROM degisiklik_gecmisi"))==count)
        db.connection.close()

    def rollback(self):
        yaz("\n[5] Transaction - sonuç ayrı bağlantıdan okunur")
        watch=self.admin(self.db).cursor()
        def state():
            return (watch.execute("SELECT COUNT(*) FROM tarama WHERE proje_id=-1").fetchone()[0],
                    watch.execute("SELECT COUNT(*) FROM bulgu b JOIN tarama t USING(tarama_id) WHERE t.proje_id=-1").fetchone()[0],
                    watch.execute("SELECT risk_durumu FROM proje WHERE proje_id=-1").fetchone()[0],
                    watch.execute("SELECT COUNT(*) FROM tarama_istegi WHERE proje_id=-1 AND durum='bekliyor'").fetchone()[0])
        watch.execute("UPDATE proje SET risk_durumu='uygun' WHERE proje_id=-1")
        watch.execute("INSERT INTO tarama_istegi(proje_id,repo_id,sebep,olusturan) VALUES(-1,-1,'repo_eklendi','uygulama')")
        before=state()
        db=self.servis()
        try:tara(db,-1,-1,fail=True)
        except ValueError:pass
        islemler=[x["sql"] for x in db.log if x["sql"] in ("START TRANSACTION","COMMIT","ROLLBACK")]
        kontrol("Kontrollü hata: tarama, bulgu, risk ve istek değişmedi",state()==before,str(before)+" - "+" -> ".join(islemler))
        watch.execute("CREATE TRIGGER kabul_hata BEFORE UPDATE ON tarama_istegi FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Kabul testi'")
        try:
            tara(db,-1,-1)
            failed=False
        except pyodbc.Error:
            failed=True
        watch.execute("DROP TRIGGER kabul_hata")
        kontrol("Son isteği kapatırken MySQL hatası: bütün yazımlar geri alındı",failed and state()==before)
        tara(db,-1,-1)
        after=state()
        kontrol("Hatasız çalışmada COMMIT: dört değişiklik birlikte yazıldı",after==(before[0]+1,before[1]+1,"riskli",0),after)
        db.connection.close()
        watch.connection.close()

    def ekranlar(self):
        yaz("\n[6] Katalog ve tarama sayfalarının kullandığı fonksiyonlar (katalog_servisi)")
        db=self.servis()
        sid=tara(db,-1,-1)
        kontrol("Tarama sonucu okunuyor",len(sonuc(db,sid,-1)["bulgular"])==1)
        kontrol("Proje durumu riskli",db.rows("SELECT risk_durumu FROM proje WHERE proje_id=-1")[0]["risk_durumu"]=="riskli")
        kontrol("Katalog araması",len(ara(db,"demo",gorev="metin-ozetleme"))>0)
        kontrol("Repo detayı",detay(db,-1)["repo"]["ad"]=="demo/model-a")
        for no in ("3-kisit","5"):
            sorgu=(ROOT/"sql"/(no+".sql")).read_text(encoding="utf-8")
            kontrol("Q"+no+" EXPLAIN ANALYZE",len(db.rows("EXPLAIN ANALYZE "+sorgu))>0)
        db.connection.close()

    def sorgular(self):
        yaz("\n[7] Q3, Q4, Q5 - elle hesaplanan küçük veri")
        db=connect(dsn=self.dsn(self.sorgu_db))
        kucuk_veri(db)
        for no,expected in BEKLENEN.items():
            got=ozet(no,db.rows((ROOT/"sql"/(no+".sql")).read_text(encoding="utf-8")))
            kontrol("Q"+no+" MySQL sonucu elle hesaplananla aynı",got==expected,got)
        db.connection.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Katalog ve tarama tarafını MySQL 8 üzerinde ODBC ile dener.")
    parser.add_argument("--dsn",default=os.environ.get("KATALOG_ODBC_YONETICI"))
    parser.add_argument("--kabul",default="bilKabul")
    parser.add_argument("--sorgu",default="bilSorgu")
    parser.add_argument("--cikti",type=Path,default=Path("docs/olcum-python/mysql-kabul.txt"))
    args=parser.parse_args()
    if not args.dsn or "bilProje" in (args.kabul,args.sorgu):raise SystemExit("Yönetici DSN gerekli; denemeler bilProje üzerinde yapılmaz.")
    k=Kabul(args.dsn,args.kabul,args.sorgu)
    k.hazirla()
    for step in (k.sema,k.kisitlar,k.rol,k.tarama,k.rollback,k.ekranlar,k.sorgular):
        try:step()
        except Exception as e:kontrol(step.__name__+" beklenmeyen hata",False,repr(e))
    cn=k.admin()
    cn.cursor().execute("DROP USER IF EXISTS 'kabul_servis'@'%'")
    cn.close()
    passed=sum(l.startswith("PASS") for l in lines)
    failed=sum(l.startswith("FAIL") for l in lines)
    yaz(f"\nSonuç: {passed} PASS, {failed} FAIL")
    args.cikti.parent.mkdir(parents=True,exist_ok=True)
    args.cikti.write_text("\n".join(lines)+"\n",encoding="utf-8")
    sys.exit(1 if failed else 0)
