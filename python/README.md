# Katalog ve lisans taraması

Bu klasörde projenin katalog ve tarama kısmı var. Model ve veri kümelerinin lisanslarını, soy ağacını ve eğitim verilerini tutuyoruz. Bir proje tarandığında projedeki modellerin atalarına ve eğitim verilerine de bakılıyor, oradan gelen lisans sorunları bulgu olarak kaydediliyor.

## Klasörler

- `katalog/`: tarama (tarama.py), katalog sorguları (katalog.py), Hugging Face eşitleme (senkron.py), veritabanı bağlantısı (db.py), web sayfaları (web.py, sablonlar/) ve sunum paneli (sunum.py, statik/)
- `mysql/`: MySQL betikleri. tablolar.sql ortak şema, 01_katalog görünümler ve tetikleyiciler, 02_demo A -> B -> C örneği, 03_indeks, 04_demo_rol katalog_servisi rolü, 05_soy_zinciri v_soy_zinciri görünümü (WITH RECURSIVE)
- `sql/`: Q3, Q4, Q5, Q6 ve indeks deneyi için filtreli Q3
- `tools/`: kurulum.py (MySQL betiklerini kurar), olcum.py (toplu yükleme ve EXPLAIN ölçümü), mysql_dogrula.py (MySQL'de kısıt, rol ve rollback denemeleri)
- `docs/`: gereksinim örneği (katalog-tarama.md), diyagramlar, ölçüm sonuçları

## Çalıştırma

Ana klasörde `.env` dosyası hazırlandıktan sonra (DB_DRIVER ve DB_PASSWORD):

```
python scripts\setup_db.py --reset
python scripts\seed_and_bulk_load.py --method batch
python python\tools\kurulum.py --dosyalar 01_katalog 02_demo 03_indeks 04_demo_rol 05_soy_zinciri
python python\uygulama.py
```

Uygulama http://127.0.0.1:5000 adresinde açılıyor, demo kullanıcısı `demo@example.invalid`. 02_demo, ücretsiz paketin yüklenmiş olmasını beklediği için seed'den sonra çalıştırılmalı. Veritabanı daha önce kurulduysa yalnızca `python python\tools\kurulum.py --dosyalar 05_soy_zinciri` yeterli.

## Soy zinciri

Bir modelin bütün atalarını ve onların eğitim verilerini MySQL'deki `v_soy_zinciri` görünümü buluyor. Görünüm WITH RECURSIVE ile yazıldı: ilk kısım her repoyu kendisiyle başlatıyor, sonraki iki kısım soy_agaci üzerinden atalara ve model_dataset üzerinden eğitim verilerine iniyor. Tarama (tarama.py), etkilenen projelerin bulunması (katalog.py) ve repo detay sayfasındaki "Soy zinciri" tablosu bu görünümü kullanıyor. Aynı kaynağa iki yoldan ulaşılırsa ROW_NUMBER() ile en kısa yol seçiliyor. sql/6.sql de aynı mantıkla ticari projelerin dolaylı kaynaklarını sayıyor.

uygulama.py, app/ klasöründeki uygulamayı açıp Katalog, Tarama ve Sistem sayfalarını ekliyor. Her sayfanın sağ altındaki "Nasıl çalıştı?" düğmesi o istekte çalışan fonksiyonları ve veritabanına giden SQL'leri gösteriyor.

`python worker.py` otomatik tarama hakkı olan projelerin bekleyen isteklerini işliyor ve HF_WATCH listesindeki Hugging Face kartlarını eşitliyor.

## Karşılaştığım sorunlar

- MySQL bağlantısında autocommit kapalıyken taramadan önceki okumalar kendiliğinden bir transaction açıyordu ve tarama eski veriyi görebiliyordu. Autocommit'i açıp transaction'ı START TRANSACTION, COMMIT ve ROLLBACK ile kendim yönettim (db.py).
- Temiz bir sunucuda 04_demo_rol.sql içindeki REVOKE, katalog_app hesabı henüz olmadığı için 1269 hatası veriyordu. Hesap önce oluşturuluyor.
- Hugging Face'ten eklenen bir bağ elle silinip kart tekrar okununca senkron_bag'de anahtar çakışması oluyordu. Artık satır yoksa ekleniyor.
- 02_demo seed'den önce çalışınca demo kullanıcısının aktif paketi olmadığı için proje limit tetikleyicisine takılıyordu. Kurulum sırası bu yüzden seed'den sonra.
- Windows'taki MySQL'de local_infile kapalı olduğu için seed'in varsayılan LOAD DATA yöntemi 3948 hatası verdi, `--method batch` ile yüklendi.
- v_soy_zinciri görünümünde ilk satırdaki 'kendi' değeri rol sütununu CHAR(5) yaptığı için 'egitim' sığmadı (1406 hatası). Değeri CAST ile CHAR(10) yaptım.
- Demo verisi eksi kimlik kullanıyor, app/ tarafındaki `<int:...>` route'ları eksi sayıyı kabul etmediği için proje sayfası 404 veriyordu. uygulama.py eksi değer kabul eden kopyalarını ekliyor.

## Testler

```
cd python
python -m unittest -v test_katalog test_sorgular
python -m unittest -v test_birlesik
python tools\mysql_dogrula.py
```

Testlerin hepsi MySQL'de çalışıyor. test_katalog ve test_sorgular her testte bilTest adında boş bir veritabanı kurup (tablolar, 01_katalog, 02_demo, 05_soy_zinciri) A -> B -> C örneği ve küçük bir veriyle deniyor, bağlantıyı .env'deki DB_ ayarlarından alıyor (deneme_db.py). test_birlesik ortak bilProje veritabanında uygulamanın sayfalarını deniyor. mysql_dogrula.py yönetici bağlantısını KATALOG_ODBC_YONETICI'den ya da .env'den alıp ayrı deneme veritabanları (bilKabul, bilSorgu) kuruyor, son çıktısı docs/olcum-python/mysql-kabul.txt.

## Ölçüm

Tarama ve bulgu tablolarına 250.000'er satır tools/olcum.py ile ayrı bir veritabanına (bilOlcum) yükleniyor, bağlantı .env'den alınıyor. Komutlar ve sonuçlar docs/olcum-karsilastirma.md dosyasında, ham planlar docs/olcum-python klasöründe. docs/olcum klasöründe projenin önceki Java/JDBC sürümüyle alınan ölçüm duruyor.
