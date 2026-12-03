# BIL372 (ÖAS) — EER Diyagramı, İlişkisel Şema ve Normalizasyon Analizi (`bilProje`)

Bu belge, ÖAS sorumluluk alanı (Kullanıcı, Abonelik, Proje ve Moderasyon) için ortak `tablolar.sql` şemasına %100 uyumlu olarak ve ekip arkadaşının `python/docs/diyagram/` çizimleriyle **aynı görsel stilde** (beyaz arka plan, `#246854` yeşil çerçeveler, `#51655c` düz çizgiler, kesikli sınır varlıkları `REPO`/`TARAMA` ve üçgen `kısmi` alt sınıf) hazırlanmıştır.

### Yüksek Çözünürlüklü Çıktılar (`docs/diyagram/`)
- **ÖAS EER Diyagramı:** `docs/diyagram/öas_eer.dot` · `docs/diyagram/öas_eer.svg` · `docs/diyagram/öas_eer.pdf`
- **ÖAS İlişkisel Şema:** `docs/diyagram/öas_iliskisel.dot` · `docs/diyagram/öas_iliskisel.svg` · `docs/diyagram/öas_iliskisel.pdf`

---

## 1. ÖAS Bölümü: Kullanıcı, Abonelik, Proje ve Moderasyon EER Diyagramı

![ÖAS EER Diyagramı](diyagram/öas_eer.svg)

*(Alternatif düzenlenebilir Mermaid sürümü — aynı renk paletiyle):*

```mermaid
flowchart TD
    KULLANICI["KULLANICI (PK: kullanici_id, UK: email)"]
    MODERATOR["MODERATÖR (PK/FK: kullanici_id)"]
    PAKET["PAKET (PK: paket_id, UK: ad)"]
    KULLANICI_LOG["KULLANICI_LOG (PK: log_id)"]
    PROJE["PROJE (PK: proje_id)"]
    ONERI["ÖNERİ (PK: oneri_id)"]
    DEGISIKLIK["DEĞİŞİKLİK_GEÇMİŞİ (PK: degisiklik_id)"]
    TARAMA_ISTEGI["TARAMA_İSTEĞİ (PK: istek_id)"]
    REPO["REPO (Katalog Sınır Varlığı)"]
    TARAMA["TARAMA (Tarama Sınır Varlığı)"]

    SP_MOD(("kısmi / IS-A"))

    R_ABONE{"ABONELİK (başlangıç, bitiş)"}
    R_LOG_K{"hareket üretir"}
    R_LOG_R{"ilgili repo"}
    R_PROJE{"oluşturur"}
    R_PR{"PROJE_REPO (eklenme_tarihi)"}
    R_ONERI_K{"önerir"}
    R_ONERI_M{"değerlendirir"}
    R_ONERI_R{"hedef repo"}
    R_DEG_O{"kaynak olur"}
    R_DEG_R{"geçmiş tutar"}
    R_TI_P{"tarama ister"}
    R_TI_R{"değişen repo"}
    R_TI_D{"tetikler"}
    R_TI_T{"kapatır"}

    KULLANICI --- SP_MOD --- MODERATOR
    KULLANICI ---|"0..N"| R_ABONE ---|"0..N"| PAKET
    KULLANICI ---|"1"| R_LOG_K ---|"0..N"| KULLANICI_LOG
    REPO ---|"0..1"| R_LOG_R ---|"0..N"| KULLANICI_LOG
    KULLANICI ---|"1"| R_PROJE ---|"0..N"| PROJE
    PROJE ---|"0..N"| R_PR ---|"0..N"| REPO
    KULLANICI ---|"0..1"| R_ONERI_K ---|"0..N"| ONERI
    MODERATOR ---|"0..1"| R_ONERI_M ---|"0..N"| ONERI
    REPO ---|"1"| R_ONERI_R ---|"0..N"| ONERI
    ONERI ---|"0..1"| R_DEG_O ---|"0..N"| DEGISIKLIK
    REPO ---|"1"| R_DEG_R ---|"0..N"| DEGISIKLIK
    PROJE ---|"1"| R_TI_P ---|"0..N"| TARAMA_ISTEGI
    REPO ---|"1"| R_TI_R ---|"0..N"| TARAMA_ISTEGI
    DEGISIKLIK ---|"0..1"| R_TI_D ---|"0..N"| TARAMA_ISTEGI
    TARAMA ---|"0..1"| R_TI_T ---|"0..N"| TARAMA_ISTEGI

    classDef entity fill:#ffffff,stroke:#246854,stroke-width:2px,color:#111827
    classDef boundary fill:#f7faf8,stroke:#246854,stroke-width:2px,stroke-dasharray: 5 5,color:#111827
    classDef rel fill:#edf5f2,stroke:#246854,stroke-width:1.5px,color:#111827
    classDef spec fill:#dbe9e3,stroke:#246854,stroke-width:2px,color:#111827

    class KULLANICI,MODERATOR,PAKET,KULLANICI_LOG,PROJE,ONERI,DEGISIKLIK,TARAMA_ISTEGI entity
    class REPO,TARAMA boundary
    class R_ABONE,R_LOG_K,R_LOG_R,R_PROJE,R_PR,R_ONERI_K,R_ONERI_M,R_ONERI_R,R_DEG_O,R_DEG_R,R_TI_P,R_TI_R,R_TI_D,R_TI_T rel
    class SP_MOD spec
```

---

## 2. ÖAS Bölümü: İlişkisel Şema Diyagramı

![ÖAS İlişkisel Şema](diyagram/öas_iliskisel.svg)

---

## 3. Anahtarlar ve Normalizasyon Özeti (ÖAS — 3NF / BCNF)

| Tablo | Birincil Anahtar (PK) | Aday / Tekil Anahtar | Fonksiyonel Bağımlılıklar | Normal Form |
|---|---|---|---|---|
| `kullanici` | `kullanici_id` | `email` (UNIQUE) | `kullanici_id → {email, ad_soyad, meslek, kayit_tarihi}`; `email → kullanici_id` | **BCNF** |
| `moderator` | `kullanici_id` (FK) | — | `kullanici_id → {uzmanlik, atanma_tarihi}` | **BCNF** |
| `paket` | `paket_id` | `ad` (UNIQUE) | `paket_id → {ad, tur, proje_limiti, otomatik_tarama, aylik_fiyat}` | **BCNF** |
| `abonelik` | `(kullanici_id, paket_id, baslangic)` | — | `(kullanici_id, paket_id, baslangic) → bitis` | **BCNF** |
| `kullanici_log` | `log_id` | — | `log_id → {kullanici_id, repo_id, islem, tarih}` | **BCNF** |
| `proje` | `proje_id` | — | `proje_id → {kullanici_id, ad, kullanim_amaci, risk_durumu, olusturma_tarihi}` | **BCNF** |
| `proje_repo` | `(proje_id, repo_id)` | — | `(proje_id, repo_id) → eklenme_tarihi` | **BCNF** |
| `oneri` | `oneri_id` | — | `oneri_id → {kullanici_id, repo_id, moderator_id, tur, aciklama, durum, tarih}` | **BCNF** |
| `degisiklik_gecmisi` | `degisiklik_id` | — | `degisiklik_id → {repo_id, oneri_id, alan, eski_deger, yeni_deger, kaynak, tarih}` | **BCNF** |
| `tarama_istegi` | `istek_id` | — | `istek_id → {proje_id, repo_id, degisiklik_id, sebep, aciklama, olusturan, tarih, durum, tarama_id}` | **BCNF** |
