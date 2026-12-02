from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from threading import Timer
from urllib.parse import urlsplit
import json
import os
import secrets
import webbrowser
from katalog.db import ROOT,connect,sqlite_hazirla
from katalog.islemler import calistir

def dosyalar():
    names=json.loads((ROOT/"dosyalar.json").read_text(encoding="utf-8"))
    source = {name:(ROOT/name).read_text(encoding="utf-8") for name in names}
    for path in (ROOT/"onceki").rglob("*"):
        if path.is_file() and not path.is_symlink() and path.suffix in (".sql",".py",".md",".dot",".tsv",".txt"):
            source[path.relative_to(ROOT).as_posix()]=path.read_text(encoding="utf-8")
    return source

def baslat():
    token=secrets.token_urlsafe(32)
    path=str(ROOT/"kisisel-demo.sqlite")
    if not os.environ.get("KATALOG_ODBC"):sqlite_hazirla(path)
    files=dosyalar()
    class Handler(BaseHTTPRequestHandler):
        def send(self,code,content,mime):
            self.send_response(code)
            self.send_header("Content-Type",mime+"; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        def do_GET(self):
            if self.headers.get("Host") != host:
                return self.send_error(403)
            if self.path == "/sources.json":
                return self.send(200, json.dumps(files,ensure_ascii=False).encode(), "application/json")
            if self.path == "/Bil372-Python.zip":
                stream = BytesIO()
                with ZipFile(stream, "w", ZIP_DEFLATED) as bundle:
                    for name, source in files.items():
                        bundle.writestr("Bil372-Python/"+name, source)
                return self.send(200, stream.getvalue(), "application/zip")
            if self.path != "/":
                return self.send_error(404)
            html = files["panel.html"].replace("{{LOCAL_TOKEN}}", token)
            html = html.replace("{{PANEL_CSS}}", "<style>"+files["panel.css"]+"</style>").replace("{{PANEL_JS}}", "<script>"+files["panel.js"]+"</script>")
            self.send(200, html.encode(), "text/html")
        def do_POST(self):
            if self.path!="/islem":return self.send_error(404)
            if self.headers.get("Host")!=host or self.headers.get("X-Panel")!=token:return self.send_error(403)
            if self.headers.get("Origin") not in (None,"http://"+host):return self.send_error(403)
            db=None
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=8192:raise ValueError("İstek boyutu geçersiz.")
                data=json.loads(self.rfile.read(n))
                db=connect(path)
                result=calistir(db,data,int(os.getenv("KATALOG_OWNER","-1")),int(os.getenv("KATALOG_PROJE","-1")))
                self.send(200,json.dumps(result,default=str,ensure_ascii=False).encode(),"application/json")
            except (ValueError, KeyError,TypeError) as exc:self.send(400,json.dumps({"hata":str(exc)}).encode(),"application/json")
            except Exception as exc:self.send(500,json.dumps({"hata":"Beklenmeyen hata: "+str(exc)}).encode(),"application/json")
            finally:
                if db is not None:db.connection.close()
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    host="127.0.0.1:"+str(server.server_port)
    address="http://"+host+"/"
    print(address,flush=True)
    Timer(.3,webbrowser.open,args=(address,)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":baslat()
