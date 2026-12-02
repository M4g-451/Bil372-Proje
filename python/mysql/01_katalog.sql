USE bilProje;
ALTER TABLE bulgu ADD COLUMN kaynak_yolu TEXT NULL;
CREATE TABLE katalog_kilit (id TINYINT PRIMARY KEY, CHECK (id=1));
INSERT INTO katalog_kilit VALUES (1);

CREATE VIEW v_katalog AS
SELECT r.*, g.ad AS gorev, y.ad AS yayinci, l.ad AS lisans,
       l.ticari_kullanim,l.turev_izni,l.atif_zorunlu,l.ayni_lisansla_paylas,l.kontrol_edildi
FROM repo r JOIN lisans l USING(lisans_kodu)
LEFT JOIN gorev g USING(gorev_id) LEFT JOIN yayinci y USING(yayinci_id);

CREATE VIEW v_tarama_bulgusu AS
SELECT t.proje_id,b.tarama_id,b.bulgu_no,b.sorun,b.risk_puani,
       r.ad AS eklenen, s.ad AS kaynak, a.ad AS alternatif,b.kaynak_yolu
FROM bulgu b JOIN tarama t USING(tarama_id) JOIN repo r ON r.repo_id=b.repo_id
LEFT JOIN repo s ON s.repo_id=b.sebep_repo_id LEFT JOIN repo a ON a.repo_id=b.alternatif_repo_id;

DELIMITER //
CREATE TRIGGER model_tur BEFORE INSERT ON model FOR EACH ROW
BEGIN
  IF (SELECT tur FROM repo WHERE repo_id=NEW.repo_id) <> 'model' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Repo model türünde olmalı';
  END IF;
END//
CREATE TRIGGER dataset_tur BEFORE INSERT ON dataset FOR EACH ROW
BEGIN
  IF (SELECT tur FROM repo WHERE repo_id=NEW.repo_id) <> 'dataset' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Repo dataset türünde olmalı';
  END IF;
END//
CREATE TRIGGER repo_tur_sabit BEFORE UPDATE ON repo FOR EACH ROW
BEGIN
  IF OLD.tur <> NEW.tur THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Repo türü değiştirilemez'; END IF;
END//
CREATE TRIGGER model_id_sabit BEFORE UPDATE ON model FOR EACH ROW
BEGIN
  IF OLD.repo_id<>NEW.repo_id THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Model kimliği sabittir'; END IF;
END//
CREATE TRIGGER dataset_id_sabit BEFORE UPDATE ON dataset FOR EACH ROW
BEGIN
  IF OLD.repo_id<>NEW.repo_id THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Dataset kimliği sabittir'; END IF;
END//
CREATE TRIGGER soy_dongu BEFORE INSERT ON soy_agaci FOR EACH ROW
BEGIN
  DECLARE dongu INT;
  WITH RECURSIVE ust(id) AS (SELECT NEW.ata_model_id UNION DISTINCT
      SELECT s.ata_model_id FROM soy_agaci s JOIN ust ON s.model_id=ust.id)
  SELECT COUNT(*) INTO dongu FROM ust WHERE id=NEW.model_id;
  IF dongu>0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Soy ağacında döngü'; END IF;
END//
CREATE TRIGGER soy_uclari BEFORE UPDATE ON soy_agaci FOR EACH ROW
BEGIN
 IF OLD.model_id<>NEW.model_id OR OLD.ata_model_id<>NEW.ata_model_id THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Bağlantıyı silip yeniden ekleyin'; END IF;
END//
DELIMITER ;

ALTER TABLE soy_agaci MODIFY iliski_turu ENUM('finetune','quantized','merge','adapter','belirtilmedi') NOT NULL;
CREATE TABLE senkron_bag (
  model_id INT NOT NULL, hedef_id INT NOT NULL, PRIMARY KEY(model_id,hedef_id),
  FOREIGN KEY(model_id) REFERENCES model(repo_id) ON DELETE CASCADE,
  FOREIGN KEY(hedef_id) REFERENCES repo(repo_id) ON DELETE CASCADE
);
