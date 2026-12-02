-- ============================================================================
-- BIL372 Veritabanı Yönetim Sistemleri Dönem Projesi
-- Dosya: sql/öas_05_roles_grants.sql (ÖAS — Roller, Yetkiler ve Demo DB Kullanıcıları)
-- ============================================================================

USE bilProje;

DROP ROLE IF EXISTS 'rol_kullanici', 'rol_moderator', 'rol_admin';
CREATE ROLE 'rol_kullanici', 'rol_moderator', 'rol_admin';

-- 1. rol_kullanici (En az yetki ilkesi - Least Privilege)
GRANT SELECT ON bilProje.paket              TO 'rol_kullanici';
GRANT SELECT ON bilProje.yayinci            TO 'rol_kullanici';
GRANT SELECT ON bilProje.lisans             TO 'rol_kullanici';
GRANT SELECT ON bilProje.gorev              TO 'rol_kullanici';
GRANT SELECT ON bilProje.repo               TO 'rol_kullanici';
GRANT SELECT ON bilProje.model              TO 'rol_kullanici';
GRANT SELECT ON bilProje.dataset            TO 'rol_kullanici';
GRANT SELECT ON bilProje.soy_agaci          TO 'rol_kullanici';
GRANT SELECT ON bilProje.model_dataset      TO 'rol_kullanici';
GRANT SELECT ON bilProje.degisiklik_gecmisi TO 'rol_kullanici';
GRANT SELECT ON bilProje.tarama             TO 'rol_kullanici';
GRANT SELECT ON bilProje.bulgu              TO 'rol_kullanici';

GRANT SELECT, INSERT, UPDATE         ON bilProje.kullanici     TO 'rol_kullanici';
GRANT SELECT, INSERT, UPDATE, DELETE ON bilProje.abonelik      TO 'rol_kullanici';
GRANT SELECT, INSERT, UPDATE, DELETE ON bilProje.proje         TO 'rol_kullanici';
GRANT SELECT, INSERT, DELETE         ON bilProje.proje_repo    TO 'rol_kullanici';
GRANT SELECT, INSERT                 ON bilProje.oneri         TO 'rol_kullanici';
GRANT SELECT, INSERT                 ON bilProje.kullanici_log TO 'rol_kullanici';
GRANT SELECT, INSERT                 ON bilProje.tarama_istegi TO 'rol_kullanici';

GRANT SELECT ON bilProje.vw_kullanici_proje_ozeti TO 'rol_kullanici';
GRANT EXECUTE ON PROCEDURE bilProje.sp_kullanici_kayit   TO 'rol_kullanici';
GRANT EXECUTE ON PROCEDURE bilProje.sp_paket_satin_al    TO 'rol_kullanici';
GRANT EXECUTE ON PROCEDURE bilProje.sp_proje_olustur     TO 'rol_kullanici';
GRANT EXECUTE ON PROCEDURE bilProje.sp_projeye_repo_ekle TO 'rol_kullanici';

-- 2. rol_moderator (rol_kullanici yetkilerini devralır + moderasyon & katalog)
GRANT 'rol_kullanici' TO 'rol_moderator';

GRANT SELECT                         ON bilProje.moderator          TO 'rol_moderator';
GRANT SELECT, UPDATE                 ON bilProje.oneri              TO 'rol_moderator';
GRANT SELECT, UPDATE                 ON bilProje.repo               TO 'rol_moderator';
GRANT SELECT, INSERT, UPDATE         ON bilProje.lisans             TO 'rol_moderator';
GRANT SELECT, INSERT, UPDATE, DELETE ON bilProje.soy_agaci          TO 'rol_moderator';
GRANT SELECT, INSERT, UPDATE, DELETE ON bilProje.model_dataset      TO 'rol_moderator';
GRANT SELECT, INSERT                 ON bilProje.degisiklik_gecmisi TO 'rol_moderator';
GRANT SELECT, INSERT, UPDATE         ON bilProje.tarama_istegi      TO 'rol_moderator';

GRANT SELECT ON bilProje.vw_moderator_oneri_kuyrugu TO 'rol_moderator';
GRANT EXECUTE ON PROCEDURE bilProje.sp_oneri_degerlendir TO 'rol_moderator';

-- 3. rol_admin (Veritabanı yöneticisi - Tam yetki)
GRANT ALL PRIVILEGES ON bilProje.* TO 'rol_admin' WITH GRANT OPTION;

-- 4. Rol bazlı örnek veritabanı kullanıcıları
CREATE USER IF NOT EXISTS 'app_kullanici'@'localhost' IDENTIFIED BY 'Kullanici123!';
CREATE USER IF NOT EXISTS 'app_moderator'@'localhost' IDENTIFIED BY 'Moderator123!';
CREATE USER IF NOT EXISTS 'app_admin'@'localhost'     IDENTIFIED BY 'Admin123!';

GRANT 'rol_kullanici' TO 'app_kullanici'@'localhost';
GRANT 'rol_moderator' TO 'app_moderator'@'localhost';
GRANT 'rol_admin'     TO 'app_admin'@'localhost';

SET DEFAULT ROLE 'rol_kullanici' TO 'app_kullanici'@'localhost';
SET DEFAULT ROLE 'rol_moderator' TO 'app_moderator'@'localhost';
SET DEFAULT ROLE 'rol_admin'     TO 'app_admin'@'localhost';

FLUSH PRIVILEGES;
