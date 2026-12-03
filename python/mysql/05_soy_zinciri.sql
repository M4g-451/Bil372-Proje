USE bilProje;

CREATE OR REPLACE VIEW v_soy_zinciri AS
WITH RECURSIVE zincir (kok_id, repo_id, rol, derinlik, yol) AS (
    SELECT r.repo_id, r.repo_id, CAST('kendi' AS CHAR(10)), 0, CAST(r.ad AS CHAR(1000))
    FROM repo r
    UNION ALL
    SELECT z.kok_id, s.ata_model_id, 'ata', z.derinlik + 1, CONCAT(z.yol, ' → ', a.ad)
    FROM zincir z
    JOIN soy_agaci s ON s.model_id = z.repo_id
    JOIN repo a ON a.repo_id = s.ata_model_id
    WHERE z.derinlik < 20
    UNION ALL
    SELECT z.kok_id, m.dataset_id, 'egitim', z.derinlik + 1, CONCAT(z.yol, ' → ', d.ad)
    FROM zincir z
    JOIN model_dataset m ON m.model_id = z.repo_id
    JOIN repo d ON d.repo_id = m.dataset_id
    WHERE z.derinlik < 20
)
SELECT kok_id, repo_id, rol, derinlik, yol FROM zincir;

CREATE ROLE IF NOT EXISTS 'katalog_servisi';
GRANT SELECT ON bilProje.v_soy_zinciri TO 'katalog_servisi';
