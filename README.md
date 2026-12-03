# Veritabanı Projesi

Yapay zekâ modellerinin soy ağacını tarayıp bir projede kullanılan model ve dataset'lerin lisans açısından sorun çıkarıp çıkarmayacağını gösteren bir web uygulaması. Veritabanı Yönetim Sistemleri dersi dönem projesi.

## Ekip

| Ad Soyad | Öğrenci No |
| --- | --- |
| | |
| | |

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

## Güncel durum (Aralık 2026)

Uygulama Python ve Flask ile yazıldı, MySQL 8'e ODBC ile (pyodbc ve MySQL Connector/ODBC) bağlanıyor. Kullanıcı, paket, proje ve moderasyon kısmı `app/`, `sql/`, `scripts/` ve `docs/` klasörlerinde, katalog ve lisans taraması kısmı `python/` klasöründe.

| Klasör | İçerik |
| --- | --- |
| `app/` | 3 katmanlı Flask + saf `pyodbc` uygulaması (ORM yok): giriş/üye ol, paketler, projelerim, moderasyon |
| `sql/` | ÖAS veritabanı nesneleri (`öas_02_triggers.sql` .. `öas_07_indeksler.sql`): tetikleyiciler, görünümler, saklı yordamlar, roller (`rol_kullanici`, `rol_moderator`, `rol_admin`), Q1, Q2 ve indeksleri |
| `scripts/` | Veritabanı kurulumu (`setup_db.py`), örnek veri ve 300.000 satırlık `kullanici_log` yüklemesi (`seed_and_bulk_load.py`), Q1 ve Q2 `EXPLAIN ANALYZE` ölçümü (`benchmark_explain.py`), uçtan uca ve rollback testi (`test_e2e.py`) |
| `docs/` | ÖAS final raporu (`öas_son_rapor_kullanici_proje.md`), EER & 1NF–BCNF normalizasyon (`öas_eer_diyagrami_ve_normalizasyon.md`), Graphviz diyagramlar (`docs/diyagram/oas_eer.{dot,svg,pdf}`, `oas_iliskisel.{dot,svg,pdf}`), 5 canlı ekran görüntüsü (`docs/ekranlar/`), Q1–Q2 indeks raporu (`öas_indeks_performans_raporu.md`) ve teslim kontrolü (`öas_teslim_kontrolu.md`) |
| `python/katalog/` | Katalog, soy ağacı, Hugging Face senkronu, lisans taraması, uygulamadaki Katalog ve Tarama sayfaları |
| `python/mysql/` | Katalog eklemeleri (görünümler, tetikleyiciler), demo verisi, indeks, katalog servis rolü ve `WITH RECURSIVE` ile soy zinciri görünümü |
| `python/sql/` | Q3, Q4, Q5, Q6 ve indeks deneyi için filtreli Q3 |
| `python/tools/` | Katalog betiklerinin kurulumu, 250.000'er satırlık tarama ve bulgu yüklemesi, ölçüm, MySQL'de kabul denemeleri |
| `python/docs/` | Katalog ve tarama bölümünün diyagramları (`katalog-eer.{dot,svg,pdf}`, `iliskisel.{dot,svg,pdf}`), gereksinim belgesi ve ölçüm sonuçları |

### Çalıştırma

```
pip install -r requirements.txt
copy .env.example .env
python scripts/setup_db.py --reset
python scripts/seed_and_bulk_load.py
python python/tools/kurulum.py --dosyalar 01_katalog 02_demo 03_indeks 04_demo_rol 05_soy_zinciri
python python/uygulama.py
```

`.env` içinde `DB_DRIVER`, `DB_USER` ve `DB_PASSWORD` kendi MySQL kurulumuna göre düzenlenmeli. Sunucuda `LOAD DATA LOCAL INFILE` kapalıysa yükleme `python scripts/seed_and_bulk_load.py --method batch` ile yapılabilir. Katalog betikleri örnek veriden sonra çalıştırılmalı, çünkü demo kullanıcısına ücretsiz paket tetikleyiciyle atanıyor.

Uygulama http://127.0.0.1:5000 adresinde açılıyor. Menüdeki Katalog, Tarama ve Sistem sayfaları ile proje sayfasındaki "Bu projeyi tara" kutusu `python/` tarafından, diğer sayfalar `app/` tarafından geliyor. `python run.py` yalnız kullanıcı ve proje ekranlarını açıyor.

**Demo hesapları (şifresiz e-posta girişi):** `ogrenci@bil372.edu.tr` (Ücretsiz · limit 3), `gelistirici@bil372.edu.tr` (Standart · limit 15), `moderator@bil372.edu.tr` (Moderatör · Sınırsız), `demo@example.invalid` (A → B → C demo örneği).

Demo akışı:
1. `ogrenci@bil372.edu.tr` ile giriş yapıp 4. proje denemesinde `trg_proje_limit_kontrol` (SQLSTATE 45000) engelini, Paketler sayfasında Standart pakete geçişi (`sp_paket_satin_al` + `trg_tek_aktif_abonelik`) ve Moderasyon kuyruğunda öneri onayını (`vw_moderator_oneri_kuyrugu`, `sp_oneri_degerlendir`) göster.
2. Projelerim'de ticari amaçlı bir proje aç, `demo/model-a` reposunu ekle, proje sayfasında "Bu projeyi tara"'ya bas. Model A'nın temel modeli B, ticari kullanımı kısıtlı C verisiyle eğitildiği için sonuç riskli çıkıyor ve `demo/alternatif` öneriliyor. Projenin amacı akademik yapılıp tekrar taranınca sonuç uygun oluyor (ve amaç değişimi `trg_proje_amac_degisimi` ile otomatik `tarama_istegi` açıyor).
3. Katalog sayfasından Hugging Face'teki bir model adı yazılıp (örneğin `distilbert/distilbert-base-uncased`, internet gerekir) kataloğa eklenebiliyor; bu model projeye eklenip taranınca eğitim verilerinin lisansı katalogda bilinmediği için sonuç dikkat çıkıyor.

### Sunumda

Sağ alttaki "Nasıl çalıştı?" düğmesi son isteklerde hangi Python fonksiyonlarının çalıştığını (tıklanınca kodu açılıyor, çalışan satırlar yeşil), hangi SQL'lerin veritabanına gittiğini ve hangi saklı yordam, görünüm ve tetikleyicilerin devreye girdiğini gösteriyor. Veritabanı bir işlemi reddederse (örneğin proje limiti) hata mesajı da orada görünüyor. Menüdeki Sistem sayfası tablo sayılarını ve tetikleyicileri listeliyor, Q1-Q5'i istenirse EXPLAIN ANALYZE ile çalıştırıyor ve iki tarafın testlerini tek düğmeyle çalıştırıyor.

### Diyagramlar, Ölçümler ve Raporlar

- **Kullanıcı, Abonelik, Proje ve Moderasyon (ÖAS):**
  - Final Raporu (ekran görüntüleri dahil): `docs/öas_son_rapor_kullanici_proje.md`
  - EER & İlişkisel Şema (Graphviz PDF/SVG/DOT): `docs/diyagram/oas_eer.pdf`, `docs/diyagram/oas_iliskisel.pdf`, `docs/öas_eer_diyagrami_ve_normalizasyon.md`
  - Q1–Q2 İndeks Performans Raporu (`kullanici_log` 300.000 satır, Q1: `1537,33 ms → 410,80 ms` · 3,74x): `docs/öas_indeks_performans_raporu.md` (`python scripts/benchmark_explain.py`)
  - Web Ekran Görüntüleri: `docs/ekranlar/oas_01_giris.png` .. `oas_05_moderasyon.jpg`
- **Katalog ve Lisans Taraması:**
  - EER & İlişkisel Şema (Graphviz PDF/SVG/DOT): `python/docs/diyagram/katalog-eer.pdf`, `python/docs/diyagram/iliskisel.pdf`
  - Q3–Q5 Ölçüm Karşılaştırması (`tarama` ve `bulgu` 250.000'er satır, filtreli Q3: ~13x hızlanma): `python/docs/olcum-karsilastirma.md`

### Testler

- `python scripts/test_e2e.py`: üyelik, otomatik ücretsiz paket, paket yükseltme/düşürme, ek hizmet limit koruması, proje limiti (`SQLSTATE 45000`), repo ekleme PK engeli, amaç değişimi tetikleyicisi ve moderasyon `ROLLBACK` testi (8/8).
- `cd python`, sonra `python -m unittest test_katalog test_sorgular test_birlesik`: tarama kuralları, soy zinciri görünümü, küçük veride Q3-Q6 sonuçları ve ortak uygulamada proje açıp tarama akışı, sunum paneli, Sistem sayfası ve Hugging Face ekleme (hepsi `.env` ile MySQL'e bağlanıyor, `test_katalog` ve `test_sorgular` kendi `bilTest` veritabanını kuruyor).
