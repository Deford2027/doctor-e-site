# -*- coding: utf-8 -*-
"""Собирает адреса всех ресурсов Тильды со страниц выгрузки.

Учитывает html-экранирование (&quot;) и json-экранирование (\\/),
поэтому находит и картинки, спрятанные внутри настроек блоков.
"""
import re, glob, html, os, json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAGES = f"{ROOT}/export/pages"
URL = re.compile(r'https?://[a-z0-9.-]*tildacdn\.(?:com|net|pub|info)/[^\s"\'()<>\\]+')
TRASH = ('&', '\\', '"', "'", ')', ',', ';', '}', ']')
EXT = (".jpg", ".jpeg", ".png", ".svg", ".gif", ".webp", ".ico",
       ".css", ".js", ".woff", ".woff2", ".ttf", ".mp4", ".webm", ".json")

urls = set()
for f in glob.glob(f"{PAGES}/*.html"):
    raw = open(f, encoding="utf-8", errors="replace").read()
    for text in (raw, html.unescape(raw), html.unescape(raw).replace("\\/", "/")):
        for u in URL.findall(text):
            u = u.split("&quot;")[0].split("&amp;")[0].split("&#")[0]
            while u and u[-1] in TRASH:
                u = u[:-1]
            name = u.split("?")[0].rsplit("/", 1)[-1].lower()
            if name.endswith(EXT):
                urls.add(u)

out = f"{ROOT}/export/data/assets.txt"
open(out, "w").write("\n".join(sorted(urls)))
print("найдено адресов:", len(urls))
have = 0
missing = []
for u in sorted(urls):
    p = f"{ROOT}/export/assets/" + u.split("://", 1)[1].split("?")[0]
    if os.path.exists(p) and os.path.getsize(p) > 0:
        have += 1
    else:
        missing.append(u)
print("уже скачано:", have, "| не хватает:", len(missing))
open(f"{ROOT}/export/data/assets-missing.txt", "w").write("\n".join(missing))
