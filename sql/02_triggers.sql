-- ============================================================================
-- BIL372 Veritabanı Yönetim Sistemleri Dönem Projesi
-- Dosya: sql/02_triggers.sql (bilProje şemasına %100 uyumlu Trigger'lar)
-- ============================================================================

USE bilProje;

DROP TRIGGER IF EXISTS trg_yeni_kullanici_ucretsiz_paket;
DROP TRIGGER IF EXISTS trg_tek_aktif_abonelik;
DROP TRIGGER IF EXISTS trg_tek_aktif_abonelik_upd;
DROP TRIGGER IF EXISTS trg_proje_limit_kontrol;
DROP TRIGGER IF EXISTS trg_proje_amac_degisimi;

DELIMITER $$

-- ----------------------------------------------------------------------------
-- 1. Yeni üyeye otomatik Ücretsiz abonelik paketi (limit 3) atanması
-- ----------------------------------------------------------------------------
CREATE TRIGGER trg_yeni_kullanici_ucretsiz_paket
AFTER INSERT ON kullanici
FOR EACH ROW
BEGIN
    DECLARE v_ucretsiz_paket_id INT DEFAULT NULL;

    SELECT paket_id
      INTO v_ucretsiz_paket_id
      FROM paket
     WHERE tur = 'abonelik'
       AND aylik_fiyat = 0
     ORDER BY paket_id ASC
     LIMIT 1;

    IF v_ucretsiz_paket_id IS NOT NULL THEN
        INSERT INTO abonelik (kullanici_id, paket_id, baslangic, bitis)
        VALUES (NEW.kullanici_id, v_ucretsiz_paket_id, CURDATE(), NULL);
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- 2. Aynı türde (abonelik / ek_hizmet) aynı anda birden fazla aktif aboneliği
--    engelleme (INSERT). Aktif tanımı: bitis IS NULL OR bitis > CURDATE()
-- ----------------------------------------------------------------------------
CREATE TRIGGER trg_tek_aktif_abonelik
BEFORE INSERT ON abonelik
FOR EACH ROW
BEGIN
    DECLARE v_yeni_tur     VARCHAR(20) DEFAULT NULL;
    DECLARE v_aktif_sayisi INT DEFAULT 0;

    IF NEW.bitis IS NULL OR NEW.bitis > CURDATE() THEN
        SELECT tur
          INTO v_yeni_tur
          FROM paket
         WHERE paket_id = NEW.paket_id;

        SELECT COUNT(*)
          INTO v_aktif_sayisi
          FROM abonelik a
          JOIN paket p ON p.paket_id = a.paket_id
         WHERE a.kullanici_id = NEW.kullanici_id
           AND p.tur = v_yeni_tur
           AND (a.bitis IS NULL OR a.bitis > CURDATE());

        IF v_aktif_sayisi > 0 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Kullanicinin bu turde zaten aktif bir aboneligi bulunmaktadir. Once mevcut aktif abonelik kapatilmalidir.';
        END IF;
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- 2b. Güncelleme ile aynı türde 2. aktif abonelik oluşmasını engelleme (UPDATE)
-- ----------------------------------------------------------------------------
CREATE TRIGGER trg_tek_aktif_abonelik_upd
BEFORE UPDATE ON abonelik
FOR EACH ROW
BEGIN
    DECLARE v_yeni_tur     VARCHAR(20) DEFAULT NULL;
    DECLARE v_aktif_sayisi INT DEFAULT 0;

    IF (NEW.bitis IS NULL OR NEW.bitis > CURDATE())
       AND NOT (OLD.bitis IS NULL OR OLD.bitis > CURDATE()) THEN

        SELECT tur
          INTO v_yeni_tur
          FROM paket
         WHERE paket_id = NEW.paket_id;

        SELECT COUNT(*)
          INTO v_aktif_sayisi
          FROM abonelik a
          JOIN paket p ON p.paket_id = a.paket_id
         WHERE a.kullanici_id = NEW.kullanici_id
           AND p.tur = v_yeni_tur
           AND (a.bitis IS NULL OR a.bitis > CURDATE())
           AND NOT (
               a.kullanici_id = OLD.kullanici_id
               AND a.paket_id = OLD.paket_id
               AND a.baslangic = OLD.baslangic
           );

        IF v_aktif_sayisi > 0 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Guncelleme engellendi: Kullanicinin bu turde baska bir aktif aboneligi bulunmaktadir.';
        END IF;
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- 3. Proje açarken aktif abonelik paket limitini kontrol etme
--    Sadece tur = 'abonelik' paketindeki proje_limiti baz alınır (ek_hizmet
--    proje limitini geçersiz kılmaz). Paket düşürmede mevcut projeler silinmez
--    ancak limit altına inene kadar yeni proje açılması engellenir.
-- ----------------------------------------------------------------------------
CREATE TRIGGER trg_proje_limit_kontrol
BEFORE INSERT ON proje
FOR EACH ROW
BEGIN
    DECLARE v_aktif_var    INT DEFAULT 0;
    DECLARE v_proje_limiti INT DEFAULT NULL;
    DECLARE v_mevcut_proje INT DEFAULT 0;
    DECLARE v_hata_mesaji  VARCHAR(255);

    SELECT COUNT(*), MAX(p.proje_limiti)
      INTO v_aktif_var, v_proje_limiti
      FROM abonelik a
      JOIN paket p ON p.paket_id = a.paket_id
     WHERE a.kullanici_id = NEW.kullanici_id
       AND p.tur = 'abonelik'
       AND (a.bitis IS NULL OR a.bitis > CURDATE());

    IF v_aktif_var = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Aktif abonelik bulunamadi. Yeni proje acmak icin aktif bir abonelik paketine sahip olmalisiniz.';
    END IF;

    IF v_proje_limiti IS NOT NULL THEN
        SELECT COUNT(*)
          INTO v_mevcut_proje
          FROM proje
         WHERE kullanici_id = NEW.kullanici_id;

        IF v_mevcut_proje >= v_proje_limiti THEN
            SET v_hata_mesaji = CONCAT(
                'Paket proje limitine ulasildi (',
                v_mevcut_proje, '/', v_proje_limiti,
                '). Yeni proje acmak icin paketinizi yukseltin veya mevcut bir projeyi silin.'
            );
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = v_hata_mesaji;
        END IF;
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- 4. Projenin kullanim_amaci değiştiğinde projedeki her repo için otomatik
--    tarama_istegi açılması (tarama_istegi.repo_id NOT NULL kısıtına uyumlu)
-- ----------------------------------------------------------------------------
CREATE TRIGGER trg_proje_amac_degisimi
AFTER UPDATE ON proje
FOR EACH ROW
BEGIN
    IF OLD.kullanim_amaci <> NEW.kullanim_amaci THEN
        INSERT INTO tarama_istegi (
            proje_id,
            repo_id,
            degisiklik_id,
            sebep,
            aciklama,
            olusturan,
            tarih,
            durum,
            tarama_id
        )
        SELECT
            NEW.proje_id,
            pr.repo_id,
            NULL,
            'lisans_degisti',
            CONCAT(
                'Proje kullanim amaci ',
                OLD.kullanim_amaci,
                ' -> ',
                NEW.kullanim_amaci,
                ' olarak degistirildi. Yeniden lisans taramasi gerekli.'
            ),
            'trigger',
            NOW(),
            'bekliyor',
            NULL
        FROM proje_repo pr
        WHERE pr.proje_id = NEW.proje_id;
    END IF;
END$$

DELIMITER ;
