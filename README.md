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

Uygulama web uygulaması olarak geliştirilecek, veritabanı olarak MySQL 8 kullanıyoruz.

## Domain

Kendi startup fikrimiz. Dersin miniworld ölçütlerine göre:

| Ölçüt | Projede |
| --- | --- |
| Başarılı bir alan | Hugging Face, açık yapay zekâ modellerinin ve dataset'lerin paylaşıldığı en büyük platform. Sistem bu ekosistemin kataloğu üzerine kurulu |
| Yüksek veri hacmi | Katalog, taramalar, bulgular ve kullanıcı hareketleri milyonlarca kayda ulaşıyor. Popüler bir temel modelin lisansı değişince binlerce proje yeniden taranabiliyor |
| Son kullanıcıya hizmet (B2C) | Kullanıcılar öğrenciler, bağımsız geliştiriciler ve akademisyenler. Herkes kendi e-postasıyla üye oluyor, kurumsal hesap yok |
| Gelir modeli | Elle tarama ücretsiz. Proje sayısı aboneliğe göre değişiyor (ücretsiz 3, standart 15, sınırsız). Lisans değişince projeleri kendiliğinden tarayan otomatik tarama ayrı satılan bir ek hizmet |

Hugging Face'te her model ve dataset bir repo olarak tutulduğu için ikisine ortak olarak repo diyoruz.

## Menüler ve fonksiyonlar

Sistemi normal kullanıcılar, moderatörler (kullanıcıların arasından seçilen, lisanslardan anlayan kişiler) ve admin kullanacak. Bunlara ek olarak Hugging Face'ten model, dataset ve lisans bilgilerini çeken bir senkron servisi arka planda çalışacak.

| Rol | Menü | Fonksiyonlar | Kullandığı tablolar |
| --- | --- | --- | --- |
| Ziyaretçi | Giriş / Üye ol | Üyelik, giriş, paketlere bakma | kullanici, paket |
| Kullanıcı | Keşfet | Model ve dataset arama, göreve, lisansa ve türe göre filtreleme | repo, lisans, gorev, yayinci |
| Kullanıcı | Model / dataset sayfası | Lisans bilgileri, soy ağacı, eğitildiği dataset'ler, değişiklik geçmişi | repo, model, dataset, lisans, soy_agaci, model_dataset, degisiklik_gecmisi |
| Kullanıcı | Projelerim | Proje açma, repo ekleme ve çıkarma, kullanım amacı seçme, bekleyen tarama istekleri | proje, proje_repo, tarama_istegi |
| Kullanıcı | Tarama ve rapor | Tarama başlatma, bulgular, atıf listesi, alternatif öneriler, eski taramalar | tarama, bulgu, tarama_istegi, soy_agaci, model_dataset, lisans |
| Kullanıcı | Düzeltme öner | Eksik ya da yanlış soy veya lisans bilgisini bildirme | oneri |
| Kullanıcı | Hesabım ve paketler | Profil, abonelik ve otomatik tarama satın alma, paket geçmişi, hesabı tüm verileriyle silme | kullanici, abonelik, paket |
| Moderatör | Öneri kuyruğu | Düzeltme önerilerini onaylama ya da reddetme | oneri, soy_agaci, model_dataset, degisiklik_gecmisi |
| Moderatör | Lisans kontrolü | Özellikleri belirsiz lisansları belirleme | lisans |
| Admin | Yönetim | Kullanıcı, moderatör, lisans ve görev yönetimi, Hugging Face senkronizasyonu | kullanici, moderator, lisans, gorev |
| Admin | Raporlar | Lisans dağılımı, en çok türetilen modeller, proje riskleri gibi raporlar | repo, lisans, soy_agaci, proje, tarama, bulgu |
| Admin | Performans | Sorguların indeksli ve indekssiz çalışma sürelerini karşılaştırma | Raporlardaki tablolar |

Tarama tamamlama, öneri onayı ve lisans değişikliği gibi birden fazla tabloyu birlikte değiştiren işlemler transaction içinde yapılacak.

## Veritabanı tasarımı

Tablolar `sql/tablolar.sql` dosyasında, dosya çalıştırılınca veritabanı ve 20 tablo oluşuyor.

| Grup | Tablolar |
| --- | --- |
| Kullanıcılar ve paketler | kullanici, moderator, paket, abonelik, kullanici_log |
| Katalog | yayinci, lisans, gorev, repo, model, dataset |
| Soy ağacı | soy_agaci, model_dataset |
| Öneriler ve geçmiş | oneri, degisiklik_gecmisi |
| Projeler ve taramalar | proje, proje_repo, tarama, bulgu, tarama_istegi |

### Anahtarlar

| Tablo | Birincil anahtar | Yabancı anahtarlar |
| --- | --- | --- |
| kullanici | kullanici_id | |
| moderator | kullanici_id | kullanici_id (kullanici) |
| paket | paket_id | |
| abonelik | kullanici_id, paket_id, baslangic | kullanici_id (kullanici), paket_id (paket) |
| kullanici_log | log_id | kullanici_id (kullanici), repo_id (repo) |
| yayinci | yayinci_id | |
| lisans | lisans_kodu | |
| gorev | gorev_id | |
| repo | repo_id | yayinci_id (yayinci), lisans_kodu (lisans), gorev_id (gorev) |
| model | repo_id | repo_id (repo) |
| dataset | repo_id | repo_id (repo) |
| soy_agaci | model_id, ata_model_id | model_id (model), ata_model_id (model) |
| model_dataset | model_id, dataset_id | model_id (model), dataset_id (dataset) |
| oneri | oneri_id | kullanici_id (kullanici), repo_id (repo), moderator_id (moderator) |
| degisiklik_gecmisi | degisiklik_id | repo_id (repo), oneri_id (oneri) |
| proje | proje_id | kullanici_id (kullanici) |
| proje_repo | proje_id, repo_id | proje_id (proje), repo_id (repo) |
| tarama | tarama_id | proje_id (proje) |
| bulgu | tarama_id, bulgu_no | tarama_id (tarama), repo_id, sebep_repo_id, alternatif_repo_id (repo) |
| tarama_istegi | istek_id | proje_id (proje), repo_id (repo), degisiklik_id (degisiklik_gecmisi), tarama_id (tarama) |

### Bağlantılar

| Tablolar | İlişki | Açıklama |
| --- | --- | --- |
| repo - model, repo - dataset | 1:1, alt sınıf | model ve dataset'in anahtarı repo_id, aynı zamanda repo'ya yabancı anahtar. Her repo ya model ya dataset |
| kullanici - moderator | 1:1, alt sınıf | Her kullanıcı moderatör değil |
| lisans - repo | 1:N | Her reponun bir lisansı var, bir lisans birçok repoda kullanılıyor |
| yayinci - repo | 1:N | Yayıncısı bilinmeyen repo olabilir |
| gorev - repo | 1:N | Modelin ne işe yaradığı (text-generation gibi) |
| model - model (soy_agaci) | M:N, kendine bağlı | Bir modelin birden fazla atası (merge), bir modelin birçok türevi olabiliyor |
| model - dataset (model_dataset) | M:N | Hangi model hangi dataset'lerle eğitildi |
| kullanici - paket (abonelik) | M:N | Başlangıç ve bitiş tarihiyle, aynı paket tekrar alınabiliyor |
| kullanici - proje | 1:N | Proje sadece sahibine ait |
| proje - repo (proje_repo) | M:N | Projede kullanılan model ve dataset'ler |
| proje - tarama | 1:N | Her tarama bir projeye ait |
| tarama - bulgu | 1:N, tanımlayıcı | bulgu zayıf varlık, taramasız anlamı yok |
| repo - bulgu | 1:N, üç ayrı sütun | Sorunlu repo, soruna yol açan repo ve önerilen alternatif |
| proje - tarama_istegi | 1:N | Projenin yeniden taranması gerektiğinde açılan istekler |
| repo - tarama_istegi | 1:N | Lisansı, versiyonu ya da soyu değişen repo |
| degisiklik_gecmisi - tarama_istegi | 1:N | İsteğe yol açan değişiklik |
| tarama - tarama_istegi | 1:N | Bir tarama, projenin bekleyen bütün isteklerini kapatabiliyor |
| kullanici - oneri, moderator - oneri | 1:N | Öneriyi yapan ve karar veren |
| repo - oneri | 1:N | Önerinin hangi repo hakkında olduğu |
| repo - degisiklik_gecmisi | 1:N | Bir reponun bütün değişiklikleri |
| oneri - degisiklik_gecmisi | 1:N | Değişiklik bir öneriden geldiyse |
| kullanici - kullanici_log, repo - kullanici_log | 1:N | Kullanıcı hareketleri |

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


MySQL 8 gerekiyor. `sql/tablolar.sql` dosyasını MySQL Workbench'te açıp çalıştırmak yeterli.
