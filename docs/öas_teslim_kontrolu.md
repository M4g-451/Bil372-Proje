# Teslim kontrolü (ÖAS): kullanıcı, abonelik, proje ve moderasyon

ÖAS sorumluluk alanındaki tüm adımlar ortak `tablolar.sql` (`bilProje`) şemasına dokunmadan birebir uyumlu olarak geliştirildi ve canlı MySQL 8.4 üzerinde test edildi.

| Aşama | ÖAS Görev Kapsamı | Dosyalar | Doğrulama |
| --- | --- | --- | --- |
| 1. Gereksinimler | Ücretsiz paket, tek aktif abonelik, proje limiti, paket düşürme, projeye repo ekleme, amaç değişimi, moderasyon | `docs/öas_son_rapor_kullanici_proje.md` | `scripts/test_e2e.py` (8/8 geçti) |
| 2. EER | ÖAS EER + İlişkisel Şema (arkadaşının `katalog-eer` / `iliskisel` Graphviz stiliyle birebir uyumlu, yalnızca `1`/`0..1`/`0..N` ve ilişki kutuları) | `docs/diyagram/oas_eer.{dot,svg,pdf}`, `docs/diyagram/oas_iliskisel.{dot,svg,pdf}` | Graphviz 16.1.2 render + görsel kontrol |
| 3. Şema ve normalizasyon | Kullanıcı, abonelik, proje ve moderasyon anahtarları ve 1NF/2NF/3NF/BCNF analizi | `tablolar.sql`, `docs/öas_eer_diyagrami_ve_normalizasyon.md`, `docs/öas_son_rapor_kullanici_proje.md` | `scripts/setup_db.py --reset` |
| 4. MySQL ve yükleme | Roller (`rol_kullanici`, `rol_moderator`, `rol_admin`), trigger'lar, view'lar, SP'ler ve `kullanici_log` 300.000 satır toplu yükleme | `sql/öas_02_triggers.sql` .. `sql/öas_05_roles_grants.sql`, `scripts/seed_and_bulk_load.py` | `kullanici_log`: 300.000 satır (`LOAD DATA LOCAL INFILE`, 3,42 sn) |
| 5. Sorgular ve indeks | Q1 (proje kullanımı & 300k log) ve Q2 (bekleyen tarama istekleri & paketler) + `EXPLAIN ANALYZE` indeks karşılaştırması | `sql/öas_06_analitik_sorgular.sql`, `sql/öas_07_indeksler.sql`, `scripts/benchmark_explain.py`, `docs/öas_indeks_performans_raporu.md` | Q1: `1537,33 ms → 410,80 ms` (3,74x hızlanma) |
| 6. Uygulama | 3 katmanlı Flask + saf `pyodbc` (ORM yok): Giriş/Üye Ol, Paketler, Projelerim, Moderasyon ekranları | `app/dal/`, `app/services/`, `app/routes/`, `app/templates/`, `run.py` | `scripts/test_e2e.py` + tarayıcıda `http://127.0.0.1:5000` |
| 7. Rapor ve demo | ÖAS rapor bölümü + 5 canlı ekran görüntüsü + demo senaryosu + ROLLBACK testi | `docs/öas_son_rapor_kullanici_proje.md`, `docs/ekranlar/oas_01..05.*`, `scripts/test_e2e.py` | Demo: proje aç → limit uyarısı → paket yükselt → repo ekle → amaç değiştir → moderatör onayı |

## Demo Günü Hızlı Başlatma (ÖAS)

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
   - Terminalde `.\venv\Scripts\python.exe scripts\test_e2e.py` çalıştırarak `ROLLBACK` testini canlı kanıtla.
