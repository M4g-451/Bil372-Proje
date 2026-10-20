
Yapay zekâ modelleri için soy ağacı ve lisans uyumluluk sistemi. Veritabanı dersi dönem projesi.

## Proje hakkında

Hugging Face'teki modellerin çoğu başka bir modelin üzerine eğitiliyor ve atalarının lisans şartlarını devralıyor. Ancak model sayfasında genelde yalnızca modelin kendi lisansı görünüyor.

Bu projede kullanıcı bir proje oluşturup kullandığı model ve veri setlerini ekliyor, projenin amacını seçiyor (akademik, kişisel, ticari). Sistem her eserin soy ağacını tarayıp sonucu "uygun", "dikkat" ya da "riskli" olarak gösteriyor. Atıf listesi çıkarıyor ve riskli modeller için alternatif öneriyor. Bir eserin lisansı ya da sürümü değiştiğinde etkilenen projeler için tarama isteği oluşturuluyor.

Öğrencilere, bağımsız geliştiricilere ve akademisyenlere yönelik bir B2C web uygulaması. Elle tarama herkese ücretsiz; proje sayısı aboneliğe göre değişiyor (Ücretsiz 3, Standart 15, Sınırsız), otomatik tarama ise ayrı bir ek hizmet olarak satılıyor.

## Ekip

----

## Veritabanı

MySQL 8 kullanıyoruz. Şu an repoda ara rapordaki tasarıma göre hazırladığımız tablolar var (`sql/tablolar.sql`). Toplam 20 tablo:

- Katalog: yayinci, lisans, gorev, eser, model, veri_seti
- Soy ağacı ve topluluk: model_turetme, model_veri_seti, duzeltme_onerisi, eser_degisiklik, moderator
- Kullanıcı ve paketler: kullanici, paket, kullanici_paket
- Proje ve tarama: proje, proje_eser, tarama, tarama_bulgusu, tarama_istegi, aktivite_logu

Çalıştırmak için dosyayı MySQL Workbench'te açıp çalıştırmak yeterli.

## Menüler

- Kullanıcı: Keşfet, Eser sayfası, Projelerim, Tarama ve rapor, Düzeltme öner, Hesabım ve paketler
- Moderatör: Öneri kuyruğu, Lisans sınıflandırma
- Admin: Yönetim, Raporlar, Performans

