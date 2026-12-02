"""Paket ve Abonelik İş Mantığı Katmanı (bilProje)."""

from __future__ import annotations

from typing import Any

from app.dal import auth_dal, paket_dal


def get_packages_page_data(kullanici_id: int) -> dict[str, Any]:
    abonelikler = paket_dal.list_user_subscriptions(kullanici_id)
    aktif_paket_idler = {a["paket_id"] for a in abonelikler if a["aktif_mi"]}
    return {
        "ozet": auth_dal.get_user_summary(kullanici_id),
        "paketler": paket_dal.list_all_packages(),
        "aktif_paket_idler": aktif_paket_idler,
        "abonelik_gecmisi": abonelikler,
    }


def switch_package(kullanici_id: int, yeni_paket_id: int, sure_gun: int = 30) -> str:
    paket_dal.purchase_package_sp(kullanici_id, yeni_paket_id, sure_gun)
    ozet_sonra = auth_dal.get_user_summary(kullanici_id)

    yeni_ad = ozet_sonra["paket_adi"] if ozet_sonra else "Aktif Paket"
    mevcut_proje = int(ozet_sonra["mevcut_proje_sayisi"]) if ozet_sonra else 0
    yeni_limit = ozet_sonra["proje_limiti"] if ozet_sonra else None

    if yeni_limit is not None and mevcut_proje > int(yeni_limit):
        return (
            f"Paket işleminiz tamamlandı (Aktif abonelik: '{yeni_ad}'). "
            f"Not: Mevcut {mevcut_proje} projeniz silinmedi, ancak yeni paket limitinin ({yeni_limit}) "
            f"altına inene kadar yeni proje oluşturamazsınız."
        )

    return f"Paket işleminiz başarıyla tamamlandı! Aktif abonelik: '{yeni_ad}'."
