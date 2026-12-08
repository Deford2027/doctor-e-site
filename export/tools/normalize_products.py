"""Собирает нормализованный каталог из выгрузок part-*.json."""
import json, glob, os, re

DATA = os.path.join(os.path.dirname(__file__), "..", "data")

def parse(v, default):
    if not v:
        return default
    try:
        return json.loads(v)
    except Exception:
        return default

parts_meta, products = {}, {}
for f in sorted(glob.glob(os.path.join(DATA, "part-*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    parts_meta[d["part"]] = {
        "uid": d["uid"],
        "total": d["meta"].get("total"),
        "filters": d["meta"].get("filters"),
        "options": d["meta"].get("options"),
    }
    for p in d["products"]:
        uid = str(p["uid"])
        if uid in products:
            products[uid]["parts"].append(d["part"])
            continue
        gallery = parse(p.get("gallery"), [])
        products[uid] = {
            "uid": uid,
            "sku": p.get("sku"),
            "title": p.get("title"),
            "text": p.get("text"),
            "descr": p.get("descr"),
            "price": float(p["price"]) if p.get("price") else None,
            "price_old": float(p["priceold"]) if p.get("priceold") else None,
            "mark": p.get("mark"),
            "url": p.get("url"),
            "slug": (p.get("url") or "").rstrip("/").rsplit("/", 1)[-1],
            "sort": p.get("sort"),
            "external_id": p.get("externalid"),
            "pack": {k: p.get("pack_" + k) for k in ("label", "x", "y", "z", "m")},
            "options": parse(p.get("json_options"), []),
            "characteristics": parse(p.get("characteristics"), []),
            "editions": parse(p.get("editions"), []),
            "images": [g.get("img") for g in gallery if g.get("img")],
            "videos": [g for g in gallery if g.get("video")],
            "part_uids": parse(p.get("partuids"), []),
            "parts": [d["part"]],
        }

out = {
    "source": "Tilda store project 13075503, api store.tildacdn.com/api/getproductslist",
    "parts": parts_meta,
    "products": sorted(products.values(), key=lambda x: -(x["sort"] or 0)),
}
json.dump(out, open(os.path.join(DATA, "products.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("товаров:", len(products), "разделов:", len(parts_meta))
print("фото:", sum(len(p["images"]) for p in products.values()),
      "видео:", sum(len(p["videos"]) for p in products.values()))
