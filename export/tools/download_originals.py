"""Архивирует оригиналы фото товаров с tildacdn, пока жив проект Тильды.

Останавливается, если на диске остаётся меньше MIN_FREE_MB.
"""
import urllib.request, os, json, shutil, sys, concurrent.futures as cf

BASE = "/root/projects/doctor-e/media-originals"
LIST = "/root/projects/doctor-e/export/data/assets.txt"
LOG = "/root/projects/doctor-e/export/data/assets-originals-index.json"
MIN_FREE_MB = 1200
stop = False

def free_mb():
    return shutil.disk_usage("/").free // 1048576

def dl(u):
    global stop
    if stop:
        return (u, "stopped", 0)
    fn = os.path.join(BASE, u.split("://", 1)[1].split("?")[0])
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        return (u, "skip", os.path.getsize(fn))
    if free_mb() < MIN_FREE_MB:
        stop = True
        return (u, "stopped: мало места на диске", 0)
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    try:
        req = urllib.request.Request(u, headers={
            "User-Agent": "Mozilla/5.0", "Referer": "https://doctor-e.ru/"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        open(fn, "wb").write(data)
        return (u, "ok", len(data))
    except Exception as e:
        return (u, f"ERR {e}", 0)

urls = sorted({l.strip().split("&quot;")[0] for l in open(LIST)
               if "/stor" in l and l.strip()})
res, tot = {}, 0
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for i, (u, st, n) in enumerate(ex.map(dl, urls), 1):
        res[u] = {"status": st, "bytes": n}
        tot += n
        if st.startswith(("ERR", "stopped")):
            print(st, u, flush=True)
        if i % 200 == 0:
            print(f"{i}/{len(urls)} {round(tot/1048576)} МБ, свободно {free_mb()} МБ", flush=True)
json.dump(res, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ok = sum(1 for v in res.values() if v["status"] in ("ok", "skip"))
print(f"готово: {ok}/{len(urls)} файлов, {round(tot/1048576)} МБ, свободно {free_mb()} МБ")
