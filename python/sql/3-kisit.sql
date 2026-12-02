SELECT d.repo_id,r.ad AS veri_kumesi,COUNT(DISTINCT t.proje_id) AS proje_sayisi
FROM bulgu b
JOIN dataset d ON d.repo_id=b.sebep_repo_id
JOIN repo r ON r.repo_id=d.repo_id
JOIN tarama t ON t.tarama_id=b.tarama_id
WHERE b.sorun='dataset_celiskisi' AND t.proje_id IN (SELECT proje_id FROM proje WHERE kullanim_amaci='ticari')
GROUP BY d.repo_id,r.ad
HAVING COUNT(DISTINCT t.proje_id)>=5
ORDER BY proje_sayisi DESC,d.repo_id