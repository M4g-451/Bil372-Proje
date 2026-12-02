"""
BIL372 - Seed Verisi + kullanici_log 300.000 Satır Toplu Yükleme (bilProje)

Kullanım:
    python scripts/seed_and_bulk_load.py --rows 300000 --method csv
    python scripts/seed_and_bulk_load.py --rows 300000 --method batch
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def get_connection(allow_local_infile: bool = False) -> pyodbc.Connection:
    driver = os.getenv("DB_DRIVER", "MySQL ODBC 8.4 Unicode Driver")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "bilProje")
    user = os.getenv("DB_USER", "root")
    password = os.getenv("DB_PASSWORD", "")

    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={host};"
        f"PORT={port};"
        f"DATABASE={db_name};"
        f"UID={user};"
        f"PWD={password};"
        "CHARSET=utf8mb4;"
    )
    if allow_local_infile:
        conn_str += "ENABLE_LOCAL_INFILE=1;"

    return pyodbc.connect(conn_str, autocommit=False)


def seed_packages(cursor: pyodbc.Cursor) -> dict[str, int]:
    """tablolar.sql: paket.tur ENUM('abonelik', 'ek_hizmet')"""
    packages = [
        ("Ücretsiz", "abonelik", 3, False, 0.00),
        ("Standart", "abonelik", 15, False, 149.90),
        ("Sınırsız", "abonelik", None, True, 399.90),
        ("Otomatik Tarama", "ek_hizmet", None, True, 79.90),
    ]
    for ad, tur, limit, oto, fiyat in packages:
        cursor.execute(
            """
            INSERT INTO paket (ad, tur, proje_limiti, otomatik_tarama, aylik_fiyat)
            VALUES (?, ?, ?, ?, ?)
            ON DUPLICATE KEY UPDATE
                tur = VALUES(tur),
                proje_limiti = VALUES(proje_limiti),
                otomatik_tarama = VALUES(otomatik_tarama),
                aylik_fiyat = VALUES(aylik_fiyat)
            """,
            (ad, tur, limit, oto, fiyat),
        )
    cursor.execute("SELECT ad, paket_id FROM paket")
    return {row[0]: row[1] for row in cursor.fetchall()}


def seed_catalog(cursor: pyodbc.Cursor) -> tuple[list[int], list[int]]:
    """Hugging Face katalog verisi (bilProje ENUM'larına %100 uyumlu)."""
    yayincilar = [
        ("Meta AI", "sirket"),
        ("Mistral AI", "sirket"),
        ("Google", "sirket"),
        ("Alibaba Qwen", "sirket"),
        ("HuggingFaceH4", "sirket"),
        ("OpenAI", "sirket"),
        ("Stability AI", "sirket"),
        ("AllenAI", "universite"),
        ("EleutherAI", "universite"),
        ("BigScience", "universite"),
        ("Stanford CRFM", "universite"),
        ("TurkishNLP Topluluğu", "bireysel"),
    ]
    for ad, tur in yayincilar:
        cursor.execute("INSERT IGNORE INTO yayinci (ad, tur) VALUES (?, ?)", (ad, tur))
    cursor.execute("SELECT ad, yayinci_id FROM yayinci")
    yayinci_map = {row[0]: row[1] for row in cursor.fetchall()}

    lisanslar = [
        ("apache-2.0", "Apache License 2.0", "2.0", True, True, True, False, True),
        ("mit", "MIT License", "1.0", True, True, True, False, True),
        ("cc-by-4.0", "Creative Commons Attribution 4.0", "4.0", True, True, True, False, True),
        ("cc-by-nc-4.0", "Creative Commons NonCommercial 4.0", "4.0", False, True, True, False, True),
        ("cc-by-nc-sa-4.0", "Creative Commons NC-ShareAlike 4.0", "4.0", False, True, True, True, True),
        ("cc-by-sa-4.0", "Creative Commons ShareAlike 4.0", "4.0", True, True, True, True, True),
        ("llama3", "Meta Llama 3 Community License", "3.0", True, True, True, False, True),
        ("gemma", "Gemma Terms of Use", "1.0", True, True, True, False, True),
        ("agpl-3.0", "GNU Affero General Public License v3", "3.0", True, True, True, True, True),
        ("openrail", "BigScience OpenRAIL-M", "1.0", True, True, True, False, True),
        ("nc-research", "Non-Commercial Research Only", "1.0", False, False, True, False, True),
        ("unknown", "Belirtilmemiş Lisans", None, None, None, None, None, False),
    ]
    for row in lisanslar:
        cursor.execute(
            """
            INSERT INTO lisans (
                lisans_kodu, ad, versiyon, ticari_kullanim, turev_izni,
                atif_zorunlu, ayni_lisansla_paylas, kontrol_edildi
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON DUPLICATE KEY UPDATE
                ad = VALUES(ad),
                ticari_kullanim = VALUES(ticari_kullanim),
                kontrol_edildi = VALUES(kontrol_edildi)
            """,
            row,
        )

    gorevler = [
        "text-generation",
        "text-classification",
        "translation",
        "summarization",
        "image-generation",
        "automatic-speech-recognition",
        "question-answering",
        "feature-extraction",
    ]
    for g in gorevler:
        cursor.execute("INSERT IGNORE INTO gorev (ad) VALUES (?)", (g,))
    cursor.execute("SELECT ad, gorev_id FROM gorev")
    gorev_map = {row[0]: row[1] for row in cursor.fetchall()}

    models = [
        ("meta-llama/Meta-Llama-3-8B", "1.0", "2024-04-18", 8450000, "Meta AI", "llama3", "text-generation", 8000000000, "llama"),
        ("meta-llama/Meta-Llama-3-8B-Instruct", "1.0", "2024-04-18", 9200000, "Meta AI", "llama3", "text-generation", 8000000000, "llama"),
        ("mistralai/Mistral-7B-v0.3", "0.3", "2024-05-22", 6100000, "Mistral AI", "apache-2.0", "text-generation", 7240000000, "mistral"),
        ("google/gemma-2-9b-it", "2.0", "2024-06-27", 4350000, "Google", "gemma", "text-generation", 9240000000, "gemma2"),
        ("Qwen/Qwen2.5-7B-Instruct", "2.5", "2024-09-19", 5800000, "Alibaba Qwen", "apache-2.0", "text-generation", 7610000000, "qwen2"),
        ("HuggingFaceH4/zephyr-7b-beta", "1.0", "2023-10-26", 3150000, "HuggingFaceH4", "mit", "text-generation", 7240000000, "mistral"),
        ("stanford-crfm/alpaca-7b-nc", "1.0", "2023-03-13", 1250000, "Stanford CRFM", "cc-by-nc-4.0", "text-generation", 7000000000, "llama"),
        ("turkish-nlp/llama3-8b-tr-chat", "1.2", "2025-01-14", 420000, "TurkishNLP Topluluğu", "mit", "text-generation", 8000000000, "llama"),
        ("turkish-nlp/llama3-8b-tr-chat-gguf", "1.2-Q4", "2025-02-02", 295000, "TurkishNLP Topluluğu", "apache-2.0", "text-generation", 8000000000, "llama"),
        ("turkish-nlp/mistral-7b-akademik-ozet", "1.0", "2025-03-10", 185000, "TurkishNLP Topluluğu", "apache-2.0", "summarization", 7240000000, "mistral"),
        ("allenai/OLMo-7B-Instruct", "1.0", "2024-04-05", 940000, "AllenAI", "apache-2.0", "text-generation", 6890000000, "olmo"),
        ("EleutherAI/pythia-6.9b", "1.0", "2023-04-03", 1620000, "EleutherAI", "apache-2.0", "text-generation", 6900000000, "gpt_neox"),
        ("openai/whisper-large-v3", "3.0", "2023-11-06", 7400000, "OpenAI", "mit", "automatic-speech-recognition", 1550000000, "whisper"),
        ("turkish-nlp/whisper-v3-tr-finetuned", "1.1", "2025-04-12", 210000, "TurkishNLP Topluluğu", "mit", "automatic-speech-recognition", 1550000000, "whisper"),
        ("stabilityai/stable-diffusion-xl-base-1.0", "1.0", "2023-07-26", 11200000, "Stability AI", "openrail", "image-generation", 3500000000, "unet2d"),
        ("bigscience/bloom-7b1", "1.0", "2022-07-11", 1450000, "BigScience", "openrail", "text-generation", 7069000000, "bloom"),
        ("turkish-nlp/bert-turkish-sentiment", "2.0", "2024-11-08", 530000, "TurkishNLP Topluluğu", "apache-2.0", "text-classification", 110000000, "bert"),
        ("turkish-nlp/qwen25-7b-tr-legal-merged", "1.0", "2025-08-20", 145000, "TurkishNLP Topluluğu", "mit", "question-answering", 7610000000, "qwen2"),
        ("stanford-crfm/research-qa-only", "0.9", "2024-09-01", 88000, "Stanford CRFM", "nc-research", "question-answering", 3000000000, "llama"),
        ("turkish-nlp/tr-en-nmt-v2", "2.0", "2025-05-19", 310000, "TurkishNLP Topluluğu", "cc-by-sa-4.0", "translation", 600000000, "marian"),
        ("google/flan-t5-large", "1.0", "2022-10-20", 4950000, "Google", "apache-2.0", "summarization", 780000000, "t5"),
        ("EleutherAI/gpt-neox-20b", "1.0", "2022-04-14", 1120000, "EleutherAI", "apache-2.0", "text-generation", 20000000000, "gpt_neox"),
        ("turkish-nlp/unverified-chat-alpha", "0.1", "2026-01-10", 42000, "TurkishNLP Topluluğu", "unknown", "text-generation", 7000000000, "mistral"),
        ("HuggingFaceH4/starchat2-15b-v0.1", "0.1", "2024-02-28", 870000, "HuggingFaceH4", "openrail", "text-generation", 15900000000, "starcoder2"),
    ]

    datasets = [
        ("tatsu-lab/alpaca", "1.0", "2023-03-13", 3900000, "Stanford CRFM", "cc-by-nc-4.0", "text-generation", 52002, "en"),
        ("HuggingFaceH4/ultrachat_200k", "1.0", "2023-10-20", 2450000, "HuggingFaceH4", "mit", "text-generation", 207865, "en"),
        ("allenai/dolma", "1.7", "2024-02-01", 1780000, "AllenAI", "apache-2.0", "text-generation", 3000000000, "en"),
        ("turkish-nlp/tr-instruction-50k-nc", "1.0", "2024-12-01", 195000, "TurkishNLP Topluluğu", "cc-by-nc-sa-4.0", "text-generation", 50000, "tr"),
        ("turkish-nlp/tr-news-corpus", "2.1", "2024-08-15", 340000, "TurkishNLP Topluluğu", "cc-by-4.0", "summarization", 420000, "tr"),
        ("turkish-nlp/common-voice-tr-clean", "16.0", "2024-06-10", 275000, "TurkishNLP Topluluğu", "cc-by-4.0", "automatic-speech-recognition", 118000, "tr"),
        ("turkish-nlp/tr-legal-qa-nc", "1.0", "2025-06-05", 98000, "TurkishNLP Topluluğu", "cc-by-nc-4.0", "question-answering", 35000, "tr"),
        ("EleutherAI/pile-uncopyrighted", "1.0", "2023-06-01", 2100000, "EleutherAI", "mit", "text-generation", 210000000, "en"),
        ("bigscience/roots-subset", "1.0", "2022-07-01", 650000, "BigScience", "openrail", "text-generation", 50000000, "multilingual"),
        ("turkish-nlp/wiki-tr-parallel", "1.4", "2024-10-12", 160000, "TurkishNLP Topluluğu", "cc-by-sa-4.0", "translation", 850000, "tr,en"),
        ("turkish-nlp/sentiment-reviews-tr", "1.0", "2024-03-22", 285000, "TurkishNLP Topluluğu", "apache-2.0", "text-classification", 240000, "tr"),
        ("google/c4-clean-mini", "3.0", "2023-05-15", 3100000, "Google", "apache-2.0", "text-generation", 12000000, "en"),
    ]

    repo_id_map: dict[str, int] = {}
    model_ids: list[int] = []
    dataset_ids: list[int] = []

    for ad, ver, tarih, indirme, yay, lis, gor, param, mimari in models:
        cursor.execute(
            """
            INSERT INTO repo (ad, tur, versiyon, yayin_tarihi, indirme_sayisi, durum, yayinci_id, lisans_kodu, gorev_id)
            VALUES (?, 'model', ?, ?, ?, 'aktif', ?, ?, ?)
            ON DUPLICATE KEY UPDATE indirme_sayisi = VALUES(indirme_sayisi)
            """,
            (ad, ver, tarih, indirme, yayinci_map[yay], lis, gorev_map[gor]),
        )
        cursor.execute("SELECT repo_id FROM repo WHERE ad = ?", (ad,))
        rid = cursor.fetchone()[0]
        repo_id_map[ad] = rid
        model_ids.append(rid)
        cursor.execute(
            """
            INSERT INTO model (repo_id, parametre_sayisi, mimari)
            VALUES (?, ?, ?)
            ON DUPLICATE KEY UPDATE parametre_sayisi = VALUES(parametre_sayisi), mimari = VALUES(mimari)
            """,
            (rid, param, mimari),
        )

    for ad, ver, tarih, indirme, yay, lis, gor, satir, dil in datasets:
        cursor.execute(
            """
            INSERT INTO repo (ad, tur, versiyon, yayin_tarihi, indirme_sayisi, durum, yayinci_id, lisans_kodu, gorev_id)
            VALUES (?, 'dataset', ?, ?, ?, 'aktif', ?, ?, ?)
            ON DUPLICATE KEY UPDATE indirme_sayisi = VALUES(indirme_sayisi)
            """,
            (ad, ver, tarih, indirme, yayinci_map[yay], lis, gorev_map[gor]),
        )
        cursor.execute("SELECT repo_id FROM repo WHERE ad = ?", (ad,))
        rid = cursor.fetchone()[0]
        repo_id_map[ad] = rid
        dataset_ids.append(rid)
        cursor.execute(
            """
            INSERT INTO dataset (repo_id, satir_sayisi, dil)
            VALUES (?, ?, ?)
            ON DUPLICATE KEY UPDATE satir_sayisi = VALUES(satir_sayisi), dil = VALUES(dil)
            """,
            (rid, satir, dil),
        )

    # soy_agaci.iliski_turu ENUM('finetune', 'quantized', 'merge', 'adapter')
    soy_agaci_edges = [
        ("meta-llama/Meta-Llama-3-8B-Instruct", "meta-llama/Meta-Llama-3-8B", "finetune"),
        ("HuggingFaceH4/zephyr-7b-beta", "mistralai/Mistral-7B-v0.3", "finetune"),
        ("turkish-nlp/llama3-8b-tr-chat", "meta-llama/Meta-Llama-3-8B-Instruct", "finetune"),
        ("turkish-nlp/llama3-8b-tr-chat-gguf", "turkish-nlp/llama3-8b-tr-chat", "quantized"),
        ("turkish-nlp/mistral-7b-akademik-ozet", "mistralai/Mistral-7B-v0.3", "adapter"),
        ("turkish-nlp/whisper-v3-tr-finetuned", "openai/whisper-large-v3", "finetune"),
        ("turkish-nlp/qwen25-7b-tr-legal-merged", "Qwen/Qwen2.5-7B-Instruct", "merge"),
        ("turkish-nlp/qwen25-7b-tr-legal-merged", "stanford-crfm/research-qa-only", "merge"),
        ("turkish-nlp/unverified-chat-alpha", "stanford-crfm/alpaca-7b-nc", "finetune"),
    ]
    for child, parent, rel in soy_agaci_edges:
        cursor.execute(
            "INSERT IGNORE INTO soy_agaci (model_id, ata_model_id, iliski_turu) VALUES (?, ?, ?)",
            (repo_id_map[child], repo_id_map[parent], rel),
        )

    model_dataset_edges = [
        ("stanford-crfm/alpaca-7b-nc", "tatsu-lab/alpaca"),
        ("HuggingFaceH4/zephyr-7b-beta", "HuggingFaceH4/ultrachat_200k"),
        ("allenai/OLMo-7B-Instruct", "allenai/dolma"),
        ("turkish-nlp/llama3-8b-tr-chat", "turkish-nlp/tr-instruction-50k-nc"),
        ("turkish-nlp/mistral-7b-akademik-ozet", "turkish-nlp/tr-news-corpus"),
        ("turkish-nlp/whisper-v3-tr-finetuned", "turkish-nlp/common-voice-tr-clean"),
        ("turkish-nlp/qwen25-7b-tr-legal-merged", "turkish-nlp/tr-legal-qa-nc"),
        ("EleutherAI/pythia-6.9b", "EleutherAI/pile-uncopyrighted"),
        ("bigscience/bloom-7b1", "bigscience/roots-subset"),
        ("turkish-nlp/tr-en-nmt-v2", "turkish-nlp/wiki-tr-parallel"),
        ("turkish-nlp/bert-turkish-sentiment", "turkish-nlp/sentiment-reviews-tr"),
        ("google/flan-t5-large", "google/c4-clean-mini"),
    ]
    for m_ad, d_ad in model_dataset_edges:
        cursor.execute(
            "INSERT IGNORE INTO model_dataset (model_id, dataset_id) VALUES (?, ?)",
            (repo_id_map[m_ad], repo_id_map[d_ad]),
        )

    return model_ids, dataset_ids


def seed_users_projects_and_requests(
    cursor: pyodbc.Cursor,
    paket_map: dict[str, int],
    all_repo_ids: list[int],
    rng: random.Random,
) -> tuple[list[int], list[int]]:
    demo_users = [
        ("ogrenci@bil372.edu.tr", "Ahmet Yılmaz", "ogrenci"),
        ("gelistirici@bil372.edu.tr", "Zeynep Demir", "gelistirici"),
        ("moderator@bil372.edu.tr", "Dr. Selin Kaya", "akademisyen"),
        ("admin@bil372.edu.tr", "Kerem Aydın", "gelistirici"),
    ]

    for email, ad, meslek in demo_users:
        cursor.execute(
            """
            INSERT INTO kullanici (email, ad_soyad, meslek, kayit_tarihi)
            VALUES (?, ?, ?, DATE_SUB(NOW(), INTERVAL 90 DAY))
            ON DUPLICATE KEY UPDATE ad_soyad = VALUES(ad_soyad)
            """,
            (email, ad, meslek),
        )

    cursor.execute("SELECT kullanici_id FROM kullanici WHERE email = ?", ("moderator@bil372.edu.tr",))
    mod_id = cursor.fetchone()[0]
    cursor.execute(
        "INSERT IGNORE INTO moderator (kullanici_id, uzmanlik, atanma_tarihi) VALUES (?, ?, ?)",
        (mod_id, "Creative Commons ve LLM Lisans Uyumluluğu", (date.today() - timedelta(days=60)).isoformat()),
    )

    cursor.execute("SELECT kullanici_id FROM kullanici WHERE email = ?", ("admin@bil372.edu.tr",))
    admin_id = cursor.fetchone()[0]
    cursor.execute(
        "INSERT IGNORE INTO moderator (kullanici_id, uzmanlik, atanma_tarihi) VALUES (?, ?, ?)",
        (admin_id, "Sistem Yönetimi ve Katalog Doğrulama", (date.today() - timedelta(days=80)).isoformat()),
    )

    cursor.execute("SELECT kullanici_id FROM kullanici WHERE email = ?", ("gelistirici@bil372.edu.tr",))
    dev_id = cursor.fetchone()[0]
    cursor.execute("CALL sp_paket_satin_al(?, ?, ?)", (dev_id, paket_map["Standart"], 30))
    cursor.execute("CALL sp_paket_satin_al(?, ?, ?)", (mod_id, paket_map["Sınırsız"], 365))
    cursor.execute("CALL sp_paket_satin_al(?, ?, ?)", (admin_id, paket_map["Sınırsız"], 365))

    # Toplam 500 kullanıcı
    cursor.execute("SELECT COUNT(*) FROM kullanici")
    existing_users = cursor.fetchone()[0]
    meslekler = ["ogrenci", "gelistirici", "akademisyen"]
    isimler = ["Ali", "Ayşe", "Mehmet", "Elif", "Can", "Deniz", "Ece", "Burak", "Merve", "Emre", "Defne", "Oğuz"]
    soyisimler = ["Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Yıldız", "Öztürk", "Aydın", "Arslan", "Koç"]

    target_users = 500
    if existing_users < target_users:
        now = datetime.now()
        batch_users = []
        for idx in range(existing_users + 1, target_users + 1):
            ad = f"{rng.choice(isimler)} {rng.choice(soyisimler)}"
            email = f"kullanici{idx}@ornek-bil372.org"
            meslek = rng.choice(meslekler)
            kayit = now - timedelta(days=rng.randint(1, 360))
            batch_users.append((email, ad, meslek, kayit))

        cursor.executemany(
            "INSERT IGNORE INTO kullanici (email, ad_soyad, meslek, kayit_tarihi) VALUES (?, ?, ?, ?)",
            batch_users,
        )

    cursor.execute("SELECT kullanici_id FROM kullanici ORDER BY kullanici_id")
    all_user_ids = [row[0] for row in cursor.fetchall()]

    # Bazı kullanıcıları Standart / Sınırsız paketlere yükselt
    for uid in all_user_ids[4:]:
        r = rng.random()
        if r < 0.25:
            cursor.execute("CALL sp_paket_satin_al(?, ?, ?)", (uid, paket_map["Standart"], rng.randint(15, 90)))
        elif r < 0.35:
            cursor.execute("CALL sp_paket_satin_al(?, ?, ?)", (uid, paket_map["Sınırsız"], rng.randint(30, 180)))

    # Projeler (proje.risk_durumu ENUM('uygun', 'dikkat', 'riskli') veya NULL)
    cursor.execute("SELECT COUNT(*) FROM proje")
    existing_projects = cursor.fetchone()[0]
    amaclar = ["akademik", "kisisel", "ticari"]
    riskler = [None, "uygun", "dikkat", "riskli"]

    if existing_projects < 900:
        cursor.execute("SELECT kullanici_id FROM kullanici WHERE email = ?", ("ogrenci@bil372.edu.tr",))
        ogr_id = cursor.fetchone()[0]
        demo_projeler = [
            (ogr_id, "Türkçe Chatbot Bitirme Projesi", "akademik", "dikkat"),
            (ogr_id, "Ticari Müşteri Destek Asistanı", "ticari", "riskli"),
            (dev_id, "Hukuk Belgesi Özetleme SaaS", "ticari", "riskli"),
            (dev_id, "Kişisel Sesli Not Dönüştürücü", "kisisel", "uygun"),
        ]
        for uid, ad, amac, risk in demo_projeler:
            cursor.execute(
                "INSERT INTO proje (kullanici_id, ad, kullanim_amaci, risk_durumu, olusturma_tarihi) VALUES (?, ?, ?, ?, DATE_SUB(NOW(), INTERVAL 20 DAY))",
                (uid, ad, amac, risk),
            )

        cursor.execute(
            """
            SELECT kullanici_id, COALESCE(proje_limiti, 8) AS max_p, mevcut_proje_sayisi
            FROM vw_kullanici_proje_ozeti
            """
        )
        for uid, max_p, mevcut in cursor.fetchall():
            if uid in (ogr_id, dev_id, mod_id, admin_id):
                continue
            target_p = rng.randint(1, min(int(max_p), 5))
            to_create = max(0, target_p - int(mevcut))
            for k in range(to_create):
                cursor.execute(
                    "INSERT INTO proje (kullanici_id, ad, kullanim_amaci, risk_durumu, olusturma_tarihi) VALUES (?, ?, ?, ?, ?)",
                    (
                        uid,
                        f"YZ Projesi #{uid}-{k+1}",
                        rng.choice(amaclar),
                        rng.choice(riskler),
                        datetime.now() - timedelta(days=rng.randint(1, 180)),
                    ),
                )

    cursor.execute("SELECT proje_id FROM proje")
    all_project_ids = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT COUNT(*) FROM proje_repo")
    if cursor.fetchone()[0] < 1000:
        pr_rows = []
        now = datetime.now()
        for pid in all_project_ids:
            chosen = rng.sample(all_repo_ids, k=rng.randint(1, min(4, len(all_repo_ids))))
            for rid in chosen:
                pr_rows.append((pid, rid, now - timedelta(days=rng.randint(0, 120))))
        cursor.fast_executemany = True
        cursor.executemany(
            "INSERT IGNORE INTO proje_repo (proje_id, repo_id, eklenme_tarihi) VALUES (?, ?, ?)",
            pr_rows,
        )
        cursor.fast_executemany = False

    # oneri.tur ENUM('soy_ekle', 'soy_sil', 'dataset_ekle', 'lisans_duzelt')
    # oneri.durum ENUM('bekliyor', 'onaylandi', 'reddedildi')
    cursor.execute("SELECT COUNT(*) FROM oneri")
    if cursor.fetchone()[0] < 25:
        oneri_turleri = ["lisans_duzelt", "soy_ekle", "dataset_ekle", "soy_sil"]
        aciklamalar = [
            "Model kartında MIT yazıyor ancak eğitim dataset'i CC BY-NC-4.0 kısıtına sahip.",
            "Hugging Face sayfasında lisans apache-2.0 olarak güncellenmiş, katalog eski.",
            "Bu modelin ata modeli meta-llama/Meta-Llama-3-8B olarak soy ağacına eklenmeli.",
            "Quantized sürümün orijinal repo lisansı cc-by-nc-4.0 olarak düzeltilmeli.",
            "Eğitim verisinde kullanılan dataset kaydı eksik görünüyor.",
        ]
        oneri_rows = []
        now = datetime.now()
        for i in range(40):
            uid = rng.choice(all_user_ids[:100])
            rid = rng.choice(all_repo_ids)
            tur = rng.choice(oneri_turleri)
            durum = "bekliyor" if i < 25 else rng.choice(["onaylandi", "reddedildi"])
            m_id = None if durum == "bekliyor" else mod_id
            tarih = now - timedelta(hours=rng.randint(1, 300))
            oneri_rows.append((uid, rid, m_id, tur, rng.choice(aciklamalar), durum, tarih))

        cursor.executemany(
            """
            INSERT INTO oneri (kullanici_id, repo_id, moderator_id, tur, aciklama, durum, tarih)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            oneri_rows,
        )

    # tarama_istegi: repo_id NOT NULL, sebep ENUM, olusturan ENUM('uygulama','trigger'), durum ENUM('bekliyor','islendi')
    cursor.execute("SELECT COUNT(*) FROM tarama_istegi")
    if cursor.fetchone()[0] < 4000:
        sebepler = ["lisans_degisti", "versiyon_degisti", "soy_degisti", "repo_eklendi"]
        olusturanlar = ["uygulama", "trigger"]
        ti_rows = []
        now = datetime.now()
        for _ in range(5000):
            pid = rng.choice(all_project_ids)
            rid = rng.choice(all_repo_ids)
            sebep = rng.choice(sebepler)
            durum = rng.choices(["bekliyor", "islendi"], weights=[0.60, 0.40])[0]
            tarih = now - timedelta(days=rng.randint(0, 120), hours=rng.randint(0, 23))
            ti_rows.append((pid, rid, None, sebep, f"Otomatik {sebep} kaydı", rng.choice(olusturanlar), tarih, durum, None))

        cursor.fast_executemany = True
        cursor.executemany(
            """
            INSERT INTO tarama_istegi (
                proje_id, repo_id, degisiklik_id, sebep, aciklama, olusturan, tarih, durum, tarama_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ti_rows,
        )
        cursor.fast_executemany = False

    return all_user_ids, all_project_ids


def bulk_insert_kullanici_log_batch(
    conn: pyodbc.Connection,
    user_ids: list[int],
    repo_ids: list[int],
    total_rows: int,
    chunk_size: int,
    rng: random.Random,
) -> float:
    islemler = ["repo_goruntule", "tarama_baslatma", "projeye_ekle", "projeden_cikar", "arama", "giris", "oneri_gonder"]
    agirliklar = [0.30, 0.25, 0.14, 0.05, 0.15, 0.07, 0.04]

    base_ts = int(datetime.now().timestamp())
    span_seconds = 365 * 24 * 3600

    cursor = conn.cursor()
    cursor.fast_executemany = True
    sql = "INSERT INTO kullanici_log (kullanici_id, repo_id, islem, tarih) VALUES (?, ?, ?, ?)"

    start = time.perf_counter()
    inserted = 0
    while inserted < total_rows:
        n = min(chunk_size, total_rows - inserted)
        cu = rng.choices(user_ids, k=n)
        cr = rng.choices(repo_ids, k=n)
        co = rng.choices(islemler, weights=agirliklar, k=n)
        batch = [
            (
                cu[i],
                cr[i] if co[i] not in ("arama", "giris") else None,
                co[i],
                datetime.fromtimestamp(base_ts - rng.randint(0, span_seconds)).strftime("%Y-%m-%d %H:%M:%S"),
            )
            for i in range(n)
        ]
        cursor.executemany(sql, batch)
        conn.commit()
        inserted += n
        elapsed = time.perf_counter() - start
        print(f"  [batch] {inserted:>7,} / {total_rows:,} ({elapsed:.2f} sn, {inserted / max(elapsed, 0.001):,.0f} satır/sn)")

    cursor.close()
    return time.perf_counter() - start


def bulk_insert_kullanici_log_csv(
    conn: pyodbc.Connection,
    user_ids: list[int],
    repo_ids: list[int],
    total_rows: int,
    rng: random.Random,
) -> float:
    islemler = ["repo_goruntule", "tarama_baslatma", "projeye_ekle", "projeden_cikar", "arama", "giris", "oneri_gonder"]
    agirliklar = [0.30, 0.25, 0.14, 0.05, 0.15, 0.07, 0.04]

    base_ts = int(datetime.now().timestamp())
    span_seconds = 365 * 24 * 3600

    tmp_path = Path(tempfile.gettempdir()) / "bilProje_kullanici_log_bulk.csv"
    t0 = time.perf_counter()
    with tmp_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        written = 0
        while written < total_rows:
            n = min(50_000, total_rows - written)
            cu = rng.choices(user_ids, k=n)
            cr = rng.choices(repo_ids, k=n)
            co = rng.choices(islemler, weights=agirliklar, k=n)
            writer.writerows(
                (
                    cu[i],
                    cr[i] if co[i] not in ("arama", "giris") else r"\N",
                    co[i],
                    datetime.fromtimestamp(base_ts - rng.randint(0, span_seconds)).strftime("%Y-%m-%d %H:%M:%S"),
                )
                for i in range(n)
            )
            written += n

    load_start = time.perf_counter()
    cursor = conn.cursor()
    cursor.execute(
        f"""
        LOAD DATA LOCAL INFILE '{tmp_path.as_posix()}'
        INTO TABLE kullanici_log
        FIELDS TERMINATED BY ','
        LINES TERMINATED BY '\\n'
        (kullanici_id, repo_id, islem, tarih)
        """
    )
    conn.commit()
    cursor.close()
    load_sec = time.perf_counter() - load_start
    tmp_path.unlink(missing_ok=True)
    print(f"  [csv] LOAD DATA LOCAL INFILE: {total_rows:,} satır / {load_sec:.2f} sn ({total_rows / max(load_sec, 0.001):,.0f} satır/sn)")
    return time.perf_counter() - t0


def main() -> None:
    parser = argparse.ArgumentParser(description="BIL372 bilProje Seed + 300.000 Satır Toplu Yükleyici")
    parser.add_argument("--rows", type=int, default=300_000)
    parser.add_argument("--chunk-size", type=int, default=10_000)
    parser.add_argument("--method", choices=["batch", "csv"], default="csv")
    parser.add_argument("--seed", type=int, default=372)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    conn = get_connection(allow_local_infile=(args.method == "csv"))
    try:
        cursor = conn.cursor()
        print("1/4 Paketler yükleniyor...")
        paket_map = seed_packages(cursor)
        conn.commit()

        print("2/4 Hugging Face katalog verisi yükleniyor...")
        model_ids, dataset_ids = seed_catalog(cursor)
        all_repo_ids = model_ids + dataset_ids
        conn.commit()
        print(f"    -> {len(model_ids)} model, {len(dataset_ids)} dataset hazır.")

        print("3/4 Kullanıcılar, projeler, öneriler ve tarama istekleri yükleniyor...")
        user_ids, project_ids = seed_users_projects_and_requests(cursor, paket_map, all_repo_ids, rng)
        conn.commit()
        print(f"    -> {len(user_ids)} kullanıcı, {len(project_ids)} proje hazır.")

        cursor.execute("SELECT COUNT(*) FROM kullanici_log")
        mevcut_log = cursor.fetchone()[0]
        eklenecek = max(0, args.rows - mevcut_log)
        if eklenecek > 0:
            print(f"4/4 kullanici_log tablosuna {eklenecek:,} satır yükleniyor ({args.method})...")
            if args.method == "csv":
                bulk_insert_kullanici_log_csv(conn, user_ids, all_repo_ids, eklenecek, rng)
            else:
                bulk_insert_kullanici_log_batch(conn, user_ids, all_repo_ids, eklenecek, args.chunk_size, rng)
        else:
            print(f"4/4 kullanici_log tablosunda zaten {mevcut_log:,} satır mevcut.")

        cursor.execute("SELECT COUNT(*) FROM kullanici_log")
        print(f"\nÖzet -> kullanici_log: {cursor.fetchone()[0]:,} satır")
        cursor.close()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
