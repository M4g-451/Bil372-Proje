import unittest
import sqlite3
from katalog.db import DB,ROOT,init_demo
from katalog.tarama import tara
from katalog.katalog import sonuc,lisans_duzenle,detay,ara,repo_lisansi_degistir,soy_ekle,soy_sil,egitim_verisi_ekle
from katalog.senkron import uygula

class KatalogTesti(unittest.TestCase):
    def setUp(self):
        self.db=DB(sqlite3.connect(":memory:",isolation_level=None))
        self.db.connection.execute("PRAGMA foreign_keys=ON")
        init_demo(self.db)
    def tearDown(self):self.db.connection.close()
    def test_gercek_tarama(self):
        sid=tara(self.db,-1,-1)
        out=sonuc(self.db,sid,-1)
        self.assertEqual(out["tarama"]["sonuc"],"riskli")
        f,=out["bulgular"]
        self.assertEqual(f["kaynak_yolu"],"demo/model-a → demo/model-b → demo/dataset-c")
        self.assertEqual(f["alternatif"],"demo/alternatif")
        with self.assertRaises(ValueError):sonuc(self.db,sid,-2)
    def test_rollback(self):
        def durum():
            return [self.db.rows("SELECT * FROM "+t) for t in ("tarama","bulgu","proje","tarama_istegi")]
        once=durum()
        with self.assertRaises(ValueError):tara(self.db,-1,-1,fail=True)
        self.assertEqual(once,durum())
    def test_belirsiz_ve_atif(self):
        tara(self.db,-1,-1)
        lisans_duzenle(self.db,"DEMO-NC",dict(ticari_kullanim=None,turev_izni=1,atif_zorunlu=1,ayni_lisansla_paylas=0))
        self.assertTrue(self.db.rows("SELECT * FROM tarama_istegi WHERE durum='bekliyor'"))
        out=sonuc(self.db,tara(self.db,-1,-1),-1)
        self.assertEqual(out["tarama"]["sonuc"],"dikkat")
        self.assertEqual(out["atiflar"],["demo/dataset-c"])
    def test_akademik(self):
        self.db.write("UPDATE proje SET kullanim_amaci='akademik'")
        self.assertEqual(sonuc(self.db,tara(self.db,-1,-1),-1)["tarama"]["sonuc"],"uygun")
    def test_ayni_kaynak(self):
        self.db.write("INSERT INTO model_dataset VALUES(-1,-3)")
        self.assertEqual(len(sonuc(self.db,tara(self.db,-1,-1),-1)["bulgular"]),1)
    def test_senkron(self):
        card={"sha":"a"*40,"cardData":{"license":"DEMO-ACIK","base_model":["demo/model-b"]}}
        rid=uygula(self.db,"model","deneme/model",card)
        n=len(self.db.rows("SELECT * FROM degisiklik_gecmisi"))
        self.assertEqual(uygula(self.db,"model","deneme/model",card),rid)
        self.assertEqual(len(self.db.rows("SELECT * FROM degisiklik_gecmisi")),n)
    def test_sql_rapor(self):
        for n in ("3","3-kisit","4","5"):
            sorgu=(ROOT/"sql"/(n+".sql")).read_text(encoding="utf-8")
            self.db.rows(sorgu)
            self.assertTrue(self.db.rows("EXPLAIN QUERY PLAN "+sorgu))
    def test_ic_ice_transaction(self):
        self.db.log.clear()
        with self.assertRaises(ValueError):
            with self.db.transaction():
                self.db.write("UPDATE proje SET risk_durumu='uygun' WHERE proje_id=-1")
                with self.db.transaction():
                    self.db.write("UPDATE proje SET ad='Değişti' WHERE proje_id=-1")
                    raise ValueError("iç hata")
        self.assertEqual([x["sql"] for x in self.db.log if x["sql"] in ("BEGIN IMMEDIATE","COMMIT","ROLLBACK")],["BEGIN IMMEDIATE","ROLLBACK"])
        self.assertEqual(self.db.rows("SELECT ad,risk_durumu FROM proje WHERE proje_id=-1")[0],{"ad":"Model seçimi","risk_durumu":None})
    def test_otomatik_tarama(self):
        import worker
        self.assertEqual(worker.tur(self.db),[])
        self.db.write("INSERT INTO paket(paket_id,ad,tur,otomatik_tarama,aylik_fiyat) VALUES(-4,'Otomatik tarama','ek_hizmet',1,49)")
        self.db.write("INSERT INTO abonelik(kullanici_id,paket_id,baslangic,bitis) VALUES(-1,-4,date('now','-1 day'),date('now','+29 day'))")
        sid,=worker.tur(self.db)
        self.assertEqual(self.db.rows("SELECT tur FROM tarama WHERE tarama_id=?",(sid,))[0]["tur"],"otomatik")
        self.assertFalse(self.db.rows("SELECT 1 FROM tarama_istegi WHERE durum='bekliyor'"))
    def test_senkron_silinen_bag(self):
        card={"sha":"b"*40,"cardData":{"license":"DEMO-ACIK","base_model":"demo/model-b"}}
        rid=uygula(self.db,"model","deneme/ikinci",card)
        soy_sil(self.db,rid,-2,"admin")
        self.assertFalse(self.db.rows("SELECT 1 FROM senkron_bag WHERE model_id=?",(rid,)))
        card["sha"]="c"*40
        self.assertEqual(uygula(self.db,"model","deneme/ikinci",card),rid)
        self.assertTrue(self.db.rows("SELECT 1 FROM soy_agaci WHERE model_id=? AND ata_model_id=-2",(rid,)))
    def test_katalog_duzenleme(self):
        tara(self.db,-1,-1)
        change=repo_lisansi_degistir(self.db,-3,"DEMO-ACIK","admin")
        req=self.db.rows("SELECT proje_id,repo_id,aciklama FROM tarama_istegi WHERE degisiklik_id=?",(change,))
        self.assertEqual(req,[{"proje_id":-1,"repo_id":-3,"aciklama":"lisans_kodu: DEMO-NC -> DEMO-ACIK"}])
        self.assertEqual(sonuc(self.db,tara(self.db,-1,-1),-1)["tarama"]["sonuc"],"uygun")
        with self.assertRaises(sqlite3.IntegrityError):soy_ekle(self.db,-2,-1,"admin")
        self.assertEqual(len(self.db.rows("SELECT * FROM degisiklik_gecmisi")),1)
        egitim_verisi_ekle(self.db,-4,-3,"admin")
        soy_sil(self.db,-1,-2,"admin")
        with self.assertRaises(ValueError):soy_sil(self.db,-1,-2,"admin")
        self.assertEqual([r["ad"] for r in detay(self.db,-4)["egitim_verileri"]],["demo/dataset-c"])
        self.assertEqual(len(self.db.rows("SELECT * FROM degisiklik_gecmisi")),3)
    def test_detay_ve_filtre(self):
        self.assertEqual([a["ad"] for a in detay(self.db,-1)["atalar"]],["demo/model-b"])
        self.assertEqual([r["ad"] for r in ara(self.db,"",gorev="metin-ozetleme",lisans="DEMO-ACIK")],["demo/alternatif","demo/model-a","demo/model-b"])
        self.assertEqual([r["ad"] for r in ara(self.db,"",tur="dataset",lisans="DEMO-NC")],["demo/dataset-c"])
if __name__=="__main__":unittest.main()
