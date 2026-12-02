CREATE DATABASE IF NOT EXISTS bilProje CHARACTER SET utf8mb4 COLLATE utf8mb4_turkish_ci;
USE bilProje;

CREATE TABLE kullanici (
    kullanici_id INT AUTO_INCREMENT,
    email VARCHAR(100) NOT NULL UNIQUE,
    ad_soyad VARCHAR(100) NOT NULL,
    meslek ENUM('ogrenci', 'gelistirici', 'akademisyen') NOT NULL,
    kayit_tarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (kullanici_id)
);

CREATE TABLE moderator (
    kullanici_id INT,
    uzmanlik VARCHAR(100),
    atanma_tarihi DATE NOT NULL,
    PRIMARY KEY (kullanici_id),
    FOREIGN KEY (kullanici_id) REFERENCES kullanici(kullanici_id) ON DELETE CASCADE
);

CREATE TABLE paket (
    paket_id INT AUTO_INCREMENT,
    ad VARCHAR(50) NOT NULL UNIQUE,
    tur ENUM('abonelik', 'ek_hizmet') NOT NULL,
    proje_limiti INT,
    otomatik_tarama BOOLEAN NOT NULL DEFAULT FALSE,
    aylik_fiyat DECIMAL(8, 2) NOT NULL DEFAULT 0,
    PRIMARY KEY (paket_id),
    CHECK (proje_limiti IS NULL OR proje_limiti > 0),
    CHECK (aylik_fiyat >= 0)
);

CREATE TABLE abonelik (
    kullanici_id INT,
    paket_id INT,
    baslangic DATE,
    bitis DATE,
    PRIMARY KEY (kullanici_id, paket_id, baslangic),
    CHECK (bitis IS NULL OR bitis > baslangic),
    FOREIGN KEY (kullanici_id) REFERENCES kullanici(kullanici_id) ON DELETE CASCADE,
    FOREIGN KEY (paket_id) REFERENCES paket(paket_id) ON DELETE RESTRICT
);

CREATE TABLE yayinci (
    yayinci_id INT AUTO_INCREMENT,
    ad VARCHAR(100) NOT NULL UNIQUE,
    tur ENUM('sirket', 'universite', 'bireysel'),
    PRIMARY KEY (yayinci_id)
);

CREATE TABLE lisans (
    lisans_kodu VARCHAR(50),
    ad VARCHAR(100) NOT NULL,
    versiyon VARCHAR(40),
    ticari_kullanim BOOLEAN,
    turev_izni BOOLEAN,
    atif_zorunlu BOOLEAN,
    ayni_lisansla_paylas BOOLEAN,
    kontrol_edildi BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (lisans_kodu)
);

CREATE TABLE gorev (
    gorev_id INT AUTO_INCREMENT,
    ad VARCHAR(80) NOT NULL UNIQUE,
    PRIMARY KEY (gorev_id)
);

CREATE TABLE repo (
    repo_id INT AUTO_INCREMENT,
    ad VARCHAR(200) NOT NULL UNIQUE,
    tur ENUM('model', 'dataset') NOT NULL,
    versiyon VARCHAR(40),
    yayin_tarihi DATE,
    indirme_sayisi BIGINT NOT NULL DEFAULT 0,
    durum ENUM('aktif', 'kaldirildi') NOT NULL DEFAULT 'aktif',
    yayinci_id INT,
    lisans_kodu VARCHAR(50) NOT NULL,
    gorev_id INT,
    PRIMARY KEY (repo_id),
    CHECK (indirme_sayisi >= 0),
    FOREIGN KEY (yayinci_id) REFERENCES yayinci(yayinci_id) ON DELETE SET NULL,
    FOREIGN KEY (lisans_kodu) REFERENCES lisans(lisans_kodu) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (gorev_id) REFERENCES gorev(gorev_id) ON DELETE RESTRICT
);

CREATE TABLE model (
    repo_id INT,
    parametre_sayisi BIGINT,
    mimari VARCHAR(50),
    PRIMARY KEY (repo_id),
    CHECK (parametre_sayisi > 0),
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE CASCADE
);

CREATE TABLE dataset (
    repo_id INT,
    satir_sayisi BIGINT,
    dil VARCHAR(30),
    PRIMARY KEY (repo_id),
    CHECK (satir_sayisi >= 0),
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE CASCADE
);

CREATE TABLE soy_agaci (
    model_id INT,
    ata_model_id INT,
    iliski_turu ENUM('finetune', 'quantized', 'merge', 'adapter') NOT NULL,
    PRIMARY KEY (model_id, ata_model_id),
    FOREIGN KEY (model_id) REFERENCES model(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (ata_model_id) REFERENCES model(repo_id) ON DELETE CASCADE
);

CREATE TABLE model_dataset (
    model_id INT,
    dataset_id INT,
    PRIMARY KEY (model_id, dataset_id),
    FOREIGN KEY (model_id) REFERENCES model(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (dataset_id) REFERENCES dataset(repo_id) ON DELETE CASCADE
);

CREATE TABLE oneri (
    oneri_id INT AUTO_INCREMENT,
    kullanici_id INT,
    repo_id INT NOT NULL,
    moderator_id INT,
    tur ENUM('soy_ekle', 'soy_sil', 'dataset_ekle', 'lisans_duzelt') NOT NULL,
    aciklama TEXT,
    durum ENUM('bekliyor', 'onaylandi', 'reddedildi') NOT NULL DEFAULT 'bekliyor',
    tarih DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (oneri_id),
    FOREIGN KEY (kullanici_id) REFERENCES kullanici(kullanici_id) ON DELETE SET NULL,
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (moderator_id) REFERENCES moderator(kullanici_id) ON DELETE SET NULL
);

CREATE TABLE degisiklik_gecmisi (
    degisiklik_id BIGINT AUTO_INCREMENT,
    repo_id INT NOT NULL,
    oneri_id INT,
    alan VARCHAR(50) NOT NULL,
    eski_deger VARCHAR(255),
    yeni_deger VARCHAR(255),
    kaynak ENUM('senkron', 'moderator', 'admin') NOT NULL,
    tarih DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (degisiklik_id),
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (oneri_id) REFERENCES oneri(oneri_id) ON DELETE SET NULL
);

CREATE TABLE proje (
    proje_id INT AUTO_INCREMENT,
    kullanici_id INT NOT NULL,
    ad VARCHAR(100) NOT NULL,
    kullanim_amaci ENUM('akademik', 'kisisel', 'ticari') NOT NULL,
    risk_durumu ENUM('uygun', 'dikkat', 'riskli'),
    olusturma_tarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (proje_id),
    FOREIGN KEY (kullanici_id) REFERENCES kullanici(kullanici_id) ON DELETE CASCADE
);

CREATE TABLE proje_repo (
    proje_id INT,
    repo_id INT,
    eklenme_tarihi DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (proje_id, repo_id),
    FOREIGN KEY (proje_id) REFERENCES proje(proje_id) ON DELETE CASCADE,
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE RESTRICT
);

CREATE TABLE tarama (
    tarama_id BIGINT AUTO_INCREMENT,
    proje_id INT NOT NULL,
    tur ENUM('elle', 'otomatik') NOT NULL,
    baslangic DATETIME NOT NULL,
    bitis DATETIME,
    sonuc ENUM('uygun', 'dikkat', 'riskli'),
    PRIMARY KEY (tarama_id),
    CHECK (bitis IS NULL OR bitis >= baslangic),
    FOREIGN KEY (proje_id) REFERENCES proje(proje_id) ON DELETE CASCADE
);

CREATE TABLE bulgu (
    tarama_id BIGINT,
    bulgu_no INT,
    repo_id INT NOT NULL,
    sebep_repo_id INT,
    alternatif_repo_id INT,
    sorun ENUM('ticari_yasak', 'turev_yasak', 'atif_gerekli', 'belirsiz_lisans', 'dataset_celiskisi') NOT NULL,
    risk_puani INT NOT NULL,
    PRIMARY KEY (tarama_id, bulgu_no),
    CHECK (risk_puani BETWEEN 0 AND 100),
    FOREIGN KEY (tarama_id) REFERENCES tarama(tarama_id) ON DELETE CASCADE,
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE RESTRICT,
    FOREIGN KEY (sebep_repo_id) REFERENCES repo(repo_id) ON DELETE RESTRICT,
    FOREIGN KEY (alternatif_repo_id) REFERENCES repo(repo_id) ON DELETE SET NULL
);

CREATE TABLE tarama_istegi (
    istek_id BIGINT AUTO_INCREMENT,
    proje_id INT NOT NULL,
    repo_id INT NOT NULL,
    degisiklik_id BIGINT,
    sebep ENUM('lisans_degisti', 'versiyon_degisti', 'soy_degisti', 'repo_eklendi') NOT NULL,
    aciklama VARCHAR(255),
    olusturan ENUM('uygulama', 'trigger') NOT NULL,
    tarih DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    durum ENUM('bekliyor', 'islendi') NOT NULL DEFAULT 'bekliyor',
    tarama_id BIGINT,
    PRIMARY KEY (istek_id),
    FOREIGN KEY (proje_id) REFERENCES proje(proje_id) ON DELETE CASCADE,
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE CASCADE,
    FOREIGN KEY (degisiklik_id) REFERENCES degisiklik_gecmisi(degisiklik_id) ON DELETE SET NULL,
    FOREIGN KEY (tarama_id) REFERENCES tarama(tarama_id) ON DELETE SET NULL
);

CREATE TABLE kullanici_log (
    log_id BIGINT AUTO_INCREMENT,
    kullanici_id INT NOT NULL,
    repo_id INT,
    islem VARCHAR(50) NOT NULL,
    tarih DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (log_id),
    FOREIGN KEY (kullanici_id) REFERENCES kullanici(kullanici_id) ON DELETE CASCADE,
    FOREIGN KEY (repo_id) REFERENCES repo(repo_id) ON DELETE SET NULL
);
