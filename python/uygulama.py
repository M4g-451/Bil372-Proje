import os
import sys
from pathlib import Path
from flask import request, session, url_for

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app
from katalog.web import bp

app = create_app()
app.register_blueprint(bp)

@app.after_request
def menu(resp):
    if resp.mimetype != "text/html" or resp.direct_passthrough or not session.get("user"):
        return resp
    html = resp.get_data(as_text=True)
    if '<nav class="nav-links">' not in html:
        return resp
    ep = request.endpoint or ""
    k = ' class="active"' if ep in ("katalog.katalog","katalog.repo") else ""
    t = ' class="active"' if ep in ("katalog.projeler","katalog.sonuc_sayfasi") else ""
    ek = f'<a href="{url_for("katalog.katalog")}"{k}>Katalog</a><a href="{url_for("katalog.projeler")}"{t}>Tarama</a>'
    resp.set_data(html.replace("</nav>", ek+"</nav>", 1))
    return resp

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("FLASK_PORT","5000")), debug=os.getenv("FLASK_DEBUG")=="1")
