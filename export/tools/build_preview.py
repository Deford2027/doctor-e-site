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

# Раскладка витрин на страницах: ячейка сетки для каждого товара.
# (колонка, ряд, ширина в колонках, выравнивание по вертикали)
BLOCK_LAYOUTS = {
    # Хиты продаж: пропуск – товар – крупный на две колонки /
    #              товар – пропуск – товар – товар
    "290311793162": [(2, 1, 1, "start"), (3, 1, 2, "start"),
                     (1, 2, 1, "start"), (3, 2, 1, "start"), (4, 2, 1, "start")],
    # Авторские принты: товар – крупный на две колонки – товар по низу /
    #                   товар – товар – товар – пропуск
    "889032484432": [(1, 1, 1, "start"), (2, 1, 2, "start"), (4, 1, 1, "end"),
                     (1, 2, 1, "start"), (2, 2, 1, "start"), (3, 2, 1, "start")],
}

# Повторяющийся шаблон каталожных страниц: 6 товаров на два ряда сетки.
# ряд 1: товар – крупный на две колонки – товар по низу
# ряд 2: товар – пропуск – товар – товар
CATALOG_PATTERN = [(1, 0, 1, "start"), (2, 0, 2, "start"), (4, 0, 1, "end"),
                   (1, 1, 1, "start"), (3, 1, 1, "start"), (4, 1, 1, "start")]


def catalog_layout(n):
    """Явные ячейки для n товаров по шаблону каталога."""
    out = []
    for i in range(n):
        col, row_off, span, align = CATALOG_PATTERN[i % 6]
        out.append((col, (i // 6) * 2 + 1 + row_off, span, align))
    return out


def card(p, big=False, place=None):
    """Карточка товара в сетке каталога."""
    src = img(p["images"][0]) if big and p["images"] else (
        thumb(p["images"][0]) if p["images"] else "")
    hover = thumb(p["images"][1]) if len(p["images"]) > 1 else ""
    old = f'<span class="dp-price-old">{money(p["price_old"])}</span>' if p["price_old"] else ""
    sizes = []
    for o in p["options"]:
        if o.get("title", "").lower().startswith("разм"):
            sizes = o.get("values", [])
    href = f"product-{esc(p['slug'])}.html"
    hover_img = (f'<img class="dp-card__img2" src="{esc(hover)}" alt="" loading="lazy" '
                 f'decoding="async">') if hover else ""
    style = ""
    if place:
        col, row, span, align = place
        style = (f' style="grid-column:{col}/span {span};grid-row:{row};'
                 f'align-self:{align}"')
    return f"""<div class="dp-card{' dp-card_big' if big else ''}"{style} data-uid="{esc(p['uid'])}"
 data-title="{esc(p['title'])}" data-price="{p['price'] or 0}" data-img="{esc(src)}"
 data-url="{href}" data-size="{esc(sizes[0]) if len(sizes) == 1 else ''}"
 data-sizes="{esc('|'.join(sizes))}">
<a class="dp-card__media" href="{href}">
<img src="{esc(src)}" alt="{esc(p['title'])}" loading="lazy" decoding="async">{hover_img}
</a>
<button class="dp-fav" type="button" data-act="fav" aria-label="В избранное">
<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M12 20.5 4.2 13a4.8 4.8 0 0 1 6.8-6.8l1 1 1-1A4.8 4.8 0 0 1 19.8 13z"/></svg>
</button>
<a class="dp-card__body" href="{href}">
<span class="dp-card__title">{esc(p['title'])}</span>
<span class="dp-card__price">{money(p['price'])} {old}</span>
</a>
</div>"""


def grid(part, limit=None, show_count=True, extra_class="", lead_gap=False,
         layout=None, pattern=False):
    sel = [p for p in products if part is None or part in p["parts"]]
    sel.sort(key=lambda p: -(p["sort"] or 0))
    if limit:
        seen, uniq = set(), []
        for pr in sel:
            key = (pr["title"] or "").strip().lower()
            if key in seen:
                continue
            seen.add(key)
            uniq.append(pr)
            if len(uniq) >= limit:
                break
        sel = uniq
    if pattern and not layout:
        layout = catalog_layout(len(sel))
    if layout:
        sel = sel[:len(layout)]
        cards = "\n".join(card(p, big=(layout[i][2] > 1), place=layout[i])
                          for i, p in enumerate(sel))
    else:
        cards = "\n".join(card(p, big=(i % 6 == 1)) for i, p in enumerate(sel))
    head = f'<div class="dp-count">Товаров: {len(sel)}</div>' if show_count else ""
    gcls = "dp-grid dp-grid_fixed" if layout else "dp-grid"
    return (f'<div class="dp-grid-wrap {extra_class}">{head}'
            f'<div class="{gcls}">{cards}</div></div>')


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
        layout = BLOCK_LAYOUTS.get(uid)
        markup = grid(part, limit=len(layout) if layout else 8, show_count=False,
                      extra_class="dp-grid-wrap_inline", layout=layout)
        return m.group(1) + markup + m.group(3)

    return GRID_RE.sub(repl, h)


def product_page(p):
    imgs = [u for u in p["images"] if img(u)]
    main_src = img(imgs[0]) if imgs else ""
    slides = "".join(
        f'<img class="dp-gal__img{" is-on" if i == 0 else ""}" src="{esc(img(u))}"'
        f' alt="{esc(p["title"])}" {"" if i == 0 else "loading=\"lazy\""} decoding="async">'
        for i, u in enumerate(imgs))
    thumbs = "".join(
        f'<button class="dp-gal__t{" is-on" if i == 0 else ""}" type="button" data-i="{i}"'
        f' aria-label="Фото {i + 1}"><img src="{esc(thumb(u))}" alt="" loading="lazy"'
        f' decoding="async"></button>'
        for i, u in enumerate(imgs))
    nav = ('<button class="dp-gal__nav dp-gal__nav_prev" type="button" data-gal="-1"'
           ' aria-label="Предыдущее фото"></button>'
           '<button class="dp-gal__nav dp-gal__nav_next" type="button" data-gal="1"'
           ' aria-label="Следующее фото"></button>') if len(imgs) > 1 else ""
    gal = (f'<div class="dp-gal" data-n="{len(imgs)}">'
           f'<div class="dp-gal__main">{slides}{nav}</div>'
           f'<div class="dp-gal__thumbs">{thumbs}</div></div>') if imgs else ""

    sizes = []
    opts = ""
    for o in p["options"]:
        title = o.get("title") or ""
        vals = o.get("values", [])
        if title.lower().startswith("разм"):
            sizes = vals
            buttons = "".join(
                f'<button class="dp-opt" type="button" data-size="{esc(v)}">{esc(v)}</button>'
                for v in vals)
        else:
            buttons = "".join(f'<span class="dp-opt dp-opt_static">{esc(v)}</span>'
                              for v in vals)
        opts += (f'<div class="dp-opts" data-opt="{esc(title)}">'
                 f'<div class="dp-opts__title">{esc(title)}</div>'
                 f'<div class="dp-opts__row">{buttons}</div></div>')

    chars = ""
    for c in p.get("characteristics") or []:
        if isinstance(c, dict):
            name = c.get("title") or c.get("name") or ""
            val = c.get("value") or ""
            if str(name).strip() or str(val).strip():
                chars += (f'<div class="dp-char"><span>{esc(str(name))}</span>'
                          f'<span>{esc(str(val))}</span></div>')
    text = esc(p["text"] or p.get("descr") or "").replace(chr(10), "<br>")

    folds = ""
    if text:
        folds += ('<div class="dp-fold is-open"><button class="dp-fold__head" type="button">'
                  '<span>Описание</span><i class="dp-fold__sign"></i></button>'
                  f'<div class="dp-fold__body">{text}</div></div>')
    if chars:
        folds += ('<div class="dp-fold"><button class="dp-fold__head" type="button">'
                  '<span>Характеристики</span><i class="dp-fold__sign"></i></button>'
                  f'<div class="dp-fold__body">{chars}</div></div>')

    old = f'<span class="dp-price-old">{money(p["price_old"])}</span>' if p["price_old"] else ""
    back = "catalog.html"
    for part in p["parts"]:
        if part != "hits":
            back = next((f for f, v in CATALOG_PARTS.items() if v == part), "catalog.html")
            break
    need_size = "1" if len(sizes) > 1 else ""
    return f"""<div class="dp-product" data-uid="{esc(p['uid'])}"
 data-title="{esc(p['title'])}" data-price="{p['price'] or 0}" data-img="{esc(main_src)}"
 data-url="product-{esc(p['slug'])}.html" data-needsize="{need_size}"
 data-size="{esc(sizes[0]) if len(sizes) == 1 else ''}">
<div class="dp-product__cols">
<div class="dp-product__gallery">{gal}</div>
<div class="dp-product__info">
<h1 class="dp-product__title">{esc(p['title'])}</h1>
<div class="dp-product__sku">Артикул: {esc(p['sku'])}</div>
<div class="dp-product__price">{money(p['price'])} {old}</div>
{opts}
<div class="dp-actions">
<button class="dp-order" type="button" data-act="cart">В корзину</button>
<button class="dp-like" type="button" data-act="fav">
<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path d="M12 20.5 4.2 13a4.8 4.8 0 0 1 6.8-6.8l1 1 1-1A4.8 4.8 0 0 1 19.8 13z"/></svg>
<span>В избранное</span></button>
</div>
<div class="dp-hint"></div>
{folds}
<a class="dp-back" href="{back}">← в каталог</a>
<div class="dp-note">Предпросмотр переноса. Корзина работает только в этом браузере,
оплата и оформление заказа появятся в новой версии сайта.</div>
</div></div></div>"""


PREVIEW_CSS = """
/* Шрифты проекта: Random Grotesque для названий, LTSuperior для цен */
.dp-grid-wrap,.dp-product{--dp-title:'Random',Arial,sans-serif;
--dp-text:'LTSuperior',Arial,sans-serif;--dp-grey:#808080;--dp-accent:#eb3337}
/* витрина выровнена по левому краю контента страницы */
.js-store-grid-cont{padding-left:0 !important;padding-right:0 !important}
.dp-grid-wrap{max-width:none;margin:0;padding:0 19px 80px;font-family:var(--dp-text)}
.dp-grid-wrap_inline{padding-top:0}
@media(max-width:860px){.dp-grid-wrap_inline{padding-top:70px}}
.dp-count{font-family:var(--dp-text);font-size:12px;color:#bbb;margin:0 0 18px}
.dp-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:34px 11px;
grid-auto-flow:row dense;align-items:start}
.dp-grid_fixed{grid-auto-flow:row}
.dp-card{position:relative;display:flex;flex-direction:column}
.dp-card_big{grid-column:span 2;grid-row:span 2}
.dp-card__media{position:relative;display:block;aspect-ratio:3/4;overflow:hidden;
background:#f3f3f3}
.dp-card__media img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;
display:block;transition:opacity .35s ease}
.dp-card__img2{opacity:0}
.dp-card:hover .dp-card__img2{opacity:1}
.dp-card__body{display:block;padding-top:14px;text-decoration:none}
.dp-card__title{display:block;font-family:var(--dp-title);font-size:12px;font-weight:800;
letter-spacing:.04em;text-transform:uppercase;color:var(--dp-grey);line-height:1.5}
.dp-card__price{display:block;margin-top:14px;font-family:var(--dp-text);font-size:12px;
color:#000}
.dp-price-old{color:#bbb;text-decoration:line-through;margin-left:8px}
.dp-card_big .dp-card__title,.dp-card_big .dp-card__price{font-size:13px}

/* Кнопки */
.dp-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;
font-family:var(--dp-title);font-size:11px;font-weight:800;letter-spacing:.08em;
text-transform:uppercase;color:#fff;background:#25282b;border:1px solid #25282b;
border-radius:10px;padding:11px 18px;cursor:pointer;text-decoration:none;
transition:background .2s,color .2s,border-color .2s}
.dp-btn:hover{background:var(--dp-accent);border-color:var(--dp-accent)}
.dp-btn_ghost{background:transparent;color:#25282b}
.dp-btn_ghost:hover{background:#25282b;color:#fff;border-color:#25282b}
.dp-btn_lg{padding:15px 26px;font-size:12px}
.dp-btn[disabled]{opacity:.35;cursor:default}
.dp-card__buy{margin-top:14px;align-self:flex-start}
.dp-pick{margin-top:10px}
.dp-pick[hidden]{display:none}
.dp-pick__t{font-family:var(--dp-title);font-size:10px;font-weight:800;letter-spacing:.08em;
text-transform:uppercase;color:var(--dp-grey);margin-bottom:6px}
.dp-pick button{border:1px solid #e3e3e3;background:#fff;border-radius:7px;padding:6px 10px;
margin:0 6px 6px 0;font-family:var(--dp-text);font-size:12px;cursor:pointer;color:#25282b}
.dp-pick button:hover{border-color:#25282b}

/* Избранное */
.dp-fav{position:absolute;top:12px;right:12px;width:36px;height:36px;display:flex;
align-items:center;justify-content:center;border:0;border-radius:50%;cursor:pointer;
background:rgba(255,255,255,.88);backdrop-filter:blur(2px)}
.dp-fav svg{fill:none;stroke:#25282b;stroke-width:1.6}
.dp-fav:hover svg{stroke:var(--dp-accent)}
.dp-fav.is-on svg{fill:var(--dp-accent);stroke:var(--dp-accent)}

/* Страница товара – по образцу боевой карточки */
.dp-product{box-sizing:border-box;max-width:none;margin:0;padding:0 19px 100px;color:#25282b;
font-family:var(--dp-text)}
.dp-product__cols{display:grid;grid-template-columns:repeat(4,1fr);gap:11px;
align-items:start}
.dp-product__gallery{grid-column:1/span 2}
.dp-product__info{grid-column:3/span 2;padding-left:30px}

/* галерея */
.dp-gal__main{position:relative;aspect-ratio:3/4;background:#f3f3f3;overflow:hidden}
.dp-gal__img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;
display:block;opacity:0;transition:opacity .25s ease}
.dp-gal__img.is-on{opacity:1}
.dp-gal__nav{position:absolute;top:50%;transform:translateY(-50%);width:38px;height:38px;
border:0;border-radius:50%;background:rgba(255,255,255,.9);cursor:pointer;opacity:0;
transition:opacity .2s ease}
.dp-gal__main:hover .dp-gal__nav{opacity:1}
.dp-gal__nav:before{content:"";position:absolute;top:13px;left:14px;width:9px;height:9px;
border-top:1.6px solid #25282b;border-right:1.6px solid #25282b;transform:rotate(45deg)}
.dp-gal__nav_prev{left:14px}
.dp-gal__nav_prev:before{left:17px;transform:rotate(-135deg)}
.dp-gal__nav_next{right:14px}
.dp-gal__thumbs{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;margin-top:8px}
.dp-gal__t{padding:0;border:1px solid transparent;background:none;cursor:pointer;
aspect-ratio:3/4;overflow:hidden}
.dp-gal__t img{width:100%;height:100%;object-fit:cover;display:block;background:#f3f3f3}
.dp-gal__t.is-on{border-color:#25282b}

/* правая колонка */
.dp-product__info{position:sticky;top:24px}
.dp-product__title{font-family:var(--dp-title);font-size:34px;font-weight:900;
line-height:1.08;letter-spacing:-.01em;text-transform:uppercase;margin:0 0 14px;
color:#25282b}
.dp-product__sku{font-size:13px;color:var(--dp-grey);margin-bottom:22px}
.dp-product__price{font-size:19px;margin-bottom:26px}
.dp-opts{margin-bottom:26px}
.dp-opts__title{font-family:var(--dp-text);font-size:13px;color:var(--dp-grey);
margin-bottom:10px}
.dp-opts__row{display:flex;flex-wrap:wrap;gap:8px}
.dp-opt{display:inline-flex;align-items:center;justify-content:center;min-width:36px;
height:34px;border:1px solid #d9d9d9;background:#fff;padding:0 10px;
font-family:var(--dp-text);font-size:13px;color:#25282b;cursor:pointer}
.dp-opt:hover{border-color:#25282b}
.dp-opt.is-on{border-color:#25282b;color:#25282b;font-weight:600}
.dp-opt_static{cursor:default}
.dp-actions{display:flex;align-items:center;gap:22px;flex-wrap:wrap;margin:4px 0 10px}
.dp-order{font-family:var(--dp-title);font-size:13px;font-weight:800;letter-spacing:.06em;
text-transform:uppercase;color:var(--dp-accent);background:#fff;
border:1px solid var(--dp-accent);padding:15px 34px;cursor:pointer;
transition:background .2s ease,color .2s ease}
.dp-order:hover{background:var(--dp-accent);color:#fff}
.dp-like{display:inline-flex;align-items:center;gap:8px;border:0;background:none;
padding:0;cursor:pointer;font-family:var(--dp-text);font-size:13px;color:var(--dp-grey)}
.dp-like svg{fill:none;stroke:currentColor;stroke-width:1.6}
.dp-like:hover,.dp-like.is-on{color:var(--dp-accent)}
.dp-like.is-on svg{fill:var(--dp-accent);stroke:var(--dp-accent)}
.dp-hint{min-height:18px;font-size:12px;color:var(--dp-accent)}

/* раскрывающиеся блоки */
.dp-fold{border-top:1px solid #e6e6e6}
.dp-fold:last-of-type{border-bottom:1px solid #e6e6e6}
.dp-fold__head{display:flex;align-items:center;justify-content:space-between;width:100%;
padding:20px 0;border:0;background:none;cursor:pointer;font-family:var(--dp-text);
font-size:15px;color:#25282b;text-align:left}
.dp-fold__sign{position:relative;width:14px;height:14px;flex:none}
.dp-fold__sign:before,.dp-fold__sign:after{content:"";position:absolute;background:#9a9a9a;
transition:transform .2s ease}
.dp-fold__sign:before{top:6px;left:0;width:14px;height:1.4px}
.dp-fold__sign:after{left:6px;top:0;width:1.4px;height:14px}
.dp-fold.is-open .dp-fold__sign:before{transform:rotate(45deg)}
.dp-fold.is-open .dp-fold__sign:after{transform:rotate(45deg)}
.dp-fold__body{display:none;padding:0 0 22px;font-size:14px;line-height:1.7;
color:#4a4a4a}
.dp-fold.is-open .dp-fold__body{display:block}
.dp-char{display:flex;justify-content:space-between;gap:20px;border-bottom:1px solid #f0f0f0;
padding:9px 0;font-size:13px}
.dp-char:last-child{border-bottom:0}
.dp-back{display:inline-block;margin-top:28px;color:#bbb;text-decoration:none;
font-family:var(--dp-title);font-size:11px;font-weight:800;letter-spacing:.08em;
text-transform:uppercase}
.dp-back:hover{color:#25282b}
.dp-note{margin-top:20px;padding:14px 16px;background:#f7f7f7;
font-size:12px;color:#9a9a9a;line-height:1.6}

/* Панель корзины и избранного */
.dp-bar{position:fixed;left:20px;bottom:20px;z-index:9000;display:flex;gap:8px}
.dp-bar__btn{display:flex;align-items:center;gap:8px;background:#25282b;color:#fff;
border:0;border-radius:30px;padding:12px 18px;cursor:pointer;font-family:var(--dp-title);
font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;
box-shadow:0 6px 24px rgba(0,0,0,.18)}
.dp-bar__btn[hidden]{display:none}
.dp-panel{position:fixed;left:20px;bottom:80px;z-index:9001;width:380px;max-width:92vw;
max-height:70vh;overflow:auto;background:#fff;border-radius:14px;padding:20px;
box-shadow:0 10px 40px rgba(0,0,0,.22);font-family:var(--dp-text);color:#25282b}
.dp-panel[hidden]{display:none}
.dp-panel__head{display:flex;justify-content:space-between;align-items:center;
font-family:var(--dp-title);font-size:12px;font-weight:800;letter-spacing:.08em;
text-transform:uppercase;margin-bottom:14px}
.dp-panel__close{border:0;background:none;font-size:20px;line-height:1;cursor:pointer;
color:#bbb}
.dp-line{display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #f0f0f0}
.dp-line img{width:54px;height:72px;object-fit:cover;background:#f3f3f3}
.dp-line__t{flex:1;font-size:13px;line-height:1.4;color:#25282b;text-decoration:none}
.dp-line__t:hover{color:var(--dp-accent)}
.dp-line__t small{display:block;color:#bbb;font-size:11px;margin-top:3px;text-decoration:none}
.dp-panel a{text-decoration:none}
.dp-line__x{border:0;background:none;color:#bbb;font-size:17px;cursor:pointer}
.dp-total{display:flex;justify-content:space-between;margin-top:14px;font-size:15px;
font-weight:600}
.dp-empty{color:#bbb;font-size:13px;padding:10px 0}

@media(max-width:1100px){.dp-grid{gap:28px 10px}
.dp-grid-wrap,.dp-product{padding-left:24px;padding-right:24px}}
@media(max-width:860px){.dp-grid{grid-template-columns:repeat(2,1fr)}
.dp-grid_fixed{grid-auto-flow:row dense}
.dp-grid_fixed .dp-card{grid-column:auto/span 1 !important;grid-row:auto !important}
.dp-grid_fixed .dp-card_big{grid-column:auto/span 2 !important}
.dp-card_big{grid-column:span 2;grid-row:span 1}
.dp-product__cols{grid-template-columns:1fr;gap:26px}
.dp-product__gallery,.dp-product__info{grid-column:1/-1;padding-left:0}
.dp-product__info{position:static}
.dp-gal__thumbs{grid-template-columns:repeat(6,1fr)}
.dp-gal__nav{opacity:1}}
@media(max-width:640px){.dp-grid{gap:22px 8px}
.dp-grid-wrap_inline{padding-top:70px}
.dp-grid-wrap,.dp-product{padding-left:15px;padding-right:15px}
.dp-product__title{font-size:26px}}
"""


PREVIEW_JS = r"""
/* Корзина и избранное предпросмотра. Данные лежат в браузере (localStorage),
   на сервер ничего не уходит. Настоящая корзина появится в новой версии сайта. */
(function () {
  var KEY_CART = 'dp_cart', KEY_FAV = 'dp_fav';
  var read = function (k) { try { return JSON.parse(localStorage.getItem(k)) || []; }
                            catch (e) { return []; } };
  var save = function (k, v) { localStorage.setItem(k, JSON.stringify(v)); render(); };
  var money = function (n) {
    return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' р.';
  };

  function dataOf(el) {
    var host = el.closest('.dp-card, .dp-product');
    if (!host) return null;
    var size = host.dataset.size || '';
    if (host.classList.contains('dp-product')) {
      var on = host.querySelector('.dp-opt.is-on');
      size = on ? on.dataset.size : size;
    }
    return {
      uid: host.dataset.uid, title: host.dataset.title,
      price: parseFloat(host.dataset.price) || 0, img: host.dataset.img,
      url: host.dataset.url, size: size, host: host
    };
  }

  function addCart(d) {
    var cart = read(KEY_CART);
    var same = cart.filter(function (i) { return i.uid === d.uid && i.size === d.size; })[0];
    if (same) { same.qty = (same.qty || 1) + 1; }
    else { cart.push({ uid: d.uid, title: d.title, price: d.price, img: d.img,
                       url: d.url, size: d.size, qty: 1 }); }
    save(KEY_CART, cart);
  }

  function toggleFav(d) {
    var fav = read(KEY_FAV);
    var idx = fav.map(function (i) { return i.uid; }).indexOf(d.uid);
    if (idx >= 0) { fav.splice(idx, 1); }
    else { fav.push({ uid: d.uid, title: d.title, price: d.price, img: d.img, url: d.url }); }
    save(KEY_FAV, fav);
  }

  document.addEventListener('click', function (e) {
    var opt = e.target.closest('.dp-opt[data-size]');
    if (opt) {
      var box = opt.closest('.dp-opts');
      box.querySelectorAll('.dp-opt').forEach(function (b) { b.classList.remove('is-on'); });
      opt.classList.add('is-on');
      var hint = document.querySelector('.dp-hint');
      if (hint) hint.textContent = '';
      return;
    }
    var pickBtn = e.target.closest('[data-pick]');
    if (pickBtn) {
      e.preventDefault();
      var host = pickBtn.closest('.dp-card');
      host.dataset.size = pickBtn.dataset.pick;
      host.querySelector('.dp-pick').hidden = true;
      var d0 = dataOf(pickBtn);
      addCart(d0);
      var b0 = host.querySelector('.dp-card__buy');
      if (b0) {
        b0.textContent = 'В корзине · ' + pickBtn.dataset.pick;
        setTimeout(function () { b0.textContent = 'В корзину'; }, 1800);
      }
      host.dataset.size = '';
      return;
    }
    var btn = e.target.closest('[data-act]');
    if (!btn) {
      if (!e.target.closest('.dp-panel, .dp-bar')) hidePanels();
      return;
    }
    e.preventDefault();
    var d = dataOf(btn);
    if (!d) return;
    if (btn.dataset.act === 'fav') { toggleFav(d); return; }
    if (d.host.dataset.needsize === '1' && !d.size) {
      var h = document.querySelector('.dp-hint');
      if (h) h.textContent = 'Выберите размер';
      return;
    }
    var sizes = (d.host.dataset.sizes || '').split('|').filter(Boolean);
    if (!d.size && sizes.length > 1 && d.host.classList.contains('dp-card')) {
      var pick = d.host.querySelector('.dp-pick');
      if (pick) {
        pick.innerHTML = '<div class="dp-pick__t">Размер</div>' +
          sizes.map(function (v) {
            return '<button type="button" data-pick="' + v + '">' + v + '</button>';
          }).join('');
        pick.hidden = false;
      }
      return;
    }
    addCart(d);
    btn.textContent = 'В корзине';
    setTimeout(function () { btn.textContent = 'В корзину'; }, 1500);
  });

  function hidePanels() {
    document.querySelectorAll('.dp-panel').forEach(function (p) { p.hidden = true; });
  }

  function line(item, kind) {
    return '<div class="dp-line"><img src="' + (item.img || '') + '" alt="">' +
      '<a class="dp-line__t" href="' + item.url + '">' + item.title +
      '<small>' + (item.size ? 'Размер ' + item.size + ' · ' : '') +
      money(item.price) + (item.qty > 1 ? ' × ' + item.qty : '') + '</small></a>' +
      '<button class="dp-line__x" data-del="' + kind + '" data-uid="' + item.uid +
      '" data-size="' + (item.size || '') + '">×</button></div>';
  }

  function render() {
    var cart = read(KEY_CART), fav = read(KEY_FAV);
    var bar = document.querySelector('.dp-bar');
    if (!bar) return;
    var sum = cart.reduce(function (a, i) { return a + i.price * (i.qty || 1); }, 0);
    var qty = cart.reduce(function (a, i) { return a + (i.qty || 1); }, 0);
    bar.querySelector('[data-open="cart"]').textContent = 'Корзина · ' + qty +
      (qty ? ' · ' + money(sum) : '');
    var favBtn = bar.querySelector('[data-open="fav"]');
    favBtn.textContent = 'Избранное · ' + fav.length;
    favBtn.hidden = fav.length === 0;

    document.querySelector('[data-panel="cart"] .dp-panel__body').innerHTML =
      (cart.length ? cart.map(function (i) { return line(i, 'cart'); }).join('') +
        '<div class="dp-total"><span>Итого</span><span>' + money(sum) + '</span></div>' +
        '<div class="dp-note">Оформление заказа и оплата появятся в новой версии сайта.</div>'
        : '<div class="dp-empty">Корзина пуста</div>');
    document.querySelector('[data-panel="fav"] .dp-panel__body').innerHTML =
      (fav.length ? fav.map(function (i) { return line(i, 'fav'); }).join('')
                  : '<div class="dp-empty">Пока пусто</div>');

    var favIds = fav.map(function (i) { return i.uid; });
    var cartIds = cart.map(function (i) { return i.uid; });
    document.querySelectorAll('.dp-card, .dp-product').forEach(function (c) {
      var f = c.querySelector('.dp-fav');
      if (f) f.classList.toggle('is-on', favIds.indexOf(c.dataset.uid) >= 0);
      c.classList.toggle('is-incart', cartIds.indexOf(c.dataset.uid) >= 0);
    });
  }

  function mount() {
    if (document.querySelector('.dp-bar')) return;
    var bar = document.createElement('div');
    bar.className = 'dp-bar';
    bar.innerHTML = '<button class="dp-bar__btn" data-open="fav" hidden></button>' +
      '<button class="dp-bar__btn" data-open="cart"></button>';
    document.body.appendChild(bar);
    ['cart', 'fav'].forEach(function (k) {
      var p = document.createElement('div');
      p.className = 'dp-panel'; p.hidden = true; p.setAttribute('data-panel', k);
      p.innerHTML = '<div class="dp-panel__head"><span>' +
        (k === 'cart' ? 'Корзина' : 'Избранное') +
        '</span><button class="dp-panel__close">×</button></div><div class="dp-panel__body"></div>';
      document.body.appendChild(p);
    });
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('[data-open]'); if (!b) return;
      var panel = document.querySelector('[data-panel="' + b.dataset.open + '"]');
      var wasHidden = panel.hidden; hidePanels(); panel.hidden = !wasHidden;
    });
    document.addEventListener('click', function (e) {
      if (e.target.classList.contains('dp-panel__close')) hidePanels();
      var del = e.target.closest('[data-del]');
      if (!del) return;
      var kind = del.dataset.del, key = kind === 'cart' ? KEY_CART : KEY_FAV;
      save(key, read(key).filter(function (i) {
        return !(i.uid === del.dataset.uid && (i.size || '') === del.dataset.size);
      }));
    });
    render();
  }

  // галерея товара: миниатюры и стрелки
  function showPhoto(gal, i) {
    var imgs = gal.querySelectorAll('.dp-gal__img');
    var ths = gal.querySelectorAll('.dp-gal__t');
    if (!imgs.length) return;
    i = (i + imgs.length) % imgs.length;
    imgs.forEach(function (im, k) { im.classList.toggle('is-on', k === i); });
    ths.forEach(function (t, k) { t.classList.toggle('is-on', k === i); });
    gal.dataset.i = i;
  }

  document.addEventListener('click', function (e) {
    var t = e.target.closest('.dp-gal__t');
    if (t) { showPhoto(t.closest('.dp-gal'), parseInt(t.dataset.i, 10)); return; }
    var nav = e.target.closest('[data-gal]');
    if (nav) {
      var g = nav.closest('.dp-gal');
      showPhoto(g, (parseInt(g.dataset.i || 0, 10)) + parseInt(nav.dataset.gal, 10));
      return;
    }
    var head = e.target.closest('.dp-fold__head');
    if (head) { head.parentElement.classList.toggle('is-open'); }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount);
  } else { mount(); }
})();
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
               f'<link rel="stylesheet" href="{BASE}preview.css">'
               f'<script src="{BASE}preview.js" defer></script>', h, count=1)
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
        h = inject(h, grid(CATALOG_PARTS[name], pattern=True))
    else:
        h = inject_store_blocks(h)
    open(f"{OUT}/{name}", "w", encoding="utf-8").write(h)
    made += 1

def only_breadcrumbs(h):
    """На странице товара оставляем крошки, но убираем заголовок раздела и фильтры."""
    recs = [(m.group(1), m.start()) for m in re.finditer(r'<div[^>]*id="(rec\d+)"', h)]
    if not recs:
        return h
    starts = {rid: pos for rid, pos in recs}
    order = [rid for rid, _ in recs]

    def rec_with(text):
        for i, (rid, pos) in enumerate(recs):
            end = recs[i + 1][1] if i + 1 < len(recs) else len(h)
            if text in h[pos:end]:
                return rid
        return None

    crumbs = rec_with(">Главная<") or rec_with("Главная")
    grid_rec = rec_with("js-store-grid-cont")
    if not crumbs or not grid_rec:
        return h
    i, j = order.index(crumbs), order.index(grid_rec)
    if j <= i + 1:
        return h
    return h[:starts[order[i + 1]]] + h[starts[grid_rec]:]


# страницы товаров – в оболочке страницы своего раздела
for p in products:
    shell_name = "catalog.html"
    for part in p["parts"]:
        cand = next((f for f, v in CATALOG_PARTS.items() if v == part), None)
        if cand and part != "hits":
            shell_name = cand
            break
    shell = only_breadcrumbs(shells.get(shell_name, shells["catalog.html"]))
    h = inject(shell, product_page(p))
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
open(f"{OUT}/preview.js", "w", encoding="utf-8").write(PREVIEW_JS)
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
