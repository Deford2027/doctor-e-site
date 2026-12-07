import urllib.request, os, re, json

OUT = "/root/projects/doctor-e/export/pages"
import xml.etree.ElementTree as ET
t = ET.parse("/root/projects/doctor-e/export/data/sitemap.xml")
urls = [e.text for e in t.iter() if e.tag.endswith("loc")]
extra = ["/header","/thankpage","/thankpage_pronocode","/personal-data-consent",
         "/advertising-consent","/cookie-policy","/members/login","/members/recover-password"]
urls += ["https://doctor-e.ru"+p for p in extra]

def name_for(u):
    p = u.replace("https://doctor-e.ru","").strip("/")
    return (p or "index").replace("/","__") + ".html"

report = {}
for u in urls:
    req = urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0 (compatible; site-export)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
            code = r.status
    except Exception as e:
        report[u] = f"ERROR {e}"; print(u, "ERROR", e, flush=True); continue
    fn = os.path.join(OUT, name_for(u))
    open(fn,"wb").write(data)
    report[u] = {"file": os.path.basename(fn), "status": code, "bytes": len(data)}
    print(code, len(data), name_for(u), flush=True)
json.dump(report, open("/root/projects/doctor-e/export/data/pages-index.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
