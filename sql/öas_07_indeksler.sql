-- ============================================================================
-- BIL372 Veritabanı Yönetim Sistemleri Dönem Projesi
-- Dosya: sql/öas_07_indeksler.sql (ÖAS — Sorgu 1 ve Sorgu 2 Performans İndeksleri)
-- ============================================================================

USE bilProje;

-- Sorgu 1 için covering & composite indeksler (300.000+ satır kullanici_log)
CREATE INDEX idx_kullanici_log_islem_tarih_kul_repo
    ON kullanici_log (islem, tarih, kullanici_id, repo_id);

CREATE INDEX idx_kullanici_log_kul_repo_islem_tarih
    ON kullanici_log (kullanici_id, repo_id, islem, tarih);

CREATE INDEX idx_proje_kul_amac
    ON proje (kullanici_id, kullanim_amaci, proje_id);

-- Sorgu 2 için indeksler (bekleyen tarama istekleri + aktif abonelik)
CREATE INDEX idx_tarama_istegi_durum_tarih_proje
    ON tarama_istegi (durum, tarih, proje_id);

CREATE INDEX idx_abonelik_kul_bitis_paket
    ON abonelik (kullanici_id, bitis, paket_id);

ANALYZE TABLE kullanici_log, proje, proje_repo, tarama_istegi, abonelik;
