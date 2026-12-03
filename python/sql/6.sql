WITH RECURSIVE zincir (proje_id, repo_id, derinlik) AS (
    SELECT pr.proje_id, pr.repo_id, 0
    FROM proje_repo pr JOIN proje p ON p.proje_id = pr.proje_id
    WHERE p.kullanim_amaci = 'ticari'
    UNION ALL
    SELECT z.proje_id, s.ata_model_id, z.derinlik + 1
    FROM zincir z JOIN soy_agaci s ON s.model_id = z.repo_id
    WHERE z.derinlik < 20
    UNION ALL
    SELECT z.proje_id, m.dataset_id, z.derinlik + 1
    FROM zincir z JOIN model_dataset m ON m.model_id = z.repo_id
    WHERE z.derinlik < 20
)
SELECT p.proje_id, p.ad AS proje,
       COUNT(DISTINCT z.repo_id) AS kaynak_sayisi,
       MAX(z.derinlik) AS en_derin,
       COUNT(DISTINCT CASE WHEN l.ticari_kullanim = 0 OR l.ticari_kullanim IS NULL THEN z.repo_id END) AS sorunlu_kaynak
FROM zincir z
JOIN proje p ON p.proje_id = z.proje_id
JOIN repo r ON r.repo_id = z.repo_id
JOIN lisans l ON l.lisans_kodu = r.lisans_kodu
GROUP BY p.proje_id, p.ad
HAVING MAX(z.derinlik) >= 1
ORDER BY sorunlu_kaynak DESC, kaynak_sayisi DESC, p.proje_id
