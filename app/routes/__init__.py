"""Sunum Katmanı Ortak Oturum / Yetki Dekoratörleri."""

from __future__ import annotations

from functools import wraps

from flask import flash, redirect, session, url_for


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            flash("Bu sayfayı görüntülemek için lütfen giriş yapınız.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped


def moderator_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        user = session.get("user")
        if not user:
            flash("Lütfen giriş yapınız.", "warning")
            return redirect(url_for("auth.login"))
        if user.get("rol") != "moderator":
            flash("Bu işlem için moderatör yetkisi gereklidir.", "danger")
            return redirect(url_for("moderasyon.moderasyon_sayfasi"))
        return view_func(*args, **kwargs)

    return wrapped
