import os
import sys
from pathlib import Path
from flask import request, session, url_for

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app
from katalog import sunum
from katalog.web import bp

app = create_app()
app.register_blueprint(bp)
sunum.kur(app)

for kural in list(app.url_map.iter_rules()):
    if "<int:" in kural.rule:
        app.add_url_rule(kural.rule.replace("<int:", "<int(signed=True):"), kural.endpoint+"_eksi",
                         app.view_functions[kural.endpoint], methods=kural.methods)

TARA = ('<div class="card"><h2>Lisans taraması</h2><p class="muted" style="margin-bottom:0.9rem;">Projedeki model ve veri '
        'kümelerinin atalarını ve eğitim verilerini de kontrol eder. Bekleyen tarama istekleri tarama bitince kapanır.</p>'
        '<form method="POST" action="%s" class="inline-form"><button type="submit" class="btn btn-primary">Bu projeyi tara</button>'
        '<a href="%s" class="muted">Tarama geçmişi</a></form></div>')

@app.after_request
def menu(resp):
    if resp.mimetype != "text/html" or resp.direct_passthrough or not session.get("user"):
        return resp
    html = resp.get_data(as_text=True)
    if '<nav class="nav-links">' not in html:
        return resp
    ep = request.endpoint or ""
    secili = lambda *ler: ' class="active"' if ep in ler else ""
    ek = (f'<a href="{url_for("katalog.katalog")}"{secili("katalog.katalog","katalog.repo")}>Katalog</a>'
          f'<a href="{url_for("katalog.projeler")}"{secili("katalog.projeler","katalog.sonuc_sayfasi")}>Tarama</a>'
          f'<a href="{url_for("sunum.sayfa")}"{secili("sunum.sayfa","sunum.sorgu","sunum.test")}>Sistem</a>')
    html = html.replace("</nav>", ek+"</nav>", 1)
    if ep in ("proje.proje_detay", "proje.proje_detay_eksi") and '<div class="grid-2">' in html:
        pid = request.view_args["proje_id"]
        kart = TARA % (url_for("katalog.baslat", pid=pid), url_for("katalog.projeler"))
        html = html.replace('<div class="grid-2">', kart+'<div class="grid-2">', 1)
    resp.set_data(html)
    return resp

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("FLASK_PORT","5000")), debug=os.getenv("FLASK_DEBUG")=="1")
