"""Sunum Katmanı - Paketler ve Abonelik Satın Alma Ekranı."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.dal.db import DatabaseError
from app.routes import login_required
from app.services import auth_service, paket_service

paket_bp = Blueprint("paket", __name__)


@paket_bp.route("/paketler", methods=["GET"])
@login_required
def paketler():
    uid = session["user"]["kullanici_id"]
    try:
        data = paket_service.get_packages_page_data(uid)
    except DatabaseError as exc:
        flash(str(exc), "danger")
        data = {"ozet": None, "paketler": [], "aktif_paket_idler": set(), "abonelik_gecmisi": []}
    return render_template("paketler.html", **data)


@paket_bp.route("/paketler/satin-al", methods=["POST"])
@login_required
def paket_satin_al():
    uid = session["user"]["kullanici_id"]
    paket_id = request.form.get("paket_id", type=int)
    sure_gun = request.form.get("sure_gun", default=30, type=int)

    if not paket_id:
        flash("Lütfen geçerli bir paket seçiniz.", "danger")
        return redirect(url_for("paket.paketler"))

    try:
        msg = paket_service.switch_package(uid, paket_id, sure_gun)
        ozet = auth_service.get_profile_summary(uid)
        if ozet:
            user = dict(session["user"])
            user["paket_adi"] = ozet["paket_adi"]
            session["user"] = user
        flash(msg, "success")
    except DatabaseError as exc:
        flash(str(exc), "danger")

    return redirect(url_for("paket.paketler"))
