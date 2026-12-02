"""Sunum Katmanı - Giriş, Kayıt ve Çıkış Ekranları (bilProje)."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.dal.db import DatabaseError
from app.services import auth_service
from app.services.auth_service import ValidationError

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("proje.projelerim"))

    if request.method == "POST":
        email = request.form.get("email", "")
        try:
            user = auth_service.authenticate(email)
            session["user"] = user
            flash(f"Hoş geldiniz, {user['ad_soyad']}! ({user['rol'].capitalize()})", "success")
            return redirect(url_for("proje.projelerim"))
        except (ValidationError, DatabaseError) as exc:
            flash(str(exc), "danger")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user"):
        return redirect(url_for("proje.projelerim"))

    if request.method == "POST":
        email = request.form.get("email", "")
        ad_soyad = request.form.get("ad_soyad", "")
        meslek = request.form.get("meslek", "ogrenci")
        try:
            user = auth_service.register_new_user(email, ad_soyad, meslek)
            session["user"] = user
            flash(
                "Kaydınız oluşturuldu! Veritabanı trigger'ı tarafından 'Ücretsiz' paket (limit: 3 proje) otomatik atandı.",
                "success",
            )
            return redirect(url_for("proje.projelerim"))
        except (ValidationError, DatabaseError) as exc:
            flash(str(exc), "danger")

    return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Oturumunuz kapatıldı.", "info")
    return redirect(url_for("auth.login"))
