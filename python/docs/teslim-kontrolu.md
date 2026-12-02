# Teslim kontrolü: katalog ve lisans taraması

İş bölümünde “Ben” yazan adımlar ve ders yönergesi esas alındı. Bu klasör katalog ve tarama kısmını tek başına çalıştırmaya yetiyor. Kullanıcı ve proje kısmı eklenince ikisi aynı uygulamada birleşecek.

| Aşama | Benim işim | Dosyalar | Nasıl denedim |
| --- | --- | --- | --- |
| 1. Gereksinimler | A → B → C örneği, taramanın ne bulacağı | docs/katalog-tarama.md | test_katalog.py |
| 2. EER | Repo, model, dataset, lisans, soy ağacı, tarama, bulgu | docs/diyagram/katalog-eer.pdf | Rapor bölüm 3 |
| 3. Şema ve normalizasyon | Katalog ve tarama tabloları | docs/son-rapor-katalog.md, docs/diyagram/iliskisel.pdf | mysql-kabul.txt adım 1–2 |
| 4. MySQL ve yükleme | Görünümler, tetikleyiciler, toplu yükleme, katalog servis rolü | mysql/01_katalog.sql, mysql/04_demo_rol.sql, tools/olcum.py | count.tsv: tarama ve bulgu 250.000; mysql-kabul.txt adım 2–3 |
| 5. Sorgular ve indeks | Q3, Q4, Q5'te bulguları sayma, filtreli Q3 indeks deneyi. Q5'in tamamı şu an bu klasörde. | sql/3.sql, 3-kisit.sql, 4.sql, 5.sql, mysql/03_indeks.sql | test_sorgular.py, mysql-kabul.txt adım 7, olcum-python/ozet.tsv |
| 6. Uygulama | Katalog, senkron, soy ağacı, tarama ve sonuç ekranları | katalog/, panel.*, worker.py | mysql-kabul.txt adım 4–6, panel tarayıcıda tıklanarak |
| 7. Rapor ve demo | Katalog ve tarama bölümü, ölçüm | docs/son-rapor-katalog.md | Demo: Model A'nın taraması, sebep C, filtreli Q3 planı |

Ölçümler ayrı klasörlerde: docs/olcum önceki Java sürümünün ölçümü, docs/olcum-python Python/ODBC ile alınan yeni ölçüm. SQLite testleri sadece doğruluğu kontrol ediyor, süreleri ölçüm sayılmaz.

## Demodan önce kendi bilgisayarımda yapılacaklar

- Workbench'te filtreli Q3'ün planını açıp ekran görüntüsü almak.
- Baslat.cmd ile paneli açmak.
- İnternet varken bir Hugging Face kartını eşitlemek. Şimdiye kadar sabit bir kartla denendi.

## Birleştirmede eklenecekler

- Q1, Q2 ve indeks denemesi, kullanıcı ve log verisinin yüklenmesi (kullanici_log 250.000 satır).
- Kullanıcı, moderatör ve yönetici rolleri, GRANT/REVOKE denemeleri.
- Giriş, paketler, projelerim ve moderasyon ekranları.
- Ortak uygulamada oturumdaki kullanıcının ve projenin tara(db, proje_id, kullanici_id) fonksiyonuna verilmesi. Moderasyonun kullanacağı katalog fonksiyonları hazır.
- Birleşik EER, normalizasyon ve rapor.
