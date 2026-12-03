import argparse
import os
import re
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from katalog.db import ROOT

def ifadeler(text):
    delim,part,out=";",[],[]
    for line in text.splitlines(keepends=True):
        m=re.match(r"\s*DELIMITER\s+(\S+)\s*$",line,re.I)
        if m and not "".join(part).strip():
            delim=m.group(1)
            continue
        part.append(line)
        joined="".join(part).rstrip()
        if joined.endswith(delim) and joined.count("'")%2==0:
            out.append(joined[:-len(delim)].strip())
            part=[]
    if "".join(part).strip():out.append("".join(part).strip())
    return [s for s in out if s]

def uygula(cn,name,database="bilProje"):
    text=(ROOT/"mysql"/(name+".sql")).read_text(encoding="utf-8")
    text=re.sub(r"\bbilProje\b",database,text)
    cur=cn.cursor()
    for stmt in ifadeler(text):
        cur.execute(stmt)
        while True:
            if cur.description:
                cols=[d[0] for d in cur.description]
                for row in cur.fetchall():print("   ",dict(zip(cols,row)))
            if not cur.nextset():break
    cur.close()

def env_dsn():
    ayar=dict(os.environ)
    env=ROOT.parent/".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k,v=line.split("=",1)
                ayar.setdefault(k.strip(),v.strip())
    if not ayar.get("DB_USER"):return None
    return "DRIVER={%s};SERVER=%s;PORT=%s;UID=%s;PWD=%s;CHARSET=utf8mb4"%(ayar.get("DB_DRIVER","MySQL ODBC 8.4 Unicode Driver"),
        ayar.get("DB_HOST","127.0.0.1"),ayar.get("DB_PORT","3306"),ayar["DB_USER"],ayar.get("DB_PASSWORD",""))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description="MySQL betiklerini ODBC üzerinden sırayla uygular.")
    parser.add_argument("--dsn",default=os.environ.get("KATALOG_ODBC_YONETICI") or env_dsn())
    parser.add_argument("--veritabani",default="bilProje")
    parser.add_argument("--dosyalar",nargs="+",default=["tablolar","01_katalog","02_demo","03_indeks","04_demo_rol"])
    parser.add_argument("--sifirla",action="store_true")
    args=parser.parse_args()
    if not args.dsn:raise SystemExit("KATALOG_ODBC_YONETICI, .env veya --dsn gerekli.")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}",args.veritabani):raise SystemExit("Veritabanı adı geçersiz.")
    import pyodbc
    cn=pyodbc.connect(args.dsn,autocommit=True)
    try:
        if args.sifirla:cn.cursor().execute("DROP DATABASE IF EXISTS `"+args.veritabani+"`")
        for name in args.dosyalar:
            print(name+".sql ->",args.veritabani)
            uygula(cn,name,args.veritabani)
    finally:cn.close()
