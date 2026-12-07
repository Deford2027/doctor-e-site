"""Собирает предпросмотр выгрузки для GitHub Pages в папке docs-preview/.

Внутренние ссылки doctor-e.ru переписываются на локальные файлы,
ресурсы остаются на tildacdn, добавляется запрет индексации.
"""
import os, re, json, glob, shutil

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
PAGES = os.path.join(ROOT, "export", "pages")
OUT = os.path.join(ROOT, "docs-preview")

# путь на сайте -> имя файла предпросмотра
paths = {}
for f in sorted(glob.glob(os.path.join(PAGES, "*.html"))):
    name = os.path.basename(f)
    site = "/" + name[:-5].replace("__", "/")
    if name == "index.html":
        site = "/"
    paths[site] = name

NOINDEX = '<meta name="robots" content="noindex, nofollow">'

def rewrite(html):
    # внутренние ссылки -> локальные файлы предпросмотра
    def repl(m):
        quote, url = m.group(1), m.group(2)
        p = url.split("?")[0].split("#")[0]
        p = p.replace("https://doctor-e.ru", "").replace("http://doctor-e.ru", "")
        tail = url[len(url.split("?")[0].split("#")[0]):]
        if p in ("", "/"):
            return f'href={quote}index.html{tail}{quote}'
        if p in paths:
            return f'href={quote}{paths[p]}{tail}{quote}'
        if p.rstrip("/") in paths:
            return f'href={quote}{paths[p.rstrip("/")]}{tail}{quote}'
        return m.group(0)
    html = re.sub(r'href=(["\'])(https?://doctor-e\.ru[^"\']*)\1', repl, html)
    # ссылки от корня: href="/catalog" -> catalog.html
    def repl_rel(m):
        quote, url = m.group(1), m.group(2)
        if url.startswith(("/tilda/", "/members/signup")):
            return m.group(0)
        p = url.split("?")[0].split("#")[0].rstrip("/")
        tail = url[len(url.split("?")[0].split("#")[0]):]
        if p == "":
            return f'href={quote}index.html{tail}{quote}'
        if p in paths:
            return f'href={quote}{paths[p]}{tail}{quote}'
        if p.endswith(".html") and os.path.basename(p) in ("",):
            return m.group(0)
        return m.group(0)
    html = re.sub(r'href=(["\'])(/[^"\':]*)\1', repl_rel, html)
    # canonical на боевой сайт убираем, чтобы предпросмотр не влиял на SEO
    html = re.sub(r'<link[^>]+rel="canonical"[^>]*>', "", html)
    html = re.sub(r'(<head[^>]*>)', r"\1" + NOINDEX, html, count=1)
    return html

if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
for site, name in paths.items():
    html = open(os.path.join(PAGES, name), encoding="utf-8", errors="replace").read()
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(rewrite(html))
# индекс страниц предпросмотра
items = "".join(
    f'<li><a href="{n}">{s if s != "/" else "/ (главная)"}</a></li>'
    for s, n in sorted(paths.items()))
open(os.path.join(OUT, "pages.html"), "w", encoding="utf-8").write(
    "<!DOCTYPE html><html lang=ru><head><meta charset=utf-8>" + NOINDEX +
    "<title>Doctor E – страницы выгрузки</title>"
    "<style>body{font:16px/1.6 system-ui;margin:40px auto;max-width:720px;padding:0 16px}"
    "h1{font-size:22px}li{margin:4px 0}</style></head><body>"
    "<h1>Doctor E – предпросмотр выгрузки с Тильды</h1>"
    "<p>Снимок боевого сайта от 07.12.2026. Это не новая версия сайта, "
    "а выгруженный HTML Тильды. Индексация закрыта.</p><ul>" + items +
    "</ul></body></html>")
open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")
open(os.path.join(OUT, ".nojekyll"), "w").write("")
print("страниц в предпросмотре:", len(paths))
