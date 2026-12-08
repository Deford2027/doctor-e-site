import urllib.request, os, sys, hashlib, json, concurrent.futures as cf

BASE = "/root/projects/doctor-e/export/assets"
def local_path(u):
    p = u.split("://",1)[1].split("?")[0]
    return os.path.join(BASE, p)

def dl(u):
    fn = local_path(u)
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        return (u, "skip", os.path.getsize(fn))
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    try:
        req = urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0","Referer":"https://doctor-e.ru/"})
        with urllib.request.urlopen(req, timeout=90) as r:
            data = r.read()
            # Тильда отдаёт css и js сжатыми даже без Accept-Encoding
            if r.headers.get("Content-Encoding") == "gzip" or data[:2] == b"\x1f\x8b":
                import gzip as _gz
                data = _gz.decompress(data)
        open(fn,"wb").write(data)
        return (u, "ok", len(data))
    except Exception as e:
        return (u, f"ERR {e}", 0)

urls = [l.strip() for l in open(sys.argv[1]) if l.strip()]
res = {}
tot = 0
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for i,(u,st,n) in enumerate(ex.map(dl, urls),1):
        res[u] = {"status": st, "bytes": n}; tot += n
        if st.startswith("ERR"): print(st, u, flush=True)
        if i % 100 == 0: print(f"{i}/{len(urls)} {round(tot/1048576)} MB", flush=True)
print("done", len(urls), round(tot/1048576), "MB")
json.dump(res, open(sys.argv[2],"w",encoding="utf-8"), ensure_ascii=False, indent=1)
