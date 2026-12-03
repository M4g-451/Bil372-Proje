# Yapay zekâ modelleri için lisans kontrol sistemi

BİL372 - Veritabanı Yönetim Sistemleri - Katalog ve tarama

## 1. Problem ve kapsam

Projeye eklenen Model A'nın lisansında ticari kullanıma izin var. Fakat A, Model B'den türemiş ve B'nin eğitiminde kullanılan Dataset C için ticari kullanım kısıtı kayıtlı. A'nın sayfasını tek başına açan bir geliştirici bu bağlantıyı kaçırabilir. Projedeki çıkış sorumuz buydu: Kullanıcı yalnızca A'yı seçtiğinde C'den gelen uyarıyı nasıl gösterebiliriz?

Katalog, projelerine model veya veri kümesi seçen geliştiriciler, öğrenciler ve araştırmacılar için tasarlandı. Hugging Face kartlarında bildirilen bağlantıları ve incelenmiş lisans alanlarını kullanıyor. Kartta bir izin yazmıyorsa ekranda "bilinmiyor" görünüyor. Aynı lisansla paylaşma koşulu da model detayında yer alıyor. Projenin nasıl dağıtılacağı kaydedilmediği için bu konuda ayrıca ihlal kararı verilmiyor.

## 2. Gereksinimler

| Kullanıcı ne yapmak istiyor? | Uygulamada karşılığı |
| --- | --- |
| Bir modelin geçmişini incelemek | Ada göre arama, tür/görev/lisans filtresi, repo detayı ve ata-veri kümesi yolları. |
| Eklediği modelin ticari projeye etkisini görmek | Projenin amacı ve içindeki repolar okunur. Her model, tüm ataları ve bunların eğitim verileri taranır. |
| Uyarının nedenini anlamak | Bulguda eklenen repo, sebep olan repo ve o gün izlenen yol saklanır. Aynı kökten aynı kaynağa ikinci yol, aynı uyarıyı çoğaltmaz. |
| Atıf ve alternatifleri görmek | Atıf isteyen kaynaklar ayrı listelenir. Riskli bir model için aynı görevdeki aktif adaylar kendi zincirleriyle değerlendirilir. Bulgusuz aday varsa gösterilir. |
| Sonradan yapılan değişiklikleri izlemek | Lisans, sürüm veya soy değişince etkilenen projelere istek açılır. Etkin otomatik tarama hakkı bulunan projelerde istek arka planda işlenir. |

**Aynı model, üç sonuç.** C'nin ticari izni kapalıyken ticari proje bir bulguyla "riskli" çıkıyor. Aynı örnekte yalnızca proje amacını akademik yapınca ticari kısıt uygulanmıyor ve sonuç "uygun" oluyor. Proje yeniden ticari yapılır ve C'nin izni boş bırakılırsa bu kez sonuç "dikkat". Böylece izin verilmemesiyle iznin bilinmemesi iki farklı şekilde gösteriliyor.

# Kavramsal ve mantıksal tasarım

## 3. EER modelinden tablolara

Model ve veri kümesini ayrı ayrı kaydetsek ad, sürüm, yayıncı ve lisans alanları iki tabloda tekrarlanacaktı. Ortak alanlar bu yüzden repo tablosunda. Modelin mimarisi ve parametre sayısı model tablosunda, veri kümesinin dili ve satır sayısı dataset tablosunda. EER'de bir repo tam olarak bir alt türe ait. Uygulama üst ve alt satırı aynı transaction'da ekliyor. Veritabanı yanlış türü reddediyor. Doğrudan SQL ile yalnızca üst satırı yazmak mümkün olduğu için tam katılımın bu kısmı uygulamada sağlanıyor.

Her reponun bir lisansı, en fazla bir yayıncısı ve bir görevi vardır. Bir lisans, görev veya yayıncı sıfır ya da daha çok repoyla ilişkilendirilebilir. Bir modelin birden fazla atası ve eğitim veri kümesi olabilir. Bu iki çoktan çoğa ilişki için iki ayrı bağlantı tablosu kullanılır. Soy ilişkisinin yönü çocuk modelden ata modele doğrudur. Döngü eklenmesi veritabanında reddedilir.

Bir projede birden çok tarama olabilir. Her taramada bulgu numarası tekrar 1'den başladığı için yalnızca bulgu_no ile bir kaydı bulamayız. Anahtar bu yüzden (tarama_id, bulgu_no). A örneğinde bulgu.repo_id projeye eklenen modeli, sebep_repo_id ise C'yi gösterir. Alternatif model bulunursa üçüncü bir repo bağlantısında saklanır.

## 4. Anahtar ve fonksiyonel bağımlılıklar

| İlişki | Belirleyici ve belirlediği değerler |
| --- | --- |
| yayinci, gorev | Her iki tabloda da kimlik ve ad ayrı aday anahtarlardır. Yayıncı türü yayıncıya bağlıdır. |
| lisans | lisans_kodu -> ad, sürüm, izin alanları ve kontrol durumu. Lisans adının benzersiz olduğu varsayılmaz. |
| repo | repo_id ve ad ayrı aday anahtarlardır. Her biri tür, lisans ve diğer katalog sütunlarını belirler. |
| model, dataset | repo_id her tabloda hem PK hem FK'dir. Sırasıyla model özellikleri veya veri kümesi özellikleri bu anahtara bağlıdır. |
| soy_agaci | (model_id, ata_model_id) -> iliski_turu. Bir modelin farklı ataları için ilişki türü değişebilir. |
| model_dataset | (model_id, dataset_id) tek bileşik anahtardır. Anahtar dışı sütun yoktur. |
| tarama | tarama_id -> proje, tür, başlangıç, bitiş ve sonuç. Başlangıç zamanı tekil kabul edilmez. |
| bulgu | (tarama_id, bulgu_no) -> eklenen repo, sebep, alternatif, sorun, puan ve kaydedilen yol. |

# Normalizasyon ve MySQL uyarlaması

**1NF.** Her hücre ilgili alan için tek bir değer taşır. Birden çok ata veya eğitim verisi ayrı ilişki satırlarıdır. Bulgudaki kaynak yolu, kullanıcıya gösterilen tarihsel metindir. Güncel soy sorguları ilişki tablolarını kullanır.

**2NF.** soy_agaci tablosunda türeme biçimi ancak iki uç birlikte bilindiğinde belirlenir. bulgu_no farklı taramalarda tekrarlanır. Bir bulgunun alanlarını tek başına bulgu_no veya tarama_id belirlemez. model_dataset zaten yalnızca anahtar sütunlarından oluşur.

**3NF ve BCNF.** Yayıncı adı ve lisans izinlerini repo içine kopyalamak repo -> lisans -> izin gibi geçişli bağımlılıklar doğururdu. Tasarım bunları kendi tablolarında tutar. Yukarıdaki iş kuralları ve aday anahtarlarla katalog ilişkilerindeki önemsiz olmayan bağımlılıkların belirleyicileri süper anahtardır. Bu, BCNF koşuludur ve 3NF'yi de sağlar.

**Puanlama varsayımı.** bulgu.risk_puani, bulgunun üretildiği andaki puanı korur. Bugünkü kod ticari kısıta 90, türev kısıtına 85, belirsizliğe 50, atfa 20 verir. 80 ve üzeri sonuç "riskli"dir. Puanlar tüm geçmiş ve gelecek için sorun türünün sabit özelliği sayılırsa sorun -> risk_puani bağımlılığı doğar ve bulgu bu yorumla 3NF/BCNF'yi karşılamaz. O iş kuralı için puanı ayrı bir sorun-türü tablosuna taşımak gerekir. Mevcut tasarımda eski bulgular yeniden puanlanmaz.

## 5. Fiziksel uygulama ve bütünlük

| Karar | İş mantığı |
| --- | --- |
| CASCADE | Bir tarama silinirse ona ait bulgular da silinir. Model/veri kümesi alt satırları ve ilişki uçları kendi üst kayıtlarına bağlıdır. |
| RESTRICT | Kullanılan lisans veya tarihsel bulgunun ana/sebep reposu silinemez. Böylece kanıtın işaret ettiği kaynak korunur. |
| SET NULL | Yayıncı kaydı silinirse repo, alternatif silinirse ilgili bulgu korunur. Yalnızca o başvuru boşalır. |
| ON UPDATE | Lisans kodu değişirse repo bağlantısı CASCADE ile güncellenir. Diğer kimlikler sabit kabul edilir. Belirtilmeyen güncelleme davranışı InnoDB'de RESTRICT/NO ACTION'dır. |
| CHECK ve teknik tablolar | Puan 0-100 arasındadır, tarama bitişi başlangıçtan önce olamaz. katalog_kilit katalog yazıları ile taramaları koordine eder. senkron_bag için (model_id, hedef_id), Hub'ın eklediği bağlantının anahtarıdır. |

**Görünümler.** v_katalog repo, lisans, yayıncı ve görevi tek satırda gösterir. v_tarama_bulgusu, bulgudaki üç repo rolünü adlandırıp proje ve tarama ile bağlar. İkinci görünümde isteğe bağlı kaynak ve alternatif için LEFT JOIN kullanılır.

# Uygulama ve veri yükleme

Uygulamayı Python ile yazdık. Tarayıcıdaki panel isteği Python'a gönderir, katalog ve tarama modülleri iş kurallarını uygular, katalog/db.py parametreli SQL'i pyodbc ve MySQL Connector/ODBC üzerinden MySQL 8'e iletir. Aynı modüller kurulumsuz önizlemede SQLite ile çalışır. Demoda proje sahibi yalnızca kendi projesini tarar; başka bir kullanıcının kimliğiyle tarama veya sonuç isteği "bulunamadı" hatası verir. Veritabanına bağlanan katalog_servisi rolünün okuma ve tablo/sütun bazında yazma yetkileri mysql/04_demo_rol.sql içindedir. Aynı hesapla katalog görünümü okunabildi. Kullanıcının adını ve hareket günlüğünü okuma, tarama geçmişini silme ve projenin amacını değiştirme denemelerini MySQL reddetti. Yöneticinin kullanici_log için verdiği SELECT yetkisiyle okuma açıldı, REVOKE sonrası tekrar reddedildi.

**Taramanın kaydedilmesi.** db.transaction() MySQL'de açıkça START TRANSACTION gönderir. Tarama katalog için paylaşılan kilidi, proje satırı için yazma kilidini alır. Bekleyen istekler ve proje repoları okunur. Tarama, bulgular, projenin risk durumu ve işlenen isteklere ait tarama kimliği aynı bağlantıyla yazılır. Blok hatasız biterse COMMIT, istisna olursa ROLLBACK gönderilir. Lisans değişikliği gibi bir işlem başka bir transaction içinden çağrılırsa dıştakine katılır, böylece ya hepsi ya hiçbiri yazılır.

**Son adımda hata çıkarsa.** Deneme veritabanında projenin önceki durumunu "uygun" yaptık. Yeni tarama "riskli" bulgusunu yazıp proje durumunu değiştirdikten sonra, bekleyen isteği kapatan UPDATE işlemine bir tetikleyiciyle hata verdirdik. Ayrı bir bağlantıdan baktığımızda proje tekrar "uygun" kalmıştı. Tarama ve bulgu sayıları artmadı, istek açık kaldı. Tetikleyiciyi kaldırıp taramayı yeniden çalıştırınca dört değişiklik birlikte yazıldı. Deneme tools/mysql_dogrula.py ile tekrarlanabilir. Panelde "Geri almayı dene" aynı şeyi kontrollü bir hatayla gösterir.

**Senkronizasyon.** Hub API'den repo sürümü, lisans kodu, görev, indirme sayısı ve kartta bildirilen ata/eğitim verileri alınır. Aynı sürümde aynı bilgiler tekrar gelirse ikinci değişiklik üretilmez. Kartta bir bağlantı alanı eksikse o grubun mevcut bağları korunur. Erişilemeyen kartta işlem hata döndürür. Yeni lisans kodunun izin alanları inceleme yapılana kadar boş kalır. worker.py yalnızca izleme listesine eklenen repoları günceller.

**Ölçüm ortamı.** MySQL 8.0.46 ve InnoDB, Ubuntu 24.04 üzerinde çalıştı. Sanal makinede 2 mantıksal işlemci (Intel Xeon 2,10 GHz) ve 8 GiB bellek vardı, innodb_buffer_pool_size 128 MiB'dı. Bağlantı MySQL Connector/ODBC 9.7, pyodbc 5.5 ve Python 3.13 ile yapıldı. Önceki ölçümümüz MySQL 8.0.41 ile Java/JDBC üzerinden yapılmıştı; onun ham dosyaları docs/olcum klasöründe duruyor.

**Hacim.** Üretici, 12 yayıncı, 120 model, 20 veri kümesi, 600 ölçüm projesi, 250.000 tarama ve 250.000 bulgu oluşturur. Her INSERT en fazla 1.000 kayıt taşır. Başarılı yüklemede tek transaction tamamlanır. Ayrı ölçüm veritabanında COUNT(*) iki ana işlem tablosu için de 250.000 döndürdü. Tarama başına bir bulgu seçildi. Kısıtlı eğitim verisinin trafiğin %5'ine karşılık gelmesi, indeksin seçici bir koşulda sınanmasını sağladı. Üretici önceki ölçümdekiyle aynı olduğu için sorgu sonuçları da aynı çıktı.

# Sorgular ve indeks deneyi

**3. Hangi veri kümeleri en az beş ticari projeyi etkiledi?** Aynı proje on kez taransa bile bir proje sayılmalı. Bu nedenle COUNT(DISTINCT proje_id) kullanıldı. Sorgu tüm bulgu türlerine bakar. Sebep alanı boş olan eski bir bulguda doğrudan kullanılan repo bir veri kümesiyse onu da sayar. Ölçümde 20 veri kümesinin her biri 30 farklı ticari projede göründü. Ekranda yalnızca eğitim verisindeki ticari kullanım kısıtları seçilince geriye bir veri kümesi kaldı.

**4. Hangi yayıncılarda yüksek riskli bulgu oranı daha yüksek?** Her yayıncı için 80 ve üzeri puan alan model bulgularını yayıncının toplam model bulgusuna oranladık. Karşılaştırma değeri, yayıncısı bilinen tüm model bulgularındaki yüksek risk oranı. Eşiği aşan üç yayıncı çıktı. Üçünün de oranı %20 idi.

**5. Ticari projelerin son taramasında hangi uyarılar var?** Önce ROW_NUMBER() ile proje başına son tamamlanmış tarama seçiliyor. İki tarama aynı anda bittiyse büyük tarama kimliği öne geçiyor. İkinci adımda bu taramaların bulguları türlerine göre sayılıyor. 600 projenin son taramalarında 570 atıf uyarısı ve 30 eğitim verisi kısıtı vardı.

| Sorgu | Ek indeks yok | Ek indeks var | Gerçek sonuç |
| --- | --- | --- | --- |
| 3 - Tüm bulgular | 2.502 ms | 2.660 ms | Aynı erişim yolu seçildi. |
| 3 - Ticari kısıt filtresi | 1.133 ms | 83,6 ms | Yaklaşık 13 kat hızlandı. |
| 4 - Yayıncılar | 1.457 ms | 1.222 ms | Belirgin fark yok, süreler değişken. |
| 5 - Son taramalar | 968 ms | 790 ms | İndeks kullanılmadı, fark ölçüm oynaklığı. |

**Nasıl ölçüldü?** Önce mevcut anahtarlarla plan ve sonuçlar alındı. Sonra bulgu(sorun, sebep_repo_id, tarama_id) indeksi oluşturuldu, tablo istatistikleri güncellendi ve aynı sorgular aynı veriyle yeniden çalıştırıldı. Tabloda beş EXPLAIN ANALYZE çalışmasının medyanı var. Önbellek sıfırlanmadı. Her sorgunun önceki ve sonraki sonuçları bire bir aynı çıktı; ayrıca betiğin Python'da ayrı hesapladığı beklenen sonuçla da karşılaştırıldı. Önceki ölçümde filtreli sorgu 627 ms'den 73,7 ms'ye inmişti; makine ve sürüm farklı olduğu için milisaniyeler doğrudan karşılaştırılmamalı, ama iki ölçümde de aynı indeks seçildi.

**Filtreli sorgunun planı.** İndeksten önce MySQL ticari projelerden taramalara gidip bulguları tarama anahtarıyla buluyordu. İndeks eklenince doğrudan dataset_celiskisi değerini aradı. Bu koşulu 250.000 bulgunun 12.500'ü sağlıyordu. Sorgunun tahmini maliyeti 47.943 -> 35.626 olarak değişti. MySQL'in maliyet tahmini ile ölçülen milisaniye iki ayrı değerdir. Ham planlar docs/olcum-python/3-kisit ile başlayan dosyalarda.

# Uygulamada örnek kullanım

## 6. Bir taramanın ekrandaki karşılığı

**Keşfet.** Kişisel panelde bu ekran Katalog sekmesinde. Repo adıyla arama yapıldığında modeller ve veri kümeleri aynı katalogda listelenir. Tür, görev ve lisans filtreleri birlikte kullanılabilir. İncele düğmesi kaydın lisansını, ata ve eğitim verisi yollarını ve değişiklik geçmişini açar.

![Katalog sekmesinde demo kayıtları ve filtreler](ekranlar/katalog.png)

**Tarama sonucu.** "Model seçimi" projesinde tek ekli kayıt Model A. Zincir C'ye nasıl ulaşıldığını gösteriyor. Sağdaki bölümde kararı veren Python satırları vurgulanıyor. Aynı görevi yapabilen ve bu kontrolleri geçen alternatif de sonuçta görünüyor.

![Ticari projede Dataset C için üretilen bulgu](ekranlar/sonuc.png)

# Tarama sonucunu değerlendirme

## 7. Sonuç

Model A örneğinde en önemli sonuç, C'nin neden ekranda göründüğünün izlenebilmesiydi. Aynı C'ye iki farklı atadan ulaşınca tek bulgu oluştu. C'nin lisans bilgisi değiştiğinde yeni bir tarama isteği açıldı ve ilk taramanın sonucu tarihçede kaldı. İndeks deneyinde de aynı fark önemliydi: Tüm bulguları sayan raporla yalnızca 12.500 ticari kısıt bulgusunu seçen rapor farklı işler yapıyor. Sonuçları bu nedenle ayrı ölçtük.

**Grup demosundaki geçiş.** Proje ekranında eklenen repo ile taramada gösterilen kök repo aynı kimliği taşımalı. İki bölüm birleştiğinde kullanıcı Model A'yı kendi açtığı projeye ekleyecek, tarama da o projenin kimliğiyle çalışacak. Bağımsız katalog demosunda bu başlangıç kaydı hazır geliyor.

## 8. Kaynaklar

• Proje ara raporu ve ilk fiziksel şema. Ekip deposundaki README.md ve tablolar.sql (bu pakette mysql/tablolar.sql).

• MySQL Reference Manual 8.0. EXPLAIN ile tahmini ve gerçekleşen yürütme planları. https://dev.mysql.com/doc/refman/8.0/en/explain.html

• MySQL Reference Manual 8.0. START TRANSACTION, COMMIT ve ROLLBACK; roller ve GRANT/REVOKE. https://dev.mysql.com/doc/refman/8.0/en/commit.html ve https://dev.mysql.com/doc/refman/8.0/en/roles.html

• MySQL Connector/ODBC Developer Guide ve pyodbc belgeleri. https://dev.mysql.com/doc/connector-odbc/en/ ve https://github.com/mkleehammer/pyodbc/wiki

• Hugging Face Hub. Hub API ve model kartlarının metadata alanları. https://huggingface.co/docs/hub/api ve https://huggingface.co/docs/hub/model-cards

**Ekler.** EER ve ilişkisel şemanın büyütülebilir PDF'leri raporun devamındadır. Düzenlenebilir çizimler docs/diyagram klasöründedir.
