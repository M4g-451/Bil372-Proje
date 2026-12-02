# BIL372 (ÖAS) — İndeks Performans Karşılaştırma Raporu (`bilProje`)

- **Ölçüm Tarihi:** 2026-11-29 20:57:22
- **`kullanici_log` Satır Sayısı:** 300,000
- **`tarama_istegi` Satır Sayısı:** 5,000

| Sorgu | İndekssiz (ms) | İndeksli (ms) | Hızlanma |
|---|---:|---:|---:|
| **Sorgu 1** (Proje Kullanımı & 300k Log) | 1537.33 | 410.80 | **3.74x** |
| **Sorgu 2** (Bekleyen Tarama İstekleri & Paketler) | 173.06 | 188.48 | **0.92x** |

## Sorgu 1 — İndekssiz
```text
-> Limit: 30 row(s)  (actual time=1534..1534 rows=30 loops=1)
    -> Sort: p.kullanim_amaci, amac_ici_aktivite_sirasi  (actual time=1534..1534 rows=30 loops=1)
        -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=1534..1534 rows=605 loops=1)
            -> Temporary table  (cost=0..0 rows=0) (actual time=1534..1534 rows=605 loops=1)
                -> Window aggregate with buffering: sum(```count(distinct kullanici_log.log_id)```) OVER (PARTITION BY p.kullanim_amaci )   (actual time=1533..1534 rows=605 loops=1)
                    -> Sort: p.kullanim_amaci  (actual time=1533..1533 rows=605 loops=1)
                        -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=1532..1532 rows=605 loops=1)
                            -> Temporary table  (cost=0..0 rows=0) (actual time=1532..1532 rows=605 loops=1)
                                -> Window aggregate: rank() OVER (PARTITION BY p.kullanim_amaci ORDER BY ilgili_log_sayisi desc,kullanilan_benzersiz_repo desc )   (actual time=1532..1532 rows=605 loops=1)
                                    -> Filter: (`count(distinct kullanici_log.log_id)` > <cache>(((select #2) * 0.05)))  (actual time=1532..1532 rows=605 loops=1)
                                        -> Sort: p.kullanim_amaci, ilgili_log_sayisi DESC, kullanilan_benzersiz_repo DESC  (actual time=1007..1007 rows=841 loops=1)
                                            -> Stream results  (actual time=994..1007 rows=841 loops=1)
                                                -> Group aggregate: count(distinct kullanici_log.log_id), count(distinct kullanici_log.log_id), avg(repo.indirme_sayisi), count(distinct proje.proje_id), count(distinct repo.repo_id), count(distinct kullanici_log.log_id)  (actual time=994..1006 rows=841 loops=1)
                                                    -> Sort: k.kullanici_id, k.ad_soyad, k.meslek, p.kullanim_amaci  (actual time=994..995 rows=16198 loops=1)
                                                        -> Stream results  (cost=92738 rows=68115) (actual time=0.199..943 rows=16198 loops=1)
                                                            -> Nested loop inner join  (cost=92738 rows=68115) (actual time=0.197..933 rows=16198 loops=1)
                                                                -> Nested loop inner join  (cost=68897 rows=68115) (actual time=0.165..692 rows=233403 loops=1)
                                                                    -> Nested loop inner join  (cost=45057 rows=29860) (actual time=0.157..366 rows=102325 loops=1)
                                                                        -> Nested loop inner join  (cost=34606 rows=29860) (actual time=0.152..249 rows=102325 loops=1)
                                                                            -> Filter: ((kl.islem in ('tarama_baslatma','projeye_ekle','repo_goruntule')) and (kl.tarih >= <cache>((now() - interval 180 day))) and (kl.repo_id is not null))  (cost=24155 rows=29860) (actual time=0.147..147 rows=102325 loops=1)
                                                                                -> Table scan on kl  (cost=24155 rows=298632) (actual time=0.102..71.9 rows=300000 loops=1)
                                                                            -> Single-row index lookup on r using PRIMARY (repo_id=kl.repo_id)  (cost=0.25 rows=1) (actual time=828e-6..854e-6 rows=1 loops=102325)
                                                                        -> Single-row index lookup on k using PRIMARY (kullanici_id=kl.kullanici_id)  (cost=0.25 rows=1) (actual time=975e-6..0.001 rows=1 loops=102325)
                                                                    -> Index lookup on p using kullanici_id (kullanici_id=kl.kullanici_id)  (cost=0.57 rows=2.28) (actual time=0.00248..0.00298 rows=2.28 loops=102325)
                                                                -> Single-row covering index lookup on pr using PRIMARY (proje_id=p.proje_id, repo_id=kl.repo_id)  (cost=0.25 rows=1) (actual time=945e-6..946e-6 rows=0.0694 loops=233403)
                                        -> Select #2 (subquery in condition; run only once)
                                            -> Aggregate: avg(ort_aktivite.kul_log_sayisi)  (cost=27252..27252 rows=1) (actual time=524..524 rows=1 loops=1)
                                                -> Table scan on ort_aktivite  (cost=27192..27201 rows=510) (actual time=524..524 rows=500 loops=1)
                                                    -> Materialize  (cost=27192..27192 rows=510) (actual time=524..524 rows=500 loops=1)
                                                        -> Group aggregate: count(0)  (cost=27141 rows=510) (actual time=1.36..524 rows=500 loops=1)
                                                            -> Filter: ((kl2.islem in ('tarama_baslatma','projeye_ekle','repo_goruntule')) and (kl2.tarih >= <cache>((now() - interval 180 day))))  (cost=24155 rows=29860) (actual time=1.19..520 rows=102325 loops=1)
                                                                -> Index scan on kl2 using kullanici_id  (cost=24155 rows=298632) (actual time=1.18..456 rows=300000 loops=1)

```

## Sorgu 1 — İndeksli
```text
-> Limit: 30 row(s)  (actual time=405..405 rows=30 loops=1)
    -> Sort: p.kullanim_amaci, amac_ici_aktivite_sirasi  (actual time=405..405 rows=30 loops=1)
        -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=405..405 rows=605 loops=1)
            -> Temporary table  (cost=0..0 rows=0) (actual time=405..405 rows=605 loops=1)
                -> Window aggregate with buffering: sum(```count(distinct kullanici_log.log_id)```) OVER (PARTITION BY p.kullanim_amaci )   (actual time=404..405 rows=605 loops=1)
                    -> Sort: p.kullanim_amaci  (actual time=404..404 rows=605 loops=1)
                        -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=403..403 rows=605 loops=1)
                            -> Temporary table  (cost=0..0 rows=0) (actual time=403..403 rows=605 loops=1)
                                -> Window aggregate: rank() OVER (PARTITION BY p.kullanim_amaci ORDER BY ilgili_log_sayisi desc,kullanilan_benzersiz_repo desc )   (actual time=403..403 rows=605 loops=1)
                                    -> Filter: (`count(distinct kullanici_log.log_id)` > <cache>(((select #2) * 0.05)))  (actual time=403..403 rows=605 loops=1)
                                        -> Sort: p.kullanim_amaci, ilgili_log_sayisi DESC, kullanilan_benzersiz_repo DESC  (actual time=267..268 rows=841 loops=1)
                                            -> Stream results  (actual time=238..267 rows=841 loops=1)
                                                -> Group aggregate: count(distinct kullanici_log.log_id), count(distinct kullanici_log.log_id), avg(repo.indirme_sayisi), count(distinct proje.proje_id), count(distinct repo.repo_id), count(distinct kullanici_log.log_id)  (actual time=238..265 rows=841 loops=1)
                                                    -> Sort: k.kullanici_id, k.ad_soyad, k.meslek, p.kullanim_amaci  (actual time=237..241 rows=16198 loops=1)
                                                        -> Stream results  (cost=11656 rows=30467) (actual time=0.192..133 rows=16198 loops=1)
                                                            -> Nested loop inner join  (cost=11656 rows=30467) (actual time=0.189..122 rows=16198 loops=1)
                                                                -> Nested loop inner join  (cost=3250 rows=2824) (actual time=0.047..12.1 rows=2824 loops=1)
                                                                    -> Nested loop inner join  (cost=2261 rows=2824) (actual time=0.0423..7.59 rows=2824 loops=1)
                                                                        -> Nested loop inner join  (cost=1273 rows=2824) (actual time=0.0379..2.16 rows=2824 loops=1)
                                                                            -> Covering index scan on pr using repo_id  (cost=285 rows=2824) (actual time=0.0321..0.714 rows=2824 loops=1)
                                                                            -> Single-row index lookup on r using PRIMARY (repo_id=pr.repo_id)  (cost=0.25 rows=1) (actual time=315e-6..344e-6 rows=1 loops=2824)
                                                                        -> Single-row index lookup on p using PRIMARY (proje_id=pr.proje_id)  (cost=0.25 rows=1) (actual time=0.00174..0.00177 rows=1 loops=2824)
                                                                    -> Single-row index lookup on k using PRIMARY (kullanici_id=p.kullanici_id)  (cost=0.25 rows=1) (actual time=0.0014..0.00143 rows=1 loops=2824)
                                                                -> Filter: ((kl.islem in ('tarama_baslatma','projeye_ekle','repo_goruntule')) and (kl.tarih >= <cache>((now() - interval 180 day))))  (cost=1.4 rows=10.8) (actual time=0.0336..0.0384 rows=5.74 loops=2824)
                                                                    -> Covering index lookup on kl using idx_kullanici_log_kul_repo_islem_tarih (kullanici_id=p.kullanici_id, repo_id=pr.repo_id)  (cost=1.4 rows=15.8) (actual time=0.0316..0.0339 rows=13.1 loops=2824)
                                        -> Select #2 (subquery in condition; run only once)
                                            -> Aggregate: avg(ort_aktivite.kul_log_sayisi)  (cost=2.5..2.5 rows=1) (actual time=135..135 rows=1 loops=1)
                                                -> Table scan on ort_aktivite  (cost=2.5..2.5 rows=0) (actual time=135..135 rows=500 loops=1)
                                                    -> Materialize  (cost=0..0 rows=0) (actual time=135..135 rows=500 loops=1)
                                                        -> Table scan on <temporary>  (actual time=135..135 rows=500 loops=1)
                                                            -> Aggregate using temporary table  (actual time=135..135 rows=500 loops=1)
                                                                -> Filter: ((kl2.islem in ('tarama_baslatma','projeye_ekle','repo_goruntule')) and (kl2.tarih >= <cache>((now() - interval 180 day))))  (cost=46282 rows=203858) (actual time=0.242..113 rows=102325 loops=1)
                                                                    -> Covering index range scan on kl2 using idx_kullanici_log_islem_tarih_kul_repo over (islem = 'projeye_ekle' AND '2026-06-02 20:57:22' <= tarih) OR (islem = 'repo_goruntule' AND '2026-06-02 20:57:22' <= tarih) OR (islem = 'tarama_baslatma' AND '2026-06-02 20:57:22' <= tarih)  (cost=46282 rows=203858) (actual time=0.232..77 rows=102325 loops=1)

```

## Sorgu 2 — İndekssiz
```text
-> Limit: 30 row(s)  (actual time=170..170 rows=30 loops=1)
    -> Sort: pk.paket_id, paket_ici_oncelik_sirasi  (actual time=170..170 rows=30 loops=1)
        -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=170..170 rows=111 loops=1)
            -> Temporary table  (cost=0..0 rows=0) (actual time=170..170 rows=111 loops=1)
                -> Window aggregate with buffering: count(0) OVER (PARTITION BY pk.paket_id )   (cost=0 rows=0) (actual time=170..170 rows=111 loops=1)
                    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=170..170 rows=111 loops=1)
                        -> Temporary table  (cost=0..0 rows=0) (actual time=170..170 rows=111 loops=1)
                            -> Window aggregate with buffering: sum(```count(tarama_istegi.istek_id)```) OVER (PARTITION BY pk.paket_id )   (actual time=169..170 rows=111 loops=1)
                                -> Sort: pk.paket_id  (actual time=169..169 rows=111 loops=1)
                                    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=169..169 rows=111 loops=1)
                                        -> Temporary table  (cost=0..0 rows=0) (actual time=169..169 rows=111 loops=1)
                                            -> Window aggregate: dense_rank() OVER (PARTITION BY pk.paket_id ORDER BY bekleyen_istek_sayisi desc,en_eski_istek_tarihi )   (actual time=169..169 rows=111 loops=1)
                                                -> Filter: (`count(tarama_istegi.istek_id)` > `(select #2)`)  (actual time=169..169 rows=111 loops=1)
                                                    -> Sort: pk.paket_id, bekleyen_istek_sayisi DESC, en_eski_istek_tarihi  (actual time=169..169 rows=799 loops=1)
                                                        -> Stream results  (actual time=166..169 rows=799 loops=1)
                                                            -> Group aggregate: count(tarama_istegi.istek_id), count(tarama_istegi.istek_id), count(distinct proje.proje_id), count(tarama_istegi.istek_id), min(tarama_istegi.tarih)  (actual time=166..168 rows=799 loops=1)
                                                                -> Sort: pk.paket_id, pk.ad, pk.otomatik_tarama, p.kullanim_amaci, k.kullanici_id, k.ad_soyad  (actual time=166..167 rows=2959 loops=1)
                                                                    -> Stream results  (cost=1273 rows=110) (actual time=24.3..150 rows=2959 loops=1)
                                                                        -> Inner hash join (pk.paket_id = a.paket_id)  (cost=1273 rows=110) (actual time=14.3..14.8 rows=2959 loops=1)
                                                                            -> Filter: (pk.tur = 'abonelik')  (cost=0.00201 rows=1) (actual time=0.0059..0.0179 rows=3 loops=1)
                                                                                -> Table scan on pk  (cost=0.00201 rows=4) (actual time=0.0056..0.015 rows=4 loops=1)
                                                                            -> Hash
                                                                                -> Nested loop inner join  (cost=1228 rows=442) (actual time=0.0516..13.5 rows=2959 loops=1)
                                                                                    -> Nested loop inner join  (cost=912 rows=823) (actual time=0.0453..8.5 rows=2959 loops=1)
                                                                                        -> Nested loop inner join  (cost=624 rows=823) (actual time=0.0409..5.22 rows=2959 loops=1)
                                                                                            -> Filter: ((ti.durum = 'bekliyor') and (ti.tarih >= <cache>((now() - interval 120 day))))  (cost=336 rows=823) (actual time=0.0354..1.8 rows=2959 loops=1)
                                                                                                -> Table scan on ti  (cost=336 rows=4938) (actual time=0.0295..1.09 rows=5000 loops=1)
                                                                                            -> Single-row index lookup on p using PRIMARY (proje_id=ti.proje_id)  (cost=0.25 rows=1) (actual time=991e-6..0.00102 rows=1 loops=2959)
                                                                                        -> Single-row index lookup on k using PRIMARY (kullanici_id=p.kullanici_id)  (cost=0.25 rows=1) (actual time=947e-6..971e-6 rows=1 loops=2959)
                                                                                    -> Filter: ((a.bitis is null) or (a.bitis > <cache>(curdate())))  (cost=0.25 rows=0.537) (actual time=0.00121..0.00155 rows=1 loops=2959)
                                                                                        -> Index lookup on a using PRIMARY (kullanici_id=p.kullanici_id)  (cost=0.25 rows=1.34) (actual time=997e-6..0.00133 rows=1.43 loops=2959)

```

## Sorgu 2 — İndeksli
```text
-> Limit: 30 row(s)  (actual time=185..185 rows=30 loops=1)
    -> Sort: pk.paket_id, paket_ici_oncelik_sirasi  (actual time=185..185 rows=30 loops=1)
        -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=185..185 rows=111 loops=1)
            -> Temporary table  (cost=0..0 rows=0) (actual time=185..185 rows=111 loops=1)
                -> Window aggregate with buffering: count(0) OVER (PARTITION BY pk.paket_id )   (cost=0 rows=0) (actual time=184..185 rows=111 loops=1)
                    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=184..184 rows=111 loops=1)
                        -> Temporary table  (cost=0..0 rows=0) (actual time=184..184 rows=111 loops=1)
                            -> Window aggregate with buffering: sum(```count(tarama_istegi.istek_id)```) OVER (PARTITION BY pk.paket_id )   (actual time=184..184 rows=111 loops=1)
                                -> Sort: pk.paket_id  (actual time=184..184 rows=111 loops=1)
                                    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=184..184 rows=111 loops=1)
                                        -> Temporary table  (cost=0..0 rows=0) (actual time=184..184 rows=111 loops=1)
                                            -> Window aggregate: dense_rank() OVER (PARTITION BY pk.paket_id ORDER BY bekleyen_istek_sayisi desc,en_eski_istek_tarihi )   (actual time=184..184 rows=111 loops=1)
                                                -> Filter: (`count(tarama_istegi.istek_id)` > `(select #2)`)  (actual time=184..184 rows=111 loops=1)
                                                    -> Sort: pk.paket_id, bekleyen_istek_sayisi DESC, en_eski_istek_tarihi  (actual time=184..184 rows=799 loops=1)
                                                        -> Stream results  (actual time=181..183 rows=799 loops=1)
                                                            -> Group aggregate: count(tarama_istegi.istek_id), count(tarama_istegi.istek_id), count(distinct proje.proje_id), count(tarama_istegi.istek_id), min(tarama_istegi.tarih)  (actual time=181..183 rows=799 loops=1)
                                                                -> Sort: pk.paket_id, pk.ad, pk.otomatik_tarama, p.kullanim_amaci, k.kullanici_id, k.ad_soyad  (actual time=181..181 rows=2959 loops=1)
                                                                    -> Stream results  (cost=3967 rows=397) (actual time=25.1..162 rows=2959 loops=1)
                                                                        -> Inner hash join (pk.paket_id = a.paket_id)  (cost=3967 rows=397) (actual time=14.6..15.2 rows=2959 loops=1)
                                                                            -> Filter: (pk.tur = 'abonelik')  (cost=0.00111 rows=1) (actual time=0.0129..0.0273 rows=3 loops=1)
                                                                                -> Table scan on pk  (cost=0.00111 rows=4) (actual time=0.0118..0.0224 rows=4 loops=1)
                                                                            -> Hash
                                                                                -> Nested loop inner join  (cost=3807 rows=1588) (actual time=0.0619..13.7 rows=2959 loops=1)
                                                                                    -> Nested loop inner join  (cost=2670 rows=2959) (actual time=0.0534..8.48 rows=2959 loops=1)
                                                                                        -> Nested loop inner join  (cost=1634 rows=2959) (actual time=0.0455..5.01 rows=2959 loops=1)
                                                                                            -> Filter: ((ti.durum = 'bekliyor') and (ti.tarih >= <cache>((now() - interval 120 day))))  (cost=599 rows=2959) (actual time=0.038..1.4 rows=2959 loops=1)
                                                                                                -> Covering index range scan on ti using idx_tarama_istegi_durum_tarih_proje over (durum = 'bekliyor' AND '2026-08-01 20:57:22' <= tarih)  (cost=599 rows=2959) (actual time=0.035..0.783 rows=2959 loops=1)
                                                                                            -> Single-row index lookup on p using PRIMARY (proje_id=ti.proje_id)  (cost=0.25 rows=1) (actual time=0.00106..0.00108 rows=1 loops=2959)
                                                                                        -> Single-row index lookup on k using PRIMARY (kullanici_id=p.kullanici_id)  (cost=0.25 rows=1) (actual time=0.001..0.00103 rows=1 loops=2959)
                                                                                    -> Filter: ((a.bitis is null) or (a.bitis > <cache>(curdate())))  (cost=0.25 rows=0.537) (actual time=0.00127..0.00163 rows=1 loops=2959)
                                                                                        -> Index lookup on a using PRIMARY (kullanici_id=p.kullanici_id)  (cost=0.25 rows=1.34) (actual time=0.00105..0.00139 rows=1.43 loops=2959)

```
