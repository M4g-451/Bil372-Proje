
IZIN_ALANLARI = ("ticari_kullanim","turev_izni","atif_zorunlu","ayni_lisansla_paylas")

def izin_etiketi(v):
    return "bilinmiyor" if v is None else "evet" if v else "hayır"

def ara(db, ad="", tur="", gorev="", lisans="", sayfa=0):
    clauses = ["durum='aktif'", "INSTR(ad,?)>0"]
    args = [ad]
    for col, value in (("tur",tur),("gorev",gorev),("lisans_kodu",lisans)):
        if value:
            clauses.append(col+"=?")
            args.append(value)
    offset = max(0, min(int(sayfa), 1000000)) * 25
    return db.rows("SELECT * FROM v_katalog WHERE "+" AND ".join(clauses)+" ORDER BY ad LIMIT 25 OFFSET "+str(offset),args)

def filtre_secenekleri(db):
    return {"gorevler":[r["ad"] for r in db.rows("SELECT ad FROM gorev ORDER BY ad")],
            "lisanslar":db.rows("SELECT lisans_kodu,ad FROM lisans ORDER BY lisans_kodu")}

def detay(db, rid):
    row = db.rows("SELECT * FROM v_katalog WHERE repo_id=?", (rid,))
    if not row:
        raise ValueError("Repo bulunamadı.")
    table = "model" if row[0]["tur"]=="model" else "dataset"
    return {"repo":row[0], "ozellikler":db.rows("SELECT * FROM "+table+" WHERE repo_id=?",(rid,)),
            "zincir":db.rows("""SELECT z.derinlik,z.rol,z.yol,r.repo_id,r.ad,r.lisans_kodu,l.ticari_kullanim
                                FROM v_soy_zinciri z JOIN repo r ON r.repo_id=z.repo_id
                                JOIN lisans l ON l.lisans_kodu=r.lisans_kodu
                                WHERE z.kok_id=? ORDER BY z.derinlik,z.yol""",(rid,)),
            "atalar":db.rows("SELECT r.repo_id,r.ad,s.iliski_turu FROM soy_agaci s JOIN repo r ON r.repo_id=s.ata_model_id WHERE s.model_id=? ORDER BY r.ad",(rid,)),
            "egitim_verileri":db.rows("SELECT r.repo_id,r.ad FROM model_dataset m JOIN repo r ON r.repo_id=m.dataset_id WHERE m.model_id=? ORDER BY r.ad",(rid,)),
            "gecmis":db.rows("SELECT alan,eski_deger,yeni_deger,kaynak,tarih FROM degisiklik_gecmisi WHERE repo_id=? ORDER BY degisiklik_id DESC LIMIT 50",(rid,))}

def sonuc(db, sid, owner):
    rows=db.rows("""SELECT t.* FROM tarama t JOIN proje p ON p.proje_id=t.proje_id
                    WHERE t.tarama_id=? AND p.kullanici_id=?""",(sid,owner))
    if not rows:
        raise ValueError("Tarama bulunamadı.")
    findings=db.rows("SELECT * FROM v_tarama_bulgusu WHERE tarama_id=? ORDER BY bulgu_no",(sid,))
    return {"tarama":rows[0],"bulgular":findings,"atiflar":sorted({f["kaynak"] for f in findings if f["sorun"]=="atif_gerekli" and f["kaynak"]})}

def etkilenen_projeler(db, rid):
    rows = db.rows("""SELECT DISTINCT pr.proje_id FROM v_soy_zinciri z
                      JOIN proje_repo pr ON pr.repo_id=z.kok_id
                      WHERE z.repo_id=? ORDER BY pr.proje_id""", (rid,))
    return [r["proje_id"] for r in rows]

def degisiklik(db, rid, field, before, after, reason, actor, oneri_id=None):
    if before == after:
        return None
    db.write("INSERT INTO degisiklik_gecmisi(repo_id,oneri_id,alan,eski_deger,yeni_deger,kaynak) VALUES(?,?,?,?,?,?)",(rid,oneri_id,field,before,after,actor))
    change=db.last_id()
    text=(field+": "+(before or "-")+" -> "+(after or "-"))[:255]
    for pid in etkilenen_projeler(db,rid):
        db.write("INSERT INTO tarama_istegi(proje_id,repo_id,degisiklik_id,sebep,aciklama,olusturan) VALUES(?,?,?,?,?,'uygulama')",(pid,rid,change,reason,text))
    return change

def lisans_duzenle(db, kod, izinler, kaynak="admin"):
    if set(izinler)!=set(IZIN_ALANLARI) or any(v not in (None,0,1) for v in izinler.values()):
        raise ValueError("Her lisans alanı evet, hayır veya bilinmiyor olmalı.")
    with db.transaction():
        db.lock_catalog(writing=True)
        old=db.rows("SELECT * FROM lisans WHERE lisans_kodu=?",(kod,))
        if not old: raise ValueError("Lisans bulunamadı.")
        db.write("UPDATE lisans SET "+",".join(f+"=?" for f in IZIN_ALANLARI)+",kontrol_edildi=1 WHERE lisans_kodu=?", [izinler[f] for f in IZIN_ALANLARI]+[kod])
        for repo in db.rows("SELECT repo_id FROM repo WHERE lisans_kodu=?",(kod,)):
            for f in IZIN_ALANLARI:
                degisiklik(db,repo["repo_id"],f,izin_etiketi(old[0][f]),izin_etiketi(izinler[f]),"lisans_degisti",kaynak)

def repo_bul(db, ad, tur=None):
    rows=db.rows("SELECT repo_id,tur FROM repo WHERE ad=?",((ad or "").strip(),))
    if not rows: raise ValueError("Katalogda bu adla bir repo yok: "+str(ad))
    if tur and rows[0]["tur"]!=tur: raise ValueError(str(ad)+" "+("model" if tur=="model" else "veri kümesi")+" değil.")
    return rows[0]["repo_id"]

def repo_getir(db, rid):
    rows=db.rows("SELECT repo_id,ad,tur,lisans_kodu FROM repo WHERE repo_id=?",(rid,))
    if not rows: raise ValueError("Repo bulunamadı.")
    return rows[0]

def repo_lisansi_degistir(db, rid, kod, kaynak, oneri_id=None):
    with db.transaction():
        db.lock_catalog(writing=True)
        repo=repo_getir(db,rid)
        if not db.rows("SELECT 1 FROM lisans WHERE lisans_kodu=?",(kod,)): raise ValueError("Lisans bulunamadı.")
        if repo["lisans_kodu"]==kod: raise ValueError(repo["ad"]+" zaten "+kod+" lisansında.")
        db.write("UPDATE repo SET lisans_kodu=? WHERE repo_id=?",(kod,rid))
        return degisiklik(db,rid,"lisans_kodu",repo["lisans_kodu"],kod,"lisans_degisti",kaynak,oneri_id)

def soy_ekle(db, model_id, ata_id, kaynak, oneri_id=None, iliski="belirtilmedi"):
    with db.transaction():
        db.lock_catalog(writing=True)
        model,ata=repo_getir(db,model_id),repo_getir(db,ata_id)
        if model["tur"]!="model" or ata["tur"]!="model": raise ValueError("Soy bağlantısının iki ucu da model olmalı.")
        if db.rows("SELECT 1 FROM soy_agaci WHERE model_id=? AND ata_model_id=?",(model_id,ata_id)): raise ValueError(ata["ad"]+" zaten "+model["ad"]+" modelinin atası.")
        db.write("INSERT INTO soy_agaci(model_id,ata_model_id,iliski_turu) VALUES(?,?,?)",(model_id,ata_id,iliski))
        return degisiklik(db,model_id,"soy_agaci",None,ata["ad"],"soy_degisti",kaynak,oneri_id)

def soy_sil(db, model_id, ata_id, kaynak, oneri_id=None):
    with db.transaction():
        db.lock_catalog(writing=True)
        model,ata=repo_getir(db,model_id),repo_getir(db,ata_id)
        if not db.write("DELETE FROM soy_agaci WHERE model_id=? AND ata_model_id=?",(model_id,ata_id)): raise ValueError(ata["ad"]+", "+model["ad"]+" modelinin kayıtlı atası değil.")
        db.write("DELETE FROM senkron_bag WHERE model_id=? AND hedef_id=?",(model_id,ata_id))
        return degisiklik(db,model_id,"soy_agaci",ata["ad"],None,"soy_degisti",kaynak,oneri_id)

def egitim_verisi_ekle(db, model_id, dataset_id, kaynak, oneri_id=None):
    with db.transaction():
        db.lock_catalog(writing=True)
        model,data=repo_getir(db,model_id),repo_getir(db,dataset_id)
        if model["tur"]!="model" or data["tur"]!="dataset": raise ValueError("Eğitim bağlantısı bir modelden bir veri kümesine kurulur.")
        if db.rows("SELECT 1 FROM model_dataset WHERE model_id=? AND dataset_id=?",(model_id,dataset_id)): raise ValueError(data["ad"]+" zaten "+model["ad"]+" modelinin eğitim verisi.")
        db.write("INSERT INTO model_dataset(model_id,dataset_id) VALUES(?,?)",(model_id,dataset_id))
        return degisiklik(db,model_id,"model_dataset",None,data["ad"],"soy_degisti",kaynak,oneri_id)
