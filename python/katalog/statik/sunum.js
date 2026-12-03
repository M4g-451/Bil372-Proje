(function(){
  const veri=JSON.parse(document.getElementById("sunum-veri").textContent||"[]");
  const kok=document.getElementById("sunum-kok");
  const e=(etiket,sinif,metin)=>{const x=document.createElement(etiket);if(sinif)x.className=sinif;if(metin!=null)x.textContent=metin;return x};
  const rozet=(metin,tur)=>e("span","badge badge-"+(tur||"muted"),metin);
  const yardimci=new Set(["execute","rows","write","last_id","__init__","connect","rollback","get_connection",
    "_build_connection_string","fetch_all_dicts","fetch_one_dict","db_cursor","inject_session_user","wrapped",
    "giris","kullanici","baglan"]);
  let hepsi=false;try{hepsi=localStorage.getItem("sunum-hepsi")==="1"}catch(_){}
  let acik=false;try{acik=localStorage.getItem("sunum")==="1"}catch(_){}
  const dugme=e("button",null,"Nasıl çalıştı?");dugme.id="sunum-ac";
  const panel=e("aside");panel.id="sunum";panel.hidden=!acik;
  const ust=e("header");ust.append(e("h2",null,"Sunum paneli - son istekler"));
  const sayfa=e("a",null,"Sistem sayfası");sayfa.href="/sunum";ust.append(sayfa);
  const secim=e("label","secim");const kutucuk=e("input");kutucuk.type="checkbox";kutucuk.checked=hepsi;
  secim.append(kutucuk,document.createTextNode("yardımcılar"));ust.append(secim);
  kutucuk.onchange=()=>{try{localStorage.setItem("sunum-hepsi",kutucuk.checked?"1":"0")}catch(_){}location.reload()};
  const kapat=e("button",null,"Kapat");ust.append(kapat);
  const govde=e("div","govde");panel.append(ust,govde);
  const ayarla=d=>{panel.hidden=!d;dugme.hidden=d;try{localStorage.setItem("sunum",d?"1":"0")}catch(_){}};
  dugme.onclick=()=>ayarla(true);kapat.onclick=()=>ayarla(false);ayarla(acik);
  if(!veri.length)govde.append(e("p","muted","Henüz kayıt yok. Sayfada gezindikçe her isteğin çalıştırdığı kod ve SQL burada görünür."));
  veri.forEach((k,i)=>{
    const kutu=e("details","istek");kutu.open=i===0||(i===1&&veri[0].yontem==="GET"&&k.yonlendirme);
    const bas=e("summary");
    bas.append(rozet(k.yontem,k.yontem==="POST"?"warning":"primary"),e("span","yol",k.yol),rozet(String(k.durum),k.durum>=400?"danger":k.durum>=300?"muted":"success"),rozet(k.ms+" ms"));
    if(k.sahip)bas.append(rozet(k.sahip,k.sahip.startsWith("Katalog")?"success":"primary"));
    kutu.append(bas);
    const ic=e("div","ic");kutu.append(ic);
    const yazma=k.sql.filter(s=>/^(INSERT|UPDATE|DELETE|CALL)/i.test(s.sql)).length;
    const tetik=[...new Set(k.sql.flatMap(s=>s.tetik))];
    const hata=k.sql.find(s=>s.hata);
    const cagrilar=[];
    k.cagri.filter(c=>hepsi||!yardimci.has(c.fonk)).forEach(c=>{const son=cagrilar[cagrilar.length-1];
      if(son&&son.fonk===c.fonk&&son.dosya===c.dosya&&son.derinlik===c.derinlik)son.kez++;else cagrilar.push({...c,kez:1})});
    let ozet=new Set(cagrilar.map(c=>c.dosya+c.fonk)).size+" fonksiyon, "+k.sql.length+" SQL ("+yazma+" yazma)";
    if(tetik.length)ozet+=", tetikleyici: "+tetik.join(", ");
    if(k.yonlendirme)ozet+=" -> "+k.yonlendirme+" sayfasına yönlendirdi";
    ic.append(e("p","ozet",ozet));
    if(hata)ic.append(e("p","ozet","Veritabanı işlemi durdurdu: "+hata.hata));
    if(cagrilar.length){
      ic.append(e("h3",null,"Çalışan Python kodu"));
      const kodAlani=e("div");
      const taban=Math.min(...cagrilar.map(c=>c.derinlik));
      cagrilar.forEach(c=>{
        const s=e("div","cagri");s.style.paddingLeft=(.3+(c.derinlik-taban)*.9)+"rem";
        s.append(e("span",null,c.fonk+"()"),e("span","dosya",c.dosya+":"+c.satir));
        if(c.kez>1)s.append(e("span","kez","×"+c.kez));
        s.onclick=()=>{
          ic.querySelectorAll(".cagri.secili").forEach(x=>x.classList.remove("secili"));s.classList.add("secili");
          const p=k.kod.find(x=>x.dosya===c.dosya&&x.satirlar.some(r=>r[0]<=c.satir)&&x.satirlar.some(r=>r[0]>=c.satir));
          kodAlani.innerHTML="";if(!p)return;
          const blok=e("div","kod");
          p.satirlar.forEach(([no,metin,calisti])=>{const d=e("div",calisti?"calisti":"");d.append(e("span",null,no),document.createTextNode(metin));blok.append(d)});
          kodAlani.append(e("div","bilgi",p.dosya+": yeşil satırlar bu istekte çalıştı"),blok);
        };
        ic.append(s);
      });
      ic.append(kodAlani);
    }
    if(k.sql.length){
      ic.append(e("h3",null,"Veritabanına giden SQL"));
      k.sql.forEach((s,j)=>{
        const islem=/^(COMMIT|ROLLBACK|START TRANSACTION|BEGIN)/i.test(s.sql);
        const satir=e("div","sql"+(s.hata?" hatali":islem?" islem":/^(INSERT|UPDATE|DELETE|CALL)/i.test(s.sql)?" yazma":""));
        satir.append(e("code",null,(j+1)+". "+s.sql));
        const b=e("div","bilgi");b.append(e("span",null,s.ms+" ms"));
        if(s.args.length)b.append(e("span",null,"parametreler: "+s.args.join(", ")));
        if(s.satir!=null&&s.satir>=0)b.append(rozet(s.satir+" satır"));
        if(s.yordam)b.append(rozet("saklı yordam: "+s.yordam,"primary"));
        s.gorunum.forEach(v=>b.append(rozet("görünüm: "+v,"primary")));
        s.tetik.forEach(t=>b.append(rozet("tetikleyici: "+t,"warning")));
        if(s.hata)b.append(rozet("hata","danger"),e("span",null,s.hata));
        satir.append(b);ic.append(satir);
      });
    }
    govde.append(kutu);
  });
  kok.append(dugme,panel);
})();
