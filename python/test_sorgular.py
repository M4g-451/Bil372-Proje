import unittest
from decimal import Decimal
from katalog.db import ROOT
from deneme_db import kur

def kucuk_veri(db):
    def ekle(table,cols,rows):
        for row in rows:
            db.write("INSERT INTO "+table+"("+cols+") VALUES("+",".join("?"*len(row))+")",row)
    with db.transaction():
        ekle("kullanici","kullanici_id,email,ad_soyad,meslek",[(101,"a@kucuk.invalid","Kişi A","ogrenci"),(102,"b@kucuk.invalid","Kişi B","akademisyen")])
        ekle("yayinci","yayinci_id,ad,tur",[(401,"Küçük yayıncı 1","sirket"),(402,"Küçük yayıncı 2","universite")])
        ekle("repo","repo_id,ad,tur,lisans_kodu,yayinci_id",[(201,"kucuk/d1","dataset","DEMO-NC",None),(202,"kucuk/d2","dataset","DEMO-ATIF",None),
             (301,"kucuk/m1","model","DEMO-ACIK",401),(302,"kucuk/m2","model","DEMO-NC",402),(303,"kucuk/m3","model","DEMO-ACIK",402)])
        ekle("dataset","repo_id",[(201,),(202,)])
        ekle("model","repo_id",[(301,),(302,),(303,)])
        ekle("proje","proje_id,kullanici_id,ad,kullanim_amaci",[(501,101,"T1","ticari"),(502,101,"T2","ticari"),(503,101,"T3","ticari"),(504,101,"T4","ticari"),
             (505,101,"T5","ticari"),(506,101,"T6","ticari"),(511,102,"A1","akademik"),(521,102,"K1","kisisel")])
        scans=[(1,501),(2,501),(5,501),(8,502),(11,503),(18,504),(19,505),(20,506),(21,511),(25,521)]
        ekle("tarama","tarama_id,proje_id,tur,baslangic,bitis,sonuc",[(1000+t,p,"elle","2026-11-20 10:00:%02d"%t,"2026-11-20 10:00:%02d"%t,"dikkat") for t,p in scans]
             +[(1026,501,"elle","2026-11-20 10:00:26",None,None)])
        findings=[(2,1,301,201,"dataset_celiskisi",90),(5,1,301,201,"dataset_celiskisi",90),(5,2,303,202,"atif_gerekli",20),
                  (8,1,301,201,"dataset_celiskisi",90),(8,2,303,202,"atif_gerekli",20),(11,1,301,201,"dataset_celiskisi",90),(11,2,303,202,"atif_gerekli",20),
                  (18,1,302,201,"dataset_celiskisi",90),(18,2,303,202,"atif_gerekli",20),(19,1,302,201,"dataset_celiskisi",90),(19,2,303,202,"dataset_celiskisi",90),
                  (20,1,302,302,"ticari_yasak",90),(21,1,303,202,"atif_gerekli",20),(25,1,301,303,"turev_yasak",85)]
        ekle("bulgu","tarama_id,bulgu_no,repo_id,sebep_repo_id,sorun,risk_puani",[(1000+t,n,r,c,k,p) for t,n,r,c,k,p in findings])

BEKLENEN={"3":[(201,"kucuk/d1",5),(202,"kucuk/d2",5)],"3-kisit":[(201,"kucuk/d1",5)],
          "4":[("Küçük yayıncı 1",5,100.0)],"5":[("dataset_celiskisi",6),("atif_gerekli",4),("ticari_yasak",1)],
          "6":[(-1,"Model seçimi",3,2,1)]}

def ozet(no,rows):
    if no in ("3","3-kisit"):return [(int(r["repo_id"]),r["veri_kumesi"],int(r["proje_sayisi"])) for r in rows]
    if no=="6":return [(int(r["proje_id"]),r["proje"],int(r["kaynak_sayisi"]),int(r["en_derin"]),int(r["sorunlu_kaynak"])) for r in rows]
    if no=="4":return [(r["yayinci"],int(r["bulgu_sayisi"]),round(float(Decimal(str(r["yuksek_risk_yuzdesi"]))),2)) for r in rows]
    return [(r["sorun"],int(r["bulgu_sayisi"])) for r in rows]

def sorgu(no):
    return (ROOT/"sql"/(no+".sql")).read_text(encoding="utf-8")

class SorguTesti(unittest.TestCase):
    def setUp(self):
        self.db=kur()
        kucuk_veri(self.db)
    def tearDown(self):self.db.connection.close()
    def test_elle_hesaplanan_sonuclar(self):
        for no,beklenen in BEKLENEN.items():
            with self.subTest(sorgu=no):
                self.assertEqual(ozet(no,self.db.rows(sorgu(no))),beklenen)
    def test_sorgu_kosullari(self):
        for no in ("3","4","5","6"):
            sql=sorgu(no).upper()
            with self.subTest(sorgu=no):
                self.assertGreaterEqual(sql.count("JOIN"),2)
                self.assertGreaterEqual(sql.count("SELECT"),2)
                self.assertIn("GROUP BY",sql)
                self.assertTrue("HAVING" in sql or "OVER(" in sql or "OVER (" in sql)
if __name__=="__main__":unittest.main()
