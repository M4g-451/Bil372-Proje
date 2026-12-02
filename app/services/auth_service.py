"""Kimlik Doğrulama ve Oturum İş Mantığı Katmanı (bilProje - şifresiz ortak şema)."""

from __future__ import annotations

from typing import Any

from app.dal import auth_dal

VALID_JOBS = {"ogrenci", "gelistirici", "akademisyen"}


class ValidationError(ValueError):
    """Form veya iş kuralı doğrulama hataları."""


def authenticate(email: str) -> dict[str, Any]:
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        raise ValidationError("Lütfen geçerli bir e-posta adresi giriniz.")

    user = auth_dal.get_user_by_email(email)
    if not user:
        raise ValidationError("Bu e-posta adresine kayıtlı bir kullanıcı bulunamadı.")

    auth_dal.log_user_login(user["kullanici_id"])
    summary = auth_dal.get_user_summary(user["kullanici_id"])
    return {
        "kullanici_id": user["kullanici_id"],
        "email": user["email"],
        "ad_soyad": user["ad_soyad"],
        "meslek": user["meslek"],
        "rol": user["rol"],
        "paket_adi": summary["paket_adi"] if summary else "Ücretsiz",
    }


def register_new_user(email: str, ad_soyad: str, meslek: str) -> dict[str, Any]:
    email = (email or "").strip().lower()
    ad_soyad = (ad_soyad or "").strip()

    if not email or "@" not in email:
        raise ValidationError("Geçerli bir e-posta adresi giriniz.")
    if len(ad_soyad) < 2:
        raise ValidationError("Ad soyad en az 2 karakter olmalıdır.")
    if meslek not in VALID_JOBS:
        raise ValidationError("Meslek alanı ogrenci, gelistirici veya akademisyen olmalıdır.")

    new_id = auth_dal.register_user_sp(email, ad_soyad, meslek)
    summary = auth_dal.get_user_summary(new_id)
    return {
        "kullanici_id": new_id,
        "email": email,
        "ad_soyad": ad_soyad,
        "meslek": meslek,
        "rol": summary["rol"] if summary else "kullanici",
        "paket_adi": summary["paket_adi"] if summary else "Ücretsiz",
    }


def get_profile_summary(kullanici_id: int) -> dict[str, Any] | None:
    return auth_dal.get_user_summary(kullanici_id)
