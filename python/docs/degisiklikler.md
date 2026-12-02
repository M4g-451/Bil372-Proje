# Bu güncellemede değişenler

Katalog ve lisans taraması tarafını 2 Aralık 2026'da baştan gözden geçirdim. Bulduğum hataları düzelttim, eksik kalan birkaç işlevi ve testi ekledim. MySQL ölçümü Python ve ODBC ile tekrar alındı. Değişikliklerden sonra testler ve MySQL denemeleri yeniden çalıştırıldı.

## Düzeltilen hatalar

- **katalog/db.py:** MySQL bağlantısında autocommit kapalıyken transaction'dan önceki okumalar örtük bir transaction açıyordu, tarama eski görüntüyle devam edebiliyordu. Artık autocommit açık, transaction() START TRANSACTION, COMMIT ve ROLLBACK'i kendisi gönderiyor. İç içe çağrı dıştaki transaction'a katılıyor.
- **mysql/04_demo_rol.sql:** Temiz bir sunucuda katalog_app hesabı olmadığı için REVOKE 1269 hatası veriyordu. Hesap yoksa rastgele parolayla açılıyor.
- **katalog/islemler.py:** İndeks kurulmamışken plan isteği IGNORE INDEX yüzünden 1176 hatası veriyordu. Önce indeksin olup olmadığına bakıyor.
- **katalog/senkron.py:** Eşitlemenin eklediği bir bağı elle silip kartı tekrar okuyunca senkron_bag'de anahtar çakışması oluyordu, bütün eşitleme geri alınıyordu. Satır yoksa ekleniyor.
- **worker.py:** KATALOG_ODBC tanımlı değilken boş bir SQLite dosyası açıp “no such table” hatası veriyordu. Artık demo veritabanını kullanıyor.
- **panel.py:** Beklenmeyen bir hatada bağlantı cevapsız kapanıyordu, şimdi hata mesajı dönüyor. Eski şemadaki SQLite dosyası .eski adıyla saklanıp yenisi kuruluyor.

## Eklenenler

- **katalog/katalog.py:** Görev ve lisans filtre seçenekleri, detayda atalar ve eğitim verileri. Moderasyon ekranının kullanacağı repo_lisansi_degistir, soy_ekle, soy_sil ve egitim_verisi_ekle.
- **panel.js:** Katalogda görev ve lisans filtresi.
- **sql/demo.sqlite.sql:** 20 tablonun hepsi, MySQL ile aynı sütun sırasında.
- **Testler:** test_katalog.py'ye beş test daha. test_sorgular.py küçük bir veride Q3, Q4 ve Q5'in sonucunu elle hesaplanmış değerlerle karşılaştırıyor.
- **tools:** kurulum.py MySQL betiklerini ODBC ile kuruyor. mysql_dogrula.py MySQL'de kısıtları, rolü, taramayı ve rollback'i deniyor. olcum.py artık her sorguyu beş kez çalıştırıyor ve sonuçların değişmediğini kontrol ediyor.
- **docs:** Rapor bölümü Python sürümüne göre güncellendi, yeni ölçüm docs/olcum-python klasöründe, ekran görüntüleri docs/ekranlar klasöründe.

## Yorumlar

Kod dosyalarındaki açıklama yorumlarını ve docstring'leri kaldırdım. panel.html'deki yorum gibi görünen yer tutucular {{PANEL_CSS}} ve {{PANEL_JS}} oldu. Davranışın değişmediğini testlerle ve panel çıktılarını eskisiyle karşılaştırarak kontrol ettim. docs/olcum altındaki eski ölçüm dosyalarına dokunmadım.

## Birleştirme

Kullanıcı ve proje tarafı (app/, sql/, scripts/, docs/) depoya eklendikten sonra iki kısmı aynı uygulamada çalıştırdım. Onların dosyalarında değişiklik yok, bağlantı python/ tarafında kuruldu.

- **katalog/web.py ve katalog/sablonlar/:** Katalog (arama, filtre, repo detayı) ve Tarama (proje listesi, Tara düğmesi, sonuç) sayfaları. Sayfalar app/ uygulamasının base.html şablonunu ve oturumunu kullanıyor.
- **uygulama.py:** app/ uygulamasını açıp bu sayfaları ekliyor, menüye Katalog ve Tarama bağlantılarını koyuyor.
- **mysql/04_demo_rol.sql:** katalog_servisi rolü kullanici_log tablosuna yalnız ekleme yapabiliyor (kullanici_id, repo_id, islem). Tarama başlatılınca Q1'in saydığı tarama_baslatma kaydı yazılıyor, log okunamıyor.
- **tools/kurulum.py:** Bağlantıyı ana klasördeki .env dosyasından da okuyabiliyor.
- **katalog/sunum.py, katalog/statik/, katalog/sablonlar/sunum.html:** Sunum paneli. Her istekte çalışan Python fonksiyonlarını ve satırları, veritabanına giden SQL'leri, devreye giren saklı yordam ve tetikleyicileri kaydedip sayfadaki “Nasıl çalıştı?” panelinde gösteriyor. Sistem sayfası tablo sayılarını, tetikleyicileri, Q1–Q5'i ve iki tarafın testlerini çalıştırıyor.
- **Proje sayfası ve katalog:** Proje sayfasına “Bu projeyi tara” kutusu, katalog sayfasına Hugging Face'ten ekleme formu geldi. Demo verisinin eksi kimlikli projesi app/ sayfalarında 404 veriyordu, uygulama.py eksi kimlik kabul eden route kopyalarını ekliyor.
- **test_birlesik.py:** Ortak uygulamada üye olma, proje açma, repo ekleme, tarama, yeniden tarama, başka kullanıcının sonucu görememesi, sunum paneli, Sistem sayfası, eksi kimlikli demo projesi ve Hugging Face ekleme.

Ortak veritabanı sıfırdan kurulup (setup_db.py, seed_and_bulk_load.py, sonra katalog betikleri) iki tarafın testleri birlikte çalıştırıldı: test_e2e.py 8/8, test_katalog ve test_sorgular 14 test, test_birlesik 7 test geçti.
