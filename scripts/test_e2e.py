"""
BIL372 - bilProje Uçtan Uca Trigger, SP, View ve ROLLBACK Test Betiği
Kullanım:
    python scripts/test_e2e.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from app.dal.db import DatabaseError, db_cursor


def main() -> None:
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    test_email = "test_e2e_bilproje@example.com"
    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM kullanici WHERE email = ?", (test_email,))

    # 1. Kayıt -> otomatik Ücretsiz abonelik (limit 3)
    r = client.post(
        "/register",
        data={"ad_soyad": "Test Öğrenci", "email": test_email, "meslek": "ogrenci"},
        follow_redirects=True,
    )
    assert r.status_code == 200 and "Ücretsiz" in r.get_data(as_text=True)
    print("[OK] 1. Kayıt + trg_yeni_kullanici_ucretsiz_paket")

    # 2. 3 proje aç, 4. proje trg_proje_limit_kontrol (45000) ile engellensin
    for i in range(1, 4):
        r = client.post(
            "/projelerim/olustur",
            data={"ad": f"Test Proje {i}", "kullanim_amaci": "akademik"},
            follow_redirects=True,
        )
        assert r.status_code == 200 and f"Test Proje {i}" in r.get_data(as_text=True)

    r4 = client.post(
        "/projelerim/olustur",
        data={"ad": "Limit Aşan 4", "kullanim_amaci": "ticari"},
        follow_redirects=True,
    )
    assert "Paket proje limitine ulasildi" in r4.get_data(as_text=True)
    print("[OK] 2. trg_proje_limit_kontrol (SQLSTATE 45000) 4. projeyi engelledi")

    # 3. Ek hizmet (Otomatik Tarama) alınsa bile Ücretsiz proje limiti (3) korunmalı!
    with db_cursor() as cur:
        cur.execute("SELECT ad, paket_id FROM paket")
        pmap = dict(cur.fetchall())

    r_addon = client.post(
        "/paketler/satin-al",
        data={"paket_id": pmap["Otomatik Tarama"], "sure_gun": 30},
        follow_redirects=True,
    )
    assert r_addon.status_code == 200
    r4_still_blk = client.post(
        "/projelerim/olustur",
        data={"ad": "Ek Hizmet Limit Testi", "kullanim_amaci": "akademik"},
        follow_redirects=True,
    )
    assert "Paket proje limitine ulasildi" in r4_still_blk.get_data(as_text=True)
    print("[OK] 3. ek_hizmet (Otomatik Tarama) proje limitini bozmuyor")

    # 4. Standart pakete geç -> 4. proje aç -> Ücretsiz'e düş -> projeler silinmez, 5. engellenir
    client.post("/paketler/satin-al", data={"paket_id": pmap["Standart"], "sure_gun": 30}, follow_redirects=True)
    r4_ok = client.post(
        "/projelerim/olustur",
        data={"ad": "Standart Proje 4", "kullanim_amaci": "akademik"},
        follow_redirects=True,
    )
    assert "Standart Proje 4" in r4_ok.get_data(as_text=True)

    r_down = client.post(
        "/paketler/satin-al",
        data={"paket_id": pmap["Ücretsiz"], "sure_gun": 0},
        follow_redirects=True,
    )
    assert "silinmedi" in r_down.get_data(as_text=True)

    r5_blk = client.post(
        "/projelerim/olustur",
        data={"ad": "Limit Aşan 5", "kullanim_amaci": "kisisel"},
        follow_redirects=True,
    )
    assert "Paket proje limitine ulasildi" in r5_blk.get_data(as_text=True)
    print("[OK] 4. sp_paket_satin_al (aynı gün geçiş + DATE CHECK) + paket düşürme kuralı")

    # 5. Doğrudan ikinci aktif abonelik INSERT -> trg_tek_aktif_abonelik engeli
    with db_cursor() as cur:
        cur.execute("SELECT kullanici_id FROM kullanici WHERE email = ?", (test_email,))
        uid = cur.fetchone()[0]
    try:
        with db_cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO abonelik (kullanici_id, paket_id, baslangic, bitis) VALUES (?, ?, CURDATE(), NULL)",
                (uid, pmap["Standart"]),
            )
        raise AssertionError("İkinci aktif abonelik engellenmeliydi!")
    except DatabaseError as exc:
        assert exc.sqlstate == "45000"
    print("[OK] 5. trg_tek_aktif_abonelik doğrudan 2. aktif aboneliği engelledi")

    # 6. Projeye repo ekle -> tekrar ekle (PK engeli) -> amaç değiştir (trg_proje_amac_degisimi)
    with db_cursor() as cur:
        cur.execute("SELECT proje_id FROM proje WHERE kullanici_id = ? LIMIT 1", (uid,))
        pid = cur.fetchone()[0]
        cur.execute("SELECT repo_id FROM repo LIMIT 1")
        rid = cur.fetchone()[0]

    r_add1 = client.post(f"/projelerim/{pid}/repo-ekle", data={"repo_id": rid}, follow_redirects=True)
    assert "Repo projeye eklendi" in r_add1.get_data(as_text=True)

    r_add2 = client.post(f"/projelerim/{pid}/repo-ekle", data={"repo_id": rid}, follow_redirects=True)
    assert "zaten eklenmi" in r_add2.get_data(as_text=True)

    r_amac = client.post(f"/projelerim/{pid}/amac-guncelle", data={"kullanim_amaci": "ticari"}, follow_redirects=True)
    assert "trigger" in r_amac.get_data(as_text=True)
    print("[OK] 6. sp_projeye_repo_ekle + PK tekrarı engeli + trg_proje_amac_degisimi")

    # 7. Öneri gönder -> moderatör girişi -> ROLLBACK testi -> reddet
    r_sug = client.post(
        "/moderasyon/oneri-olustur",
        data={"repo_id": rid, "tur": "lisans_duzelt", "aciklama": "E2E test lisans düzeltme önerisi."},
        follow_redirects=True,
    )
    assert "kuyruğuna eklendi" in r_sug.get_data(as_text=True)

    with db_cursor() as cur:
        cur.execute("SELECT oneri_id FROM oneri WHERE kullanici_id = ? ORDER BY oneri_id DESC LIMIT 1", (uid,))
        oid = cur.fetchone()[0]

    client.get("/logout", follow_redirects=True)
    client.post("/login", data={"email": "moderator@bil372.edu.tr"}, follow_redirects=True)
    r_mod = client.get("/moderasyon")
    assert "vw_moderator_oneri_kuyrugu" in r_mod.get_data(as_text=True)

    # ROLLBACK testi: geçersiz lisans kodu -> oneri 'bekliyor' kalmalı
    client.post(
        f"/moderasyon/degerlendir/{oid}",
        data={"karar": "onaylandi", "yeni_lisans_kodu": "GECERSIZ-LISANS-999"},
        follow_redirects=True,
    )
    with db_cursor() as cur:
        cur.execute("SELECT durum FROM oneri WHERE oneri_id = ?", (oid,))
        assert cur.fetchone()[0] == "bekliyor"
    print("[OK] 7. sp_oneri_degerlendir ROLLBACK testi geçti")

    r_rej = client.post(f"/moderasyon/degerlendir/{oid}", data={"karar": "reddedildi"}, follow_redirects=True)
    assert "reddedildi" in r_rej.get_data(as_text=True)
    print("[OK] 8. Moderasyon kuyruğu ve karar kaydı doğrulandı")

    with db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM oneri WHERE oneri_id = ?", (oid,))
        cur.execute("DELETE FROM kullanici WHERE email = ?", (test_email,))

    print("\nTÜM bilProje UÇTAN UCA TESTLERİ BAŞARILI!")


if __name__ == "__main__":
    main()
