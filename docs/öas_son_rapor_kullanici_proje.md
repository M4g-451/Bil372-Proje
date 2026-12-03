# Yapay zekâ modelleri için lisans kontrol sistemi

BİL372 · Veritabanı Yönetim Sistemleri · ÖAS — Kullanıcı, abonelik, proje ve moderasyon

## 1. Problem ve kapsam

Katalog ve tarama bölümünde ele alınan örnekte, ticari bir projeye eklenen Model A’nın lisansında ticari kullanım serbest görünse de soy ağacındaki Dataset C nedeniyle ticari kullanım kısıtı ortaya çıkmaktadır. Bu uyarının doğru kullanıcıya, doğru proje amacı altında ve sürdürülebilir bir gelir modeli içinde sunulabilmesi için sistemin başlangıç akışı gereklidir: Kullanıcının üye olması, abonelik paketinin proje limitini belirlemesi, kullanıcının projeler açıp model/veri kümesi eklemesi, kullanım amacını güncelleyebilmesi ve katalogdaki olası lisans hataları için düzeltme önerisi gönderebilmesi.

Bu bölüm, B2C kullanıcıların (öğrenciler, bağımsız geliştiriciler ve akademisyenler) hesap, abonelik, proje yönetimi, kullanıcı hareket günlüğü (`kullanici_log`) ve topluluk moderasyonu (`oneri`, `degisiklik_gecmisi`) süreçlerini kapsar. Tüm iş kuralları yalnızca uygulama katmanında değil, doğrudan MySQL 8 üzerinde tanımlanan tetikleyiciler (trigger), saklı yordamlar (stored procedure), görünümler (view) ve roller (`rol_kullanici`, `rol_moderator`, `rol_admin`) ile güvence altına alınmıştır.

## 2. Gereksinimler

| Kullanıcı ne yapmak istiyor? | Uygulamada karşılığı |
| --- | --- |
| Sisteme üye olup hemen proje açmaya başlamak | Üye olunduğunda `trg_yeni_kullanici_ucretsiz_paket` tetikleyicisi kullanıcıya otomatik olarak Ücretsiz abonelik paketini (limit: 3 proje) tanımlar. |
| İhtiyacına göre abonelik paketini yükseltmek veya ek hizmet almak | Paketler ekranından `Ücretsiz` (3), `Standart` (15), `Sınırsız` (limit `NULL`) abonelikleri veya `Otomatik Tarama` (`ek_hizmet`) seçilir. `sp_paket_satin_al` mevcut aktif aboneliği kapatıp yenisini tek transaction içinde başlatır; `trg_tek_aktif_abonelik` aynı türde ikinci aktif aboneliği engeller. |
| Proje oluşturmak ve kullanım amacını belirlemek | Projelerim ekranından `akademik`, `kisisel` veya `ticari` amaçlı proje açılır. Aktif abonelik paketi limiti doluysa `trg_proje_limit_kontrol` (`SIGNAL SQLSTATE '45000'`) işlemi veritabanı düzeyinde durdurur. |
| Paketini düşürdüğünde mevcut verilerini kaybetmemek | Paket düşürmede kullanıcının mevcut projeleri silinmez; ancak toplam proje sayısı yeni limitin altına inene kadar yeni proje açılması engellenir. |
| Projeye model/dataset ekleyip çıkarmak ve amaç değiştirmek | `sp_projeye_repo_ekle` projeye repo ekler (`proje_repo` bileşik PK aynı reponun ikinci kez eklenmesini engeller), `kullanici_log` yazar ve `tarama_istegi` açar. Projenin `kullanim_amaci` değiştiğinde `trg_proje_amac_degisimi` projedeki her repo için otomatik `tarama_istegi` üretir. |
| Hatalı lisans veya soy ağacı bilgisini bildirmek ve onaylamak | Kullanıcılar `oneri` tablosuna düzeltme talebi açar. Moderatörler `vw_moderator_oneri_kuyrugu` görünümünden bekleyen talepleri görüp `sp_oneri_degerlendir` ile onaylar veya reddeder; lisans değişikliği onaylanırsa `degisiklik_gecmisi` kaydı açılır ve etkilenen tüm projelere `tarama_istegi` üretilir. |

**Tek akışta üç kural.** Yeni üye olan öğrenci ücretsiz pakette 3 proje açabilir; 4. proje denemesi veritabanı tetikleyicisiyle engellenir. Kullanıcı Standart pakete geçip 4. projeyi açtıktan sonra Ücretsiz pakete geri döndüğünde 4 projesi korunur ama 5. proje açamaz. Projesinin kullanım amacını `akademik` yerine `ticari` yaptığında ise yeniden tarama isteği kendiliğinden açılır ve tarama modülüne hazır hale gelir.

# Kavramsal ve mantıksal tasarım

## 3. EER modelinden tablolara

Kullanıcı, abonelik, proje ve moderasyon tasarımı ortak `tablolar.sql` şemasıyla birebir uyumludur (yüksek çözünürlüklü PDF çizimleri `docs/diyagram/oas_eer.pdf` ve `docs/diyagram/oas_iliskisel.pdf` dosyalarındadır):

- **Alt sınıf / Özelleşme (Partial Specialization):** Her moderatör aynı zamanda bir kullanıcıdır (`moderator.kullanici_id` hem PK hem FK’dir ve `kullanici` tablosuna `ON DELETE CASCADE` ile bağlıdır). Her kullanıcı moderatör olmadığı için `uzmanlik` ve `atanma_tarihi` alanları `kullanici` tablosunda boş (`NULL`) bırakılmak yerine alt sınıf tablosuna ayrılmıştır.
- **Çoktan çoğa ilişkisel varlıklar:** Bir kullanıcı aynı paketi farklı tarihlerde yeniden alabileceği için `abonelik` tablosunun birincil anahtarı `(kullanici_id, paket_id, baslangic)` üçlüsüdür. Bir projede kullanılan model ve veri kümeleri `proje_repo(proje_id, repo_id)` ile tutulur; aynı reponun aynı projeye iki kez eklenmesi doğrudan birincil anahtarla engellenir.
- **İşlem ve izleme tabloları:** Kullanıcı etkileşimleri `kullanici_log`, düzeltme önerileri `oneri`, onaylanan değişiklikler `degisiklik_gecmisi`, yeniden tarama gereksinimi ise `tarama_istegi` tablosunda tutulur. Projede ayrıca türetilmiş bir `"yeniden_taranmali"` sütunu bulunmaz; `durum = 'bekliyor'` olan bir tarama isteğinin varlığı projenin yeniden taranması gerektiğini ifade eder.

![ÖAS EER Diyagramı — Kullanıcı, Abonelik, Proje ve Moderasyon](diyagram/oas_eer.svg)

![ÖAS İlişkisel Şema Diyagramı](diyagram/oas_iliskisel.svg)

## 4. Anahtar ve fonksiyonel bağımlılıklar

| İlişki | Belirleyici ve belirlediği değerler |
| --- | --- |
| `kullanici` | `kullanici_id` ve `email` ayrı aday anahtarlardır. Her biri `ad_soyad`, `meslek` ve `kayit_tarihi` sütunlarını belirler. |
| `moderator` | `kullanici_id` (PK, FK) → `uzmanlik`, `atanma_tarihi`. |
| `paket` | `paket_id` ve `ad` ayrı aday anahtarlardır. Her biri `tur`, `proje_limiti`, `otomatik_tarama` ve `aylik_fiyat` alanlarını belirler. |
| `abonelik` | `(kullanici_id, paket_id, baslangic)` → `bitis`. |
| `kullanici_log` | `log_id` → `kullanici_id`, `repo_id`, `islem`, `tarih`. |
| `proje` | `proje_id` → `kullanici_id`, `ad`, `kullanim_amaci`, `risk_durumu`, `olusturma_tarihi`. |
| `proje_repo` | `(proje_id, repo_id)` → `eklenme_tarihi`. |
| `oneri` | `oneri_id` → `kullanici_id`, `repo_id`, `moderator_id`, `tur`, `aciklama`, `durum`, `tarih`. |
| `degisiklik_gecmisi` | `degisiklik_id` → `repo_id`, `oneri_id`, `alan`, `eski_deger`, `yeni_deger`, `kaynak`, `tarih`. |
| `tarama_istegi` | `istek_id` → `proje_id`, `repo_id`, `degisiklik_id`, `sebep`, `aciklama`, `olusturan`, `tarih`, `durum`, `tarama_id`. |

# Normalizasyon ve MySQL uyarlaması

**1NF.** Tüm tablolarda her hücre tek ve atomik bir değer taşır. Bir projede yer alan birden fazla repo virgülle ayrılmış metin yerine `proje_repo` satırlarında, kullanıcının abonelik tarihçesi `abonelik` satırlarında saklanır.

**2NF.** Bileşik birincil anahtara sahip iki tabloda (`abonelik` ve `proje_repo`) anahtar dışı sütunların tamamı bileşik anahtarın tüm parçalarına tam bağımlıdır: `abonelik.bitis` yalnızca `(kullanici_id, paket_id, baslangic)` birlikte bilindiğinde, `proje_repo.eklenme_tarihi` ise `(proje_id, repo_id)` birlikte bilindiğinde belirlenir.

**3NF ve BCNF.** Geçişli bağımlılık (transitive dependency) bulunmamaktadır. Kullanıcının proje limiti `kullanici` veya `abonelik` tablosunda kopyalanmamış, yalnızca `paket` tablosunda tutulmuştur (aksi halde `kullanici_id → paket_id → proje_limiti` geçişli bağımlılığı oluşurdu). Benzer biçimde moderatöre özgü alanlar `moderator` alt sınıfına ayrılmıştır. Tüm önemsiz olmayan fonksiyonel bağımlılıkların sol tarafı süper anahtar olduğundan tüm kullanıcı, abonelik, proje ve moderasyon tabloları **BCNF** (ve dolayısıyla 3NF) koşulunu sağlar.

**Önlenen anomaliler.** Yeni bir paket henüz abonesi yokken bağımsız tanımlanabilir (ekleme anomalisi yok); paket limiti veya fiyatı değiştiğinde yalnızca `paket` tablosundaki tek satır güncellenir (güncelleme anomalisi yok); bir kullanıcı silinse bile `oneri` kayıtlarında `SET NULL` ile katalog değişiklik kanıtı korunur (silme anomalisi yok).

## 5. Fiziksel uygulama ve bütünlük

| Karar | İş mantığı |
| --- | --- |
| `CASCADE` | Bir kullanıcı silindiğinde moderatör kaydı, abonelikleri, projeleri ve logları; bir proje silindiğinde `proje_repo` ve `tarama_istegi` kayıtları otomatik temizlenir. |
| `RESTRICT` | Aboneliklerde kullanılan bir paket veya projelerde kullanılan bir repo doğrudan silinemez; tarihsel veri tutarlılığı korunur. |
| `SET NULL` | Öneriyi gönderen kullanıcı veya kararı veren moderatör silinse bile öneri ve değişiklik geçmişi kaydı korunur, yalnızca ilgili kimlik sütunu boşalır. |
| `CHECK` kısıtları | `paket.aylik_fiyat >= 0`, `paket.proje_limiti IS NULL OR proje_limiti > 0` ve `abonelik.bitis IS NULL OR bitis > baslangic` kısıtları veritabanı düzeyinde zorlanır. |
| Tetikleyiciler (`sql/öas_02_triggers.sql`) | `trg_yeni_kullanici_ucretsiz_paket`, `trg_tek_aktif_abonelik` (+ UPDATE koruması), `trg_proje_limit_kontrol` (`SQLSTATE '45000'`), `trg_proje_amac_degisimi`. |
| Görünümler (`sql/öas_03_views.sql`) | `vw_kullanici_proje_ozeti` (aktif paket, limit, mevcut proje, ek hizmetle gelen otomatik tarama) ve `vw_moderator_oneri_kuyrugu` (`durum = 'bekliyor'` öneriler). |
| Saklı yordamlar (`sql/öas_04_stored_procedures.sql`) | `sp_kullanici_kayit`, `sp_paket_satin_al`, `sp_proje_olustur`, `sp_projeye_repo_ekle`, `sp_oneri_degerlendir` — her biri `START TRANSACTION` / `COMMIT` ve `EXIT HANDLER FOR SQLEXCEPTION` ile `ROLLBACK` içerir. |
| Roller ve yetkiler (`sql/öas_05_roles_grants.sql`) | En az yetki ilkesiyle `rol_kullanici`, `rol_moderator` ve `rol_admin` rolleri ile bunlara atanmış `app_kullanici`, `app_moderator`, `app_admin` veritabanı hesapları tanımlanmıştır. |

# Uygulama ve veri yükleme

Uygulama Python (Flask) ile **3 katmanlı mimari** olarak geliştirilmiştir ve **ORM kullanılmamıştır**:
- **Sunum Katmanı (`app/routes/`, `app/templates/`, `app/static/`):** Giriş/Üye Ol, Paketler & Abonelik, Projelerim / Proje Detayı ve Moderasyon ekranları.
- **Uygulama / İş Mantığı Katmanı (`app/services/`):** Form doğrulamaları, oturum ve rol kontrolleri, paket düşürme uyarıları.
- **Veri Erişim Katmanı (`app/dal/`):** `pyodbc` ve `MySQL ODBC 8.4 Unicode Driver` üzerinden doğrudan parametreli SQL (`cursor.execute`) ve `CALL sp_...` çağrıları. MySQL’den gelen `SQLSTATE 45000` (trigger) ve `1062` (duplicate PK) hataları yakalanarak kullanıcıya anlaşılır Türkçe uyarı olarak gösterilir.

**Transaction ve ROLLBACK testi.** `sp_oneri_degerlendir` yordamı tek transaction içinde `oneri` durumunu günceller, `repo.lisans_kodu` alanını değiştirir, `degisiklik_gecmisi` ekler ve etkilenen tüm projelere `tarama_istegi` açar. `scripts/test_e2e.py` içindeki 7. kabul testinde, onay sırasında `lisans` tablosunda bulunmayan geçersiz bir lisans kodu (`GECERSIZ-LISANS-999`) gönderildiğinde yabancı anahtar hatası tetiklenir; `EXIT HANDLER` tüm işlemi geri alır ve `oneri.durum` yeniden sorgulandığında `'bekliyor'` olarak kaldığı doğrulanır. Tüm 8 uçtan uca test (otomatik ücretsiz paket, limit aşımı, ek hizmetin limiti bozmaması, aynı gün paket değişimi, ikinci aktif abonelik engeli, aynı repo tekrarı engeli, amaç değişimi tetikleyicisi ve rollback) canlı MySQL 8.4 üzerinde geçmiştir.

**Ölçüm ortamı ve 300.000 satır toplu veri yükleme.** Ölçümler Windows üzerinde **MySQL Server 8.4.9 (InnoDB)**, **MySQL Connector/ODBC 8.4.0 (64-bit)**, **Python 3.12.10** ve **pyodbc 5.5.0** ile yapılmıştır. `scripts/seed_and_bulk_load.py` betiği 4 paket, 12 yayıncı, 12 lisans, 8 görev, 24 model, 12 veri kümesi, 500 kullanıcı, 1.136 proje ve 5.000 tarama isteği oluşturduktan sonra `kullanici_log` tablosunu **300.000 satıra** tamamlar. Tekli `INSERT` yerine `LOAD DATA LOCAL INFILE` (`--method csv`) kullanılarak **299.829 satır 3,42 saniyede (87.566 satır/sn)** yüklenmiştir; alternatif olarak `pyodbc fast_executemany` (`--method batch`) seçeneği de desteklenmektedir.

# Sorgular ve indeks deneyi

**1. Proje kullanımı ve kullanıcı hareketleri analizi (`sql/öas_06_analitik_sorgular.sql` — Sorgu 1).** Beş tabloyu (`kullanici`, `proje`, `proje_repo`, `repo`, `kullanici_log`) birleştirir. Son 180 günde `tarama_baslatma`, `projeye_ekle` veya `repo_goruntule` işlemi yapmış kullanıcıların projelerinde kullandıkları benzersiz repo ve ilgili log sayılarını kullanım amacına göre gruplar; `HAVING` içindeki alt sorgu ile ortalama kullanıcı aktivitesinin belirli eşiğinin üzerinde kalanları süzer ve `RANK() OVER (...)` ile `SUM(...) OVER (...)` pencere fonksiyonlarıyla her kullanım amacı grubu içindeki aktivite sırasını ve toplam payını hesaplar.

**2. Bekleyen tarama istekleri ve abonelik paketleri analizi (`sql/öas_06_analitik_sorgular.sql` — Sorgu 2).** Beş tabloyu (`tarama_istegi`, `proje`, `kullanici`, `abonelik`, `paket`) birleştirir. Aktif aboneliğe sahip (`tur = 'abonelik'`) kullanıcıların son 120 gündeki bekleyen (`durum = 'bekliyor'`) tarama isteklerini paket ve kullanım amacı bazında gruplar; `HAVING` içindeki ilişkili alt sorgu ile kendi paketindeki kullanıcı ortalamasının üzerinde bekleyen isteği bulunan proje sahiplerini süzer ve `DENSE_RANK() OVER (...)`, `SUM(...) OVER (...)` ve `COUNT(*) OVER (...)` ile paket içi tarama öncelik sırasını belirler.

| Sorgu | Ek indeks yok | Ek indeks var | Hızlanma / Plan değişimi |
| --- | ---: | ---: | --- |
| **Sorgu 1** (Proje kullanımı & 300.000 `kullanici_log`) | `1537,33 ms` | **`410,80 ms`** | **3,74 kat hızlandı** (`Table scan` → `Covering index lookup`) |
| **Sorgu 2** (Bekleyen tarama istekleri & paketler — 5.000 istek) | `173,06 ms` | `188,48 ms` | `Table scan on ti` → `Covering index range scan` (ana maliyet ilişkili alt sorguda kaldı) |

**Nasıl ölçüldü?** `scripts/benchmark_explain.py` betiği önce `sql/öas_07_indeksler.sql` içindeki özel indeksleri kaldırıp `ANALYZE TABLE` sonrası iki sorguyu `EXPLAIN ANALYZE` ile çalıştırdı; ardından 5 birleşik indeksi (`idx_kullanici_log_islem_tarih_kul_repo`, `idx_kullanici_log_kul_repo_islem_tarih`, `idx_proje_kul_amac`, `idx_tarama_istegi_durum_tarih_proje`, `idx_abonelik_kul_bitis_paket`) oluşturup `ANALYZE TABLE` sonrasında aynı sorguları tekrar ölçtü. Ham yürütme planları `docs/öas_indeks_performans_raporu.md` dosyasındadır.

**Plan yorumu.** Sorgu 1’de ek indeks yokken MySQL, 300.000 satırlık `kullanici_log` tablosunda tam tablo taraması (`Table scan on kl`) ve alt sorguda `fk_kullanici_log_kullanici` üzerinden 300.000 satırlık tarama yapıyordu. `idx_kullanici_log_kul_repo_islem_tarih` eklendikten sonra hem ana birleşimde `Covering index lookup`, hem de alt sorguda `Covering index scan` seçildi ve süre **1.537 ms’den 410 ms’ye** düştü. Sorgu 2’de ise `tarama_istegi` 5.000 satır olup `durum = 'bekliyor'` koşulu satırların %60’ını seçtiği için tablo taraması `Covering index range scan` planına dönse de toplam süreyi belirleyen kısım ilişkili alt sorgu oldu; bu durum indekslerin yalnızca yüksek seçicilik ve büyük veri hacminde belirgin hızlanma sağladığını göstermektedir.

# Uygulamada örnek kullanım ve demo akışı

## 6. Web ekranları ve demo adımları

Uygulama `http://127.0.0.1:5000` adresinde çalışır ve iş bölümündeki dört ana ekranı sunar:

**Giriş ve Üye Ol (`/login`, `/register`).** Ortak `bilProje` şemasıyla uyumlu e-posta tabanlı rol oturumu açılır; demo hesaplarıyla (`ogrenci@bil372.edu.tr`, `gelistirici@bil372.edu.tr`, `moderator@bil372.edu.tr`) tek tıkla giriş yapılabilir veya yeni üye kaydı açılarak `trg_yeni_kullanici_ucretsiz_paket` ile `Ücretsiz` paketin otomatik atanması gösterilir.

![Giriş ekranı ve rol bazlı hızlı demo hesapları](ekranlar/oas_01_giris.png)

**Projelerim ve paket limiti tetikleyicisi (`/projelerim`).** `vw_kullanici_proje_ozeti` görünümünden kullanıcının aktif paketi ve kota çubuğu (`3 / 3 · Limit Dolu`) okunur. Ücretsiz paketteki öğrenci 4. projeyi açmaya çalıştığında `trg_proje_limit_kontrol` tetikleyicisi (`SQLSTATE 45000`, MySQL hata kodu `1644`) işlemi `pyodbc` (`SQLExecDirectW`) düzeyinde durdurur ve uyarı doğrudan ekranda gösterilir.

![Ücretsiz pakette 4. proje denemesinde trg_proje_limit_kontrol uyarısı ve bekleyen tarama istekleri](ekranlar/oas_02_proje_limit.png)

**Paketler ve abonelik yönetimi (`/paketler`).** Kullanıcı `Ücretsiz` (3 proje), `Standart` (15 proje), `Sınırsız` abonelikleri veya `Otomatik Tarama` (`ek_hizmet`) arasında geçiş yapar. `Standart` pakete geçildiğinde `sp_paket_satin_al` önceki `Ücretsiz` aboneliği kapatıp (`Sona Erdi`) yeni aboneliği tek transaction içinde başlatır (`Aktif`); böylece `trg_tek_aktif_abonelik` kuralı korunur ve proje kotası anında `3 / 15` olarak güncellenir.

![Standart pakete geçiş sonrası aktif abonelik kartları ve abonelik geçmişi tablosu](ekranlar/oas_03_paketler.png)

**Proje detayı, repo ekleme ve amaç değişimi tetikleyicisi (`/projelerim/<id>`).** Projeye eklenen Hugging Face model ve veri kümeleri lisans ve ticari izin durumlarıyla listelenir (`proje_repo` bileşik PK aynı reponun tekrar eklenmesini engeller). Projenin kullanım amacı `akademik → kisisel → ticari` şeklinde güncellendiğinde `trg_proje_amac_degisimi` tetikleyicisi projedeki her repo için otomatik olarak `olusturan: trigger` ve `durum: bekliyor` kaydı üretir; repo eklendiğinde ise `sp_projeye_repo_ekle` üzerinden `olusturan: uygulama` kaydı açılır.

![Proje detayında ekli repo listesi ve trg_proje_amac_degisimi ile oluşan tarama istekleri](ekranlar/oas_04_proje_detay.jpg)

**Moderasyon ve öneri kuyruğu (`/moderasyon`).** Moderatör hesabıyla (`Dr. Selin Kaya · moderator`) giriş yapıldığında `vw_moderator_oneri_kuyrugu` görünümündeki bekleyen düzeltme önerileri bekleme süreleriyle birlikte listelenir. Bir öneri `sp_oneri_degerlendir` saklı yordamıyla onaylandığında veya reddedildiğinde işlem tek transaction içinde tamamlanır; yeni lisans seçildiyse `repo`, `degisiklik_gecmisi` ve etkilenen projelerin `tarama_istegi` kayıtları atomik olarak güncellenir.

![Moderatör öneri kuyruğu (vw_moderator_oneri_kuyrugu) ve öneri onay bildirimi](ekranlar/oas_05_moderasyon.jpg)

## 7. Sonuç ve grup demosundaki geçiş

Bu modülde oluşturulan her proje (`proje_id`) ve projeye eklenen her model/dataset (`proje_repo.repo_id`) doğrudan ortak `bilProje` veritabanına yazılır. Grup demosunda önce bu arayüzden proje açılıp kullanım amacı `ticari` seçilir ve hedef model projeye eklenir; oluşan `proje_id` ve `bekliyor` durumundaki `tarama_istegi` kaydı, hemen ardından katalog ve tarama modülünde taranarak soy ağacı bulgularının ve uyumlu alternatiflerin gösterilmesiyle uçtan uca akış tamamlanır.

## 8. Kaynaklar

- R. Elmasri ve S. B. Navathe, *Fundamentals of Database Systems* (7. Baskı), Pearson — EER modelleme (özelleşme/alt sınıf), fonksiyonel bağımlılıklar ve normalizasyon (1NF, 2NF, 3NF, BCNF).
- Ekip deposu tasarım belgeleri ve fiziksel şema: `README.md`, `tablolar.sql`, `docs/öas_eer_diyagrami_ve_normalizasyon.md`, `docs/diyagram/oas_eer.pdf`, `docs/diyagram/oas_iliskisel.pdf`.
- MySQL 8.4 Reference Manual — Triggers, Stored Programs ve Views. https://dev.mysql.com/doc/refman/8.4/en/stored-objects.html
- MySQL 8.4 Reference Manual — `START TRANSACTION`, `COMMIT` / `ROLLBACK` ve Roller (`CREATE ROLE`, `GRANT`, `REVOKE`). https://dev.mysql.com/doc/refman/8.4/en/commit.html ve https://dev.mysql.com/doc/refman/8.4/en/roles.html
- MySQL 8.4 Reference Manual — `EXPLAIN ANALYZE`, indeks optimizasyonu ve `LOAD DATA INFILE`. https://dev.mysql.com/doc/refman/8.4/en/explain.html ve https://dev.mysql.com/doc/refman/8.4/en/load-data.html
- MySQL Connector/ODBC Developer Guide ve `pyodbc` dokümantasyonu. https://dev.mysql.com/doc/connector-odbc/en/ ve https://github.com/mkleehammer/pyodbc/wiki
- Flask Web Framework dokümantasyonu (3 katmanlı web mimarisi). https://flask.palletsprojects.com/
- Hugging Face Hub — Model ve Dataset kartları lisans metadata alanları. https://huggingface.co/docs/hub/model-cards
- Graphviz — DOT dili ile EER ve ilişkisel şema çizimi. https://graphviz.org/documentation/
