"use strict";
const $=id=>document.getElementById(id);
const token=document.body.dataset.token, local=token.length>28;
let files={}, worker, seq=0, pending=new Map(), ready=false, busy=false;
let pane="Tarama", tab="Çalışan kod", file="katalog/tarama.py", step=0, last=null, state=null, scan=null, msg="", result=null, before=null;
let nodes=[], conditions={}, catalog=[], search="", kind="", task="", lic="", options={gorevler:[],lisanslar:[]}, details=null, report=null, tests=null, mysql=false, runArgs=null;
const sub={Bölümüm:"Katalog, lisans kontrolü ve SQL raporları için ilgili dosyayı buradan açabilirsin.",Tarama:"Modelin soy zincirini ve eğitim verisinin lisansını birlikte incele.",Katalog:"Model ve veri kümelerinin lisanslarını, görevlerini ve kaynaklarını incele.",Geçmiş:"Bu projede kaydedilen taramaları aç.",Raporlar:"Analitik sorgunun sonucunu ve veritabanının yürütme planını gör.",Testler:"Tarama kurallarını ayrı bir deneme veritabanında doğrula."};
const labels={dataset_celiskisi:"Eğitim verisinde ticari kullanım kısıtı",ticari_yasak:"Ticari kullanıma izin verilmiyor",turev_yasak:"Ata modelde türetme kısıtı",atif_gerekli:"Atıf gerekiyor",belirsiz_lisans:"Lisans bilgisi eksik",riskli:"Riskli",uygun:"Uygun",dikkat:"Dikkat"};
function node(t,x,c){const n=document.createElement(t);if(x!=null)n.textContent=x;if(c)n.className=c;return n}
function add(p,t,x,c){const n=node(t,x,c);p.append(n);return n}
function button(p,t,fn,c,requires=false){const b=add(p,"button",t,c);b.type="button";b.disabled=requires&&(!ready||busy);b.onclick=fn;return b}
function select(p,t,choices,val,change){const lab=add(p,"label",t),s=add(lab,"select");for(const [k,v] of choices){const opt=add(s,"option",v);opt.value=k}s.value=val;if(change)s.onchange=()=>change(s.value);return s}
function box(p,t,c=""){const n=add(p,"section",null,"box "+c);if(t)add(n,"h2",t);return n}
function table(p,rows){if(!rows.length){add(p,"p","Bu örnekte koşulu karşılayan kayıt yok.","empty");return}const keys=Object.keys(rows[0]),t=add(p,"table"),h=add(t,"tr");for(const k of keys)add(h,"th",k.replaceAll("_"," "));for(const r of rows){let line=add(t,"tr");for(const k of keys)add(line,"td",r[k]??"-")}}
function initWorker(){worker=new Worker("browser-worker.js");worker.onmessage=e=>{const a=pending.get(e.data.id);if(a){pending.delete(e.data.id);e.data.error?a[1](Error(e.data.error)):a[0](e.data.result)}};worker.onerror=e=>{for(const [,a] of pending)a[1](Error(e.message||"Python işçisi başlatılamadı."));pending.clear()}}
async function call(payload,init=false){if(local){const r=await fetch("/islem",{method:"POST",headers:{"Content-Type":"application/json","X-Panel":token},body:JSON.stringify(payload)});const out=await r.json();if(!r.ok)throw Error(out.hata||String(r.status));return out}
return new Promise((ok,bad)=>{const id=++seq;pending.set(id,[ok,bad]);worker.postMessage(init?{init:true,id,files,payload}:{id,payload})})}
async function act(data){if(busy||!ready)return;busy=true;msg="";render();
try{
let previousStatus=null;
if(data.action==="deney") {
    previousStatus=state?.taramalar[0]?.sonuc;
    const changed=await call({...data,action:"senaryo"});
    if(!changed.ok)throw Error(changed.hata);
    state=changed.durum;nodes=state.zincir;conditions=state.kosullar;result=null;
    data={action:"tara"};
}
const r=await call(data);state=r.durum;nodes=state.zincir;conditions=state.kosullar;last=r;runArgs=data;step=0;
if(["tara","sonuc","rollback"].includes(data.action)){scanTrace=r;scanAction=data;comparison=previousStatus;}
if(!r.ok){if(data.action==="rollback"){result={rollback:true,ok:r.sql.some(e=>e.sql==="ROLLBACK")&&state.tarama_adedi===before.tarama_adedi&&state.bulgu_adedi===before.bulgu_adedi&&state.bekleyen===before.bekleyen&&state.proje.risk_durumu===before.proje.risk_durumu};tab="SQL günlüğü"}else msg=r.hata}
else switch(data.action){case "tara": case "sonuc":scan=r.veri;result={scan};tab="Çalışan kod";file=data.action==="tara"?"katalog/tarama.py":"katalog/katalog.py";break;
case "senaryo": result=null;msg="Koşullar kaydedildi. Yeni sonuç için Tara'ya bas.";break;
case "katalog":catalog=r.veri.kayitlar;options=r.veri.secenekler||options;details=null;tab="Çalışan kod";file="katalog/katalog.py";break;
case "detay":case "esitle":details=r.veri;tab="Çalışan kod";break;
case "rapor":report=r.veri;tab="Dosyalar";file="sql/"+data.no+".sql";break;
case "test":tests=r.veri;tab="Dosyalar";file="test_katalog.py";break}}
catch(e){msg=e.message||String(e)}finally{busy=false;render()}}
function navTo(n){if(busy)return;pane=n;msg="";
if(n==="Tarama"){last=scanTrace;runArgs=scanAction;tab=result?.rollback?"SQL günlüğü":"Çalışan kod";step=0;}
else if(n==="Bölümüm"){tab="Dosyalar";file="katalog/tarama.py";}
render();if(n==="Katalog"&&ready&&!busy)act({action:"katalog",q:search,tur:kind,gorev:task,lisans:lic})}
const aliases = {
  "demo/model-a": "Özetleme modeli",
  "demo/model-b": "Temel model",
  "demo/dataset-c": "Eğitim metinleri",
  "demo/alternatif": "Alternatif özetleme modeli"
};
const displayName = key => aliases[key] || key;
const relation = {
  "Projeye eklenen kaynak": "Projede kullanmak istediğimiz kaynak",
  "Ata model": "Özetleme modelinin türetildiği model",
  "Eğitim verisi": "Temel modeli eğitmek için kullanılan veri"
};
let comparison = null, scanTrace = null, scanAction = null;
function showResponsibilities(w) {
  const c = box(w, "Katalog ve lisans taraması");
  add(c, "p", "Senin bölümün, projeye eklenen modelden başlayıp lisans bulgusunu kaydetmeye kadar uzanıyor. Bir dosya seçince sağda kaynağı açılır.", "desc");
  for (const [task, name, why] of [
    ["Modeli katalogda bul", "katalog/katalog.py", "Arama, model kartı ve kayıtlı tarama sonucu."],
    ["Modelin kaynaklarını tara", "katalog/tarama.py", "Ata modeli ve eğitim verisini bulur, lisans koşullarını denetler, bulguyu kaydeder."],
    ["Kataloğu güncelle", "katalog/senkron.py", "Model kartındaki değişiklikleri kataloğa işler."],
    ["Veritabanına bağlan", "katalog/db.py", "Bağlantı, SQL çalıştırma ve işlemi geri alma."],
    ["Verileri raporla", "sql/3.sql", "Ticari projelerde kaç projenin aynı veri kümesinden etkilendiğini hesaplar."],
    ["İndeksi ölç", "tools/olcum.py", "Toplu veri yükler ve MySQL sorgu planlarını karşılaştırır."],
    ["MySQL'de dene", "tools/mysql_dogrula.py", "Kısıtları, servis rolünü, taramayı ve geri almayı gerçek ODBC bağlantısıyla dener."]
  ]) {
    const row=add(c,"div",null,"item"), text=add(row,"div");
    add(text,"strong",task);add(text,"p",why,"small");
    button(row,"Kodu aç",()=>{file=name;tab="Dosyalar";drawCode()});
  }
  add(box(w,"Ortak uygulamaya bağlandığı yer"),"p","Birleştirme sırasında arkadaşının proje ekranından seçilen projenin ve oturumdaki kullanıcının kimliği gönderilecek. Tarama servisi bu projeye ait kaynakları inceler ve kaydedilen taramanın numarasını döndürür.");
}
function drawScan(w) {
  const saved=scanAction?.action==="sonuc";
  const c=box(w,null,"verdict "+(result?.scan?.tarama.sonuc||""));
  const current=result?.scan;
  if (result?.rollback) {
    add(c,"small","Geri alma deneyi");add(c,"h2",result.ok?"Yarım tarama kaydedilmedi":"Geri alma kontrolü başarısız");
    add(c,"p","Yazma işleminin sonunda bir hata oluşturuldu. Tarama ve bulgu sayısını önceki değerlerle karşılaştırabilirsin.");
    add(c,"p","Tarama: "+before.tarama_adedi+" -> "+state.tarama_adedi+" | Bulgu: "+before.bulgu_adedi+" -> "+state.bulgu_adedi);
  } else if(current) {
    const t=current.tarama, findings=current.bulgular;
    add(c,"small",(saved?"Geçmiş tarama":"Tarama sonucu")+" #"+t.tarama_id+" - "+labels[t.sonuc]);
    const restricted=findings.find(f=>f.sorun==="dataset_celiskisi");
    const title=restricted?"Eğitim verisi ticari kullanıma kapalı.":t.sonuc==="uygun"?"Taranan kaynaklarda engel bulunmadı.":t.sonuc==="dikkat"?"Bazı koşullar ayrıca incelenmeli.":"Bir lisans kısıtı bulundu.";
    add(c,"h2",title);
    if(restricted) {
      const demo = !mysql && restricted.eklenen==="demo/model-a" && restricted.kaynak==="demo/dataset-c";
      add(c,"p",demo?"Özetleme modelinin kendi lisansı ticari kullanıma izin veriyor. Ancak dayandığı temel model, ticari kullanımı kısıtlı metinlerle eğitilmiş.":displayName(restricted.eklenen)+" için tarama, eğitim verisinde bir kısıt buldu: "+displayName(restricted.kaynak)+".");
    } else if(!findings.length) add(c,"p","Bu taramada model, ata model ve eğitim verisi için değerlendirilen koşullar hiçbir bulgu üretmedi.");
    for(const f of findings) {
      if(f!==restricted)add(c,"p",(labels[f.sorun]||f.sorun)+" - "+displayName(f.kaynak));
      if(f.alternatif)add(c,"small","Aynı görevde önerilen model: "+displayName(f.alternatif));
      if(saved&&f.kaynak_yolu)add(c,"small",f.kaynak_yolu);
    }
    if(current.atiflar.length)add(c,"small","Atıf isteyen kaynaklar: "+current.atiflar.map(displayName).join(", "));
  } else {
    add(c,"h2",!ready?"Örnek proje açılıyor...":busy?"Lisanslar taranıyor...":"Proje taramaya hazır");
    add(c,"p","Tarama, projedeki kaynakların lisans koşullarını kullanım amacıyla karşılaştırır.");
  }
  if(comparison && current && !saved) {
    const a=add(c,"div",null,"delta");
    add(a,"span","Önce: "+labels[comparison]);add(a,"strong","Şimdi: "+labels[current.tarama.sonuc]);
  }
  const graph=box(w,"Hangi kaynaklar kontrol ediliyor?");
  const list=add(graph,"ol",null,"chain");
  for(const n of nodes){
    const li=add(list,"li"), name=add(li,"div");add(name,"strong",displayName(n.ad));
    const human=aliases[n.ad]?relation[n.role]:n.role;
    add(name,"p",human||n.role,"small");
    add(li,"span",n.ticari==null?"Ticari izin belirsiz":n.ticari?"Ticari izin var":"Ticari izin yok",n.ticari?"allowed":"limited");
  }
  if(!nodes.length)add(graph,"p",ready?"Projede kaynak bulunmuyor.":"Kaynaklar yükleniyor...","small");
  if(!mysql&&ready) {
    const exp=box(w,"İzin değişirse ne olur?","experiment");
    add(exp,"p","Eğitim metinlerinin ticari kullanım iznini değiştirip aynı projeyi yeniden tara. İki tarama da geçmişte kalır.");
    const permit=conditions.izin!=="evet";
    button(exp,permit?"Ticari izni aç ve tara":"Ticari izni kapat ve tara",()=>act({action:"deney",amac:conditions.amac,atif:conditions.atif,izin:permit?"evet":"hayir"}),"primary",true);
  }
  const extra=box(w),d=add(extra,"details");add(d,"summary","Diğer tarama işlemleri");
  button(d,"Aynı koşullarla tara",()=>act({action:"tara"}),"outline",true);
  if(!mysql&&ready) {
    button(d,"Geri almayı dene",()=>{before=state;act({action:"rollback"})},"outline",true);
    const form=add(d,"div",null,"formgrid");
    const a=select(form,"Projenin amacı",[["ticari","Ticari"],["akademik","Akademik"],["kisisel","Kişisel"]],conditions.amac);
    const v=select(form,"Eğitim verisinin ticari izni",[["hayir","Yok"],["evet","Var"],["bilinmiyor","Bilinmiyor"]],conditions.izin);
    const at=select(form,"Atıf gerekiyor mu?",[["0","Hayır"],["1","Evet"]],conditions.atif?"1":"0");
    button(d,"Bu koşullarla tara",()=>act({action:"deney",amac:a.value,izin:v.value,atif:at.value==="1"}),"outline",true);
  }
}
function drawCatalog(w){const c=box(w);const f=add(c,"div",null,"formgrid"),l=add(f,"label","Repo adı"),q=add(l,"input");q.value=search;q.placeholder="Model veya veri kümesi";const k=select(f,"Tür",[["","Tümü"],["model","Model"],["dataset","Veri kümesi"]],kind);const g=select(f,"Görev",[["","Tümü"],...options.gorevler.map(x=>[x,x])],task);const li=select(f,"Lisans",[["","Tümü"],...options.lisanslar.map(x=>[x.lisans_kodu,x.lisans_kodu])],lic);const find=()=>{search=q.value;kind=k.value;task=g.value;lic=li.value;act({action:"katalog",q:search,tur:kind,gorev:task,lisans:lic})};q.onkeydown=e=>{if(e.key==="Enter")find()};button(f,"Ara",find,"primary",true);
 for(const r of catalog){const a=add(c,"div",null,"item"),b=add(a,"div");add(b,"strong",r.ad);add(b,"div",r.lisans_kodu+" - "+r.tur,"small");button(a,"İncele",()=>act({action:"detay",id:r.repo_id}),"",true)}
 if(details){const d=box(w,details.repo.ad);add(d,"p",details.repo.lisans_kodu,"small");for(const path of details.yollar)add(d,"p",path.join(" → "),"path");table(d,details.ozellikler);if(details.gecmis.length)table(d,details.gecmis)}
 if(mysql){const d=box(w,"Hub eşitleme"),r=add(d,"div",null,"formgrid"),name=add(r,"input");name.placeholder="distilbert/distilbert-base-uncased";const t=select(r,"Tür",[["model","Model"],["dataset","Veri kümesi"]],"model");button(r,"Kartı güncelle",()=>act({action:"esitle",ad:name.value,tur:t.value}),"",true)}}
function render(){const n=$("nav");n.replaceChildren();for(const t of ["Tarama","Bölümüm","Katalog","Geçmiş","Raporlar","Testler"]){
 const b=button(n,t==="Tarama"?"Canlı örnek":t==="Bölümüm"?"Benim bölümüm":t,()=>navTo(t),pane===t?"active":"");
 b.disabled=busy;b.setAttribute("aria-current",pane===t?"page":"false");
}
 const purpose=conditions.amac||"ticari";
 $("title").textContent=pane==="Tarama"?(mysql?"Bu projede hangi lisans koşulları var?":purpose==="ticari"?"Bu modeli ücretli bir üründe kullanabilir miyiz?":"Bu model seçilen amaca uygun mu?"):pane==="Bölümüm"?"Benim bölümüm":pane;
 $("sub").textContent=pane==="Tarama"&&!mysql?"Bir metin özetleme uygulaması geliştiriyoruz. Seçtiğimiz modelin ve eğitiminde kullanılan verilerin lisanslarını birlikte kontrol ediyoruz.":sub[pane];
 $("inspect-title").textContent=pane==="Tarama"?"Python bu kararı nasıl verdi?":"Kod ve sorgular";
 const note=$("notice");note.hidden=!msg;note.textContent=msg;const w=$("workspace");w.replaceChildren();
 if(pane==="Bölümüm")showResponsibilities(w);else if(pane==="Tarama")drawScan(w);else if(pane==="Katalog")drawCatalog(w);else if(pane==="Geçmiş"){const c=box(w,"Son taramalar");for(const t of state?.taramalar||[]){const r=add(c,"div",null,"item");add(r,"strong","#"+t.tarama_id+" - "+labels[t.sonuc]);add(r,"small",t.bitis);button(r,"Aç",()=>{pane="Tarama";act({action:"sonuc",id:t.tarama_id})},"",true)}if(!state?.taramalar?.length)add(c,"p","Henüz tamamlanan tarama yok.","empty")}
 else if(pane==="Raporlar"){const c=box(w,"Analitik sorgu");const row=add(c,"div",null,"formgrid");const pick=select(row,"Sorgu",[["3","Etkilenen veri kümeleri"],["3-kisit","Ticari kullanım kısıtları"],["4","Yayıncı oranları"],["5","Son taramalar"]],runArgs?.no||"5");button(row,"Çalıştır",()=>act({action:"rapor",no:pick.value,plan:true}),"primary",true);if(report){table(box(w,"Sonuç"),report.satirlar);const d=box(w,"Yürütme planı");for(const [key,data]of Object.entries(report))if(key!=="satirlar"){add(d,"small",key);for(const entry of data)add(d,"pre",entry.detail||Object.values(entry).join(" - "))}}}
 else{const c=box(w,"Kabul testleri");add(c,"p","Her test kendi geçici veritabanını açar.","desc");button(c,"Testleri çalıştır",()=>act({action:"test"}),"primary",true);if(tests){const d=box(w,tests.basarili?"Testler geçti":"Test sonucu",tests.basarili?"good":"risk");add(d,"pre",tests.testler)}}drawCode()}
const methodLabels={tara:"Projeyi ve taramayı aç",yollar:"Soy zincirini oku",degerlendir:"Lisans koşullarını değerlendir",alternatif:"Uygun alternatif ara",sonuc:"Kaydedilen sonucu oku",ara:"Kataloğu ara",detay:"Repo detayını oku",lisans_duzenle:"Lisansı güncelle",degisiklik:"Etkilenen projeleri bul"};
function steps(){const seen=new Set(),groups=[];for(const x of (last?.iz||[])){if(!methodLabels[x[1]])continue;const key=x[0]+":"+x[1];if(!seen.has(key)){seen.add(key);groups.push({name:methodLabels[x[1]],file:"katalog/"+x[0],line:x[2],method:x[1]})}}return groups}
function colorLine(parent,txt){for(const chunk of txt.split(/(#[^\n]*|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b(?:def|if|else|elif|from|import|for|in|with|return|raise|yield|while|try|except|finally|class|SELECT|JOIN|WHERE|ORDER|GROUP|BY|INSERT|UPDATE|VALUES|LIMIT|AND|BEGIN|COMMIT|ROLLBACK)\b)/g)){if(!chunk)continue;if(/^["'#]/.test(chunk))add(parent,"em",chunk);else if(/^(def|if|else|elif|from|import|for|in|with|return|raise|yield|while|try|except|finally|class|[A-Z]{2,})$/.test(chunk))add(parent,"b",chunk);else parent.append(document.createTextNode(chunk))}}
function drawCode(){const tabs=$("tabs"),v=$("viewer");tabs.replaceChildren();v.replaceChildren();for(const t of ["Çalışan kod","SQL günlüğü","Dosyalar"])button(tabs,t,()=>{tab=t;drawCode()},(tab===t||(t==="Çalışan kod"&&tab==="İşlem adımları"))?"active":"");
 if(tab==="SQL günlüğü"){const list=add(v,"div",null,"scroll");if(!last?.sql?.length)add(list,"p","Bir işlem çalıştırdığında SQL komutları burada sıralanır.","inspect desc");for(const [i,e]of(last?.sql||[]).entries()){const a=add(list,"div",null,"sqlitem");add(a,"small",String(i+1).padStart(2,"0"));add(a,"pre",e.sql);if(e.args.length)add(a,"small",JSON.stringify(e.args))}return}
 if(tab==="Çalışan kod" && pane==="Tarama" && runArgs?.action==="tara" && last?.ticari_kontroller?.length){
   drawRule(v);return;
 }
 const ctrl=add(v,"div",null,"inspect");let at=0,shown=file,marked=new Set();
 if(tab==="Dosyalar"){const opts=Object.keys(files).sort();if(opts.length){select(ctrl,"Kaynak dosyası",opts.map(k=>[k,k]),file,f=>{file=f;drawCode()}).className="filepick"}}
 else{const gs=steps();if(gs.length){step=Math.min(step,gs.length-1);const g=gs[step];at=g.line;shown=g.file;marked=new Set(last.iz.filter(x=>"katalog/"+x[0]===shown&&x[1]===g.method).map(x=>x[2]));const row=add(ctrl,"div",null,"step");
 const prev=button(row,"Önceki",()=>{step--;drawCode()});prev.disabled=!step;const pick=select(row,"",gs.map((x,i)=>[String(i),(i+1)+". "+x.name]),String(step),val=>{step=Number(val);drawCode()});pick.setAttribute("aria-label","İşlem adımı");const next=button(row,"Sonraki",()=>{step++;drawCode()});next.disabled=step===gs.length-1;
 add(ctrl,"small",marked.size+" farklı Python satırı yürütüldü.")}else{shown="katalog/tarama.py";at=(files[shown]||"").split("\n").findIndex(s=>s.startsWith("def tara("))+1;add(ctrl,"p","Bir tarama çalıştığında yürütülen fonksiyonları buradan izleyebilirsin.","small")}}
 const wrap=add(v,"div",null,"codewrap");add(wrap,"div",shown,"filemeta");const listing=add(wrap,"div",null,"listing");let target=null;
 (files[shown]||"Kaynak yükleniyor...").split("\n").forEach((line,i)=>{const r=add(listing,"div",null,"line"+(marked.has(i+1)?" hit":""));add(r,"span",String(i+1),"num");colorLine(add(r,"span",null,"src"),line||" ");if(i+1===at){target=r;if(marked.size)r.classList.add("focus")}});if(target)listing.scrollTop=Math.max(0,target.offsetTop-listing.offsetTop-20)}
function drawRule(view){
  const checks=last.ticari_kontroller;
  const cause=scan?.bulgular.find(f=>["dataset_celiskisi","ticari_yasak","belirsiz_lisans"].includes(f.sorun));
  const record=checks.find(x=>x.ad===cause?.kaynak&&x.bulgu===cause?.sorun)||checks.find(x=>x.rol==="egitim")||checks[0];
  const header=add(view,"div",null,"ruleintro");
  add(header,"h3",displayName(record.ad));
  const flag=record.izin==null?"bilinmiyor":record.izin?"var":"yok";
  add(header,"p","Python'un okuduğu ticari izin: "+flag+". "+(record.bulgu?"Bu kontrolde kaydedilen bulgu: "+(labels[record.bulgu]||record.bulgu)+".":"Bu kontrol bir bulgu üretmedi."));
  const name="katalog/tarama.py", lines=files[name].split("\n");
  const start=lines.findIndex(l=>l.startsWith("def ticari_bulgu("));
  const wrap=add(view,"div",null,"codewrap");
  add(wrap,"div",name+" - ticari_bulgu","filemeta");
  const listing=add(wrap,"div",null,"listing");
  const ran=new Set(record.satirlar);
  for(let i=start;i>=0 && i<lines.length && lines[i].trim();i++){
    const row=add(listing,"div",null,"line"+(ran.has(i+1)?" hit":"")+(record.satirlar.at(-1)===i+1?" focus":""));
    add(row,"span",String(i+1),"num");colorLine(add(row,"span",null,"src"),lines[i]);
  }
  const footer=add(view,"div",null,"inspect footnote");
  const explanation=record.bulgu==="dataset_celiskisi"?"Vurgulanan return satırı, eğitim verisindeki kısıt için 90 risk puanı döndürüyor. Tarama 80 ve üzerini riskli sayıyor.":record.bulgu?"Vurgulanan return satırı, bu kaynaktaki sorunun türünü ve risk puanını döndürüyor.":"Vurgulanan return None satırı, bu kaynak için ticari kullanım sorunu bulunmadığını bildiriyor.";
  add(footer,"p",explanation);
  button(footer,"Taramanın tüm adımlarını gör",()=>{tab="İşlem adımları";drawCode()});
}
async function boot(){render();try{files=await (await fetch("sources.json")).json();if(!local)initWorker();const r=await call({action:"durum"},true);if(!r.ok)throw Error(r.hata);state=r.durum;mysql=r.mysql;nodes=state.zincir||[];conditions=state.kosullar||{amac:state.proje.kullanim_amaci,izin:"hayir",atif:false};ready=true;if(pane==="Katalog")await act({action:"katalog"});$("engine").textContent=mysql?"Python - MySQL / ODBC":"Python - SQLite";$("download").disabled=false;render();if(!local&&pane==="Tarama")await act({action:"tara"})}catch(e){msg="Panel açılamadı: "+(e.message||e);$("engine").textContent="Başlatma hatası";render()}}
$("download").disabled=true;$("download").onclick=()=>{const a=document.createElement("a");a.href="Bil372-Python.zip";a.download="Bil372-Python.zip";a.click()};boot();
