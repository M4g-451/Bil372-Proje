# BIL372 (ÖAS) — EER Diyagramı, İlişkisel Şema ve Normalizasyon Analizi (`bilProje`)

Bu belge, ÖAS sorumluluk alanı (**Kullanıcı, Abonelik, Proje ve Moderasyon**) için ortak `tablolar.sql` (`bilProje`) şemasına %100 uyumlu olarak ve ekip arkadaşının `python/docs/diyagram/` çizimleriyle aynı Graphviz stilinde hazırlanmıştır.

### Yüksek Çözünürlüklü Çıktılar (`docs/diyagram/`)
- **ÖAS EER Diyagramı:** `docs/diyagram/öas_eer.dot` · `docs/diyagram/öas_eer.svg` · `docs/diyagram/öas_eer.pdf`
- **ÖAS İlişkisel Şema:** `docs/diyagram/öas_iliskisel.dot` · `docs/diyagram/öas_iliskisel.svg` · `docs/diyagram/öas_iliskisel.pdf`

---

## 1. ÖAS EER Diyagramı (Kullanıcı, Abonelik, Proje ve Moderasyon)

![ÖAS EER Diyagramı](diyagram/öas_eer.svg)

**EER Tasarım Kararları:**
- **Kısmi Alt Sınıf (`IS-A`, üçgen `kısmi`):** Her moderatör aynı zamanda bir kullanıcıdır (`MODERATÖR ⊆ KULLANICI`), ancak her kullanıcı moderatör olmak zorunda değildir. `uzmanlik` ve `atanma_tarihi` yalnızca moderatörlerde dolu olduğu için ayrı alt sınıf tablosuna alınmıştır.
- **Çoktan Çoğa (M:N) İlişkiler:** `ABONELİK(kullanici_id, paket_id, baslangic, bitis)` bir kullanıcının aynı paketi farklı tarihlerde tekrar alabilmesini; `PROJE_REPO(proje_id, repo_id, eklenme_tarihi)` ise aynı projeye aynı reponun iki kez eklenmesini engellemeyi sağlar.
- **Kesikli Sınır Varlıkları (`REPO`, `TARAMA`):** Katalog ve tarama bölümüne ait bu iki varlık yalnızca yabancı anahtar bağlantı noktalarını göstermek amacıyla kesikli çerçeveyle verilmiştir.

---

## 2. ÖAS İlişkisel Şema Diyagramı

![ÖAS İlişkisel Şema](diyagram/öas_iliskisel.svg)

---

## 3. Anahtarlar, Fonksiyonel Bağımlılıklar ve Normalizasyon (1NF → 2NF → 3NF → BCNF)

### 3.1. Tablolar, Aday Anahtarlar ve Fonksiyonel Bağımlılıklar

| Tablo | Birincil Anahtar (PK) | Diğer Aday Anahtarlar | Yabancı Anahtarlar (Silme Kuralı) | Önemsiz Olmayan Fonksiyonel Bağımlılıklar | Normal Form |
|---|---|---|---|---|---|
| `kullanici` | `kullanici_id` | `email` (`UNIQUE`) | — | `kullanici_id → {email, ad_soyad, meslek, kayit_tarihi}`; `email → {kullanici_id, ad_soyad, meslek, kayit_tarihi}` | **BCNF** |
| `moderator` | `kullanici_id` | — | `kullanici_id → kullanici` (`CASCADE`) | `kullanici_id → {uzmanlik, atanma_tarihi}` | **BCNF** |
| `paket` | `paket_id` | `ad` (`UNIQUE`) | — | `paket_id → {ad, tur, proje_limiti, otomatik_tarama, aylik_fiyat}`; `ad → {paket_id, tur, proje_limiti, otomatik_tarama, aylik_fiyat}` | **BCNF** |
| `abonelik` | `(kullanici_id, paket_id, baslangic)` | — | `kullanici_id → kullanici` (`CASCADE`); `paket_id → paket` (`RESTRICT`) | `(kullanici_id, paket_id, baslangic) → bitis` | **BCNF** |
| `kullanici_log` | `log_id` | — | `kullanici_id → kullanici` (`CASCADE`); `repo_id → repo` (`SET NULL`) | `log_id → {kullanici_id, repo_id, islem, tarih}` | **BCNF** |
| `proje` | `proje_id` | — | `kullanici_id → kullanici` (`CASCADE`) | `proje_id → {kullanici_id, ad, kullanim_amaci, risk_durumu, olusturma_tarihi}` | **BCNF** |
| `proje_repo` | `(proje_id, repo_id)` | — | `proje_id → proje` (`CASCADE`); `repo_id → repo` (`RESTRICT`) | `(proje_id, repo_id) → eklenme_tarihi` | **BCNF** |
| `oneri` | `oneri_id` | — | `kullanici_id → kullanici` (`SET NULL`); `repo_id → repo` (`CASCADE`); `moderator_id → moderator` (`SET NULL`) | `oneri_id → {kullanici_id, repo_id, moderator_id, tur, aciklama, durum, tarih}` | **BCNF** |
| `degisiklik_gecmisi` | `degisiklik_id` | — | `repo_id → repo` (`CASCADE`); `oneri_id → oneri` (`SET NULL`) | `degisiklik_id → {repo_id, oneri_id, alan, eski_deger, yeni_deger, kaynak, tarih}` | **BCNF** |
| `tarama_istegi` | `istek_id` | — | `proje_id → proje` (`CASCADE`); `repo_id → repo` (`CASCADE`); `degisiklik_id → degisiklik_gecmisi` (`SET NULL`); `tarama_id → tarama` (`SET NULL`) | `istek_id → {proje_id, repo_id, degisiklik_id, sebep, aciklama, olusturan, tarih, durum, tarama_id}` | **BCNF** |

### 3.2. Normal Form Doğrulaması

- **1NF (Birinci Normal Form — Atomiklik):** Tüm tablolarda her sütun tek ve bölünemez bir değer taşır; tekrarlayan grup veya çok değerli öznitelik yoktur. Bir projede kullanılan birden fazla model/dataset tek hücrede liste olarak tutulmak yerine `proje_repo` satırlarına, bir kullanıcının abonelik geçmişi ise `abonelik` satırlarına ayrılmıştır.
- **2NF (İkinci Normal Form — Kısmi Bağımlılık Yok):** Tek sütunlu PK'ya sahip 8 tablo (`kullanici`, `moderator`, `paket`, `kullanici_log`, `proje`, `oneri`, `degisiklik_gecmisi`, `tarama_istegi`) doğal olarak 2NF'dedir. Bileşik PK'ya sahip iki tabloda da kısmi bağımlılık yoktur:
  - `abonelik(kullanici_id, paket_id, baslangic)` tablosunda anahtar dışı tek sütun olan `bitis`, ne tek başına kullanıcıya ne tek başına pakete bağlıdır; yalnızca üçlü anahtarın tamamıyla belirlenir.
  - `proje_repo(proje_id, repo_id)` tablosunda `eklenme_tarihi`, yalnızca ilgili proje ile reponun birlikte oluşturduğu bileşik anahtara tam bağımlıdır.
- **3NF (Üçüncü Normal Form — Geçişli Bağımlılık Yok):** Hiçbir anahtar dışı sütun, başka bir anahtar dışı sütun üzerinden birincil anahtara bağlı değildir:
  - `proje_limiti`, `otomatik_tarama` ve `aylik_fiyat` alanları `kullanici` veya `abonelik` içinde tutulmaz; yalnızca `paket` tablosundadır (aksi halde `kullanici_id → paket_id → proje_limiti` geçişli bağımlılığı oluşurdu).
  - Moderatörlük bilgileri (`uzmanlik`, `atanma_tarihi`) `kullanici` tablosundan ayrılıp `moderator` alt sınıfına alınmıştır.
  - Projenin yeniden taranması gerekip gerekmediği `proje` tablosunda türetilmiş bir sütun olarak tekrarlanmaz; `tarama_istegi` (`durum = 'bekliyor'`) üzerinden sorgulanır.
- **BCNF (Boyce-Codd Normal Form):** Yukarıdaki 10 tablonun tamamında her önemsiz olmayan fonksiyonel bağımlılığın (`X → Y`) belirleyicisi (`X`) ilgili tablonun bir **süper anahtarıdır** (`kullanici` için `kullanici_id` veya `email`, `paket` için `paket_id` veya `ad`, diğerlerinde ilgili PK). Dolayısıyla ÖAS kapsamındaki tüm tablolar **BCNF** (ve otomatik olarak 3NF) koşulunu eksiksiz sağlar.

### 3.3. Önlenen Veri Anomalileri

| Anomali Türü | Kötü Tasarımda Ne Olurdu? | Bu Şemada Nasıl Önlendi? |
|---|---|---|
| **Ekleme Anomalisi (Insertion)** | `paket` bilgileri `abonelik` içinde tutulsa, henüz kimsenin satın almadığı yeni bir paket sisteme eklenemezdi. | `paket` ayrı tablodur; sıfır aboneliği olan paket bağımsız tanımlanır. |
| **Güncelleme Anomalisi (Update)** | `proje_limiti` veya `aylik_fiyat` her kullanıcının satırında kopyalansa, fiyat/limit değişiminde yüzlerce satırın güncellenmesi gerekir ve tutarsızlık riski doğardı. | Paket özellikleri yalnızca `paket` tablosunda tek satırda güncellenir; tüm aktif abonelikler anında güncel limiti görür. |
| **Silme Anomalisi (Deletion)** | Bir kullanıcı öneriyi gönderdikten sonra hesabını silse ve öneri kullanıcı tablosuna gömülü olsa, katalog değişiklik kanıtı kaybolurdu. | `oneri.kullanici_id` ve `oneri.moderator_id` için `ON DELETE SET NULL` kullanılarak denetim izi ve `degisiklik_gecmisi` korunur. |
