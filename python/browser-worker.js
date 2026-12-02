let database, runtime;
self.onmessage = async ({data}) => {
  try {
    if (data.init) {
      importScripts("runtime/pyodide.js");
      runtime = await loadPyodide({indexURL:new URL("runtime/", self.location.href).href});
      await runtime.loadPackage("sqlite3");
      for (const [name, source] of Object.entries(data.files)) {
        if (!name.endsWith(".py") && !name.endsWith(".sql")) continue;
        const path = "/bil372/"+name;
        runtime.FS.mkdirTree(path.substring(0,path.lastIndexOf("/")));
        runtime.FS.writeFile(path, source);
      }
      await runtime.runPythonAsync("import sys,json\nsys.path.insert(0,'/bil372')\nfrom katalog.db import connect,init_demo\nfrom katalog.islemler import calistir\ndb=connect(':memory:')\ninit_demo(db)");
    }
    runtime.globals.set("request_json",JSON.stringify(data.payload || {action:"durum"}));
    const raw=await runtime.runPythonAsync("json.dumps(calistir(db,json.loads(request_json)),default=str,ensure_ascii=False)");
    self.postMessage({id:data.id,result:JSON.parse(raw)});
  } catch(e) { self.postMessage({id:data.id,error:String(e.message||e)}); }
};
