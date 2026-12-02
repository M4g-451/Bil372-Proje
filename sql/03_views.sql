-- ============================================================================
-- BIL372 Veritabanı Yönetim Sistemleri Dönem Projesi
-- Dosya: sql/03_views.sql (bilProje şemasına %100 uyumlu View'lar)
-- ============================================================================

USE bilProje;

DROP VIEW IF EXISTS vw_kullanici_proje_ozeti;
DROP VIEW IF EXISTS vw_moderator_oneri_kuyrugu;

-- ----------------------------------------------------------------------------
-- 1. vw_kullanici_proje_ozeti
--    Her kullanıcının aktif abonelik paketini, otomatik tarama durumunu
--    (paketten veya aktif ek_hizmetten), proje limitini ve mevcut proje sayısını
--    tek satırda özetler.
-- ----------------------------------------------------------------------------
CREATE VIEW vw_kullanici_proje_ozeti AS
SELECT
    k.kullanici_id,
    k.email,
    k.ad_soyad,
    k.meslek,
    k.kayit_tarihi,
    CASE
        WHEN m.kullanici_id IS NOT NULL THEN 'moderator'
        ELSE 'kullanici'
    END AS rol,
    m.uzmanlik AS moderator_uzmanlik,
    ab.paket_id,
    ab.paket_adi,
    ab.proje_limiti,
    CASE
        WHEN COALESCE(ab.otomatik_tarama, FALSE) = TRUE
          OR COALESCE(eh.ek_otomatik_tarama, 0) > 0 THEN TRUE
        ELSE FALSE
    END AS otomatik_tarama,
    COALESCE(ab.aylik_fiyat, 0.00) AS aylik_fiyat,
    ab.baslangic AS abonelik_baslangic,
    ab.bitis AS abonelik_bitis,
    COALESCE(ps.mevcut_proje_sayisi, 0) AS mevcut_proje_sayisi,
    CASE
        WHEN ab.paket_id IS NULL THEN 0
        WHEN ab.proje_limiti IS NULL THEN NULL
        ELSE GREATEST(ab.proje_limiti - COALESCE(ps.mevcut_proje_sayisi, 0), 0)
    END AS kalan_proje_hakki,
    CASE
        WHEN ab.paket_id IS NULL THEN TRUE
        WHEN ab.proje_limiti IS NULL THEN FALSE
        WHEN COALESCE(ps.mevcut_proje_sayisi, 0) >= ab.proje_limiti THEN TRUE
        ELSE FALSE
    END AS limit_doldu_mu
FROM kullanici k
LEFT JOIN moderator m
       ON m.kullanici_id = k.kullanici_id
LEFT JOIN (
    SELECT
        a.kullanici_id,
        p.paket_id,
        p.ad AS paket_adi,
        p.proje_limiti,
        p.otomatik_tarama,
        p.aylik_fiyat,
        a.baslangic,
        a.bitis
    FROM abonelik a
    JOIN paket p ON p.paket_id = a.paket_id
    WHERE p.tur = 'abonelik'
      AND (a.bitis IS NULL OR a.bitis > CURDATE())
) ab
       ON ab.kullanici_id = k.kullanici_id
LEFT JOIN (
    SELECT
        a.kullanici_id,
        COUNT(*) AS ek_otomatik_tarama
    FROM abonelik a
    JOIN paket p ON p.paket_id = a.paket_id
    WHERE p.tur = 'ek_hizmet'
      AND p.otomatik_tarama = TRUE
      AND (a.bitis IS NULL OR a.bitis > CURDATE())
    GROUP BY a.kullanici_id
) eh
       ON eh.kullanici_id = k.kullanici_id
LEFT JOIN (
    SELECT kullanici_id, COUNT(*) AS mevcut_proje_sayisi
    FROM proje
    GROUP BY kullanici_id
) ps
       ON ps.kullanici_id = k.kullanici_id;

-- ----------------------------------------------------------------------------
-- 2. vw_moderator_oneri_kuyrugu
--    Moderatör onayını bekleyen (durum = 'bekliyor') düzeltme önerilerini
--    repo, mevcut lisans ve yayıncı bilgileriyle birlikte kuyruk olarak sunar.
-- ----------------------------------------------------------------------------
CREATE VIEW vw_moderator_oneri_kuyrugu AS
SELECT
    o.oneri_id,
    o.tarih AS oneri_tarihi,
    o.tur AS oneri_turu,
    o.aciklama,
    o.durum,
    k.kullanici_id AS oneriyi_yapan_id,
    COALESCE(k.ad_soyad, 'Silinmiş Kullanıcı') AS oneriyi_yapan_ad,
    k.email AS oneriyi_yapan_email,
    r.repo_id,
    r.ad AS repo_adi,
    r.tur AS repo_turu,
    r.lisans_kodu AS mevcut_lisans_kodu,
    l.ad AS mevcut_lisans_adi,
    y.ad AS yayinci_adi,
    TIMESTAMPDIFF(HOUR, o.tarih, NOW()) AS bekleme_saati
FROM oneri o
JOIN repo r
  ON r.repo_id = o.repo_id
LEFT JOIN kullanici k
       ON k.kullanici_id = o.kullanici_id
LEFT JOIN lisans l
       ON l.lisans_kodu = r.lisans_kodu
LEFT JOIN yayinci y
       ON y.yayinci_id = r.yayinci_id
WHERE o.durum = 'bekliyor';
