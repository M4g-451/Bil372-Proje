# Veritabanı Projesi

Yapay zekâ modellerinin soy ağacını tarayıp bir projede kullanılan model ve dataset'lerin lisans açısından sorun çıkarıp çıkarmayacağını gösteren bir web uygulaması. Veritabanı Yönetim Sistemleri dersi dönem projesi.

## Ekip

| Ad Soyad | Öğrenci No | Sorumlu Olduğu Kısım |
| --- | --- | --- |
| Mustafa Giray Akın | 231101043 | Katalog, soy ağacı ve lisans taraması; Q3, Q4, Q6 ve indeks deneyi |
| Ömer Ali Sarıcalar | 211101061 | Kullanıcı, abonelik, proje ve moderasyon; Q1, Q2 ve indeksleri |

## Proje konusu

Hugging Face'teki modellerin çoğu sıfırdan eğitilmiyor; başka bir modelin üzerine üretiliyor (finetune, quantize, merge) ve hem atasının hem de eğitildiği dataset'lerin lisans şartlarını devralıyor. Model sayfasında ise genelde sadece modelin kendi lisansı yazıyor. Yani serbest lisanslı görünen bir model, ticari kullanımı yasak bir dataset ile eğitilmiş bir modelden türemiş olabiliyor.

Bizim sistemde kullanıcı bir proje açıyor, projede kullandığı model ve dataset'leri ekliyor ve projenin amacını seçiyor (akademik, kişisel, ticari). Tarama yapınca sistem her birinin atalarını ve eğitim verilerini en tepeye kadar dolaşıyor, amaçla çelişen her şeyi bulgu olarak gösteriyor ve projeyi uygun, dikkat ya da riskli olarak işaretliyor. Atıf yapılması gerekenleri listeliyor, sorunlu bir model için aynı işi yapan uyumlu bir alternatif öneriyor. Kullanılan bir reponun lisansı ya da versiyonu sonradan değişirse etkilenen projeler için tarama isteği açılıyor.

Proje web uygulaması olarak geliştirilecek, veritabanı olarak MySQL 8 kullanıyoruz.

## Domain

Kendi startup fikrimiz. Dersin miniworld ölçütlerine göre:

| Ölçüt | Projede |
| --- | --- |
| Başarılı bir alan | Hugging Face, açık yapay zekâ modellerinin paylaşıldığı en büyük platform |
| Yüksek veri hacmi | Katalog, taramalar ve kullanıcı hareketleri milyonlarca kayda ulaşıyor |
| B2C | Öğrenciler, bağımsız geliştiriciler ve akademisyenler kendi e-postasıyla üye oluyor |
| Gelir modeli | Elle tarama ücretsiz, proje sayısı aboneliğe göre (3, 15, sınırsız), otomatik tarama ek hizmet |

Hugging Face'te her model ve dataset bir repo olarak tutulduğu için ikisine ortak olarak repo diyoruz.

## Menüler ve fonksiyonlar

Sistemi normal kullanıcılar, moderatörler (kullanıcıların arasından seçilen, lisanslardan anlayan kişiler) ve admin kullanacak. Bunlara ek olarak Hugging Face'ten model, dataset ve lisans bilgilerini çeken bir senkron servisi arka planda çalışacak.

| Rol | Menü | Fonksiyonlar |
| --- | --- | --- |
| Ziyaretçi | Giriş / Üye ol | Üyelik, giriş, paketlere bakma |
| Kullanıcı | Keşfet | Model ve dataset arama, göreve, lisansa ve türe göre filtreleme |
| Kullanıcı | Model / dataset sayfası | Lisans bilgileri, soy ağacı, eğitildiği dataset'ler, değişiklik geçmişi |
| Kullanıcı | Projelerim | Proje açma, repo ekleme ve çıkarma, kullanım amacı seçme, bekleyen tarama istekleri |
| Kullanıcı | Tarama ve rapor | Tarama başlatma, bulgular, atıf listesi, alternatif öneriler, eski taramalar |
| Kullanıcı | Düzeltme öner | Eksik ya da yanlış soy veya lisans bilgisini bildirme |
| Kullanıcı | Hesabım ve paketler | Profil, abonelik ve otomatik tarama satın alma, paket geçmişi, hesabı tüm verileriyle silme |
| Moderatör | Öneri kuyruğu | Düzeltme önerilerini onaylama ya da reddetme |
| Moderatör | Lisans kontrolü | Özellikleri belirsiz lisansları belirleme |
| Admin | Yönetim | Kullanıcı, moderatör, lisans ve görev yönetimi, Hugging Face senkronizasyonu |
| Admin | Raporlar | Lisans dağılımı, en çok türetilen modeller, proje riskleri gibi raporlar |
| Admin | Performans | Sorguların indeksli ve indekssiz çalışma sürelerini karşılaştırma |

Tarama tamamlama, öneri onayı ve lisans değişikliği gibi birden fazla tabloyu birlikte değiştiren işlemler transaction içinde yapılacak.

## Veritabanı tasarımı

Tablolar `tablolar.sql` dosyasında, dosya çalıştırılınca veritabanı ve 20 tablo oluşuyor.

| Grup | Tablolar |
| --- | --- |
| Kullanıcılar ve paketler | kullanici, moderator, paket, abonelik, kullanici_log |
| Katalog | yayinci, lisans, gorev, repo, model, dataset |
| Soy ağacı | soy_agaci, model_dataset |
| Öneriler ve geçmiş | oneri, degisiklik_gecmisi |
| Projeler ve taramalar | proje, proje_repo, tarama, bulgu, tarama_istegi |

### Bağlantılar

| Tablolar | İlişki | Açıklama |
| --- | --- | --- |
| repo - model, repo - dataset | 1:1, alt sınıf | Her repo ya model ya dataset, anahtarları repo_id |
| kullanici - moderator | 1:1, alt sınıf | Her kullanıcı moderatör değil |
| lisans, yayinci, gorev - repo | 1:N | Her reponun bir lisansı var, yayıncı ve görev boş olabilir |
| model - model (soy_agaci) | M:N | Bir modelin birden fazla atası olabilir (merge) |
| model - dataset (model_dataset) | M:N | Modelin eğitildiği dataset'ler |
| kullanici - paket (abonelik) | M:N | Aynı paket farklı tarihlerde tekrar alınabilir |
| kullanici - proje | 1:N | Proje sadece sahibine ait |
| proje - repo (proje_repo) | M:N | Projede kullanılan model ve dataset'ler |
| proje - tarama | 1:N | Her tarama bir projeye ait |
| tarama - bulgu | 1:N, tanımlayıcı | bulgu zayıf varlık, anahtarı (tarama_id, bulgu_no) |
| repo - bulgu | 1:N, üç ayrı sütun | Sorunlu repo, soruna yol açan repo ve önerilen alternatif |
| proje, repo, degisiklik_gecmisi, tarama - tarama_istegi | 1:N | Lisans, versiyon ya da soy değişince açılan istek: hangi proje ve repo için, hangi değişiklikten doğduğu, hangi taramanın kapattığı |
| kullanici, moderator, repo - oneri | 1:N | Öneriyi yapan, karar veren ve önerinin ilgili olduğu repo |
| repo, oneri - degisiklik_gecmisi | 1:N | Reponun değişiklikleri, varsa kaynağı olan öneri |
| kullanici, repo - kullanici_log | 1:N | Kullanıcı hareketleri |

Projede ayrıca "yeniden taranmalı" diye bir sütun yok, bekleyen tarama isteği olan proje yeniden taranmalı demek. Kullanıcının kaç proje açabileceği de kullanıcı tablosunda değil, aldığı paketten okunuyor.

### Tablolar

PK birincil anahtar, FK yabancı anahtar. Parantez içinde silme kuralı yazıyor.

#### Kullanıcılar ve paketler

**kullanici**: üyeler

| Sütun | Tip | Not |
| --- | --- | --- |
| kullanici_id | INT | PK, otomatik artan |
| email | VARCHAR(100) | Zorunlu, tekil |
| ad_soyad | VARCHAR(100) | Zorunlu |
| meslek | ENUM | ogrenci, gelistirici, akademisyen |
| kayit_tarihi | DATETIME | Varsayılan şu an |

**moderator**: moderatör olan kullanıcılar

| Sütun | Tip | Not |
| --- | --- | --- |
| kullanici_id | INT | PK, FK kullanici (CASCADE) |
| uzmanlik | VARCHAR(100) | |
| atanma_tarihi | DATE | Zorunlu |

**paket**: satılan paketler

| Sütun | Tip | Not |
| --- | --- | --- |
| paket_id | INT | PK |
| ad | VARCHAR(50) | Zorunlu, tekil |
| tur | ENUM | abonelik, ek_hizmet |
| proje_limiti | INT | Boşsa sınırsız, doluysa 0'dan büyük |
| otomatik_tarama | BOOLEAN | Varsayılan false |
| aylik_fiyat | DECIMAL(8,2) | Varsayılan 0, negatif olamaz |

**abonelik**: kim hangi paketi ne zaman aldı

| Sütun | Tip | Not |
| --- | --- | --- |
| kullanici_id | INT | PK, FK kullanici (CASCADE) |
| paket_id | INT | PK, FK paket (RESTRICT) |
| baslangic | DATE | PK |
| bitis | DATE | Boşsa devam ediyor, başlangıçtan sonra olmalı |

**kullanici_log**: kullanıcı hareketleri

| Sütun | Tip | Not |
| --- | --- | --- |
| log_id | BIGINT | PK |
| kullanici_id | INT | Zorunlu, FK kullanici (CASCADE) |
| repo_id | INT | FK repo (SET NULL) |
| islem | VARCHAR(50) | Zorunlu (giris, arama, tarama_baslatma gibi) |
| tarih | DATETIME | Varsayılan şu an |

#### Katalog

**yayinci**: repoyu yayınlayan şirket, üniversite ya da kişi

| Sütun | Tip | Not |
| --- | --- | --- |
| yayinci_id | INT | PK |
| ad | VARCHAR(100) | Zorunlu, tekil |
| tur | ENUM | sirket, universite, bireysel |

**lisans**: lisanslar ve özellikleri, tarama bunlara bakıyor. BOOLEAN alanlar boşsa o özellik bilinmiyor demek.

| Sütun | Tip | Not |
| --- | --- | --- |
| lisans_kodu | VARCHAR(50) | PK (apache-2.0, mit, cc-by-nc-4.0 gibi) |
| ad | VARCHAR(100) | Zorunlu |
| versiyon | VARCHAR(40) | |
| ticari_kullanim | BOOLEAN | Ticari kullanıma izin var mı |
| turev_izni | BOOLEAN | Türev üretmeye izin var mı |
| atif_zorunlu | BOOLEAN | Atıf gerekiyor mu |
| ayni_lisansla_paylas | BOOLEAN | Türev aynı lisansla paylaşılmak zorunda mı |
| kontrol_edildi | BOOLEAN | Moderatör baktı mı, varsayılan false |

**gorev**: modelin ne işe yaradığı

| Sütun | Tip | Not |
| --- | --- | --- |
| gorev_id | INT | PK |
| ad | VARCHAR(80) | Zorunlu, tekil (text-generation, translation gibi) |

**repo**: Hugging Face'teki her model ve dataset

| Sütun | Tip | Not |
| --- | --- | --- |
| repo_id | INT | PK |
| ad | VARCHAR(200) | Zorunlu, tekil, Hugging Face'teki adı |
| tur | ENUM | model, dataset |
| versiyon | VARCHAR(40) | |
| yayin_tarihi | DATE | |
| indirme_sayisi | BIGINT | Varsayılan 0, negatif olamaz |
| durum | ENUM | aktif, kaldirildi |
| yayinci_id | INT | FK yayinci (SET NULL) |
| lisans_kodu | VARCHAR(50) | Zorunlu, FK lisans (RESTRICT, ON UPDATE CASCADE) |
| gorev_id | INT | FK gorev (RESTRICT) |

**model**: modele özel bilgiler

| Sütun | Tip | Not |
| --- | --- | --- |
| repo_id | INT | PK, FK repo (CASCADE) |
| parametre_sayisi | BIGINT | 0'dan büyük |
| mimari | VARCHAR(50) | llama, bert gibi |

**dataset**: dataset'e özel bilgiler

| Sütun | Tip | Not |
| --- | --- | --- |
| repo_id | INT | PK, FK repo (CASCADE) |
| satir_sayisi | BIGINT | Negatif olamaz |
| dil | VARCHAR(30) | |

#### Soy ağacı

**soy_agaci**: hangi model hangisinden türedi

| Sütun | Tip | Not |
| --- | --- | --- |
| model_id | INT | PK, FK model (CASCADE), türeyen model |
| ata_model_id | INT | PK, FK model (CASCADE), atası |
| iliski_turu | ENUM | finetune, quantized, merge, adapter |

**model_dataset**: model hangi dataset'lerle eğitildi

| Sütun | Tip | Not |
| --- | --- | --- |
| model_id | INT | PK, FK model (CASCADE) |
| dataset_id | INT | PK, FK dataset (CASCADE) |

#### Öneriler ve geçmiş

**oneri**: kullanıcıların gönderdiği düzeltmeler

| Sütun | Tip | Not |
| --- | --- | --- |
| oneri_id | INT | PK |
| kullanici_id | INT | FK kullanici (SET NULL), öneriyi yapan |
| repo_id | INT | Zorunlu, FK repo (CASCADE) |
| moderator_id | INT | FK moderator (SET NULL), karar veren |
| tur | ENUM | soy_ekle, soy_sil, dataset_ekle, lisans_duzelt |
| aciklama | TEXT | |
| durum | ENUM | bekliyor, onaylandi, reddedildi |
| tarih | DATETIME | Varsayılan şu an |

**degisiklik_gecmisi**: repolarda yapılan değişiklikler

| Sütun | Tip | Not |
| --- | --- | --- |
| degisiklik_id | BIGINT | PK |
| repo_id | INT | Zorunlu, FK repo (CASCADE) |
| oneri_id | INT | FK oneri (SET NULL), değişiklik bir öneriden geldiyse |
| alan | VARCHAR(50) | Değişen alan (lisans_kodu, versiyon gibi) |
| eski_deger | VARCHAR(255) | |
| yeni_deger | VARCHAR(255) | |
| kaynak | ENUM | senkron, moderator, admin |
| tarih | DATETIME | Varsayılan şu an |

#### Projeler ve taramalar

**proje**: kullanıcının projeleri

| Sütun | Tip | Not |
| --- | --- | --- |
| proje_id | INT | PK |
| kullanici_id | INT | Zorunlu, FK kullanici (CASCADE) |
| ad | VARCHAR(100) | Zorunlu |
| kullanim_amaci | ENUM | akademik, kisisel, ticari |
| risk_durumu | ENUM | uygun, dikkat, riskli. Boşsa henüz taranmadı |
| olusturma_tarihi | DATETIME | Varsayılan şu an |

**proje_repo**: projede kullanılan model ve dataset'ler

| Sütun | Tip | Not |
| --- | --- | --- |
| proje_id | INT | PK, FK proje (CASCADE) |
| repo_id | INT | PK, FK repo (RESTRICT) |
| eklenme_tarihi | DATETIME | Varsayılan şu an |

**tarama**: her tarama

| Sütun | Tip | Not |
| --- | --- | --- |
| tarama_id | BIGINT | PK |
| proje_id | INT | Zorunlu, FK proje (CASCADE) |
| tur | ENUM | elle, otomatik |
| baslangic | DATETIME | Zorunlu |
| bitis | DATETIME | Başlangıçtan önce olamaz |
| sonuc | ENUM | uygun, dikkat, riskli |

**bulgu**: taramada bulunan sorunlar

| Sütun | Tip | Not |
| --- | --- | --- |
| tarama_id | BIGINT | PK, FK tarama (CASCADE) |
| bulgu_no | INT | PK, taramanın içindeki sıra |
| repo_id | INT | Zorunlu, FK repo (RESTRICT), sorunlu repo |
| sebep_repo_id | INT | FK repo (RESTRICT), soruna yol açan ata ya da dataset |
| alternatif_repo_id | INT | FK repo (SET NULL), önerilen alternatif |
| sorun | ENUM | ticari_yasak, turev_yasak, atif_gerekli, belirsiz_lisans, dataset_celiskisi |
| risk_puani | INT | Zorunlu, 0 ile 100 arası |

**tarama_istegi**: projenin yeniden taranması gerektiğinde açılan istekler

| Sütun | Tip | Not |
| --- | --- | --- |
| istek_id | BIGINT | PK |
| proje_id | INT | Zorunlu, FK proje (CASCADE) |
| repo_id | INT | Zorunlu, FK repo (CASCADE), değişen repo |
| degisiklik_id | BIGINT | FK degisiklik_gecmisi (SET NULL) |
| sebep | ENUM | lisans_degisti, versiyon_degisti, soy_degisti, repo_eklendi |
| aciklama | VARCHAR(255) | |
| olusturan | ENUM | uygulama, trigger |
| tarih | DATETIME | Varsayılan şu an |
| durum | ENUM | bekliyor, islendi |
| tarama_id | BIGINT | FK tarama (SET NULL), isteği işleyen tarama |

## Kurulum

MySQL 8 gerekiyor. `tablolar.sql` dosyasını MySQL Workbench'te açıp çalıştırmak yeterli.

## Güncel durum (Aralık 2026 — Son Teslim)

Uygulama Python ve Flask ile **3 katmanlı mimari** olarak yazıldı, MySQL 8'e (InnoDB) ORM kullanmadan doğrudan ODBC (`pyodbc` ve MySQL Connector/ODBC) ile bağlanıyor. İki taraf **`python/uygulama.py`** üzerinde tek bir web uygulamasında birleştirildi.

Kurulum tamamlandığında veritabanında (`bilProje`) **22 tablo** (20 ana tablo + 2 yardımcı tablo: `katalog_kilit`, `senkron_bag`), **5 görünüm** (`vw_kullanici_proje_ozeti`, `vw_moderator_oneri_kuyrugu`, `v_katalog`, `v_tarama_bulgusu`, `WITH RECURSIVE` kullanan `v_soy_zinciri`), **12 tetikleyici**, **5 saklı yordam** ve **4 rol** (`rol_kullanici`, `rol_moderator`, `rol_admin`, `katalog_servisi`) yer alır.

### Depo Yapısı ve Katmanlar

| Klasör | İçerik |
| --- | --- |
| `app/` | Kullanıcı tarafı 3 katmanlı Flask uygulaması (`routes/templates/static` → `services` → `dal`): Giriş/Üye Ol, Paketler & Abonelik, Projelerim, Moderasyon |
| `sql/` | ÖAS veritabanı nesneleri (`öas_02_triggers.sql` .. `öas_07_indeksler.sql`): 5 tetikleyici, 2 görünüm, 5 transaction/rollback güvenli saklı yordam, 3 kullanıcı rolü, Q1–Q2 ve 5 indeks |
| `scripts/` | Veritabanı kurulumu (`setup_db.py`), örnek veri + `kullanici_log` 300.000 satır yüklemesi (`seed_and_bulk_load.py`), Q1–Q2 `EXPLAIN ANALYZE` ölçümü (`benchmark_explain.py`), uçtan uca ve rollback testi (`test_e2e.py`) |
| `docs/` | ÖAS rapor ve normalizasyon dokümanları (`öas_son_rapor_kullanici_proje.md`, `öas_eer_diyagrami_ve_normalizasyon.md`), Graphviz diyagramlar (`docs/diyagram/oas_eer.{dot,svg,pdf}`, `oas_iliskisel.{dot,svg,pdf}`), ekran görüntüleri (`docs/ekranlar/`), Q1–Q2 indeks raporu (`öas_indeks_performans_raporu.md`) |
| `python/katalog/` | Katalog, soy ağacı, Hugging Face senkronu, lisans taraması (`tarama.py`, `katalog.py`, `senkron.py`, `db.py`), web sayfaları (`web.py`, `sablonlar/`) ve sunum paneli (`sunum.py`, `statik/`) |
| `python/mysql/` | Katalog eklemeleri (`01_katalog.sql`), A → B → C demo verisi (`02_demo.sql`), `ix_bulgu_sorun_kaynak` indeksi (`03_indeks.sql`), `katalog_servisi` rolü (`04_demo_rol.sql`) ve `v_soy_zinciri` görünümü (`05_soy_zinciri.sql`) |
| `python/sql/` | Q3, filtreli Q3 (`3-kisit.sql`), Q4, ortak Q5 ve `WITH RECURSIVE` kullanan Q6 |
| `python/tools/` | Katalog kurulumu (`kurulum.py`), `bilOlcum` için 250.000'er satırlık tarama/bulgu yüklemesi ve ölçüm (`olcum.py`), MySQL kabul testleri (`mysql_dogrula.py`) |
| `python/docs/` | Katalog EER ve ilişkisel şema (`katalog-eer.{dot,svg,pdf}`, `iliskisel.{dot,svg,pdf}`), gereksinim belgesi ve `olcum-python` ölçüm çıktıları |

### Kurulum ve Çalıştırma

```powershell
pip install -r requirements.txt
copy .env.example .env
python scripts\setup_db.py --reset
python scripts\seed_and_bulk_load.py --method batch
python python\tools\kurulum.py --dosyalar 01_katalog 02_demo 03_indeks 04_demo_rol 05_soy_zinciri
python python\uygulama.py
```

- `.env` dosyasında `DB_DRIVER` (bilgisayarda kurulu MySQL Connector/ODBC sürücü adı), `DB_USER` ve `DB_PASSWORD` düzenlenmelidir.
- MySQL sunucuda `local_infile=1` açıksa 300.000 satırlık `kullanici_log` yüklemesi `python scripts\seed_and_bulk_load.py --method csv` ile (`LOAD DATA LOCAL INFILE`, ~3,42 sn) yapılabilir; kapalıysa `--method batch` (`pyodbc fast_executemany`) kullanılır.
- Katalog betikleri (`02_demo`) ücretsiz paketin hazır olmasını beklediği için `seed_and_bulk_load.py` sonrasında çalıştırılmalıdır.
- Uygulama **http://127.0.0.1:5000** adresinde açılır (`python run.py` yalnızca kullanıcı/proje tarafını, `python python\uygulama.py` ise birleşik uygulamayı açar).

### Menüler ve Demo Akışı

**Demo hesapları:** `demo@example.invalid` (A → B → C örneği), `ogrenci@bil372.edu.tr` (Ücretsiz · limit 3), `gelistirici@bil372.edu.tr` (Standart · limit 15), `moderator@bil372.edu.tr` (Moderatör · Sınırsız).

1. `demo@example.invalid` hesabıyla giriş yapıp **"Model seçimi"** ticari projesinde `demo/model-a` için **"Bu projeyi tara"** düğmesine basılır: `demo/model-a → demo/model-b → demo/dataset-c` zinciri nedeniyle sonuç **`riskli`** çıkar ve `demo/alternatif` önerilir.
2. Projenin kullanım amacı `akademik` yapıldığında `trg_proje_amac_degisimi` yeni tarama isteği açar; yeniden taramada sonuç **`uygun`** olur.
3. Ücretsiz pakette 4. proje denemesi `trg_proje_limit_kontrol` (`SQLSTATE 45000`) tarafından engellenir; `Standart` pakete geçilip (`sp_paket_satin_al`, `trg_tek_aktif_abonelik`) 4. proje açıldıktan sonra Ücretsiz'e dönüldüğünde mevcut projeler silinmez ama yenisi açılamaz.
4. Kullanıcı lisans düzeltme önerisi gönderir; moderatör `vw_moderator_oneri_kuyrugu` kuyruğundan `sp_oneri_degerlendir` ile tek transaction içinde onaylar (lisans güncellenir, `degisiklik_gecmisi` yazılır, etkilenen projelere tarama isteği açılır).
5. **Katalog** ekranından Hugging Face'ten canlı model eklenebilir (ör. `distilbert/distilbert-base-uncased`) ve **Sistem** sayfasından tablo sayıları, tetikleyiciler, Q1–Q6 `EXPLAIN ANALYZE` planları ve testler çalıştırılabilir. Sağ alttaki **"Nasıl çalıştı?"** paneli her istekte çalışan Python fonksiyonlarını ve MySQL sorgularını gösterir.

### Analitik Sorgular ve İndeks Performans Özeti

| Sorgu | Ortam | İndekssiz | İndeksli | Sonuç |
| --- | --- | ---: | ---: | --- |
| **Q1** (Proje kullanımı & 300.000 `kullanici_log`) | Windows, MySQL 8.4.9 | `1.537 ms` | **`411 ms`** | **~3,7x hızlanma** (kapsayan indeks) |
| **Q2** (Bekleyen tarama istekleri & paketler) | Windows, MySQL 8.4.9 | `173 ms` | `188 ms` | Aralık taraması; ana maliyet alt sorguda |
| **Q3 — Tüm bulgular** (250.000 tarama/bulgu) | Ubuntu, MySQL 8.0.46 | `2.502 ms` | `2.660 ms` | Tüm bulgular okunduğu için plan aynı |
| **Q3 — Ticari kısıt filtresi (`dataset_celiskisi`)** | Ubuntu, MySQL 8.0.46 | `1.133 ms` | **`83,6 ms`** | **~13,6x hızlanma** (`ix_bulgu_sorun_kaynak`) |
| **Q4** (Yayıncı yüksek risk oranları) | Ubuntu, MySQL 8.0.46 | `1.457 ms` | `1.222 ms` | Plan değişmedi |
| **Q5** (Ortak — Ticari projelerin son taramaları) | Ubuntu, MySQL 8.0.46 | `968 ms` | `790 ms` | Plan değişmedi |

*(Q6: `WITH RECURSIVE` ile ticari projelerin soy zinciri kaynak analizi — `python/sql/6.sql`, Sistem sayfasında planıyla çalıştırılabilir.)*

### Testler

| Test Komutu | Kapsam | Sonuç |
| --- | --- | --- |
| `python scripts\test_e2e.py` | Paket ve abonelik kuralları, proje limiti, amaç değişimi tetikleyicisi, moderasyon `ROLLBACK` testi | **8 / 8** |
| `cd python && python -m unittest -v test_katalog test_sorgular` | Tarama kuralları, `v_soy_zinciri`, küçük veride Q3–Q6 doğrulaması (`bilTest`) | **15 / 15** |
| `cd python && python -m unittest -v test_birlesik` | Birleşik uygulamada tarama akışı, erişim engeli, sunum paneli, Sistem sayfası | **7 / 7** |
| `python python\tools\mysql_dogrula.py` | Rol yetkileri (`GRANT`/`REVOKE`), transaction `ROLLBACK`, kısıt doğrulamaları | **45 / 45** |
