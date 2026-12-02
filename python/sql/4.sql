SELECT y.ad AS yayinci, COUNT(*) AS bulgu_sayisi,
       ROUND(100*AVG(b.risk_puani>=80),2) AS yuksek_risk_yuzdesi
FROM bulgu b JOIN model m ON m.repo_id=b.repo_id JOIN repo r ON r.repo_id=m.repo_id
JOIN yayinci y ON y.yayinci_id=r.yayinci_id GROUP BY y.yayinci_id,y.ad
HAVING AVG(b.risk_puani>=80) > (SELECT AVG(b2.risk_puani>=80) FROM bulgu b2
 JOIN model m2 ON m2.repo_id=b2.repo_id JOIN repo r2 ON r2.repo_id=m2.repo_id WHERE r2.yayinci_id IS NOT NULL)
ORDER BY yuksek_risk_yuzdesi DESC,y.ad