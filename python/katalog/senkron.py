import json
import re
from urllib.request import Request, urlopen
from .katalog import degisiklik

def isim(ad):
    if not isinstance(ad,str) or len(ad)>200 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)?", ad):
        raise ValueError("Repo adı geçersiz.")
    return ad

def kart_getir(tur, ad):
    if tur not in ("model","dataset"):
        raise ValueError("Tür geçersiz.")
    endpoint="models" if tur=="model" else "datasets"
    url="https://huggingface.co/api/"+endpoint+"/"+isim(ad)
    with urlopen(Request(url,headers={"Accept":"application/json"}),timeout=15) as response:
        raw=response.read(4_000_001)
    if len(raw)>4_000_000: raise ValueError("Kart çok büyük.")
    return json.loads(raw)

def uygula(db,tur,ad,kart):
    isim(ad)
    if tur not in ("model","dataset"): raise ValueError("Tür geçersiz.")
    sha=kart.get("sha")
    if not isinstance(sha,str) or not re.fullmatch("[a-fA-F0-9]{40}",sha):
        raise ValueError("Kartta geçerli bir sürüm yok.")
    card=kart.get("cardData") or {}
    code=card.get("license")
    if not isinstance(code,str) or not code.strip() or len(code)>50: code="BILINMIYOR"
    def named(table,key,name):
        if not name: return None
        found=db.rows("SELECT "+key+" FROM "+table+" WHERE ad=?",(name,))
        if found:return found[0][key]
        db.write("INSERT INTO "+table+"(ad) VALUES(?)",(name,))
        return db.last_id()
    def license_row(key):
        if not db.rows("SELECT lisans_kodu FROM lisans WHERE lisans_kodu=?",(key,)):
            db.write("INSERT INTO lisans(lisans_kodu,ad) VALUES(?,?)",(key,key))
    def repo(name,kind):
        rows=db.rows("SELECT repo_id,tur FROM repo WHERE ad=?",(isim(name),))
        if rows:
            if rows[0]["tur"]!=kind:raise ValueError("Kayıtlı repo türü farklı.")
            return rows[0]["repo_id"]
        license_row("BILINMIYOR")
        publisher=named("yayinci","yayinci_id",name.split("/")[0]) if "/" in name else None
        db.write("INSERT INTO repo(ad,tur,lisans_kodu,yayinci_id) VALUES(?,?,'BILINMIYOR',?)",(name,kind,publisher))
        rid=db.last_id()
        db.write("INSERT INTO "+kind+"(repo_id) VALUES(?)",(rid,))
        return rid
    with db.transaction():
        db.lock_catalog(writing=True)
        rid=repo(ad,tur)
        old=db.rows("SELECT versiyon,lisans_kodu FROM repo WHERE repo_id=?",(rid,))[0]
        license_row(code)
        task=named("gorev","gorev_id",kart.get("pipeline_tag"))
        db.write("UPDATE repo SET versiyon=?,lisans_kodu=?,gorev_id=?,durum='aktif',indirme_sayisi=? WHERE repo_id=?",(sha,code,task,int(kart.get("downloads") or 0),rid))
        for field,kind,table,col in (("base_model","model","soy_agaci","ata_model_id"),("datasets","dataset","model_dataset","dataset_id")):
            refs=card.get(field)
            if tur!="model" or refs is None: continue
            if isinstance(refs,str):refs=[refs]
            if not isinstance(refs,list):raise ValueError("Bağlantı listesi okunamadı.")
            wanted={repo(isim(ref),kind) for ref in refs}
            owned={row["hedef_id"] for row in db.rows("SELECT s.hedef_id FROM senkron_bag s JOIN repo r ON r.repo_id=s.hedef_id WHERE s.model_id=? AND r.tur=?",(rid,kind))}
            for target in sorted(owned-wanted):
                db.write("DELETE FROM "+table+" WHERE model_id=? AND "+col+"=?",(rid,target))
                db.write("DELETE FROM senkron_bag WHERE model_id=? AND hedef_id=?",(rid,target))
                degisiklik(db,rid,table,str(target),None,"soy_degisti","senkron")
            for target in sorted(wanted):
                exists=db.rows("SELECT 1 FROM "+table+" WHERE model_id=? AND "+col+"=?",(rid,target))
                if exists: continue
                if kind=="model":db.write("INSERT INTO soy_agaci(model_id,ata_model_id,iliski_turu) VALUES(?,?,'belirtilmedi')",(rid,target))
                else:db.write("INSERT INTO model_dataset(model_id,dataset_id) VALUES(?,?)",(rid,target))
                if not db.rows("SELECT 1 FROM senkron_bag WHERE model_id=? AND hedef_id=?",(rid,target)):
                    db.write("INSERT INTO senkron_bag(model_id,hedef_id) VALUES(?,?)",(rid,target))
                degisiklik(db,rid,table,None,str(target),"soy_degisti","senkron")
        degisiklik(db,rid,"versiyon",old["versiyon"],sha,"versiyon_degisti","senkron")
        degisiklik(db,rid,"lisans_kodu",old["lisans_kodu"],code,"lisans_degisti","senkron")
    return rid
