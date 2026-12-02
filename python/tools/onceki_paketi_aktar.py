from pathlib import Path
from zipfile import ZipFile
import sys
root=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2:raise SystemExit("Kullanım: python tools/onceki_paketi_aktar.py eski-proje.zip")
with ZipFile(sys.argv[1]) as archive:
    names=archive.namelist()
    base=next((name[:-len("tablolar.sql")] for name in names if name.endswith("/tablolar.sql")),None)
    if base is None:raise SystemExit("Önceki BİL372 şeması bulunamadı.")
    for name in names:
        if not name.startswith(base) or name.endswith("/"):continue
        rel=name[len(base):]
        if rel=="tablolar.sql" or rel in ("tools/veri_uret.py","tools/plan_olc.py") or rel.startswith(("sql/","docs/","src/main/resources/sorgu/")):
            target=(root/"onceki"/rel).resolve()
            if not target.is_relative_to((root/"onceki").resolve()):raise ValueError("Geçersiz yol")
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(archive.read(name))
print("Ortak MySQL şeması, veri üretici, ölçümler ve rapor ekleri onceki klasöründe.")
