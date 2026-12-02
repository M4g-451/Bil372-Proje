-- ============================================================================
-- BIL372 Veritabanı Yönetim Sistemleri Dönem Projesi
-- Dosya: sql/06_analitik_sorgular.sql (İlk 2 Karmaşık Analitik Sorgu - bilProje)
-- Gereksinimler: En az 3 tablo JOIN + Subquery + GROUP BY / HAVING + Window Function
-- ============================================================================

USE bilProje;

-- ============================================================================
-- SORGU 1: Proje Kullanımı ve Kullanıcı Hareketleri Analizi
-- Tablolar (5): kullanici, proje, proje_repo, repo, kullanici_log
-- ============================================================================
SELECT
    k.kullanici_id,
    k.ad_soyad,
    k.meslek,
    p.kullanim_amaci,
    COUNT(DISTINCT p.proje_id) AS proje_sayisi,
    COUNT(DISTINCT r.repo_id)  AS kullanilan_benzersiz_repo,
    COUNT(DISTINCT kl.log_id)  AS ilgili_log_sayisi,
    ROUND(AVG(r.indirme_sayisi), 0) AS ort_repo_indirme,
    RANK() OVER (
        PARTITION BY p.kullanim_amaci
        ORDER BY COUNT(DISTINCT kl.log_id) DESC, COUNT(DISTINCT r.repo_id) DESC
    ) AS amac_ici_aktivite_sirasi,
    SUM(COUNT(DISTINCT kl.log_id)) OVER (
        PARTITION BY p.kullanim_amaci
    ) AS amac_grubu_toplam_log
FROM kullanici k
JOIN proje p
  ON p.kullanici_id = k.kullanici_id
JOIN proje_repo pr
  ON pr.proje_id = p.proje_id
JOIN repo r
  ON r.repo_id = pr.repo_id
JOIN kullanici_log kl
  ON kl.kullanici_id = k.kullanici_id
 AND kl.repo_id = r.repo_id
WHERE kl.islem IN ('tarama_baslatma', 'projeye_ekle', 'repo_goruntule')
  AND kl.tarih >= DATE_SUB(NOW(), INTERVAL 180 DAY)
GROUP BY
    k.kullanici_id,
    k.ad_soyad,
    k.meslek,
    p.kullanim_amaci
HAVING COUNT(DISTINCT kl.log_id) > (
    SELECT AVG(kul_log_sayisi)
    FROM (
        SELECT
            kl2.kullanici_id,
            COUNT(*) AS kul_log_sayisi
        FROM kullanici_log kl2
        WHERE kl2.islem IN ('tarama_baslatma', 'projeye_ekle', 'repo_goruntule')
          AND kl2.tarih >= DATE_SUB(NOW(), INTERVAL 180 DAY)
        GROUP BY kl2.kullanici_id
    ) AS ort_aktivite
) * 0.05
ORDER BY
    p.kullanim_amaci,
    amac_ici_aktivite_sirasi ASC
LIMIT 30;


-- ============================================================================
-- SORGU 2: Bekleyen Tarama İstekleri ve Abonelik Paketleri Analizi
-- Tablolar (5): tarama_istegi, proje, kullanici, abonelik, paket
-- ============================================================================
SELECT
    pk.paket_id,
    pk.ad AS paket_adi,
    pk.otomatik_tarama,
    p.kullanim_amaci,
    k.kullanici_id,
    k.ad_soyad,
    COUNT(DISTINCT p.proje_id) AS bekleyen_proje_sayisi,
    COUNT(ti.istek_id)         AS bekleyen_istek_sayisi,
    MIN(ti.tarih)              AS en_eski_istek_tarihi,
    DENSE_RANK() OVER (
        PARTITION BY pk.paket_id
        ORDER BY COUNT(ti.istek_id) DESC, MIN(ti.tarih) ASC
    ) AS paket_ici_oncelik_sirasi,
    SUM(COUNT(ti.istek_id)) OVER (
        PARTITION BY pk.paket_id
    ) AS paket_toplam_bekleyen_istek,
    COUNT(*) OVER (
        PARTITION BY pk.paket_id
    ) AS paketteki_yogun_kullanici_sayisi
FROM tarama_istegi ti
JOIN proje p
  ON p.proje_id = ti.proje_id
JOIN kullanici k
  ON k.kullanici_id = p.kullanici_id
JOIN abonelik a
  ON a.kullanici_id = k.kullanici_id
 AND (a.bitis IS NULL OR a.bitis > CURDATE())
JOIN paket pk
  ON pk.paket_id = a.paket_id
 AND pk.tur = 'abonelik'
WHERE ti.durum = 'bekliyor'
  AND ti.tarih >= DATE_SUB(NOW(), INTERVAL 120 DAY)
GROUP BY
    pk.paket_id,
    pk.ad,
    pk.otomatik_tarama,
    p.kullanim_amaci,
    k.kullanici_id,
    k.ad_soyad
HAVING COUNT(ti.istek_id) > (
    SELECT AVG(paket_kul_sayisi)
    FROM (
        SELECT
            a2.paket_id,
            p2.kullanici_id,
            COUNT(ti2.istek_id) AS paket_kul_sayisi
        FROM tarama_istegi ti2
        JOIN proje p2
          ON p2.proje_id = ti2.proje_id
        JOIN abonelik a2
          ON a2.kullanici_id = p2.kullanici_id
         AND (a2.bitis IS NULL OR a2.bitis > CURDATE())
        JOIN paket pk2
          ON pk2.paket_id = a2.paket_id
         AND pk2.tur = 'abonelik'
        WHERE ti2.durum = 'bekliyor'
          AND ti2.tarih >= DATE_SUB(NOW(), INTERVAL 120 DAY)
        GROUP BY a2.paket_id, p2.kullanici_id
    ) AS paket_ort
    WHERE paket_ort.paket_id = pk.paket_id
)
ORDER BY
    pk.paket_id,
    paket_ici_oncelik_sirasi ASC
LIMIT 30;
