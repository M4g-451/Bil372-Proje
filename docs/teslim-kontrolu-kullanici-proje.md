# Teslim kontrolü: kullanıcı, abonelik, proje ve moderasyon

İş bölümünde “Sen” yazan adımlar ve ders yönergesi esas alındı. Tüm dosyalar ortak `tablolar.sql` (`bilProje`) şemasına dokunmadan birebir uyumlu olarak geliştirildi ve canlı MySQL 8.4 üzerinde test edildi.

| Aşama | Benim işim | Dosyalar | Nasıl denedim |
| --- | --- | --- | --- |
| 1. Gereksinimler | Ücretsiz paket, tek aktif abonelik, proje limiti, paket düşürme, projeye repo ekleme, amaç değişimi, moderasyon | `docs/son-rapor-kullanici-proje.md` | `scripts/test_e2e.py` (8/8 geçti) |
| 2. EER | Kullanıcı, abonelik, proje, moderasyon EER + 20 tablo birleşik EER (Chen / Elmasri-Navathe, yalnızca `1`/`N`/`M` ve ilişki kutuları) | `docs/eer_diyagrami_ve_normalizasyon.md` | Mermaid canlı önizleme |
| 3. Şema ve normalizasyon | Kullanıcı, abonelik, proje ve moderasyon anahtarları ve 1NF/2NF/3NF/BCNF analizi | `tablolar.sql`, `docs/eer_diyagrami_ve_normalizasyon.md`, `docs/son-rapor-kullanici-proje.md` | `scripts/setup_db.py --reset` |
| 4. MySQL ve yükleme | Roller (`rol_kullanici`, `rol_moderator`, `rol_admin`), trigger'lar, view'lar, SP'ler ve `kullanici_log` 300.000 satır toplu yükleme | `sql/02_triggers.sql` .. `sql/05_roles_grants.sql`, `scripts/seed_and_bulk_load.py` | `kullanici_log`: 300.000 satır (`LOAD DATA LOCAL INFILE`, 3,42 sn) |
| 5. Sorgular ve indeks | Q1 (proje kullanımı & 300k log) ve Q2 (bekleyen tarama istekleri & paketler) + `EXPLAIN ANALYZE` indeks karşılaştırması | `sql/06_analitik_sorgular.sql`, `sql/07_indeksler.sql`, `scripts/benchmark_explain.py`, `docs/indeks_performans_raporu.md` | Q1: `1537,33 ms → 410,80 ms` (3,74x hızlanma) |
| 6. Uygulama | 3 katmanlı Flask + saf `pyodbc` (ORM yok): Giriş/Üye Ol, Paketler, Projelerim, Moderasyon ekranları | `app/dal/`, `app/services/`, `app/routes/`, `app/templates/`, `run.py` | `scripts/test_e2e.py` + tarayıcıda `http://127.0.0.1:5000` |
| 7. Rapor ve demo | Kullanıcı/proje rapor bölümü + demo senaryosu + ROLLBACK testi | `docs/son-rapor-kullanici-proje.md`, `scripts/test_e2e.py` | Demo: proje aç → limit uyarısı → paket yükselt → repo ekle → amaç değiştir → moderatör onayı |

## Demo Günü Hızlı Başlatma (2 Komut)

1. MySQL 8.4 sunucusunu başlat (henüz açık değilse).
2. `Bil372-Proje` klasöründe web uygulamasını başlat:
   ```powershell
   .\venv\Scripts\python.exe run.py
   ```
3. Tarayıcıda `http://127.0.0.1:5000` adresini aç ve demo adımlarını sırayla göster:
   - `ogrenci@bil372.edu.tr` ile giriş yap → 3. projeyi aç → 4. projede `trg_proje_limit_kontrol` uyarısını göster.
   - `Paketler` sayfasından `Standart` pakete geç → 4. projeyi aç → `Ücretsiz`'e düşüp mevcut projelerin silinmediğini göster.
   - Bir projenin detayında repo ekle → aynı repoyu 2. kez ekleyip PK engelini göster → kullanım amacını `ticari` yapıp otomatik açılan `tarama_istegi` satırını göster.
   - `moderator@bil372.edu.tr` ile giriş yap → `Moderasyon` kuyruğundan (`vw_moderator_oneri_kuyrugu`) bir öneriyi yeni lisansla onayla → `degisiklik_gecmisi` kaydını göster.
   - İstenirse terminalde `.\venv\Scripts\python.exe scripts\test_e2e.py` çalıştırarak `ROLLBACK` testini canlı kanıtla.
