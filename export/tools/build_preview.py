# -*- coding: utf-8 -*-
"""Собирает автономный предпросмотр сайта в docs-preview/.

Без связей с Тильдой: CSS, JS, шрифты и графика берутся локально,
товары и фото – из выгрузки, скрипты статистики и магазина Тильды отключены.
"""
import os, re, json, glob, shutil, html

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAGES = f"{ROOT}/export/pages"
ASSETS = f"{ROOT}/export/assets"
IMGS = f"{ROOT}/media-web"
THUMBS = f"{ROOT}/media-thumb"
OUT = f"{ROOT}/docs-preview"

CDN_HOSTS = ["static.tildacdn.com", "thb.tildacdn.com", "optim.tildacdn.com",
             "optim.tildacdn.net", "static.tildacdn.info", "static.tildacdn.pub",
             "neo.tildaapi.com", "stat.tildacdn.com", "search.tildacdn.com",
             "fonts.tildacdn.com", "ws.tildacdn.com"]
NOINDEX = '<meta name="robots" content="noindex, nofollow">'

# Корень, по которому отдаётся предпросмотр. Пути к ресурсам делаем абсолютными
# от него: скрипты Тильды подставляют адреса в правила CSS, а относительный путь
# там считается от файла стилей, а не от страницы, и ломается.
BASE = "/doctor-e-site/"

# страница сайта -> файл предпросмотра
paths = {}
for f in sorted(glob.glob(f"{PAGES}/*.html")):
    name = os.path.basename(f)
    site = "/" if name == "index.html" else "/" + name[:-5].replace("__", "/")
    paths[site] = name

CATALOG_PARTS = {  # файл страницы -> раздел каталога в products.json
    "catalog.html": None, "catalog__hits.html": "hits",
    "catalog__down_jackets.html": "down_jackets", "catalog__coat.html": "coat",
    "catalog__parks.html": "parks", "catalog__raincoats.html": "raincoats",
    "catalog__trench_coats.html": "trench_coats", "catalog__mens.html": "mens",
    "catalog__prints.html": "prints", "catalog__sale.html": "sale",
}

UID_TO_PART = {  # витрины Тильды на страницах -> раздел каталога
    "602037723232": None, "290311793162": "hits", "952287765532": "down_jackets",
    "643778132072": "coat", "984472723442": "parks", "322561492702": "raincoats",
    "495748497962": "trench_coats", "792557307662": "mens", "889032484432": "prints",
    "923640687813": "sale",
}

catalog = json.load(open(f"{ROOT}/export/data/products.json", encoding="utf-8"))
# карта фото считается по пути: .../<dir>/<file>.jpg -> img/<dir>/<file>.webp
products = catalog["products"]
by_slug = {p["slug"]: p for p in products}


def rel_of(url):
    parts = url.split("/")
    if len(parts) < 2:
        return None
    return f"{parts[-2]}/{os.path.splitext(parts[-1])[0]}.webp"


def img(url, default=""):
    if not url:
        return default
    rel = rel_of(url)
    return f"{BASE}img/{rel}" if rel and os.path.exists(f"{IMGS}/{rel}") else default


def thumb(url, default=""):
    rel = rel_of(url) if url else None
    if rel and os.path.exists(f"{THUMBS}/{rel}"):
        return f"{BASE}thumb/{rel}"
    return img(url, default)


def money(v):
    if v is None:
        return ""
    s = f"{int(round(v)):,}".replace(",", " ")
    return f"{s} р."


def esc(s):
    return html.escape(s or "", quote=True)


# ---------- наша разметка каталога и карточки товара ----------

def card(p):
    src = thumb(p["images"][0]) if p["images"] else ""
    old = f'<span class="dp-price-old">{money(p["price_old"])}</span>' if p["price_old"] else ""
    sizes = ""
    for o in p["options"]:
        if o.get("title", "").lower().startswith("разм"):
            sizes = " · ".join(o.get("values", [])[:8])
    return f"""<a class="dp-card" href="product-{esc(p['slug'])}.html">
<span class="dp-card__img"><img src="{esc(src)}" alt="{esc(p['title'])}" loading="lazy" decoding="async" width="450" height="600"></span>
<span class="dp-card__title">{esc(p['title'])}</span>
<span class="dp-card__price">{money(p['price'])} {old}</span>
<span class="dp-card__sizes">{esc(sizes)}</span>
</a>"""


def grid(part, limit=None, show_count=True, extra_class=""):
    sel = [p for p in products if part is None or part in p["parts"]]
    sel.sort(key=lambda p: -(p["sort"] or 0))
    if limit:
        sel = sel[:limit]
    cards = "\n".join(card(p) for p in sel)
    head = f'<div class="dp-count">Товаров: {len(sel)}</div>' if show_count else ""
    return (f'<div class="dp-grid-wrap {extra_class}">{head}'
            f'<div class="dp-grid">{cards}</div></div>')


def inject_store_blocks(h):
    """Заполняет все витрины Тильды на странице товарами из выгрузки."""
    uids = re.findall(r"storepart:'(\d+)'", h)
    if not uids:
        return h
    it = iter(uids)

    def repl(m):
        uid = next(it, None)
        if uid is None:
            return m.group(0)
        part = UID_TO_PART.get(uid)
        markup = grid(part, limit=4, show_count=False, extra_class="dp-grid-wrap_inline")
        return m.group(1) + markup + m.group(3)

    return GRID_RE.sub(repl, h)


def product_page(p):
    gal = "".join(
        f'<img src="{esc(img(u))}" alt="{esc(p["title"])}" loading="lazy">'
        for u in p["images"] if img(u))
    opts = ""
    for o in p["options"]:
        vals = "".join(f'<span class="dp-opt">{esc(v)}</span>' for v in o.get("values", []))
        opts += f'<div class="dp-opts"><div class="dp-opts__title">{esc(o.get("title"))}</div>{vals}</div>'
    chars = ""
    for c in p.get("characteristics") or []:
        if isinstance(c, dict):
            chars += f'<div class="dp-char"><span>{esc(str(c.get("title") or c.get("name")))}</span>' \
                     f'<span>{esc(str(c.get("value")))}</span></div>'
    old = f'<span class="dp-price-old">{money(p["price_old"])}</span>' if p["price_old"] else ""
    back = "catalog.html"
    for part in p["parts"]:
        if part != "hits":
            back = next((f for f, v in CATALOG_PARTS.items() if v == part), "catalog.html")
            break
    return f"""<div class="dp-product">
<a class="dp-back" href="{back}">← в каталог</a>
<div class="dp-product__cols">
<div class="dp-product__gallery">{gal}</div>
<div class="dp-product__info">
<h1 class="dp-product__title">{esc(p['title'])}</h1>
<div class="dp-product__price">{money(p['price'])} {old}</div>
<div class="dp-product__sku">Артикул: {esc(p['sku'])}</div>
{opts}
<div class="dp-product__text">{esc(p['text']).replace(chr(10), '<br>')}</div>
{chars}
<div class="dp-note">Предпросмотр переноса. Корзина и оформление заказа появятся
в новой версии сайта.</div>
</div></div></div>"""


PREVIEW_CSS = """
.dp-grid-wrap{max-width:1200px;margin:0 auto;padding:0 20px 60px;font-family:inherit}
.dp-grid-wrap_inline{padding-top:110px}
@media(max-width:640px){.dp-grid-wrap_inline{padding-top:70px}}
.dp-count{font-size:14px;color:#888;margin:0 0 18px}
.dp-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:28px 18px}
.dp-card{display:block;text-decoration:none;color:#222}
.dp-card__img{display:block;aspect-ratio:3/4;overflow:hidden;background:#f3f3f3}
.dp-card__img img{width:100%;height:100%;object-fit:cover;display:block;
transition:transform .4s ease}
.dp-card:hover .dp-card__img img{transform:scale(1.04)}
.dp-card__title{display:block;margin:12px 0 4px;font-size:15px;line-height:1.35}
.dp-card__price{display:block;font-size:15px;font-weight:600}
.dp-price-old{font-weight:400;color:#aaa;text-decoration:line-through;margin-left:6px}
.dp-card__sizes{display:block;margin-top:4px;font-size:12px;color:#999}
.dp-product{max-width:1200px;margin:0 auto;padding:20px 20px 80px;color:#222}
.dp-back{display:inline-block;margin-bottom:20px;color:#888;text-decoration:none;font-size:14px}
.dp-product__cols{display:grid;grid-template-columns:1.2fr 1fr;gap:40px}
.dp-product__gallery{display:grid;gap:10px}
.dp-product__gallery img{width:100%;display:block;background:#f3f3f3}
.dp-product__info{position:sticky;top:24px;align-self:start}
.dp-product__title{font-size:26px;font-weight:600;margin:0 0 12px}
.dp-product__price{font-size:22px;font-weight:600;margin-bottom:8px}
.dp-product__sku{font-size:13px;color:#999;margin-bottom:20px}
.dp-opts{margin-bottom:18px}
.dp-opts__title{font-size:13px;color:#888;margin-bottom:6px}
.dp-opt{display:inline-block;border:1px solid #ddd;border-radius:6px;padding:6px 10px;
margin:0 6px 6px 0;font-size:13px}
.dp-product__text{font-size:15px;line-height:1.6;margin:20px 0}
.dp-char{display:flex;justify-content:space-between;gap:20px;border-bottom:1px solid #eee;
padding:8px 0;font-size:14px}
.dp-note{margin-top:28px;padding:14px 16px;background:#f7f7f7;border-radius:8px;
font-size:13px;color:#777}
@media(max-width:960px){.dp-grid{grid-template-columns:repeat(3,1fr)}
.dp-product__cols{grid-template-columns:1fr;gap:24px}}
@media(max-width:640px){.dp-grid{grid-template-columns:repeat(2,1fr);gap:20px 12px}
.dp-product__title{font-size:21px}}
"""


# ---------- обработка HTML ----------

USELESS_JS = ("tilda-catalog", "tilda-cart", "tilda-delivery", "tilda-promocode",
              "tilda-products", "tilda-buyer-dashboard", "tilda-search")


def strip_tilda_runtime(h):
    for n in USELESS_JS:
        h = re.sub(r'<script[^>]+src="[^"]*' + n + r'[^"]*"[^>]*>\s*</script>', "", h)
    # статистика и внешние сервисы
    h = re.sub(r'<script[^>]+src="[^"]*(tilda-stat|tilda-fallback|ya-share|'
               r'mc\.yandex\.ru|googletagmanager|tilda-events)[^"]*"[^>]*>\s*</script>', "", h)
    h = re.sub(r'<script[^>]*>[^<]*mc\.yandex\.ru.*?</script>', "", h, flags=re.S)
    h = re.sub(r'<noscript>\s*<div><img src="https://mc\.yandex\.ru.*?</noscript>', "", h, flags=re.S)
    # Tilda Members – без Тильды не работает, убираем подключения
    h = re.sub(r'<script[^>]+src="https?://(members2?\.tildacdn\.com|members\.tildaapi\.com)'
               r'[^"]*"[^>]*>\s*</script>', "", h)
    h = re.sub(r'<link[^>]+href="https?://(members2?\.tildacdn\.com|members\.tildaapi\.com)'
               r'[^"]*"[^>]*>', "", h)
    # инициализация магазина Тильды – сетку рисуем сами
    h = re.sub(r"t_onFuncLoad\('t_store_init',\s*function\s*\(\)\s*\{[^}]*\}\);", "", h)
    h = re.sub(r"t_onFuncLoad\('t_store_initFilters'[^;]*;", "", h)
    return h


def localize(h, depth=0):
    pre = BASE
    for host in CDN_HOSTS:
        h = h.replace(f"https://{host}/", f"{pre}assets/{host}/")
        h = h.replace(f"http://{host}/", f"{pre}assets/{host}/")
        h = h.replace(f"//{host}/", f"{pre}assets/{host}/")
    # хост без слеша – его подставляют скрипты Тильды в рантайме
    for host in CDN_HOSTS:
        h = h.replace(f"https://{host}", f"{pre}assets/{host}")
        h = h.replace(f"http://{host}", f"{pre}assets/{host}")
    return h


def relink(h):
    def repl_abs(m):
        q, url = m.group(1), m.group(2)
        p = url.split("?")[0].split("#")[0].replace("https://doctor-e.ru", "") \
               .replace("http://doctor-e.ru", "")
        tail = url[len(url.split("?")[0].split("#")[0]):]
        key = p if p in paths else p.rstrip("/")
        if p in ("", "/"):
            return f'href={q}index.html{tail}{q}'
        if key in paths:
            return f'href={q}{paths[key]}{tail}{q}'
        return m.group(0)
    h = re.sub(r'href=(["\'])(https?://doctor-e\.ru[^"\']*)\1', repl_abs, h)

    def repl_rel(m):
        q, url = m.group(1), m.group(2)
        if url.startswith(("/tilda/", "/members/")) or url.startswith("//"):
            return m.group(0)
        p = url.split("?")[0].split("#")[0].rstrip("/")
        tail = url[len(url.split("?")[0].split("#")[0]):]
        if p == "":
            return f'href={q}index.html{tail}{q}'
        if p in paths:
            return f'href={q}{paths[p]}{tail}{q}'
        return m.group(0)
    return re.sub(r'href=(["\'])(/[^"\']*)\1', repl_rel, h)


# свои сервисы: бонусы и рефералка из встроенного кода страниц
LIVE_SERVICES = ["https://api.doctor-e.ru", "https://webhook.nodul.ru",
                 "https://ncdb.doctor-e.ru"]


def prepare(h):
    h = re.sub(r'<link[^>]+rel="canonical"[^>]*>', "", h)
    for u in LIVE_SERVICES:
        h = h.replace(u, "/__preview-disabled__")
    h = re.sub(r'https?://[a-z0-9.-]*tilda\.cc[^"\' <]*', "/__preview-disabled__", h)
    h = strip_tilda_runtime(h)
    h = localize(h)
    h = relink(h)
    h = re.sub(r"(<head[^>]*>)", r"\1" + NOINDEX +
               f'<link rel="stylesheet" href="{BASE}preview.css">', h, count=1)
    return h


GRID_RE = re.compile(r'(<div class="js-store-grid-cont [^>]*>)(\s*)(</div>)')
PRELOADER_RE = re.compile(r'<!-- preloader els -->.*?<!-- preloader els end -->', re.S)


def inject(h, markup):
    h = PRELOADER_RE.sub("", h)
    if GRID_RE.search(h):
        return GRID_RE.sub(lambda m: m.group(1) + markup + m.group(3), h, count=1)
    return h.replace("</body>", markup + "</body>")


# ---------- сборка ----------

if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)

shutil.copytree(ASSETS, f"{OUT}/assets")
if os.path.isdir(IMGS):
    shutil.copytree(IMGS, f"{OUT}/img")
if os.path.isdir(THUMBS):
    shutil.copytree(THUMBS, f"{OUT}/thumb")

made = 0
shells = {}
for site, name in paths.items():
    h = open(f"{PAGES}/{name}", encoding="utf-8", errors="replace").read()
    h = prepare(h)
    if name in CATALOG_PARTS:
        shells[name] = h
        h = inject(h, grid(CATALOG_PARTS[name]))
    else:
        h = inject_store_blocks(h)
    open(f"{OUT}/{name}", "w", encoding="utf-8").write(h)
    made += 1

# страницы товаров – в оболочке страницы своего раздела
for p in products:
    shell_name = "catalog.html"
    for part in p["parts"]:
        cand = next((f for f, v in CATALOG_PARTS.items() if v == part), None)
        if cand and part != "hits":
            shell_name = cand
            break
    h = inject(shells.get(shell_name, shells["catalog.html"]), product_page(p))
    h = re.sub(r"<title>.*?</title>", f"<title>{esc(p['title'])} – Doctor E</title>", h,
               count=1, flags=re.S)
    open(f"{OUT}/product-{p['slug']}.html", "w", encoding="utf-8").write(h)
    made += 1

# ссылки внутри CSS -> относительные локальные пути
css_fixed = 0
for f in glob.glob(f"{OUT}/assets/**/*.css", recursive=True):
    css = open(f, encoding="utf-8", errors="replace").read()
    new = css
    for host in CDN_HOSTS:
        for pre in (f"https://{host}/", f"http://{host}/", f"//{host}/"):
            new = new.replace(pre, f"{BASE}assets/{host}/")
    if new != css:
        open(f, "w", encoding="utf-8").write(new)
        css_fixed += 1

# ссылки внутри JS Тильды: статику – на локальную, сервисные вызовы – отключить
js_fixed = 0
DEAD_HOSTS = ["forms.tildacdn.com", "members2.tildacdn.com", "members.tildacdn.com",
              "members.tildaapi.com", "static3.tildacdn.com", "stat.tildacdn.com",
              "tilda.cc", "api.tildacdn.info"]
for f in glob.glob(f"{OUT}/assets/**/*.js", recursive=True):
    js = open(f, encoding="utf-8", errors="replace").read()
    new = js
    for host in CDN_HOSTS:
        for pre in (f"https://{host}/", f"http://{host}/", f"//{host}/"):
            new = new.replace(pre, f"{BASE}assets/{host}/")
        new = new.replace(f"https://{host}", f"{BASE}assets/{host}")
    for host in DEAD_HOSTS:
        new = new.replace(f"https://{host}", "/__preview-disabled__")
        new = new.replace(f"//{host}", "/__preview-disabled__")
    # остатки: хост Тильды, который скрипты собирают из частей
    new = re.sub(r'https?://[a-z0-9.-]*(?:tildacdn|tildaapi|tilda\.cc)[a-z.]*',
                 "/__preview-disabled__", new)
    if new != js:
        open(f, "w", encoding="utf-8").write(new)
        js_fixed += 1

open(f"{OUT}/preview.css", "w", encoding="utf-8").write(PREVIEW_CSS)
open(f"{OUT}/robots.txt", "w").write("User-agent: *\nDisallow: /\n")
open(f"{OUT}/.nojekyll", "w").write("")

items = "".join(f'<li><a href="{n}">{s if s != "/" else "/ (главная)"}</a></li>'
                for s, n in sorted(paths.items()))
open(f"{OUT}/pages.html", "w", encoding="utf-8").write(
    "<!DOCTYPE html><html lang=ru><head><meta charset=utf-8>" + NOINDEX +
    "<title>Doctor E – страницы предпросмотра</title>"
    "<style>body{font:16px/1.6 system-ui;margin:40px auto;max-width:720px;padding:0 16px}"
    "h1{font-size:22px}li{margin:4px 0}</style></head><body>"
    "<h1>Doctor E – предпросмотр переноса</h1>"
    f"<p>Снимок страниц от 07.12.2026, каталог собран из выгрузки: "
    f"{len(products)} товаров. Связей с Тильдой нет, индексация закрыта.</p><ul>"
    + items + "</ul></body></html>")

print("css с переписанными ссылками:", css_fixed, "| js:", js_fixed)
print("страниц:", made, "(в т.ч. товарных:", len(products), ")")
