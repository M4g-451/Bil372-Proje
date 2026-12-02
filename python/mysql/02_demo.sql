USE bilProje;
START TRANSACTION;
INSERT INTO kullanici(kullanici_id,email,ad_soyad,meslek) VALUES(-1,'demo@example.invalid','Demo kullanıcı','ogrenci'),(-2,'admin@example.invalid','Katalog yöneticisi','gelistirici');
INSERT INTO proje(proje_id,kullanici_id,ad,kullanim_amaci) VALUES(-1,-1,'Model seçimi','ticari');
INSERT INTO yayinci VALUES(-1,'Örnek yayıncı','universite');
INSERT INTO gorev VALUES(-1,'metin-ozetleme');
INSERT INTO lisans VALUES
 ('DEMO-ACIK','Örnek serbest kullanım',NULL,1,1,0,0,1),
 ('DEMO-NC','Örnek ticari kısıt',NULL,0,1,0,0,1),
 ('DEMO-ATIF','Örnek atıf koşulu',NULL,1,1,1,0,1),
 ('BILINMIYOR','Kural henüz incelenmedi',NULL,NULL,NULL,NULL,NULL,0);
INSERT INTO repo(repo_id,ad,tur,yayinci_id,lisans_kodu,gorev_id) VALUES
 (-1,'demo/model-a','model',-1,'DEMO-ACIK',-1),(-2,'demo/model-b','model',-1,'DEMO-ACIK',-1),
 (-3,'demo/dataset-c','dataset',-1,'DEMO-NC',NULL),(-4,'demo/alternatif','model',-1,'DEMO-ACIK',-1);
INSERT INTO model VALUES(-1,120000,'demo'),(-2,100000,'demo'),(-4,140000,'demo');
INSERT INTO dataset VALUES(-3,2000,'tr');
INSERT INTO soy_agaci VALUES(-1,-2,'finetune');
INSERT INTO model_dataset VALUES(-2,-3);
INSERT INTO proje_repo(proje_id,repo_id) VALUES(-1,-1);
INSERT INTO tarama_istegi(proje_id,repo_id,sebep,olusturan) VALUES(-1,-1,'repo_eklendi','uygulama');
COMMIT;
