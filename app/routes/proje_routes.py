"""Sunum Katmanı - Projelerim, Proje Detayı, Repo Ekle/Çıkar ve Tarama İstekleri."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.dal.db import DatabaseError
from app.routes import login_required
from app.services import proje_service
from app.services.auth_service import ValidationError

proje_bp = Blueprint("proje", __name__)


@proje_bp.route("/projelerim", methods=["GET"])
@login_required
def projelerim():
    uid = session["user"]["kullanici_id"]
    try:
        data = proje_service.get_projects_dashboard(uid)
    except DatabaseError as exc:
        flash(str(exc), "danger")
        data = {"ozet": None, "projeler": [], "bekleyen_istekler": []}
    return render_template("projelerim.html", **data)


@proje_bp.route("/projelerim/olustur", methods=["POST"])
@login_required
def proje_olustur():
    uid = session["user"]["kullanici_id"]
    ad = request.form.get("ad", "")
    kullanim_amaci = request.form.get("kullanim_amaci", "akademik")

    try:
        yeni_id = proje_service.create_project(uid, ad, kullanim_amaci)
        flash(f"'{ad.strip()}' projesi başarıyla oluşturuldu!", "success")
        return redirect(url_for("proje.proje_detay", proje_id=yeni_id))
    except (ValidationError, DatabaseError) as exc:
        flash(str(exc), "danger")
        return redirect(url_for("proje.projelerim"))


@proje_bp.route("/projelerim/<int:proje_id>", methods=["GET"])
@login_required
def proje_detay(proje_id: int):
    uid = session["user"]["kullanici_id"]
    try:
        data = proje_service.get_project_detail(proje_id, uid)
    except DatabaseError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("proje.projelerim"))

    if not data:
        flash("Proje bulunamadı veya erişim yetkiniz yok.", "warning")
        return redirect(url_for("proje.projelerim"))

    return render_template("proje_detay.html", **data)


@proje_bp.route("/projelerim/<int:proje_id>/amac-guncelle", methods=["POST"])
@login_required
def amac_guncelle(proje_id: int):
    uid = session["user"]["kullanici_id"]
    yeni_amac = request.form.get("kullanim_amaci", "")
    try:
        degisti = proje_service.change_project_purpose(proje_id, uid, yeni_amac)
        if degisti:
            flash(
                f"Kullanım amacı '{yeni_amac}' olarak güncellendi. "
                f"trg_proje_amac_degisimi trigger'ı projedeki repolar için otomatik tarama isteği açtı!",
                "success",
            )
        else:
            flash("Kullanım amacı zaten seçili değerde.", "info")
    except (ValidationError, DatabaseError) as exc:
        flash(str(exc), "danger")

    return redirect(url_for("proje.proje_detay", proje_id=proje_id))


@proje_bp.route("/projelerim/<int:proje_id>/sil", methods=["POST"])
@login_required
def proje_sil(proje_id: int):
    uid = session["user"]["kullanici_id"]
    try:
        if proje_service.delete_project(proje_id, uid):
            flash("Proje ve bağlı kayıtları silindi.", "success")
        else:
            flash("Silinecek proje bulunamadı.", "warning")
    except DatabaseError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("proje.projelerim"))


@proje_bp.route("/projelerim/<int:proje_id>/repo-ekle", methods=["POST"])
@login_required
def repo_ekle(proje_id: int):
    uid = session["user"]["kullanici_id"]
    repo_id = request.form.get("repo_id", type=int)
    if not repo_id:
        flash("Lütfen eklenecek bir model veya dataset seçiniz.", "warning")
        return redirect(url_for("proje.proje_detay", proje_id=proje_id))

    try:
        proje_service.add_repo(proje_id, repo_id, uid)
        flash("Repo projeye eklendi ve otomatik tarama isteği oluşturuldu.", "success")
    except DatabaseError as exc:
        flash(str(exc), "danger")

    return redirect(url_for("proje.proje_detay", proje_id=proje_id))


@proje_bp.route("/projelerim/<int:proje_id>/repo-cikar/<int:repo_id>", methods=["POST"])
@login_required
def repo_cikar(proje_id: int, repo_id: int):
    uid = session["user"]["kullanici_id"]
    try:
        if proje_service.remove_repo(proje_id, repo_id, uid):
            flash("Repo projeden çıkarıldı.", "info")
        else:
            flash("Kayıt bulunamadı.", "warning")
    except DatabaseError as exc:
        flash(str(exc), "danger")

    return redirect(url_for("proje.proje_detay", proje_id=proje_id))
