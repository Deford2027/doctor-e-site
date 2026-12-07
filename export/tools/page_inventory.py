"""Инвентаризация страниц: title, description, перечень блоков Tilda."""
import re, json, glob, os, collections

PAGES = os.path.join(os.path.dirname(__file__), "..", "pages")
rows = []
for f in sorted(glob.glob(os.path.join(PAGES, "*.html"))):
    h = open(f, encoding="utf-8", errors="replace").read()
    title = re.search(r"<title>(.*?)</title>", h, re.S)
    desc = re.search(r'name="description" content="(.*?)"', h, re.S)
    blocks = collections.Counter(re.findall(r'data-record-type="(\d+)"', h))
    recs = re.findall(r'id="rec(\d+)"', h)
    rows.append({
        "file": os.path.basename(f),
        "title": (title.group(1).strip() if title else None),
        "description": (desc.group(1).strip() if desc else None),
        "records": len(recs),
        "block_types": dict(sorted(blocks.items(), key=lambda x: -x[1])),
        "bytes": len(h),
    })
json.dump(rows, open(os.path.join(os.path.dirname(__file__), "..", "data", "pages-inventory.json"),
                     "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allb = collections.Counter()
for r in rows:
    allb.update(r["block_types"])
print("страниц:", len(rows), "| уникальных типов блоков:", len(allb))
for t, n in allb.most_common(20):
    print(f"  T{t}: {n}")
