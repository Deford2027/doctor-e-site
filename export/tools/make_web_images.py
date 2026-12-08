# -*- coding: utf-8 -*-
"""Пережимает фото товаров в webp для витрины (cwebp, 1000px по ширине).

Источник – media-originals/, для 23 фото без оригинала – media/ (1200px).
Уже готовые файлы пропускаются, запуск можно повторять.
"""
import os, glob, subprocess, json

ROOT = "/root/projects/doctor-e"
SRC_ORIG = f"{ROOT}/media-originals/static.tildacdn.com"
SRC_1200 = f"{ROOT}/media/thb.tildacdn.com"
OUT = f"{ROOT}/media-web"
MAXW, Q = 1000, 78

def convert(src, rel):
    dst = os.path.join(OUT, rel)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return "skip"
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    r = subprocess.run(["cwebp", "-quiet", "-q", str(Q), "-resize", str(MAXW), "0",
                        src, "-o", dst], capture_output=True)
    if r.returncode != 0 or not os.path.exists(dst):
        # фото уже уже MAXW – пережимаем без ресайза
        r = subprocess.run(["cwebp", "-quiet", "-q", str(Q), src, "-o", dst],
                           capture_output=True)
    return "ok" if r.returncode == 0 else f"err {r.stderr[:80]!r}"

jobs = []
for root, _, files in os.walk(SRC_ORIG):
    d = os.path.basename(root)
    for f in files:
        jobs.append((os.path.join(root, f), f"{d}/{os.path.splitext(f)[0]}.webp"))
have = {rel for _, rel in jobs}
for p in glob.glob(f"{SRC_1200}/*/-/resize/1200x/*"):
    parts = p.split(os.sep)
    rel = f"{parts[-5]}/{os.path.splitext(parts[-1])[0]}.webp"
    if rel not in have:
        jobs.append((p, rel))

stats = {"ok": 0, "skip": 0, "err": 0}
errors = []
for i, (src, rel) in enumerate(jobs, 1):
    r = convert(src, rel)
    if r.startswith("err"):
        stats["err"] += 1
        errors.append((rel, r))
    else:
        stats[r] += 1
    if i % 400 == 0:
        print(i, "из", len(jobs), stats, flush=True)

size = sum(os.path.getsize(os.path.join(r, f))
           for r, _, fs in os.walk(OUT) for f in fs)
print(f"готово: {stats}, всего {round(size/1048576)} МБ")
for e in errors[:5]:
    print("ошибка", e)
