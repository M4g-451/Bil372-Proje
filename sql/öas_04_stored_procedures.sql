-- ============================================================================
-- BIL372 Veritabanı Yönetim Sistemleri Dönem Projesi
-- Dosya: sql/öas_04_stored_procedures.sql (ÖAS — bilProje Transaction Güvenli SP'ler)
-- Not: pyodbc üzerinden CALL sp_... ile doğrudan çağrılır (ORM kullanılmaz).
-- ============================================================================

USE bilProje;

DROP PROCEDURE IF EXISTS sp_kullanici_kayit;
DROP PROCEDURE IF EXISTS sp_paket_satin_al;
DROP PROCEDURE IF EXISTS sp_proje_olustur;
DROP PROCEDURE IF EXISTS sp_projeye_repo_ekle;
DROP PROCEDURE IF EXISTS sp_oneri_degerlendir;

DELIMITER $$

-- ----------------------------------------------------------------------------
-- 1. sp_kullanici_kayit
--    Yeni kullanıcı oluşturur; trg_yeni_kullanici_ucretsiz_paket otomatik
--    olarak Ücretsiz abonelik paketini (limit 3) başlatır.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE sp_kullanici_kayit(
    IN  p_email        VARCHAR(100),
    IN  p_ad_soyad     VARCHAR(100),
    IN  p_meslek       ENUM('ogrenci', 'gelistirici', 'akademisyen'),
    OUT p_kullanici_id INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    INSERT INTO kullanici (email, ad_soyad, meslek, kayit_tarihi)
    VALUES (p_email, p_ad_soyad, p_meslek, NOW());

    SET p_kullanici_id = LAST_INSERT_ID();

    COMMIT;
END$$

-- ----------------------------------------------------------------------------
-- 2. sp_paket_satin_al
--    Aynı türdeki (abonelik / ek_hizmet) mevcut aktif aboneliği kapatır ve
--    yeni paketi başlatır.
--    Not: tablolar.sql'deki CHECK (bitis IS NULL OR bitis > baslangic) ve
--    PK (kullanici_id, paket_id, baslangic DATE) kısıtlarıyla %100 uyumludur.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE sp_paket_satin_al(
    IN p_kullanici_id  INT,
    IN p_yeni_paket_id INT,
    IN p_sure_gun      INT
)
BEGIN
    DECLARE v_paket_turu     VARCHAR(20) DEFAULT NULL;
    DECLARE v_paket_fiyat    DECIMAL(8,2) DEFAULT 0;
    DECLARE v_bugun          DATE;
    DECLARE v_yeni_bitis     DATE DEFAULT NULL;
    DECLARE v_eski_paket_id  INT DEFAULT NULL;
    DECLARE v_eski_baslangic DATE DEFAULT NULL;
    DECLARE v_kaydir_gun     INT DEFAULT 1;
    DECLARE v_cakisma        INT DEFAULT 0;
    DECLARE v_mevcut_bugun   INT DEFAULT 0;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    SELECT tur, aylik_fiyat
      INTO v_paket_turu, v_paket_fiyat
      FROM paket
     WHERE paket_id = p_yeni_paket_id;

    IF v_paket_turu IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Secilen paket bulunamadi.';
    END IF;

    SET v_bugun = CURDATE();

    START TRANSACTION;

    -- 1) Aynı türde daha önceki günlerden başlayan aktif abonelikleri bugün kapat
    UPDATE abonelik a
      JOIN paket p ON p.paket_id = a.paket_id
       SET a.bitis = v_bugun
     WHERE a.kullanici_id = p_kullanici_id
       AND p.tur = v_paket_turu
       AND (a.bitis IS NULL OR a.bitis > v_bugun)
       AND a.baslangic < v_bugun;

    -- 2) Aynı gün (bugün) başlamış aktif abonelik varsa CHECK(bitis > baslangic)
    --    ihlal edilmeden geçmişe kaydırarak kapat (canlı demo geçişleri için)
    SELECT a.paket_id, a.baslangic
      INTO v_eski_paket_id, v_eski_baslangic
      FROM abonelik a
      JOIN paket p ON p.paket_id = a.paket_id
     WHERE a.kullanici_id = p_kullanici_id
       AND p.tur = v_paket_turu
       AND (a.bitis IS NULL OR a.bitis > v_bugun)
       AND a.baslangic >= v_bugun
     LIMIT 1;

    IF v_eski_paket_id IS NOT NULL THEN
        -- Boş geçmiş başlangıç tarihi bul (PK çakışması olmadan)
        SET v_kaydir_gun = 1;
        SET v_cakisma = 1;
        WHILE v_cakisma > 0 AND v_kaydir_gun <= 30 DO
            SELECT COUNT(*)
              INTO v_cakisma
              FROM abonelik
             WHERE kullanici_id = p_kullanici_id
               AND paket_id = v_eski_paket_id
               AND baslangic = DATE_SUB(v_bugun, INTERVAL v_kaydir_gun DAY);
            IF v_cakisma > 0 THEN
                SET v_kaydir_gun = v_kaydir_gun + 1;
            END IF;
        END WHILE;

        IF v_cakisma = 0 THEN
            UPDATE abonelik
               SET baslangic = DATE_SUB(v_bugun, INTERVAL v_kaydir_gun DAY),
                   bitis = DATE_SUB(v_bugun, INTERVAL (v_kaydir_gun - 1) DAY)
             WHERE kullanici_id = p_kullanici_id
               AND paket_id = v_eski_paket_id
               AND baslangic = v_eski_baslangic;
        ELSE
            DELETE FROM abonelik
             WHERE kullanici_id = p_kullanici_id
               AND paket_id = v_eski_paket_id
               AND baslangic = v_eski_baslangic;
        END IF;
    END IF;

    -- Ücretsiz pakette bitiş NULL (süresiz), ücretlide p_sure_gun sonra
    IF v_paket_fiyat = 0 OR p_sure_gun IS NULL OR p_sure_gun <= 0 THEN
        SET v_yeni_bitis = NULL;
    ELSE
        SET v_yeni_bitis = DATE_ADD(v_bugun, INTERVAL p_sure_gun DAY);
    END IF;

    -- 3) Yeni aktif aboneliği başlat (trg_tek_aktif_abonelik burada kontrol yapar)
    SELECT COUNT(*)
      INTO v_mevcut_bugun
      FROM abonelik
     WHERE kullanici_id = p_kullanici_id
       AND paket_id = p_yeni_paket_id
       AND baslangic = v_bugun;

    IF v_mevcut_bugun > 0 THEN
        UPDATE abonelik
           SET bitis = v_yeni_bitis
         WHERE kullanici_id = p_kullanici_id
           AND paket_id = p_yeni_paket_id
           AND baslangic = v_bugun;
    ELSE
        INSERT INTO abonelik (kullanici_id, paket_id, baslangic, bitis)
        VALUES (p_kullanici_id, p_yeni_paket_id, v_bugun, v_yeni_bitis);
    END IF;

    INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih)
    VALUES (p_kullanici_id, NULL, CONCAT('paket_', v_paket_turu), NOW());

    COMMIT;
END$$

-- ----------------------------------------------------------------------------
-- 3. sp_proje_olustur
--    Yeni proje ekler (risk_durumu NULL = henüz taranmadı). Limit aşıldıysa
--    trg_proje_limit_kontrol SQLSTATE '45000' fırlatır ve ROLLBACK yapılır.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE sp_proje_olustur(
    IN  p_kullanici_id   INT,
    IN  p_ad             VARCHAR(100),
    IN  p_kullanim_amaci ENUM('akademik', 'kisisel', 'ticari'),
    OUT p_proje_id       INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    INSERT INTO proje (kullanici_id, ad, kullanim_amaci, risk_durumu, olusturma_tarihi)
    VALUES (p_kullanici_id, p_ad, p_kullanim_amaci, NULL, NOW());

    SET p_proje_id = LAST_INSERT_ID();

    INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih)
    VALUES (p_kullanici_id, NULL, 'proje_olustur', NOW());

    COMMIT;
END$$

-- ----------------------------------------------------------------------------
-- 4. sp_projeye_repo_ekle
--    Projeye model/dataset ekler (aynı repo tekrarında PK ihlali verir),
--    kullanici_log yazar ve bekleyen bir tarama_istegi açar.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE sp_projeye_repo_ekle(
    IN p_proje_id     INT,
    IN p_repo_id      INT,
    IN p_kullanici_id INT
)
BEGIN
    DECLARE v_sahip_id INT DEFAULT NULL;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    SELECT kullanici_id
      INTO v_sahip_id
      FROM proje
     WHERE proje_id = p_proje_id;

    IF v_sahip_id IS NULL OR v_sahip_id <> p_kullanici_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Proje bulunamadi veya bu projeye repo ekleme yetkiniz yok.';
    END IF;

    START TRANSACTION;

    INSERT INTO proje_repo (proje_id, repo_id, eklenme_tarihi)
    VALUES (p_proje_id, p_repo_id, NOW());

    INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih)
    VALUES (p_kullanici_id, p_repo_id, 'projeye_ekle', NOW());

    INSERT INTO tarama_istegi (
        proje_id, repo_id, degisiklik_id, sebep, aciklama, olusturan, tarih, durum, tarama_id
    )
    VALUES (
        p_proje_id,
        p_repo_id,
        NULL,
        'repo_eklendi',
        'Projeye yeni model/dataset eklendi. Soy agaci lisans taramasi bekleniyor.',
        'uygulama',
        NOW(),
        'bekliyor',
        NULL
    );

    COMMIT;
END$$

-- ----------------------------------------------------------------------------
-- 5. sp_oneri_degerlendir
--    Moderatör kararını tek transaction'da işler. Onaylanıp yeni lisans kodu
--    verildiyse repo güncellenir, degisiklik_gecmisi eklenir ve etkilenen tüm
--    projelere tarama_istegi açılır. Hata halinde tam ROLLBACK uygulanır.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE sp_oneri_degerlendir(
    IN p_oneri_id         INT,
    IN p_moderator_id     INT,
    IN p_karar            ENUM('onaylandi', 'reddedildi'),
    IN p_yeni_lisans_kodu VARCHAR(50)
)
BEGIN
    DECLARE v_mod_var       INT DEFAULT 0;
    DECLARE v_repo_id       INT DEFAULT NULL;
    DECLARE v_mevcut_durum  VARCHAR(20) DEFAULT NULL;
    DECLARE v_eski_lisans   VARCHAR(50) DEFAULT NULL;
    DECLARE v_degisiklik_id BIGINT DEFAULT NULL;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    SELECT COUNT(*)
      INTO v_mod_var
      FROM moderator
     WHERE kullanici_id = p_moderator_id;

    IF v_mod_var = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Bu islem yalnizca moderator yetkisine sahip kullanicilar tarafindan yapilabilir.';
    END IF;

    START TRANSACTION;

    SELECT repo_id, durum
      INTO v_repo_id, v_mevcut_durum
      FROM oneri
     WHERE oneri_id = p_oneri_id
       FOR UPDATE;

    IF v_repo_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Degerlendirilecek oneri kaydi bulunamadi.';
    END IF;

    IF v_mevcut_durum <> 'bekliyor' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Bu oneri daha once degerlendirilmistir.';
    END IF;

    UPDATE oneri
       SET durum = p_karar,
           moderator_id = p_moderator_id
     WHERE oneri_id = p_oneri_id;

    IF p_karar = 'onaylandi' AND p_yeni_lisans_kodu IS NOT NULL AND TRIM(p_yeni_lisans_kodu) <> '' THEN
        SELECT lisans_kodu
          INTO v_eski_lisans
          FROM repo
         WHERE repo_id = v_repo_id
           FOR UPDATE;

        UPDATE repo
           SET lisans_kodu = TRIM(p_yeni_lisans_kodu)
         WHERE repo_id = v_repo_id;

        INSERT INTO degisiklik_gecmisi (
            repo_id, oneri_id, alan, eski_deger, yeni_deger, kaynak, tarih
        )
        VALUES (
            v_repo_id,
            p_oneri_id,
            'lisans_kodu',
            v_eski_lisans,
            TRIM(p_yeni_lisans_kodu),
            'moderator',
            NOW()
        );

        SET v_degisiklik_id = LAST_INSERT_ID();

        INSERT INTO tarama_istegi (
            proje_id, repo_id, degisiklik_id, sebep, aciklama, olusturan, tarih, durum, tarama_id
        )
        SELECT
            pr.proje_id,
            v_repo_id,
            v_degisiklik_id,
            'lisans_degisti',
            CONCAT('Repo lisansi ', v_eski_lisans, ' -> ', TRIM(p_yeni_lisans_kodu), ' olarak guncellendi.'),
            'uygulama',
            NOW(),
            'bekliyor',
            NULL
        FROM proje_repo pr
        WHERE pr.repo_id = v_repo_id;
    END IF;

    INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih)
    VALUES (p_moderator_id, v_repo_id, CONCAT('oneri_', p_karar), NOW());

    COMMIT;
END$$

DELIMITER ;
