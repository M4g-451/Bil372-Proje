import os
import sys
from katalog.db import ROOT, connect, sqlite_hazirla
from katalog.tarama import tara
from katalog.senkron import kart_getir, uygula

def tur(db):
    for item in filter(None,os.environ.get("HF_WATCH","").split(",")):
        try:
            kind,name=item.strip().split(":",1)
            uygula(db,kind,name,kart_getir(kind,name))
        except Exception as exc:
            print(item,exc,file=sys.stderr)
    projects=db.rows("""SELECT DISTINCT p.proje_id,p.kullanici_id FROM proje p
        JOIN tarama_istegi i ON i.proje_id=p.proje_id JOIN abonelik a ON a.kullanici_id=p.kullanici_id
        JOIN paket k ON k.paket_id=a.paket_id WHERE i.durum='bekliyor' AND k.otomatik_tarama=1
        AND a.baslangic<=CURRENT_DATE AND (a.bitis IS NULL OR a.bitis>CURRENT_DATE)""")
    done=[]
    for p in projects:
        try:
            sid=tara(db,p["proje_id"],p["kullanici_id"],automatic=True)
            if sid:done.append(sid)
        except Exception as exc:
            print(p["proje_id"],exc,file=sys.stderr)
    return done
if __name__=="__main__":
    if not os.environ.get("KATALOG_ODBC"):sqlite_hazirla(ROOT/"kisisel-demo.sqlite")
    db=connect()
    try:print("Otomatik tarama:",tur(db) or "bekleyen iş yok")
    finally:db.connection.close()
