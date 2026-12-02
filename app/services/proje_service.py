"""Proje Yönetimi, Proje-Repo ve Tarama İstekleri İş Mantığı Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal import auth_dal, proje_dal
from app.services.auth_service import ValidationError

VALID_PURPOSES = {"akademik", "kisisel", "ticari"}


def get_projects_dashboard(kullanici_id: int) -> dict[str, Any]:
    return {
        "ozet": auth_dal.get_user_summary(kullanici_id),
        "projeler": proje_dal.list_user_projects(kullanici_id),
        "bekleyen_istekler": proje_dal.list_user_pending_scan_requests(kullanici_id),
    }


def create_project(kullanici_id: int, ad: str, kullanim_amaci: str) -> int:
    ad = (ad or "").strip()
    if len(ad) < 2:
        raise ValidationError("Proje adı en az 2 karakter olmalıdır.")
    if kullanim_amaci not in VALID_PURPOSES:
        raise ValidationError("Geçersiz kullanım amacı seçildi.")
    return proje_dal.create_project_sp(kullanici_id, ad, kullanim_amaci)


def get_project_detail(proje_id: int, kullanici_id: int) -> dict[str, Any] | None:
    proje = proje_dal.get_project_by_id(proje_id, kullanici_id)
    if not proje:
        return None
    return {
        "ozet": auth_dal.get_user_summary(kullanici_id),
        "proje": proje,
        "ekli_repolar": proje_dal.list_project_repos(proje_id),
        "katalog_repolar": proje_dal.list_catalog_repos(),
        "tarama_istekleri": proje_dal.list_project_scan_requests(proje_id),
    }


def change_project_purpose(proje_id: int, kullanici_id: int, yeni_amac: str) -> bool:
    if yeni_amac not in VALID_PURPOSES:
        raise ValidationError("Geçersiz kullanım amacı seçildi.")
    proje = proje_dal.get_project_by_id(proje_id, kullanici_id)
    if not proje:
        raise ValidationError("Proje bulunamadı.")
    if proje["kullanim_amaci"] == yeni_amac:
        return False
    proje_dal.update_project_purpose(proje_id, kullanici_id, yeni_amac)
    return True


def delete_project(proje_id: int, kullanici_id: int) -> bool:
    return proje_dal.delete_project(proje_id, kullanici_id) > 0


def add_repo(proje_id: int, repo_id: int, kullanici_id: int) -> None:
    proje_dal.add_repo_to_project_sp(proje_id, repo_id, kullanici_id)


def remove_repo(proje_id: int, repo_id: int, kullanici_id: int) -> bool:
    return proje_dal.remove_repo_from_project(proje_id, repo_id, kullanici_id) > 0
