"""Sunum Katmanı - Moderasyon ve Öneri Kuyruğu Ekranı."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.dal.db import DatabaseError
from app.routes import login_required, moderator_required
from app.services import moderasyon_service
from app.services.auth_service import ValidationError

moderasyon_bp = Blueprint("moderasyon", __name__)


@moderasyon_bp.route("/moderasyon", methods=["GET"])
@login_required
def moderasyon_sayfasi():
    uid = session["user"]["kullanici_id"]
    try:
        data = moderasyon_service.get_moderation_page_data(uid)
    except DatabaseError as exc:
        flash(str(exc), "danger")
        data = {
            "ozet": None,
            "is_moderator": False,
            "katalog_repolar": [],
            "lisanslar": [],
            "kullanici_onerileri": [],
            "moderator_kuyrugu": [],
            "son_degisiklikler": [],
        }
    return render_template("moderasyon.html", **data)


@moderasyon_bp.route("/moderasyon/oneri-olustur", methods=["POST"])
@login_required
def oneri_olustur():
    uid = session["user"]["kullanici_id"]
    repo_id = request.form.get("repo_id", type=int)
    tur = request.form.get("tur", "lisans_duzelt")
    aciklama = request.form.get("aciklama", "")

    if not repo_id:
        flash("Lütfen bir repo seçiniz.", "warning")
        return redirect(url_for("moderasyon.moderasyon_sayfasi"))

    try:
        moderasyon_service.submit_suggestion(uid, repo_id, tur, aciklama)
        flash("Düzeltme öneriniz başarıyla kaydedildi ve moderatör kuyruğuna eklendi.", "success")
    except (ValidationError, DatabaseError) as exc:
        flash(str(exc), "danger")

    return redirect(url_for("moderasyon.moderasyon_sayfasi"))


@moderasyon_bp.route("/moderasyon/degerlendir/<int:oneri_id>", methods=["POST"])
@moderator_required
def oneri_degerlendir(oneri_id: int):
    mod_id = session["user"]["kullanici_id"]
    karar = request.form.get("karar", "")
    yeni_lisans = request.form.get("yeni_lisans_kodu", "").strip() or None

    try:
        moderasyon_service.evaluate_suggestion(oneri_id, mod_id, karar, yeni_lisans)
        if karar == "onaylandi" and yeni_lisans:
            flash(
                f"Öneri #{oneri_id} onaylandı! Repo lisansı '{yeni_lisans}' olarak güncellendi, "
                f"değişiklik geçmişi işlendi ve etkilenen projelere yeniden tarama isteği açıldı.",
                "success",
            )
        elif karar == "onaylandi":
            flash(f"Öneri #{oneri_id} onaylandı.", "success")
        else:
            flash(f"Öneri #{oneri_id} reddedildi.", "info")
    except (ValidationError, DatabaseError) as exc:
        flash(str(exc), "danger")

    return redirect(url_for("moderasyon.moderasyon_sayfasi"))
