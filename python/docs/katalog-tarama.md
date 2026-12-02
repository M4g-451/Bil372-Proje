# Katalog ve lisans taraması

## Model A seçildiğinde

Kullanıcı ticari amaçlı bir proje açıyor ve projeye yalnızca Model A’yı ekliyor. A’nın kendi lisans kaydında ticari kullanıma izin var. Ancak A, Model B’den türemiş ve B’nin eğitiminde Dataset C kullanılmış. C’nin katalog kaydında ticari kullanım kapalı. Bu örnekte diğer ilgili lisans alanları biliniyor ve başka bir uyarı yok.

Kullanıcı **Tara** düğmesine bastığında sonuç ekranında şu bilgiler görünür.

| Sonuç ekranı | Örnekte gösterilecek değer |
|---|---|
| Projenin durumu | Riskli |
| Projeye eklenen model | Model A |
| Uyarıya sebep olan kaynak | Dataset C |
| Bağlantı | Model A, Model B’den türemiş. Model B, Dataset C ile eğitilmiş. |
| Açıklama | Projenin amacı ticari. Dataset C’nin katalog kaydında ticari kullanım kısıtı var. |

Bu örnekte tek bulgu oluşmalı. Veritabanında `bulgu.repo_id` A’yı, `bulgu.sebep_repo_id` C’yi göstermeli. Sorun türü `dataset_celiskisi`. Kullanıcı böylece uyarının A’nın kendi lisansından mı, geçmişindeki bir kaynaktan mı geldiğini görebilir.

## Katalogda ne görünecek?

Keşfet sayfasında model ve dataset’ler ada göre aranabilir, tür, görev ve lisansa göre filtrelenebilir. Model sayfasında kendi lisansı, doğrudan ataları ve eğitiminde kullanılan dataset’ler görünür. Dataset sayfasında veri kümesinin lisansı ve bilinen özellikleri yer alır. Katalogda eksik olan bir izin ekranda “bilinmiyor” olarak gösterilir.

## Tara düğmesine basılınca

1. Proje ekranından gelen `proje_id` ile projenin sahibi, kullanım amacı ve eklenen repolar okunur. Kullanıcı yalnızca kendi projesi için elle tarama başlatabilir. Boş projede “Önce bir model veya dataset ekle” mesajı gösterilir.
2. Her repo önce kendi lisansıyla incelenir. Projeye doğrudan eklenmiş bir dataset varsa bu kontrol onun için de geçerlidir.
3. Eklenen repo bir modelse `soy_agaci` tablosunda `model_id` üzerinden atalarına gidilir. Bir model birden fazla modelden türemişse bütün dallar izlenir. Hem modelin hem de ziyaret edilen her atasının eğitim verileri `model_dataset` üzerinden kontrol edilir.
4. Aynı proje modeli için aynı kaynağa iki farklı yoldan ulaşıldığında aynı tür bulgu bir kez yazılır. Ekranda bağlantıyı açıklayan bir yol göstermek yeterli. Ayrı proje modellerinin aynı kaynaktan etkilenmesi durumunda ikisi de raporda görünür.
5. Sonuç ekranında tarama zamanı, proje durumu, bulgular ve atıf listesi gösterilir. Alternatif arandığında aynı görevi yapan aktif bir model, aynı kullanım amacıyla ve kendi atalarıyla birlikte kontrolden geçirilir. Uygun aday bulunamazsa alternatif alanı boş kalır.

## Hangi durumda hangi uyarı çıkıyor?

Ticari kullanım izni proje amacına bağlıdır. Atıf koşulunu ise akademik ve ticari projelerde aynı şekilde kontrol ediyoruz.

| Durum | Beklenen davranış |
|---|---|
| Ticari projede doğrudan kullanılan reponun veya bir ata modelin ticari kullanım izni kapalı | Kaynağı gösteren bir `ticari_yasak` bulgusu oluştur. |
| Ticari projede modelin eğitim zincirindeki dataset’in ticari kullanım izni kapalı | Kaynağı gösteren bir `dataset_celiskisi` bulgusu oluştur. |
| Kayıtlı bir türetme ilişkisinde ata modelin türev izni kapalı | İlgili ata için `turev_yasak` bulgusu oluştur. |
| Atıf zorunluluğu kayıtlı | Kaynağı atıf listesine ekle ve `atif_gerekli` olarak göster. |
| Uygulanacak bir kural için gereken lisans özelliği bilinmiyor | `belirsiz_lisans` uyarısı göster. |
| Aynı lisansla paylaşma koşulu kayıtlı | Koşulu lisans detayında göster. Mevcut proje kaydında dağıtım biçimi tutulmadığı için ihlal kararı verme. |

İlk üç türden en az bir bulgu varsa proje sonucu **riskli** olur. Yalnızca atıf veya belirsizlik uyarısı varsa **dikkat**, uygulanan kontrollerde bulgu çıkmadıysa **uygun** görünür. Tarama başlamamışsa sonuç boş kalır. Sonuç, o taramada kullanılan katalog bilgisine dayanır.

## Proje ekranıyla bağlantı

- **Girdi:** Proje tarafı kullanım amacını `proje.kullanim_amaci` alanında, eklenen repoları `proje_repo` tablosunda tutar. Tarama bunları `proje_id` ile okur.
- **Başarı:** Tarama, bulgular, `proje.risk_durumu` ve bu taramada ele alınan bekleyen istekler aynı transaction içinde kaydedilir. Proje ekranı tamamlanan taramayı ve risk durumunu gösterir.
- **Hata:** Bekleyen istekler kapatılırken hata oluşursa işlem geri alınır. Önceki proje sonucu korunur ve bekleyen istekler açık kalır.
- **Sonradan değişiklik:** Bir reponun lisansı, sürümü veya soy bilgisi değiştiğinde onu doğrudan veya ataları ve eğitim verileri üzerinden kullanan projeler için yeniden tarama isteği açılır. Örneğin C’nin lisans kaydı değiştiğinde yalnızca A’yı eklemiş proje de etkilenir. Geçmiş sonuç, yeni tarama tamamlanana kadar son taramanın sonucu olarak gösterilir.

## İlk denemede kontrol edilecekler

| Küçük veride yapılan değişiklik | Beklenen sonuç |
|---|---|
| Yukarıdaki A, B ve C örneği aynen kullanılır. | Tek bulgu, kaynak C, proje riskli. |
| Yalnızca proje amacı akademik yapılır. | Ticari kullanıma bağlı C bulgusu kalkar. Örnekte başka uyarı olmadığı için sonuç uygun. |
| Amaç yeniden ticari yapılır, C’nin ticari kullanım alanı bilinmiyor olarak değiştirilir. | Kesin kısıt yerine belirsiz lisans uyarısı, proje dikkat. |
| A’nın ikinci atası da C ile eğitilmiş olarak eklenir. | C’den gelen aynı bulgu A için tekrar yazılmaz. |
| Son adımda, bekleyen istek kapatılırken kontrollü hata oluşturulur. | Yarım tarama veya bulgu kalmaz, proje durumu ve açık istekler değişmez. |
