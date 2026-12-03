# Ölçümler

İki ayrı MySQL ölçümü ve SQLite testleri var. Karışmasın diye ayrı klasörlerde duruyorlar.

- **docs/olcum:** Önceki Java/JDBC sürümümle MySQL 8.0.41'de aldığım ölçüm. Dosyalara dokunmadım.
- **docs/olcum-python:** Bu sürümde Python, pyodbc ve MySQL Connector/ODBC 9.7 ile MySQL 8.0.46'da alınan ölçüm.
- **test_katalog.py, test_sorgular.py:** SQLite'ta doğruluk testleri. Süreleri performans ölçümü değil.

## Yeni ölçüm

Ölçüm ayrı bir veritabanında (bilOlcum) yapıldı, bilProje'ye dokunulmadı. Makine 2 işlemcili (Intel Xeon 2,10 GHz), 8 GiB bellekli bir Ubuntu 24.04 sanal makinesiydi. innodb_buffer_pool_size 128 MiB'dı. Ayrıntılar ortam.tsv dosyasında.

250.000 tarama 13,5 saniyede, 250.000 bulgu 15,4 saniyede yüklendi. Hepsi tek transaction'da, her INSERT en fazla 1.000 satır. COUNT(*) ikisinde de 250.000 çıktı.

Önce ek indeks yokken ölçüldü. Sonra bulgu(sorun, sebep_repo_id, tarama_id) indeksi kurulup ANALYZE TABLE çalıştırıldı ve aynı sorgular aynı veriyle tekrarlandı. Süre beş EXPLAIN ANALYZE çalışmasının medyanı, maliyet EXPLAIN FORMAT=JSON'daki query_cost.

| Sorgu | Satır | İndeks yok | İndeks var | Maliyet | Not |
| --- | ---: | ---: | ---: | --- | --- |
| Q3 tüm bulgular | 20 | 2.502 ms | 2.660 ms | 93.315 -> 93.315 | Plan değişmedi. |
| Q3 filtreli | 1 | 1.133 ms | 83,6 ms | 47.943 -> 35.626 | Yeni indeks kullanıldı, 250.000 yerine 12.500 bulgu okunuyor. |
| Q4 yayıncılar | 3 | 1.457 ms | 1.222 ms | 87.881 -> 82.817 | İndeks kullanılmadı, fark ölçüm oynaklığı. |
| Q5 son taramalar | 2 | 968 ms | 790 ms | 10.758 -> 10.758 | İndeks kullanılmadı, fark ölçüm oynaklığı. |

Her sorgunun indeksten önceki ve sonraki sonucu aynı çıktı. olcum.py ayrıca beklenen sonucu Python'da kendisi hesaplayıp karşılaştırıyor, fark olsaydı hata verip duracaktı. Ham planlar 3-kisit-once-plan.txt, 3-kisit-sonra-gercek.txt gibi dosyalarda.

## Eski ve yeni ölçüm

| Sorgu | Eski (8.0.41) | Yeni (8.0.46) | Sonuç |
| --- | --- | --- | --- |
| Q3 tüm bulgular | 2.088 -> 2.069 ms | 2.502 -> 2.660 ms | 20 veri kümesi, her biri 30 proje |
| Q3 filtreli | 627 -> 73,7 ms | 1.133 -> 83,6 ms | 1 veri kümesi, 30 proje |
| Q4 | 787 -> 776 ms | 1.457 -> 1.222 ms | Üç yayıncı, %20 |
| Q5 | 551 -> 553 ms | 968 -> 790 ms | 570 atıf, 30 eğitim verisi kısıtı |

Eski ölçüm 9 çekirdekli bir makinede üçer tekrarla, yeni ölçüm 2 çekirdekli makinede beşer tekrarla alındı, bu yüzden milisaniyeleri doğrudan karşılaştırmak doğru olmaz. İkisinde de aynı şey oluyor: filtreli Q3'te indeks seçiliyor ve sorgu belirgin şekilde hızlanıyor (eskisinde yaklaşık 8,5 kat, yenisinde yaklaşık 13 kat), diğer üç sorguda bir şey değişmiyor. Filtreli Q3'ün indeksli maliyeti ikisinde de 35.626.

## Tekrar ölçmek için

```
set KATALOG_ODBC_YONETICI=DRIVER={MySQL ODBC 9.7 Unicode Driver};SERVER=localhost;UID=root;PWD=...;CHARSET=utf8mb4
python tools/kurulum.py --veritabani bilOlcum --dosyalar tablolar 01_katalog 02_demo --sifirla
set KATALOG_ODBC=DRIVER={MySQL ODBC 9.7 Unicode Driver};SERVER=localhost;DATABASE=bilOlcum;UID=root;PWD=...;CHARSET=utf8mb4
python tools/olcum.py yukle
python tools/olcum.py olc
```

03_indeks.sql'i ölçümden önce kurmamak gerekiyor, indeksi olc adımı kendisi ekliyor. Bağlantı bilProje'yi gösteriyorsa betik çalışmıyor. Sürücü adı kurulu ODBC sürümüne göre değişir (8.0 için MySQL ODBC 8.0 Unicode Driver).
