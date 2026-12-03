import argparse
import json
import os
import platform
import re
import statistics
import time
from collections import Counter,defaultdict
from datetime import datetime,timedelta
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from katalog.db import connect,env_dsn,ROOT

SORGULAR=("3","3-kisit","4","5")
TEKRAR=5

def yukle(db,n,dest):
    if n<250000:raise ValueError("Ölçüm için en az 250000 satır girin.")
    if db.rows("SELECT DATABASE() AS ad")[0]["ad"]=="bilProje":raise ValueError("Ölçüm ayrı bir veritabanında yapılır.")
    if db.rows("SELECT tarama_id FROM tarama WHERE tarama_id<=-1000000 LIMIT 1"):
        raise ValueError("Ölçüm kayıtları zaten var.")
    times=[]
    with db.transaction():
        def batch(sql,rows):
            from itertools import islice
            it=iter(rows)
            start,count=time.perf_counter(),0
            while True:
                part=list(islice(it,1000))
                if not part:break
                marks="("+",".join("?" for _ in part[0])+")"
                db.connection.cursor().execute(sql+" VALUES "+",".join([marks]*len(part)),tuple(v for row in part for v in row)).close()
                count+=len(part)
            times.append((sql.split()[2].split("(")[0],count,time.perf_counter()-start))
        batch("INSERT INTO yayinci(yayinci_id,ad,tur)",((-1000-i,f"Ölçüm {i}","universite") for i in range(12)))
        batch("INSERT INTO repo(repo_id,ad,tur,lisans_kodu)",((-2000-i,f"olcum/veri-{i}","dataset","DEMO-NC" if not i else "DEMO-ATIF") for i in range(20)))
        batch("INSERT INTO dataset(repo_id,satir_sayisi,dil)",((-2000-i,1200+i,"tr") for i in range(20)))
        batch("INSERT INTO repo(repo_id,ad,tur,yayinci_id,lisans_kodu,gorev_id)",((-3000-i,f"olcum/model-{i}","model",-1000-i%12,"DEMO-ACIK",-1) for i in range(120)))
        batch("INSERT INTO model(repo_id,parametre_sayisi,mimari)",((-3000-i,100000+i,"demo") for i in range(120)))
        batch("INSERT INTO model_dataset(model_id,dataset_id)",((-3000-i,-2000-i%20) for i in range(120)))
        batch("INSERT INTO proje(proje_id,kullanici_id,ad,kullanim_amaci,risk_durumu)",((-4000-i,-1,f"Ölçüm {i}","ticari","dikkat" if i%20 else "riskli") for i in range(600)))
        batch("INSERT INTO proje_repo(proje_id,repo_id)",((-4000-i,-3000-i%120) for i in range(600)))
        t=datetime(2026,11,1)
        def scans():
            for i in range(n):
                when=t+timedelta(seconds=i*3)
                yield -1000000-i,-4000-i%600,"elle",when,when+timedelta(seconds=1),"dikkat" if i%20 else "riskli"
        batch("INSERT INTO tarama(tarama_id,proje_id,tur,baslangic,bitis,sonuc)",scans())
        batch("INSERT INTO bulgu(tarama_id,bulgu_no,repo_id,sebep_repo_id,sorun,risk_puani)",
              ((-1000000-i,1,-3000-i%120,-2000-i%20,"atif_gerekli" if i%20 else "dataset_celiskisi",20 if i%20 else 90) for i in range(n)))
    dest.mkdir(parents=True,exist_ok=True)
    with open(dest/"yukleme.tsv","w",encoding="utf-8") as f:
        f.write("tablo\tsatir\tsure_sn\n"+"".join(f"{a}\t{b}\t{c:.2f}\n" for a,b,c in times))
    with open(dest/"count.tsv","w",encoding="utf-8") as f:
        f.write("tablo\tCOUNT(*)\n")
        for table in ("tarama","bulgu","proje","repo"):
            count=db.rows("SELECT COUNT(*) AS adet FROM "+table)[0]["adet"]
            print(table,count)
            f.write(f"{table}\t{count}\n")

def beklenen(n):
    projects,limited,pubs,last=defaultdict(set),defaultdict(set),defaultdict(lambda:[0,0]),{}
    for i in range(n):
        data,project,high=-2000-i%20,-4000-i%600,i%20==0
        projects[data].add(project)
        if high:limited[data].add(project)
        pubs[f"Ölçüm {i%120%12}"][0]+=1
        pubs[f"Ölçüm {i%120%12}"][1]+=high
        last[project]=i
    overall=sum(v[1] for v in pubs.values())/sum(v[0] for v in pubs.values())
    q3=sorted(((d,f"olcum/veri-{-2000-d}",len(p)) for d,p in projects.items() if len(p)>=5),key=lambda r:(-r[2],r[0]))
    q3k=sorted(((d,f"olcum/veri-{-2000-d}",len(p)) for d,p in limited.items() if len(p)>=5),key=lambda r:(-r[2],r[0]))
    q4=sorted(((a,v[0],round(100*v[1]/v[0],2)) for a,v in pubs.items() if v[1]/v[0]>overall),key=lambda r:(-r[2],r[0]))
    q5=sorted(Counter("atif_gerekli" if i%20 else "dataset_celiskisi" for i in last.values()).items(),key=lambda r:(-r[1],r[0]))
    return {"3":q3,"3-kisit":q3k,"4":q4,"5":q5}

def ozet(no,rows):
    if no in ("3","3-kisit"):return [(int(r["repo_id"]),r["veri_kumesi"],int(r["proje_sayisi"])) for r in rows]
    if no=="4":return [(r["yayinci"],int(r["bulgu_sayisi"]),round(float(r["yuksek_risk_yuzdesi"]),2)) for r in rows]
    return [(r["sorun"],int(r["bulgu_sayisi"])) for r in rows]

def sure(plan):
    m=re.search(r"actual time=[\d.]+\.\.([\d.]+)",plan)
    return float(m.group(1)) if m else None

def olc(db,n,dest):
    if db.rows("SELECT DATABASE() AS ad")[0]["ad"]=="bilProje":raise ValueError("Ölçüm ayrı bir veritabanında yapılır.")
    if db.rows("SHOW INDEX FROM bulgu WHERE Key_name='ix_bulgu_sorun_kaynak'"):
        db.write("DROP INDEX ix_bulgu_sorun_kaynak ON bulgu")
    dest.mkdir(parents=True,exist_ok=True)
    expected=beklenen(n)
    before,results={},[]
    for phase in ("once","sonra"):
        if phase=="sonra":
            db.write("CREATE INDEX ix_bulgu_sorun_kaynak ON bulgu(sorun,sebep_repo_id,tarama_id)")
        db.rows("ANALYZE TABLE bulgu,tarama,proje")
        for no in SORGULAR:
            sql=(ROOT/"sql"/(no+".sql")).read_text(encoding="utf-8")
            rows=db.rows(sql)
            if phase=="once":before[no]=rows
            elif before[no]!=rows:raise ValueError("Sonuçlar değişti: "+no)
            if ozet(no,rows)!=expected[no]:raise ValueError("Sonuç beklenenden farklı: "+no)
            tree="\n".join(r["EXPLAIN"] for r in db.rows("EXPLAIN FORMAT=TREE "+sql))
            cost=float(json.loads(db.rows("EXPLAIN FORMAT=JSON "+sql)[0]["EXPLAIN"])["query_block"]["cost_info"]["query_cost"])
            runs=["\n".join(r["EXPLAIN"] for r in db.rows("EXPLAIN ANALYZE "+sql)) for _ in range(TEKRAR)]
            (dest/f"{no}-{phase}-plan.txt").write_text(tree+"\n",encoding="utf-8")
            (dest/f"{no}-{phase}-gercek.txt").write_text("\n\n".join(runs)+"\n",encoding="utf-8")
            with open(dest/f"{no}-{phase}-sonuc.tsv","w",encoding="utf-8") as f:
                f.write("\t".join(rows[0])+"\n"+"".join("\t".join(str(v) for v in r.values())+"\n" for r in rows))
            ms=[sure(r) for r in runs]
            results.append({"sorgu":no,"evre":phase,"satir":len(rows),"ms":statistics.median(ms),"en_az":min(ms),"en_cok":max(ms),
                            "maliyet":cost,"indeks":"ix_bulgu_sorun_kaynak" in runs[0]})
            print(no,phase,len(rows),"satır",round(statistics.median(ms),1),"ms","maliyet",round(cost))
    with open(dest/"ozet.tsv","w",encoding="utf-8") as f:
        f.write("sorgu\tsatir\tonce_ms\tsonra_ms\tonce_aralik\tsonra_aralik\tonce_maliyet\tsonra_maliyet\tindeks_kullanildi\n")
        for no in SORGULAR:
            a,b=[r for r in results if r["sorgu"]==no]
            aralik_a=f"{a['en_az']:.1f}-{a['en_cok']:.1f}"
            aralik_b=f"{b['en_az']:.1f}-{b['en_cok']:.1f}"
            f.write(f"{no}\t{b['satir']}\t{a['ms']:.1f}\t{b['ms']:.1f}\t{aralik_a}\t{aralik_b}\t{a['maliyet']:.0f}\t{b['maliyet']:.0f}\t{'evet' if b['indeks'] else 'hayır'}\n")

def ortam(db,dest):
    import pyodbc
    row=db.rows("SELECT VERSION() AS v,@@innodb_buffer_pool_size AS b,@@transaction_isolation AS i")[0]
    info={"zaman":datetime.now().strftime("%Y-%m-%d %H:%M"),"mysql":row["v"],"innodb_buffer_pool_size":row["b"],"yalitim":row["i"],
          "odbc":db.connection.getinfo(pyodbc.SQL_DRIVER_NAME)+" "+db.connection.getinfo(pyodbc.SQL_DRIVER_VER),"pyodbc":pyodbc.version,
          "python":platform.python_version(),"sistem":platform.platform(),"cpu":os.cpu_count()}
    with open(dest/"ortam.tsv","w",encoding="utf-8") as f:
        f.write("alan\tdeger\n"+"".join(f"{k}\t{v}\n" for k,v in info.items()))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description="MySQL: ayrı ölçüm veritabanında toplu yükleme ve fiziksel indeks karşılaştırması.")
    parser.add_argument("islem",choices=["yukle","olc"])
    parser.add_argument("--adet",type=int,default=250000)
    parser.add_argument("--veritabani",default="bilOlcum")
    parser.add_argument("--cikti",type=Path,default=ROOT/"docs"/"olcum-python")
    args=parser.parse_args()
    db=connect(os.environ.get("KATALOG_ODBC") or env_dsn(args.veritabani))
    try:
        args.cikti.mkdir(parents=True,exist_ok=True)
        ortam(db,args.cikti)
        if args.islem=="yukle":yukle(db,args.adet,args.cikti)
        else:olc(db,args.adet,args.cikti)
    finally:db.connection.close()
