# BIL372 (ÖAS) — EER Diyagramı ve Normalizasyon Analizi (`bilProje`)

Bu belge, ÖAS sorumluluk alanı için ortak `tablolar.sql` şemasına (%100 birebir) uygun olarak klasik **Chen / Elmasri-Navathe EER notasyonunda** (varlıklar dikdörtgen, ilişkiler baklava kutusu, alt sınıflar daire, uçlarda şekil olmadan yalnızca `1`, `N`, `M`) hazırlanmıştır.

> [!TIP]
> Word/PDF raporuna yüksek çözünürlüklü PNG/SVG olarak eklemek için aşağıdaki `mermaid` kodlarını [mermaid.live](https://mermaid.live) veya **draw.io** (`Arrange → Insert → Advanced → Mermaid`) üzerinden dışa aktarabilirsiniz.

---

## 1. ÖAS Bölümü: Kullanıcı, Abonelik, Proje ve Moderasyon EER Diyagramı

```mermaid
flowchart TD
    KULLANICI["KULLANICI (PK: kullanici_id, UK: email)"]
    MODERATOR["MODERATOR (PK/FK: kullanici_id)"]
    PAKET["PAKET (PK: paket_id, UK: ad)"]
    KULLANICI_LOG["KULLANICI_LOG (PK: log_id)"]
    PROJE["PROJE (PK: proje_id)"]
    ONERI["ONERI (PK: oneri_id)"]
    DEGISIKLIK["DEGISIKLIK_GECMISI (PK: degisiklik_id)"]
    TARAMA_ISTEGI["TARAMA_ISTEGI (PK: istek_id)"]
    REPO["REPO (PK: repo_id — Katalog Koprusu)"]

    SP_MOD(("IS-A / kismi"))

    R_ABONE{"ABONELIK (baslangic, bitis)"}
    R_LOG_K{"hareket uretir"}
    R_LOG_R{"log hedefi"}
    R_PROJE{"olusturur"}
    R_PR{"PROJE_REPO (eklenme_tarihi)"}
    R_ONERI_K{"gonderir"}
    R_ONERI_M{"degerlendirir"}
    R_ONERI_R{"onerilen repo"}
    R_DEG_O{"kaynak olur"}
    R_DEG_R{"gecmis tutar"}
    R_TI_P{"tarama ister"}
    R_TI_R{"degisen repo"}
    R_TI_D{"tetikler"}

    KULLANICI --- SP_MOD --- MODERATOR

    KULLANICI ---|"M"| R_ABONE ---|"N"| PAKET

    KULLANICI ---|"1"| R_LOG_K ---|"N"| KULLANICI_LOG
    REPO ---|"1"| R_LOG_R ---|"N"| KULLANICI_LOG

    KULLANICI ---|"1"| R_PROJE ---|"N"| PROJE
    PROJE ---|"M"| R_PR ---|"N"| REPO

    KULLANICI ---|"1"| R_ONERI_K ---|"N"| ONERI
    MODERATOR ---|"1"| R_ONERI_M ---|"N"| ONERI
    REPO ---|"1"| R_ONERI_R ---|"N"| ONERI

    ONERI ---|"1"| R_DEG_O ---|"N"| DEGISIKLIK
    REPO ---|"1"| R_DEG_R ---|"N"| DEGISIKLIK

    PROJE ---|"1"| R_TI_P ---|"N"| TARAMA_ISTEGI
    REPO ---|"1"| R_TI_R ---|"N"| TARAMA_ISTEGI
    DEGISIKLIK ---|"1"| R_TI_D ---|"N"| TARAMA_ISTEGI

    classDef entity fill:#1e293b,stroke:#60a5fa,stroke-width:2px,color:#f8fafc
    classDef rel fill:#312e81,stroke:#a78bfa,stroke-width:2px,color:#f5f3ff
    classDef spec fill:#0f766e,stroke:#2dd4bf,stroke-width:2px,color:#f0fdfa

    class KULLANICI,MODERATOR,PAKET,KULLANICI_LOG,PROJE,ONERI,DEGISIKLIK,TARAMA_ISTEGI,REPO entity
    class R_ABONE,R_LOG_K,R_LOG_R,R_PROJE,R_PR,R_ONERI_K,R_ONERI_M,R_ONERI_R,R_DEG_O,R_DEG_R,R_TI_P,R_TI_R,R_TI_D rel
    class SP_MOD spec
```

---

## 2. Anahtarlar ve Normalizasyon Özeti (ÖAS — 3NF / BCNF)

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
