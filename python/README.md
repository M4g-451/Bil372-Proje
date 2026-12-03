# Katalog ve lisans taraması

Bu klasörde projenin katalog ve tarama kısmı var. Model ve veri kümelerinin lisanslarını, soy ağacını ve eğitim verilerini tutuyoruz. Bir proje tarandığında projedeki modellerin atalarına ve eğitim verilerine de bakılıyor, oradan gelen lisans sorunları bulgu olarak kaydediliyor.

## Klasörler

- `katalog/`: tarama (tarama.py), katalog sorguları (katalog.py), Hugging Face eşitleme (senkron.py), veritabanı bağlantısı (db.py), web sayfaları (web.py, sablonlar/) ve sunum paneli (sunum.py, statik/)
- `mysql/`: MySQL betikleri. tablolar.sql ortak şema, 01_katalog görünümler ve tetikleyiciler, 02_demo A -> B -> C örneği, 03_indeks, 04_demo_rol katalog_servisi rolü
- `sql/`: Q3, Q4, Q5, indeks deneyi için filtreli Q3 ve SQLite demo şeması
- `tools/`: kurulum.py (MySQL betiklerini kurar), olcum.py (toplu yükleme ve EXPLAIN ölçümü), mysql_dogrula.py (MySQL'de kısıt, rol ve rollback denemeleri)
- `docs/`: rapor bölümü, diyagramlar, ölçüm sonuçları, ekran görüntüleri

## Çalıştırma

Ana klasörde `.env` dosyası hazırlandıktan sonra (DB_DRIVER ve DB_PASSWORD):

```
python scripts\setup_db.py --reset
python scripts\seed_and_bulk_load.py --method batch
python python\tools\kurulum.py --dosyalar 01_katalog 02_demo 03_indeks 04_demo_rol
python python\uygulama.py
```

Uygulama http://127.0.0.1:5000 adresinde açılıyor, demo kullanıcısı `demo@example.invalid`. 02_demo, ücretsiz paketin yüklenmiş olmasını beklediği için seed'den sonra çalıştırılmalı.

uygulama.py, app/ klasöründeki uygulamayı açıp Katalog, Tarama ve Sistem sayfalarını ekliyor. Her sayfanın sağ altındaki "Nasıl çalıştı?" düğmesi o istekte çalışan fonksiyonları ve veritabanına giden SQL'leri gösteriyor.

MySQL olmadan yalnızca tarama tarafını denemek için `python panel.py` (ya da Baslat.cmd) yeterli, aynı modüller SQLite ile çalışıyor.

`python worker.py` otomatik tarama hakkı olan projelerin bekleyen isteklerini işliyor ve HF_WATCH listesindeki Hugging Face kartlarını eşitliyor.

## Testler

```
cd python
python -m unittest -v test_katalog test_sorgular
python -m unittest -v test_birlesik
python tools\mysql_dogrula.py
```

İlk ikisi SQLite'ta çalışıyor. test_birlesik için MySQL ve .env gerekiyor. mysql_dogrula.py yönetici bağlantısını KATALOG_ODBC_YONETICI'den alıyor ve ayrı deneme veritabanları (bilKabul, bilSorgu) kuruyor, son çıktısı docs/olcum-python/mysql-kabul.txt.

## Ölçüm

Tarama ve bulgu tablolarına 250.000'er satır tools/olcum.py ile ayrı bir veritabanına (bilOlcum) yükleniyor. Komutlar ve sonuçlar docs/olcum-karsilastirma.md dosyasında, ham planlar docs/olcum-python klasöründe. docs/olcum klasöründe projenin önceki Java/JDBC sürümüyle alınan ölçüm duruyor.
