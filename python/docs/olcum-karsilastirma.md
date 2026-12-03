# Ölçümler

Q3, Q4 ve Q5'i ek indeks yokken ve varken ölçtüm. Ölçüm ayrı bir veritabanında (bilOlcum) yapıldı, bilProje'ye dokunulmadı.

Ortam: Ubuntu 24.04 sanal makine, 2 işlemci, 8 GiB bellek, MySQL 8.0.46 (innodb_buffer_pool_size 128 MiB), Connector/ODBC 9.7, pyodbc 5.5. Ayrıntılar docs/olcum-python/ortam.tsv dosyasında.

Veri: 250.000 tarama ve 250.000 bulgu. Her INSERT en fazla 1.000 satır, hepsi tek transaction'da yüklendi (tarama 13,5 sn, bulgu 15,4 sn).

Yöntem: önce her sorguyu ek indeks yokken EXPLAIN ANALYZE ile beş kez çalıştırıp medyanı aldım. Sonra bulgu(sorun, sebep_repo_id, tarama_id) indeksini kurdum, ANALYZE TABLE çalıştırdım ve aynı sorguları aynı veriyle tekrarladım. Maliyet EXPLAIN FORMAT=JSON çıktısındaki query_cost.

| Sorgu | Satır | İndeks yok | İndeks var | Maliyet | Not |
| --- | ---: | ---: | ---: | --- | --- |
| Q3 tüm bulgular | 20 | 2.502 ms | 2.660 ms | 93.315 -> 93.315 | Plan değişmedi. |
| Q3 filtreli | 1 | 1.133 ms | 83,6 ms | 47.943 -> 35.626 | Yeni indeks kullanıldı, 250.000 yerine 12.500 bulgu okunuyor. |
| Q4 yayıncılar | 3 | 1.457 ms | 1.222 ms | 87.881 -> 82.817 | İndeks kullanılmadı. |
| Q5 son taramalar | 2 | 968 ms | 790 ms | 10.758 -> 10.758 | İndeks kullanılmadı. |

Yalnızca filtreli Q3'te yeni indeks seçildi ve sorgu yaklaşık 13 kat hızlandı. Q4 ve Q5'teki farklar ölçümden ölçüme oynuyor, plan aynı. Sorguların sonuçları indeksten önce ve sonra aynı çıktı. Ham planlar docs/olcum-python klasöründe.

docs/olcum klasöründe projenin önceki Java/JDBC sürümüyle MySQL 8.0.41'de aldığım ölçüm var. Orada da filtreli Q3 627 ms'den 73,7 ms'ye inmişti, diğer sorgular değişmemişti. Makineler farklı olduğu için milisaniyeleri birbiriyle karşılaştırmadım.

## Tekrar ölçmek için

```
set KATALOG_ODBC_YONETICI=DRIVER={MySQL ODBC 9.7 Unicode Driver};SERVER=localhost;UID=root;PWD=...;CHARSET=utf8mb4
python tools/kurulum.py --veritabani bilOlcum --dosyalar tablolar 01_katalog 02_demo --sifirla
set KATALOG_ODBC=DRIVER={MySQL ODBC 9.7 Unicode Driver};SERVER=localhost;DATABASE=bilOlcum;UID=root;PWD=...;CHARSET=utf8mb4
python tools/olcum.py yukle
python tools/olcum.py olc
```

03_indeks.sql ölçümden önce kurulmamalı, indeksi olc adımı kendisi ekliyor. Sürücü adı kurulu ODBC sürümüne göre değişiyor.
