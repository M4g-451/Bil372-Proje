"""Moderasyon ve Öneri Kuyruğu İş Mantığı Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal import auth_dal, moderasyon_dal, proje_dal
from app.services.auth_service import ValidationError

VALID_SUGGESTION_TYPES = {"lisans_duzelt", "soy_ekle", "soy_sil", "dataset_ekle"}


def get_moderation_page_data(kullanici_id: int) -> dict[str, Any]:
    ozet = auth_dal.get_user_summary(kullanici_id)
    is_mod = bool(ozet and ozet.get("rol") == "moderator")
    return {
        "ozet": ozet,
        "is_moderator": is_mod,
        "katalog_repolar": proje_dal.list_catalog_repos(),
        "lisanslar": moderasyon_dal.list_all_licenses(),
        "kullanici_onerileri": moderasyon_dal.list_user_suggestions(kullanici_id),
        "moderator_kuyrugu": moderasyon_dal.list_moderator_queue() if is_mod else [],
        "son_degisiklikler": moderasyon_dal.list_recent_changes(),
    }


def submit_suggestion(kullanici_id: int, repo_id: int, tur: str, aciklama: str) -> None:
    if tur not in VALID_SUGGESTION_TYPES:
        raise ValidationError("Geçersiz öneri türü.")
    if not aciklama or len(aciklama.strip()) < 10:
        raise ValidationError("Öneri açıklaması en az 10 karakter olmalıdır.")
    moderasyon_dal.create_suggestion(kullanici_id, repo_id, tur, aciklama)


def evaluate_suggestion(
    oneri_id: int,
    moderator_id: int,
    karar: str,
    yeni_lisans_kodu: str | None = None,
) -> None:
    if karar not in {"onaylandi", "reddedildi"}:
        raise ValidationError("Geçersiz moderatör kararı.")
    moderasyon_dal.evaluate_suggestion_sp(oneri_id, moderator_id, karar, yeni_lisans_kodu)
