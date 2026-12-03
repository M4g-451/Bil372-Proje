from collections import deque

def yollar(db, root):
    queue = deque([(root, [], "kendi")])
    seen = set()
    while queue:
        rid, names, role = queue.popleft()
        if rid in seen:
            continue
        seen.add(rid)
        r = db.rows("""SELECT r.repo_id,r.ad,r.tur,r.gorev_id,r.lisans_kodu,l.ticari_kullanim,l.turev_izni,l.atif_zorunlu
                       FROM repo r JOIN lisans l ON l.lisans_kodu=r.lisans_kodu WHERE r.repo_id=?""", (rid,))[0]
        path = names + [r["ad"]]
        yield r, role, path
        if r["tur"] == "model":
            for row in db.rows("SELECT ata_model_id FROM soy_agaci WHERE model_id=? ORDER BY ata_model_id", (rid,)):
                queue.append((row["ata_model_id"], path, "ata"))
            for row in db.rows("SELECT dataset_id FROM model_dataset WHERE model_id=? ORDER BY dataset_id", (rid,)):
                queue.append((row["dataset_id"], path, "egitim"))

def ticari_bulgu(kaynak, rol):
    izin = kaynak["ticari_kullanim"]
    if izin is None:
        return "belirsiz_lisans", 50
    if not izin and rol == "egitim":
        return "dataset_celiskisi", 90
    if not izin:
        return "ticari_yasak", 90
    return None

def degerlendir(db, root, purpose):
    findings = []
    for r, role, path in yollar(db, root):
        checks = []
        ticari = ticari_bulgu(r, role) if purpose == "ticari" else None
        if role == "ata":
            checks.append((r["turev_izni"], False, "turev_yasak", 85))
        checks.append((r["atif_zorunlu"], True, "atif_gerekli", 20))
        hits = [(code, score) for value, trigger, code, score in checks
                if value is not None and bool(value) == trigger]
        if ticari:
            hits.insert(0, ticari)
        if any(value is None for value, *_ in checks) and ("belirsiz_lisans", 50) not in hits:
            hits.append(("belirsiz_lisans", 50))
        for code, score in hits:
            findings.append((root, r["repo_id"], code, score, " → ".join(path)))
    return findings

def alternatif(db, root, purpose):
    candidates = db.rows("""SELECT r.repo_id FROM repo r JOIN repo ilk ON r.gorev_id=ilk.gorev_id
        WHERE ilk.repo_id=? AND ilk.tur='model' AND r.repo_id<>ilk.repo_id
        AND r.tur='model' AND r.durum='aktif' ORDER BY r.indirme_sayisi DESC,r.ad""", (root,))
    for c in candidates:
        if not degerlendir(db, c["repo_id"], purpose):
            return c["repo_id"]
    return None

def tara(db, project_id, owner, *, automatic=False, fail=False):
    with db.transaction():
        db.lock_catalog()
        lock = " FOR UPDATE" if db.mysql else ""
        project = db.rows("SELECT proje_id,kullanim_amaci FROM proje WHERE proje_id=? AND kullanici_id=?" + lock, (project_id, owner))
        if not project:
            raise ValueError("Proje bulunamadı.")
        purpose = project[0]["kullanim_amaci"]
        pending = db.rows("SELECT istek_id FROM tarama_istegi WHERE proje_id=? AND durum='bekliyor'" + lock, (project_id,))
        if automatic:
            active = db.rows("""SELECT 1 FROM abonelik a JOIN paket p ON p.paket_id=a.paket_id
                WHERE a.kullanici_id=? AND p.otomatik_tarama=1 AND a.baslangic<=CURRENT_DATE
                AND (a.bitis IS NULL OR a.bitis>CURRENT_DATE) LIMIT 1""", (owner,))
            if not pending or not active:
                return None
        roots = db.rows("SELECT repo_id FROM proje_repo WHERE proje_id=? ORDER BY repo_id", (project_id,))
        if not roots:
            raise ValueError("Projeye önce bir model veya veri kümesi ekleyin.")
        db.write("INSERT INTO tarama(proje_id,tur,baslangic) VALUES(?,?,CURRENT_TIMESTAMP)",
                 (project_id, "otomatik" if automatic else "elle"))
        scan_id = db.last_id()
        number, highest = 0, 0
        for row in roots:
            rid = row["repo_id"]
            found = degerlendir(db, rid, purpose)
            choice = alternatif(db, rid, purpose) if any(f[3] >= 80 for f in found) else None
            for root, cause, code, score, path in found:
                number += 1
                highest = max(highest, score)
                db.write("""INSERT INTO bulgu(tarama_id,bulgu_no,repo_id,sebep_repo_id,sorun,risk_puani,kaynak_yolu,alternatif_repo_id)
                    VALUES(?,?,?,?,?,?,?,?)""", (scan_id, number, root, cause, code, score, path, choice if score >= 80 else None))
        result = "riskli" if highest >= 80 else "dikkat" if number else "uygun"
        db.write("UPDATE tarama SET sonuc=?,bitis=CURRENT_TIMESTAMP WHERE tarama_id=?", (result, scan_id))
        db.write("UPDATE proje SET risk_durumu=? WHERE proje_id=?", (result, project_id))
        for req in pending:
            db.write("UPDATE tarama_istegi SET durum='islendi',tarama_id=? WHERE istek_id=?", (scan_id, req["istek_id"]))
        if fail:
            raise ValueError("Deneme hatası: yazılan kayıtlar geri alındı.")
    return scan_id
