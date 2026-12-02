WITH son AS (SELECT t.tarama_id,
 ROW_NUMBER() OVER(PARTITION BY p.proje_id ORDER BY t.bitis DESC,t.tarama_id DESC) AS sira
 FROM proje p JOIN tarama t ON t.proje_id=p.proje_id
 WHERE p.kullanim_amaci='ticari' AND t.bitis IS NOT NULL)
SELECT b.sorun,COUNT(*) AS bulgu_sayisi FROM bulgu b
JOIN (SELECT tarama_id FROM son WHERE sira=1) son_tarama USING(tarama_id)
GROUP BY b.sorun ORDER BY bulgu_sayisi DESC,b.sorun