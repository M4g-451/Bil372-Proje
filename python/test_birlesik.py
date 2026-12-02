import os
import re
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
try:
    import flask, dotenv, pyodbc
    HAZIR = (KOK/".env").exists() or bool(os.getenv("DB_USER"))
except ImportError:
    HAZIR = False

@unittest.skipUnless(HAZIR, "MySQL ayarı (.env) ve Flask gerekli")
class BirlesikAkis(unittest.TestCase):
    EPOSTA = ("tarama_birlesik_1@example.com", "tarama_birlesik_2@example.com", "tarama_birlesik_3@example.com")

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from uygulama import app
        from app.dal.db import db_cursor
        cls.app, cls.cursor = app, db_cursor
        cls.temizle()

    @classmethod
    def tearDownClass(cls):
        cls.temizle()

    @classmethod
    def temizle(cls):
        with cls.cursor(commit=True) as cur:
            for e in cls.EPOSTA:
                cur.execute("DELETE FROM kullanici WHERE email=?", (e,))

    def tek(self, sql, args=()):
        with self.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()

    def uye(self, eposta):
        c = self.app.test_client()
        r = c.post("/register", data={"ad_soyad":"Tarama Deneme","email":eposta,"meslek":"ogrenci"}, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        return c

    def test_proje_tarama_ve_yeniden_tarama(self):
        c = self.uye(self.EPOSTA[0])
        c.post("/projelerim/olustur", data={"ad":"Özetleme servisi","kullanim_amaci":"ticari"})
        pid = self.tek("SELECT p.proje_id FROM proje p JOIN kullanici k USING(kullanici_id) WHERE k.email=?", (self.EPOSTA[0],))[0][0]
        c.post(f"/projelerim/{pid}/repo-ekle", data={"repo_id":-1})
        sayfa = c.get("/tarama").get_data(as_text=True)
        self.assertIn("Özetleme servisi", sayfa)
        self.assertIn(">Tarama</a>", sayfa)

        r = c.post(f"/tarama/{pid}")
        self.assertEqual(r.status_code, 302)
        sid = int(re.search(r"/tarama/sonuc/(\d+)", r.headers["Location"]).group(1))
        sayfa = c.get(f"/tarama/sonuc/{sid}").get_data(as_text=True)
        for metin in ("riskli","dataset_celiskisi","demo/dataset-c","demo/alternatif"):
            self.assertIn(metin, sayfa)
        self.assertEqual(self.tek("SELECT risk_durumu FROM proje WHERE proje_id=?", (pid,))[0][0], "riskli")
        self.assertEqual(self.tek("SELECT COUNT(*) FROM tarama_istegi WHERE proje_id=? AND (durum<>'islendi' OR tarama_id<>?)", (pid,sid))[0][0], 0)
        self.assertEqual(self.tek("""SELECT COUNT(*) FROM kullanici_log l JOIN kullanici k USING(kullanici_id)
            WHERE k.email=? AND l.islem='tarama_baslatma' AND l.repo_id=-1""", (self.EPOSTA[0],))[0][0], 1)

        diger = self.uye(self.EPOSTA[1])
        r = diger.get(f"/tarama/sonuc/{sid}", follow_redirects=True)
        self.assertIn("Tarama bulunamadı", r.get_data(as_text=True))
        r = diger.post(f"/tarama/{pid}", follow_redirects=True)
        self.assertIn("Proje bulunamadı", r.get_data(as_text=True))

        c.post(f"/projelerim/{pid}/amac-guncelle", data={"kullanim_amaci":"akademik"})
        self.assertEqual(self.tek("SELECT COUNT(*) FROM tarama_istegi WHERE proje_id=? AND durum='bekliyor'", (pid,))[0][0], 1)
        r = c.post(f"/tarama/{pid}")
        yeni = int(re.search(r"/tarama/sonuc/(\d+)", r.headers["Location"]).group(1))
        self.assertGreater(yeni, sid)
        self.assertEqual(self.tek("SELECT sonuc FROM tarama WHERE tarama_id=?", (yeni,))[0][0], "uygun")
        self.assertEqual(self.tek("SELECT risk_durumu FROM proje WHERE proje_id=?", (pid,))[0][0], "uygun")

    def test_katalog_sayfalari(self):
        c = self.uye(self.EPOSTA[2])
        sayfa = c.get("/katalog?ad=demo/model").get_data(as_text=True)
        self.assertIn("demo/model-a", sayfa)
        sayfa = c.get("/katalog/-1").get_data(as_text=True)
        self.assertIn("demo/model-b", sayfa)
        self.assertIn("demo/model-a → demo/model-b → demo/dataset-c", sayfa)

    def test_giris_gerekli(self):
        r = self.app.test_client().get("/tarama")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])

if __name__ == "__main__":
    unittest.main()
