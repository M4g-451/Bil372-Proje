# Bu güncellemede değişenler

Katalog ve lisans taraması tarafını 2 Aralık 2026'da yapay zekâ desteğiyle baştan gözden geçirdim. Bulduğum hataları düzelttim, eksik kalan birkaç işlevi ve testi ekledim, MySQL ölçümünü Python ve ODBC ile tekrar aldım. Değişikliklerden sonra testleri ve MySQL denemelerini yeniden çalıştırdım.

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
