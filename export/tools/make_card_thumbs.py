# -*- coding: utf-8 -*-
"""Миниатюры для карточек каталога: webp 450px по ширине."""
import os, json, subprocess

ROOT = "/root/projects/doctor-e"
SRC = f"{ROOT}/media-web"
OUT = f"{ROOT}/media-thumb"
W, Q = 450, 72

products = json.load(open(f"{ROOT}/export/data/products.json", encoding="utf-8"))["products"]
need = []
for p in products:
    for u in p["images"][:2]:          # первая – в карточке, вторая – запас
        parts = u.split("/")
        rel = f"{parts[-2]}/{os.path.splitext(parts[-1])[0]}.webp"
        if os.path.exists(f"{SRC}/{rel}"):
            need.append(rel)

ok = skip = err = 0
for rel in need:
    dst = f"{OUT}/{rel}"
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        skip += 1
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    r = subprocess.run(["cwebp", "-quiet", "-q", str(Q), "-resize", str(W), "0",
                        f"{SRC}/{rel}", "-o", dst], capture_output=True)
    ok += r.returncode == 0
    err += r.returncode != 0

size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
print(f"миниатюр: {ok} новых, {skip} готовых, ошибок {err}, всего {round(size/1048576)} МБ")
