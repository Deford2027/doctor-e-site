import json, urllib.request, urllib.parse, time, os, sys

OUT = "/root/projects/doctor-e/export/data"
PARTS = {
    "catalog": 602037723232, "hits": 290311793162, "down_jackets": 952287765532,
    "coat": 643778132072, "parks": 984472723442, "raincoats": 322561492702,
    "trench_coats": 495748497962, "mens": 792557307662, "prints": 889032484432,
    "sale": 923640687813,
}
RECID = "1066411696"

def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0", "Referer": "https://doctor-e.ru/catalog"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def fetch_part(uid):
    products, slice_n, meta = [], 1, None
    while True:
        q = urllib.parse.urlencode({
            "storepartuid": uid, "recid": RECID, "c": int(time.time()),
            "getparts": "true", "getoptions": "true", "slice": slice_n,
            "size": 100, "projectid": "13075503"})
        d = get("https://store.tildacdn.com/api/getproductslist/?" + q)
        if meta is None:
            meta = {k: v for k, v in d.items() if k != "products"}
        batch = d.get("products") or []
        products += batch
        nxt = d.get("nextslice")
        if not nxt or not batch:
            break
        slice_n = nxt
    return meta, products

summary = {}
for name, uid in PARTS.items():
    meta, prods = fetch_part(uid)
    json.dump({"part": name, "uid": uid, "meta": meta, "products": prods},
              open(f"{OUT}/part-{name}.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    summary[name] = len(prods)
    print(name, len(prods), "total:", meta.get("total"), flush=True)
json.dump(summary, open(f"{OUT}/parts-summary.json", "w"), indent=1)
