# R.G.FORGE | discord channel 1554904443055509504
"""Build the REALTIME static storefront into docs/ (served by GitHub Pages).

  python3 tools/build.py                 # preview build (noindex, base /Realtime/)
  python3 tools/build.py --live          # refresh prices/stock from realtime.ge first
  python3 tools/build.py --prod --base / --site https://realtime.ge   # when moving to the real domain

Prices and stock: catalog.json values, or with --live the current WooCommerce
values (the shop stays the single source of truth; buying happens in its cart).
"""
import argparse, html, json, os, re, shutil, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs")
VERSION = "0.0.2"
SHOP = "https://realtime.ge"

SITE = {
    "name": "REALTIME",
    "phone": "599 86 22 36", "phone_intl": "+995599862236",
    "phone2": "599 79 70 62", "phone2_intl": "+995599797062",
    "email": "real.time@mail.com",
    "address": "გოგი დოლიძის ქ. 24, თბილისი",
    "facebook": "https://www.facebook.com/realtime.ge/",
    "terms": SHOP + "/%e1%83%ac%e1%83%94%e1%83%a1%e1%83%94%e1%83%91%e1%83%98-%e1%83%93%e1%83%90%e1%83%9e%e1%83%98%e1%83%a0%e1%83%9d%e1%83%91%e1%83%94%e1%83%91%e1%83%98/",
}
GENDER = {"men": "კაცის", "women": "ქალის"}
MOVE = {"quartz": "კვარცი", "automatic": "ავტომატური (მექანიკური)"}
MOVE_SHORT = {"quartz": "კვარცი", "automatic": "ავტომატური"}
STRAP = {"leather": "ტყავის სამაჯური", "metal": "მეტალის სამაჯური"}
STRAP_SHORT = {"leather": "ტყავი", "metal": "მეტალი"}
FEAT = {
    "anadigi": "ანალოგური და ციფრული ეკრანი",
    "luminous": "ღამის განათება",
    "daydate24": "დღე, რიცხვი და 24-საათიანი მაჩვენებელი",
    "doubleclasp": "ორმაგი შესაკრავი",
}
STYLE = {"classic": "კლასიკა", "sport": "სპორტული", "dress": "ელეგანტური", "mechanical": "მექანიკური"}
# lifestyle collections on the home page: (style, title, line) - lines describe only what the watches really have
COLLECTIONS = [
    ("classic", "კლასიკა", "ტყავის სამაჯური და მკაფიო ციფერბლატი — ოფისიდან საღამომდე."),
    ("sport", "სპორტული ხასიათი", "ისრები და ციფრული ეკრანი, ღამის განათება."),
    ("dress", "ელეგანტური", "დახვეწილი მეტალის სამაჯური და სადაფისფერი ციფერბლატი."),
    ("mechanical", "ცოცხალი მექანიზმი", "ავტომატური საათი, რომელიც ბატარეას არ საჭიროებს."),
]
PRICE_BANDS = [("0-250", "250 ₾-მდე"), ("250-350", "250 – 350 ₾"), ("350-", "350 ₾ და მეტი")]

# ---------------------------------------------------------------- icons
I = {
 "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>',
 "heart": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M12 20s-7.5-4.6-7.5-10A4.3 4.3 0 0 1 12 7.4 4.3 4.3 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z"/></svg>',
 "bag": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M5 8h14l-1 12H6L5 8z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/></svg>',
 "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
 "close": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
 "truck": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M3 6h11v10H3zM14 9h4l3 3v4h-7z"/><circle cx="7" cy="17.5" r="1.6"/><circle cx="17" cy="17.5" r="1.6"/></svg>',
 "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6l7-3z"/><path d="M9 12l2 2 4-4"/></svg>',
 "phone": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M6.5 3.5h3l1.5 4-2 1.5a11 11 0 0 0 6 6l1.5-2 4 1.5v3a2 2 0 0 1-2 2C10.5 19.5 4.5 13.5 4.5 5.5a2 2 0 0 1 2-2z"/></svg>',
 "left": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
 "right": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>',
 "filter": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true" width="18" height="18"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg>',
}
LOGO = ('<svg viewBox="0 0 236 28" role="img" aria-label="REALTIME"><g fill="none" stroke="currentColor" stroke-width="1.6">'
        '<circle cx="14" cy="14" r="11.5"/></g><path d="M14 14V6.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
        '<path d="M14 14l5 3" stroke="#a88c5f" stroke-width="1.6" stroke-linecap="round"/>'
        '<text x="36" y="21" fill="currentColor" font-family="Noto Serif Georgian,Noto Serif,Georgia,serif" font-size="19" font-weight="500" letter-spacing="6.2">REALTIME</text></svg>')
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#141618"/>'
           '<circle cx="32" cy="32" r="20" fill="none" stroke="#f6f4ef" stroke-width="3.5"/>'
           '<path d="M32 32V18" stroke="#f6f4ef" stroke-width="3.5" stroke-linecap="round"/>'
           '<path d="M32 32l9 5.5" stroke="#b49a70" stroke-width="3.5" stroke-linecap="round"/></svg>')

E = html.escape


def money(v):
    return f"{int(v):,}".replace(",", " ") + " ₾" if float(v).is_integer() else f"{v:,.2f} ₾"


class Site:
    def __init__(self, a):
        self.base = a.base if a.base.endswith("/") else a.base + "/"
        self.site = a.site.rstrip("/")
        self.prod = a.prod
        self.rel = a.relative
        self.depth = 0
        global OUT
        if a.out:
            OUT = os.path.abspath(a.out)
        cat = json.load(open(os.path.join(ROOT, "data", "catalog.json"), encoding="utf-8"))
        self.products = [p for p in cat["products"] if p.get("publish")]
        for i, p in enumerate(self.products):
            p["order"] = i
            p["name"] = f'{p["brand"]} {p["model"]}'
            p["stock"] = True
            p["brandKey"] = re.sub(r"[^a-z0-9]+", "-", p["brand"].lower()).strip("-")
            p["studio"] = os.path.exists(os.path.join(ROOT, "docs", "img", "p", f'{p["slug"]}-s-480.webp'))
        if a.live:
            self.refresh()
        self.by_slug = {p["slug"]: p for p in self.products}
        self.today = date.fromisoformat(a.today) if a.today else date.today()
        camp = json.load(open(os.path.join(ROOT, "data", "campaign.json"), encoding="utf-8"))
        self.weekly = [s for s in camp.get("weekly", []) if s in self.by_slug] or [self.products[0]["slug"]]
        self.campaign = next((c for c in camp.get("campaigns", []) if c.get("enabled") and c.get("product") in self.by_slug
                              and c["start"] <= self.today.isoformat() <= c["end"]), None)

    # ------------------------------------------------------------ data
    def refresh(self):
        for p in self.products:
            try:
                req = urllib.request.Request(f"{SHOP}/wp-json/wc/store/products/{p['wc']}", headers={"User-Agent": "Mozilla/5.0"})
                m = json.load(urllib.request.urlopen(req, timeout=30))
                live = int(m["prices"]["price"]) / 10 ** m["prices"]["currency_minor_unit"]
                if live != p["price"]:
                    print(f"  price changed {p['slug']}: {p['price']} -> {live}")
                p["price"] = live
                p["stock"] = bool(m.get("is_in_stock"))
                # a "was" price only when the shop itself runs a sale on this watch
                reg = int(m["prices"]["regular_price"]) / 10 ** m["prices"]["currency_minor_unit"]
                p["was"] = reg if m.get("on_sale") and reg > live else None
            except Exception as e:  # keep catalogue values, say so
                print(f"  live refresh failed for {p['slug']}: {e}")

    # ------------------------------------------------------------ urls
    def at(self, path):
        """Set the page being written (relative-link mode needs its folder depth)."""
        self.depth = 0 if path.endswith(".html") else path.count("/")

    def u(self, path=""):
        if not self.rel:
            return self.base + path
        p, q = (path.split("?", 1) + [""])[:2]
        if p == "" or p.endswith("/"):
            p += "index.html"
        return "../" * self.depth + p + ("?" + q if q else "")

    def abs(self, path=""):
        return self.site + "/" + path

    def img(self, p, n, size):
        return self.u(f"img/p/{p['slug']}-{n}-{size}.webp")

    def add_url(self, p):
        return f"{SHOP}/cart/?add-to-cart={p['wc']}"

    # ------------------------------------------------------------ parts
    def head(self, title, desc, path, extra="", ld=None, og_img=None, preload=None):
        robots = "index,follow" if self.prod else "noindex,nofollow"
        ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (ld or []))
        og = og_img or self.abs("img/hero-1440.webp")
        pre = f'<link rel="preload" as="image" href="{preload[0]}" imagesrcset="{preload[1]}" imagesizes="{preload[2]}" fetchpriority="high">' if preload else ""
        return f"""<!doctype html>
<html lang="ka" data-base="{self.base}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{self.abs(path)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="REALTIME">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{self.abs(path)}"><meta property="og:image" content="{og}"><meta property="og:locale" content="ka_GE">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#141618">
<link rel="icon" href="{self.u('favicon.svg')}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Noto+Sans+Georgian:wght@400;500;600&family=Noto+Serif+Georgian:wght@400;500&display=swap">
{pre}
<link rel="stylesheet" href="{self.u('assets/styles.css')}?v={VERSION}">
{extra}{ld_html}
</head>"""

    def header(self, current=""):
        def nav(href, label, key):
            cur = ' aria-current="page"' if key == current else ""
            return f'<a href="{self.u(href)}"{cur}>{label}</a>'
        links = [("men/", "კაცის საათები", "men"), ("women/", "ქალის საათები", "women"), ("shop/", "ყველა საათი", "shop"), ("guides/", "გზამკვლევი", "guides")]
        return f"""<body data-page="{{page}}"{{body_attrs}}>
<a class="skip" href="#main">მთავარ შინაარსზე გადასვლა</a>
<div class="announce">{{announce}}<span class="hide-s"> · კონსულტაცია: <a href="tel:{SITE['phone_intl']}">{SITE['phone']}</a></span></div>
<header class="header">
 <div class="wrap header-in">
  <button class="icon-btn menu-btn" id="menu-btn" aria-label="მენიუ" aria-expanded="false" aria-controls="drawer">{I['menu']}</button>
  <a class="logo" href="{self.u()}" aria-label="REALTIME — მთავარი">{LOGO}</a>
  <nav class="nav" aria-label="მთავარი მენიუ">{''.join(nav(*l) for l in links)}</nav>
  <div class="tools">
   <button class="icon-btn" id="search-btn" aria-label="ძიება" aria-expanded="false" aria-controls="searchbar">{I['search']}</button>
   <a class="icon-btn" href="{self.u('wishlist/')}" aria-label="სურვილების სია">{I['heart']}<span class="count" data-wish-count hidden>0</span></a>
   <a class="icon-btn" href="{SHOP}/cart/" aria-label="კალათა">{I['bag']}</a>
  </div>
 </div>
 <div class="searchbar" id="searchbar" hidden>
  <form class="wrap" action="{self.u('shop/')}" role="search">
   <label class="sr" for="q-top">საათის ძიება</label>
   <input id="q-top" name="q" type="search" placeholder="მაგ.: Kademan, ქალის, ავტომატური" autocomplete="off">
   <button class="btn" type="submit">ძიება</button>
  </form>
 </div>
</header>
<div class="drawer" id="drawer">
 <div class="drawer-bg" data-close-drawer></div>
 <nav class="drawer-panel" aria-label="მობილური მენიუ">
  <button class="icon-btn" data-close-drawer aria-label="დახურვა" style="align-self:flex-end">{I['close']}</button>
  {''.join(f'<a class="big" href="{self.u(h)}">{l}</a>' for h, l, k in links)}
  <a class="big" href="{self.u('wishlist/')}">სურვილების სია</a>
  <a class="big" href="{self.u('delivery/')}">მიწოდება და გარანტია</a>
  <p class="small">კონსულტაცია: <a href="tel:{SITE['phone_intl']}">{SITE['phone']}</a><br>{SITE['address']}</p>
 </nav>
</div>
<main id="main">"""

    def footer(self):
        return f"""</main>
<footer class="footer">
 <div class="wrap">
  <div class="footer-in">
   <div>
    <a class="logo" href="{self.u()}" style="color:#f6f4ef;justify-self:start">{LOGO}</a>
    <p style="margin-top:1rem;max-width:22em">საათების ონლაინ მაღაზია თბილისში. ვყიდით მხოლოდ იმას, რისი წარმოშობის და ფასის პასუხისმგებლობაც შეგვიძლია.</p>
   </div>
   <div><h4>მაღაზია</h4><ul>
    <li><a href="{self.u('men/')}">კაცის საათები</a></li><li><a href="{self.u('women/')}">ქალის საათები</a></li>
    <li><a href="{self.u('shop/')}">ყველა საათი</a></li><li><a href="{self.u('wishlist/')}">სურვილების სია</a></li></ul></div>
   <div><h4>მომსახურება</h4><ul>
    <li><a href="{self.u('delivery/')}">მიწოდება და გარანტია</a></li>
    <li><a href="{SITE['terms']}">წესები და პირობები</a></li>
    <li><a href="{self.u('guides/')}">გზამკვლევი</a></li>
    <li><a href="{SHOP}/my-account/">ჩემი ანგარიში</a></li></ul></div>
   <div><h4>კონტაქტი</h4><ul>
    <li><a href="tel:{SITE['phone_intl']}">{SITE['phone']}</a></li><li><a href="tel:{SITE['phone2_intl']}">{SITE['phone2']}</a></li>
    <li><a href="mailto:{SITE['email']}">{SITE['email']}</a></li><li>{SITE['address']}</li>
    <li><a href="{SITE['facebook']}" rel="noopener">Facebook</a></li></ul></div>
  </div>
  <div class="footer-bottom"><span>© {date.today().year} REALTIME</span><span>ფასები მითითებულია ლარში (₾)</span></div>
 </div>
</footer>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script src="{self.u('assets/app.js')}?v={VERSION}" defer></script>
</body>
</html>
"""

    def page(self, path, title, desc, body, page="", current="", body_attrs="", **kw):
        h = self.head(title, desc, path, **kw)
        parts = (self.campaign["announce"] if self.campaign and self.campaign.get("announce") else "მიწოდება მთელ საქართველოში · 12-თვიანი გარანტია").split(" · ")
        ann = E(parts[0]) + "".join(f'<span class="hide-s"> · {E(x)}</span>' for x in parts[1:])
        hdr = self.header(current).replace("{page}", page).replace("{body_attrs}", body_attrs).replace("{announce}", ann)
        out = os.path.join(OUT, path, "index.html") if not path.endswith(".html") else os.path.join(OUT, path)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(h + "\n" + hdr + body + self.promo(page, path) + self.footer())
        self.pages.append(path)

    def card(self, p, eager=False):
        alt = f'{p["name"]} — {GENDER[p["gender"][0]]} საათი'
        load = 'fetchpriority="high"' if eager else 'loading="lazy"'
        k0 = "s" if p["studio"] else 0
        k1 = 0 if p["studio"] else (1 if len(p["imgs"]) > 1 else None)
        second = (f'<img class="alt" src="{self.img(p,k1,480)}" alt="" loading="lazy" width="480" height="600">' if k1 is not None else "")
        meta = MOVE_SHORT[p["movement"]] + (f' · {STRAP_SHORT[p["strap"]]}' if p.get("strap") else "")
        return (f'<article class="card"><button class="wish" type="button" data-wish="{p["slug"]}" aria-pressed="false" aria-label="სურვილების სიაში დამატება">{I["heart"]}</button>'
                f'<a class="card-media{" studio" if p["studio"] else ""}" href="{self.u("watch/" + p["slug"] + "/")}" tabindex="-1" aria-hidden="true">'
                f'<img src="{self.img(p,k0,480)}" srcset="{self.img(p,k0,480)} 480w, {self.img(p,k0,960)} 960w" sizes="(max-width:720px) 50vw, 25vw" alt="{E(alt)}" width="480" height="600" {load}>{second}</a>'
                f'<div class="card-body"><span class="card-brand">{E(p["brand"])}</span>'
                f'<a class="card-name" href="{self.u("watch/" + p["slug"] + "/")}">{E(p["model"])}</a>'
                f'<span class="card-meta">{meta}</span><span class="price">{money(p["price"])}</span></div></article>')

    def data_json(self):
        rows = []
        for p in self.products:
            rows.append({k: p.get(k) for k in ("slug", "wc", "brand", "brandKey", "model", "gender", "movement", "strap", "style", "price", "order")}
                        | {"colour": p["colour_ka"], "search": " ".join(FEAT.get(f, "") for f in p["features"]) + " " + STYLE[p["style"]], "card": self.card(p)})
        return json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")

    def org_ld(self):
        return {"@context": "https://schema.org", "@type": "Store", "name": "REALTIME", "url": self.abs(),
                "telephone": SITE["phone_intl"], "email": SITE["email"], "priceRange": "₾₾",
                "address": {"@type": "PostalAddress", "streetAddress": "გოგი დოლიძის ქ. 24", "addressLocality": "თბილისი", "addressCountry": "GE"},
                "sameAs": [SITE["facebook"]]}

    def crumbs_ld(self, items):
        return {"@context": "https://schema.org", "@type": "BreadcrumbList",
                "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": self.abs(u)} for i, (n, u) in enumerate(items)]}

    def crumbs(self, items):
        parts = [f'<a href="{self.u(u)}">{E(n)}</a>' for n, u in items[:-1]] + [f'<span aria-current="page">{E(items[-1][0])}</span>']
        return '<nav class="crumbs wrap" aria-label="ნავიგაციის ზოლი">' + '<span aria-hidden="true">/</span>'.join(parts) + "</nav>"

    # ------------------------------------------------------------ pages
    def week_index(self, n):
        """Same rule as app.js: weeks start on Monday, counted from 1970-01-05."""
        return ((self.today.toordinal() - date(1970, 1, 5).toordinal()) // 7) % n

    def wotw(self, p, hidden=False):
        """One 'watch of the week' panel. Text = the catalogue's own story line + real specs only."""
        k = "s" if p["studio"] else 0
        facts = [("მექანიზმი", MOVE_SHORT[p["movement"]] + (f' · {p["calibre"]}' if p.get("calibre") else ""))]
        if p.get("strap"):
            facts.append(("სამაჯური", STRAP_SHORT[p["strap"]]))
        facts.append(("ფერი", p["colour_ka"]))
        dl = "".join(f"<div><dt>{a}</dt><dd>{E(b)}</dd></div>" for a, b in facts)
        url = self.u("watch/" + p["slug"] + "/")
        buy = (f'<a class="btn" href="{self.add_url(p)}" data-buy>კალათაში დამატება</a>' if p["stock"]
               else f'<a class="btn" href="tel:{SITE["phone_intl"]}">დაგვიკავშირდი</a>')
        return (f'<div class="wotw-in" data-wk="{p["slug"]}"{" hidden" if hidden else ""}>'
                f'<a class="wotw-media{" studio" if p["studio"] else ""}" href="{url}" tabindex="-1" aria-hidden="true"><img src="{self.img(p,k,960)}" srcset="{self.img(p,k,480)} 480w, {self.img(p,k,960)} 960w" sizes="(max-width:720px) 100vw, 50vw" alt="" width="960" height="1200" loading="lazy"></a>'
                f'<div class="wotw-copy"><p class="eyebrow">კვირის საათი</p><p class="wotw-brand">{E(p["brand"])}</p>'
                f'<h2><a href="{url}">{E(p["model"])}</a></h2><p class="wotw-story">{E(p.get("story_ka", ""))}</p>'
                f'<dl class="facts">{dl}</dl><p class="wotw-price">{money(p["price"])}</p>'
                f'<div class="row">{buy}<a class="btn ghost" href="{url}">დეტალურად</a></div></div></div>')

    def home(self):
        self.at("")
        P = self.by_slug
        h_src, h_set = self.u("img/hero-960.webp"), f'{self.u("img/hero-640.webp")} 640w, {self.u("img/hero-960.webp")} 960w, {self.u("img/hero-1440.webp")} 1440w'
        featured = [P[s] for s in ("kademan-silver-clasic", "mini-focus-rose", "kademan-black-dual-time", "t-goer-automatic-mechanical-watch",
                                   "mini-focus-gold", "kademan-black-gold", "skmei-woman-watch", "kademan-gold-clasic")]
        tg = P["t-goer-automatic-mechanical-watch"]
        # watch of the week: every candidate is in the page, app.js shows this week's one (no rebuild needed)
        wi = self.week_index(len(self.weekly))
        weekly = "".join(self.wotw(P[s], hidden=(i != wi)) for i, s in enumerate(self.weekly))
        # lifestyle collections, each with its best photo
        cover = {"classic": "kademan-silver-clasic", "sport": "kademan-black-dual-time", "dress": "mini-focus-rose", "mechanical": "t-goer-automatic-mechanical-watch"}
        cols = []
        for key, title, line in COLLECTIONS:
            n = sum(p["style"] == key for p in self.products)
            if not n:
                continue
            c = P[cover[key]]; k = "s" if c["studio"] else 0
            cols.append(f'<a class="coll" href="{self.u("shop/?sy=" + key)}"><span class="coll-media{" studio" if c["studio"] else ""}"><img src="{self.img(c,k,480)}" alt="" width="480" height="600" loading="lazy"></span>'
                        f'<span class="coll-t">{title}</span><span class="coll-l">{line}</span><span class="coll-n">{n} მოდელი</span></a>')
        bands = "".join(f'<button type="button" class="pill" data-gf="pr" data-v="{k}" aria-pressed="false">{l}</button>' for k, l in PRICE_BANDS)
        body = f"""
<section class="hero">
 <div class="wrap hero-in">
  <div class="hero-copy">
   <p class="eyebrow">საათების მაღაზია · თბილისი</p>
   <h1>დრო შენი სტილის ნაწილია.</h1>
   <p>შეარჩიე საათი, რომელიც შენს ყოველდღიურობას მოერგება. რეალური ფოტოები, გამჭვირვალე ფასი და 12-თვიანი გარანტია.</p>
   <div class="row"><a class="btn light" href="{self.u('shop/')}">კოლექციის ნახვა</a><a class="btn ghost-light" href="#gifts">საჩუქრის შერჩევა</a></div>
  </div>
  <div class="hero-media"><img src="{h_src}" srcset="{h_set}" sizes="(max-width:720px) 100vw, 50vw" alt="Kademan Dual Time — შავი კაცის საათი მეტალის სამაჯურით" width="960" height="1200" fetchpriority="high"></div>
 </div>
</section>
<section class="trust" aria-label="რატომ REALTIME">
 <ul class="wrap">
  <li>{I['truck']}<div><b>მიწოდება მთელ საქართველოში</b><span>ვადასა და ღირებულებას შეკვეთისას გეტყვით</span></div></li>
  <li>{I['shield']}<div><b>12-თვიანი გარანტია</b><span>ყველა საათზე, რომელსაც ვყიდით</span></div></li>
  <li>{I['phone']}<div><b>პირადი კონსულტაცია</b><span><a href="tel:{SITE['phone_intl']}">{SITE['phone']}</a> — დაგეხმარებით არჩევაში</span></div></li>
 </ul>
</section>
<section class="section wotw" id="wotw" aria-label="კვირის საათი"><div class="wrap">{weekly}</div></section>
<section class="section" style="padding-top:0">
 <div class="wrap">
  <div class="section-head"><div><p class="eyebrow">რჩეული</p><h2>ჩვენი არჩევანი</h2></div><a class="link-arrow" href="{self.u('shop/')}">ყველა საათი ({len(self.products)})</a></div>
  <div class="grid">{''.join(self.card(p) for p in featured)}</div>
 </div>
</section>
<section class="section colls-sec">
 <div class="wrap">
  <div class="section-head"><div><p class="eyebrow">ხასიათი</p><h2>რა სტილის ხარ?</h2></div></div>
  <div class="colls">{''.join(cols)}</div>
 </div>
</section>
<section class="section gifts" id="gifts">
 <div class="wrap gifts-in">
  <div class="gifts-copy"><p class="eyebrow">საჩუქრის შერჩევა</p><h2>საჩუქარი, რომელიც ყოველდღე ახსოვთ.</h2>
   <p>ორი კითხვა — და გაჩვენებთ საათებს, რომლებიც ზუსტად მოერგება. არ ხარ დარწმუნებული? დაგვირეკე, ერთად შევარჩევთ.</p></div>
  <div class="gf" id="gift-finder">
   <p class="gf-q">ვისთვის?</p>
   <div class="pills"><button type="button" class="pill" data-gf="g" data-v="men" aria-pressed="false">მამაკაცისთვის</button><button type="button" class="pill" data-gf="g" data-v="women" aria-pressed="false">ქალბატონისთვის</button></div>
   <p class="gf-q">ბიუჯეტი</p>
   <div class="pills">{bands}</div>
   <a class="btn light block" id="gf-go" href="{self.u('shop/')}">ნახე <span id="gf-n">{len(self.products)}</span> საათი</a>
  </div>
 </div>
</section>
<section class="section" style="padding-bottom:0">
 <div class="wrap">
  <div class="split dark">
   <div class="split-media"><img src="{self.img(tg,1,960)}" alt="T-GOER ავტომატური საათის მექანიზმი" width="960" height="1200" loading="lazy"></div>
   <div class="split-copy">
    <p class="eyebrow">მექანიზმი</p>
    <h2>კვარცი თუ ავტომატური?</h2>
    <p>კვარცის საათს ბატარეა ამუშავებს — ზუსტია და თითქმის არ საჭიროებს მოვლას. ავტომატურს ზამბარა და შენი მაჯის მოძრაობა ამუშავებს — მასში ცოცხალ მექანიზმს ატარებ.</p>
    <a class="btn light" href="{self.u('guides/quartz-vs-automatic/')}">წაიკითხე გზამკვლევი</a>
   </div>
  </div>
 </div>
</section>
{self.recent_section()}
<section class="section">
 <div class="wrap">
  <div class="section-head"><div><p class="eyebrow">გზამკვლევი</p><h2>სანამ შეიძენ</h2></div><a class="link-arrow" href="{self.u('guides/')}">ყველა სტატია</a></div>
  <div class="guides">{self.guide_cards()}</div>
 </div>
</section>
<section class="wrap" id="contact" aria-label="კონტაქტი"><div class="contact">
 <div><h3>გჭირდება რჩევა?</h3><p>დაგვირეკე ან მოგვწერე — გეტყვით საათის ზომას, მასალასა და მიწოდების პირობებს, სანამ შეკვეთას გააფორმებ.</p></div>
 <div><h3>დაგვიკავშირდი</h3><p><a href="tel:{SITE['phone_intl']}">{SITE['phone']}</a><br><a href="tel:{SITE['phone2_intl']}">{SITE['phone2']}</a><br><a href="mailto:{SITE['email']}">{SITE['email']}</a></p></div>
 <div><h3>მისამართი</h3><p>{SITE['address']}<br><a href="{SITE['facebook']}" rel="noopener">Facebook — REALTIME</a></p></div>
</div></section>
<script type="application/json" id="products-data">{self.data_json()}</script>
"""
        self.page("", "REALTIME — საათების მაღაზია თბილისში | კაცის და ქალის საათები",
                  "კაცის და ქალის საათები Kademan, Mini Focus, T-GOER და Skmei — რეალური ფოტოები, ფასი ლარში, მიწოდება მთელ საქართველოში და 12-თვიანი გარანტია.",
                  body, page="home", ld=[self.org_ld()], preload=(h_src, h_set, "(max-width:720px) 100vw, 50vw"))

    def recent_section(self):
        """Filled by app.js from this device's 'recently viewed' list; stays hidden when empty."""
        return ('<section class="section recent" id="recent" hidden><div class="wrap"><div class="section-head"><div><p class="eyebrow">შენი ისტორია</p>'
                '<h2>ბოლოს ნანახი</h2></div><button type="button" class="link-arrow" id="recent-clear">გასუფთავება</button></div><div class="grid" id="recent-grid"></div></div></section>')

    def promo(self, page, path):
        """Campaign card: one real watch, real price, no countdown/fake scarcity. Shown by app.js."""
        c = self.campaign
        if not c or page not in c.get("pages", []):
            return ""
        p = self.by_slug[c["product"]]
        if path == f"watch/{p['slug']}/":
            return ""
        k = c.get("image", 0)
        k = "s" if p["studio"] and k == 0 else k
        was = p.get("was") if c.get("sale_confirmed_by_owner") else None
        price = (f'<s aria-label="ძველი ფასი">{money(was)}</s> ' if was else "") + f'<b>{money(p["price"])}</b>'
        url = self.u(f"watch/{p['slug']}/")
        return f"""<aside class="promo" id="promo" role="dialog" aria-modal="false" aria-labelledby="promo-h" data-id="{E(c['id'])}" data-delay="{int(c.get('delay_seconds', 5))}" data-every="{int(c.get('show_every_days', 7))}" hidden>
 <button class="icon-btn promo-x" type="button" data-promo-close aria-label="დახურვა">{I['close']}</button>
 <a class="promo-media{" studio" if p["studio"] else ""}" href="{url}" tabindex="-1" aria-hidden="true"><img src="{self.img(p,k,480)}" alt="" width="480" height="600" loading="lazy"></a>
 <div class="promo-copy">
  <p class="eyebrow">{E(c['eyebrow'])}</p>
  <h2 id="promo-h">{E(c['headline'])}</h2>
  <p class="promo-text">{E(c['text'])}</p>
  <p class="promo-product"><span>{E(p['name'])}</span><span class="promo-price">{price}</span></p>
  <div class="row"><a class="btn" href="{url}" data-promo-go>{E(c['cta'])}</a><button class="btn-text" type="button" data-promo-close>მოგვიანებით</button></div>
 </div>
</aside>
"""

    def guide_cards(self):
        P = self.by_slug
        g = [("guides/quartz-vs-automatic/", "კვარცი თუ ავტომატური: რომელი აირჩიო?", "როგორ მუშაობს თითოეული, რამდენად ზუსტია და რას საჭიროებს.", self.img(P["t-goer-automatic-mechanical-watch"], 0, 480)),
             ("guides/watch-care/", "როგორ მოვუაროთ საათს", "წყალი, წმენდა, ტყავის და მეტალის სამაჯური, ბატარეა — მოკლე და პრაქტიკული რჩევები.", self.img(P["kademan-sport"], 2, 480))]
        return "".join(f'<a class="guide-card" href="{self.u(h)}"><img src="{im}" alt="" width="480" height="600" loading="lazy"><div><h3>{t}</h3><p>{d}</p></div></a>' for h, t, d, im in g)

    def listing(self, path, title, h1, intro, preset, current, crumb):
        self.at(path)
        counts = lambda f: sum(1 for p in self.products if f(p))
        brands = sorted({(p["brandKey"], p["brand"]) for p in self.products})
        def opt(name, val, label):
            return f'<label class="chk"><input type="checkbox" name="{name}" value="{val}"><span>{label}</span><em></em></label>'
        fs = [
            ("სქესი", "".join(opt("g", g, GENDER[g] + " საათები") for g in ("men", "women"))),
            ("ბრენდი", "".join(opt("b", k, n) for k, n in brands)),
            ("მექანიზმი", "".join(opt("mv", m, MOVE_SHORT[m]) for m in ("quartz", "automatic") if counts(lambda p: p["movement"] == m))),
            ("სტილი", "".join(opt("sy", k, v) for k, v in STYLE.items() if counts(lambda p: p["style"] == k))),
            ("სამაჯური", "".join(opt("st", s, STRAP_SHORT[s]) for s in ("leather", "metal"))),
            ("ფასი", "".join(opt("pr", k, l) for k, l in PRICE_BANDS)),
        ]
        filt = "".join(f"<fieldset><legend>{lg}</legend>{h}</fieldset>" for lg, h in fs)
        body = f"""{self.crumbs(crumb)}
<div class="wrap">
 <div class="page-head"><h1>{h1}</h1><p>{intro}</p></div>
 <div class="shop">
  <form class="filters" id="filters" aria-label="ფილტრები" onsubmit="return false">
   <div style="display:flex;justify-content:space-between;align-items:center"><b style="font-weight:500">ფილტრი</b><button class="icon-btn filter-open-x" type="button" data-filter-close aria-label="ფილტრის დახურვა">{I['close']}</button></div>
   <fieldset><legend>ძიება</legend><label class="sr" for="q-shop">ძიება კატალოგში</label><input id="q-shop" type="search" placeholder="ბრენდი, ფერი, მოდელი" style="min-height:40px;border:1px solid var(--line-strong);border-radius:2px;background:#fff;padding:0 .75rem"></fieldset>
   {filt}
   <div class="filters-actions"><button class="btn ghost" type="button" id="filter-reset">გასუფთავება</button><button class="btn" type="button" data-filter-close style="flex:1">ნახვა</button></div>
  </form>
  <div>
   <div class="toolbar">
    <button class="btn ghost filter-open" id="filter-open" type="button" style="min-height:40px;padding:0 1rem">{I['filter']} ფილტრი</button>
    <span id="result-count" aria-live="polite">{len(self.products)} საათი</span>
    <label><span class="sr">დალაგება</span><select id="sort">
     <option value="featured">რჩეული</option><option value="new">ახალი</option><option value="price-asc">ფასი: ზრდადობით</option><option value="price-desc">ფასი: კლებადობით</option></select></label>
   </div>
   <div class="chips" id="chips"></div>
   <div class="grid" id="grid">{''.join(self.card(p) for p in self.products if self._preset_ok(p, preset))}</div>
   <p class="empty" id="empty" hidden>ამ ფილტრით საათი ვერ მოიძებნა. სცადე სხვა კომბინაცია ან <a href="tel:{SITE['phone_intl']}" style="text-decoration:underline">დაგვირეკე</a> — მოგიძებნით.</p>
  </div>
 </div>
</div>
<script type="application/json" id="products-data">{self.data_json()}</script>
"""
        items = [p for p in self.products if self._preset_ok(p, preset)]
        ld = [self.crumbs_ld(crumb), {"@context": "https://schema.org", "@type": "ItemList",
              "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": self.abs("watch/" + p["slug"] + "/")} for i, p in enumerate(items)]}]
        self.page(path, title, intro, body, page="shop", current=current, body_attrs=f" data-preset='{json.dumps(preset)}'", ld=ld)

    @staticmethod
    def _preset_ok(p, preset):
        return all(p["gender"].count(v) if k == "g" else True for k, v in preset.items())

    def product(self, p):
        self.at(f"watch/{p['slug']}/")
        n = len(p["imgs"])
        keys = (["s"] if p["studio"] else []) + list(range(n))
        imgs = [{"m": self.img(p, k, 960), "ms": f"{self.img(p,k,480)} 480w, {self.img(p,k,960)} 960w", "f": self.img(p, k, "full")} for k in keys]
        thumbs = "".join(f'<button type="button" aria-label="ფოტო {i+1}" aria-current="{"true" if i == 0 else "false"}"><img src="{self.img(p,k,480)}" alt="" width="480" height="600" loading="lazy"></button>' for i, k in enumerate(keys))
        g = p["gender"]
        rows = [("მწარმოებელი", p["brand"]), ("მოდელი", p["model"]), ("სქესი", " / ".join(GENDER[x] for x in g)),
                ("მექანიზმი", MOVE[p["movement"]] + (f' ({p["calibre"]})' if p.get("calibre") else ""))]
        if p.get("strap"):
            rows.append(("სამაჯური", STRAP_SHORT[p["strap"]]))
        rows.append(("ფერი", p["colour_ka"]))
        if "scratch" in p["features"]:
            rows.append(("შუშა", "ნაკაწრებისადმი მდგრადი"))
        fe = [FEAT[f] for f in p["features"] if f in FEAT]
        if fe:
            rows.append(("ფუნქციები", "; ".join(fe)))
        rows.append(("გარანტია", "12 თვე"))
        specs = "".join(f"<tr><th scope=\"row\">{k}</th><td>{E(v)}</td></tr>" for k, v in rows)
        cat = ("men/", "კაცის საათები") if g[0] == "men" else ("women/", "ქალის საათები")
        crumb = [("მთავარი", ""), (cat[1], cat[0]), (p["name"], f"watch/{p['slug']}/")]
        # related: same audience, closest price, different product
        rel = sorted([q for q in self.products if q is not p and set(q["gender"]) & set(g)], key=lambda q: (abs(q["price"] - p["price"]), q["order"]))[:4]
        subject = f"კითხვა: {p['name']}"
        stock = '<span class="stock">მარაგშია</span>' if p["stock"] else '<span class="stock" style="color:var(--danger)">ამჟამად არ არის მარაგში</span>'
        btn = (f'<a class="btn block" id="add-btn" href="{self.add_url(p)}">კალათაში დამატება</a>' if p["stock"]
               else f'<a class="btn block" id="add-btn" href="tel:{SITE["phone_intl"]}">დაგვიკავშირდი</a>')
        body = f"""{self.crumbs(crumb)}
<div class="wrap pdp">
 <div class="gallery" id="gallery" data-images='{json.dumps(imgs)}'>
  <div class="thumbs">{thumbs}</div>
  <button class="main-img{" studio" if p["studio"] else ""}" id="main-img" type="button" aria-label="ფოტოს გადიდება"><img src="{imgs[0]['m']}" srcset="{imgs[0]['ms']}" sizes="(max-width:720px) 100vw, 55vw" alt="{E(p['name'])}" width="960" height="1200" fetchpriority="high"><span class="zoom-hint">გადიდება</span></button>
  {'<p class="photo-note">პირველი ფოტო: საათი მაღაზიის ფოტოდან, ფონი შეცვლილია. დანარჩენი — მაღაზიის ორიგინალი ფოტოები.</p>' if p["studio"] else ""}
 </div>
 <div class="buy">
  <p class="eyebrow">{E(p['brand'])}</p>
  <h1>{E(p['name'])}</h1>
  {stock}
  <p class="price">{money(p['price'])}</p>
  {f'<p class="pdp-story">{E(p["story_ka"])}</p>' if p.get("story_ka") else ""}
  <div class="buy-actions">{btn}<button class="wish" type="button" data-wish="{p['slug']}" aria-pressed="false" aria-label="სურვილების სიაში დამატება">{I['heart']}</button></div>
  <ul class="perks">
   <li>{I['truck']}<span>მიწოდება მთელ საქართველოში — ვადას და ფასს შეკვეთისას დაგიზუსტებთ</span></li>
   <li>{I['shield']}<span>12-თვიანი გარანტია</span></li>
  </ul>
  <h2 class="eyebrow" style="margin-top:2rem">მახასიათებლები</h2>
  <table class="specs">{specs}</table>
  <p class="note">კორპუსის ზომა და წყალგამძლეობა აქ ჯერ არ არის მითითებული. დაგვირეკე და ზუსტ მონაცემებს გეტყვით.</p>
  <div class="ask">
   <h2>გაქვს კითხვა ამ საათზე?</h2>
   <p style="font-size:.875rem;color:var(--muted);margin:0">დაგვირეკე ან მოგვწერე — მოდელის სახელს ჩვენ ვიცნობთ.</p>
   <div class="row"><a class="btn ghost" href="tel:{SITE['phone_intl']}">{I['phone'].replace('aria-hidden="true"', 'aria-hidden="true" width="18" height="18"')} {SITE['phone']}</a>
   <a class="btn ghost" href="mailto:{SITE['email']}?subject={urllib.parse.quote(subject)}">ელფოსტა</a></div>
  </div>
 </div>
</div>
<section class="section" style="padding-top:0"><div class="wrap">
 <div class="section-head"><h2>შეიძლება მოგეწონოს</h2><a class="link-arrow" href="{self.u(cat[0])}">{cat[1]}</a></div>
 <div class="grid">{''.join(self.card(q) for q in rel)}</div>
</div></section>
{self.recent_section()}
<div class="sticky-buy" id="sticky-buy" aria-hidden="true"><div><div style="font-size:.75rem;color:var(--muted)">{E(p['name'])}</div><div class="price">{money(p['price'])}</div></div><a class="btn" href="{self.add_url(p) if p['stock'] else 'tel:' + SITE['phone_intl']}" tabindex="-1">კალათაში</a></div>
<script type="application/json" id="products-data">{self.data_json()}</script>
<dialog class="lightbox" id="lightbox" aria-label="ფოტოები">
 <img src="" alt="{E(p['name'])}">
 <button class="icon-btn" type="button" data-lb-close aria-label="დახურვა">{I['close']}</button>
 <button class="icon-btn nav-l" type="button" data-lb-prev aria-label="წინა ფოტო">{I['left']}</button>
 <button class="icon-btn nav-r" type="button" data-lb-next aria-label="შემდეგი ფოტო">{I['right']}</button>
</dialog>
"""
        ld = [self.crumbs_ld(crumb), {
            "@context": "https://schema.org", "@type": "Product", "name": p["name"],
            "image": [self.abs(f"img/p/{p['slug']}-{k}-960.webp") for k in range(n)],
            "brand": {"@type": "Brand", "name": p["brand"]},
            "description": f"{p['name']} — {MOVE[p['movement']]}, {p['colour_ka']}. 12-თვიანი გარანტია.",
            "offers": {"@type": "Offer", "url": self.abs(f"watch/{p['slug']}/"), "priceCurrency": "GEL", "price": f"{p['price']:.2f}",
                       "availability": "https://schema.org/" + ("InStock" if p["stock"] else "OutOfStock"), "itemCondition": "https://schema.org/NewCondition"}}]
        desc = f"{p['name']} — {GENDER[g[0]]} საათი, {MOVE_SHORT[p['movement']]}" + (f", {STRAP[p['strap']]}" if p.get("strap") else "") + f". ფასი {money(p['price'])}, მიწოდება მთელ საქართველოში, 12-თვიანი გარანტია."
        self.page(f"watch/{p['slug']}/", f"{p['name']} — {money(p['price'])} | REALTIME", desc, body,
                  page="product", body_attrs=f' data-product="{p["slug"]}"', ld=ld, og_img=self.abs(f"img/p/{p['slug']}-0-960.webp"),
                  preload=(imgs[0]["m"], imgs[0]["ms"], "(max-width:720px) 100vw, 55vw"))

    def article(self, path, title, desc, h1, img, html_body, crumb):
        self.at(path)
        body = f"""{self.crumbs(crumb)}
<article class="wrap article">
 <p class="eyebrow">გზამკვლევი</p>
 <h1>{h1}</h1>
 <figure><img src="{img}" alt="" width="960" height="1200" style="aspect-ratio:16/10;object-fit:cover;width:100%"></figure>
 {html_body}
</article>"""
        ld = [self.crumbs_ld(crumb), {"@context": "https://schema.org", "@type": "Article", "headline": h1, "inLanguage": "ka", "publisher": {"@type": "Organization", "name": "REALTIME"}}]
        self.page(path, title, desc, body, page="article", current="guides", ld=ld)

    def guides(self):
        self.at("guides/")
        P = self.by_slug
        self.page("guides/", "გზამკვლევი — როგორ ავირჩიოთ და მოვუაროთ საათს | REALTIME",
                  "მოკლე, პრაქტიკული სტატიები საათის არჩევასა და მოვლაზე: კვარცი თუ ავტომატური, წყალგამძლეობა, სამაჯურის მოვლა.",
                  f'{self.crumbs([("მთავარი", ""), ("გზამკვლევი", "guides/")])}<div class="wrap" style="padding-bottom:4.5rem"><div class="page-head"><h1>გზამკვლევი</h1><p>მოკლე რჩევები, რომ საათი სწორად შეარჩიო და დიდხანს გემსახუროს.</p></div><div class="guides">{self.guide_cards()}</div></div>',
                  page="guides", current="guides")
        c1 = [("მთავარი", ""), ("გზამკვლევი", "guides/"), ("კვარცი თუ ავტომატური", "guides/quartz-vs-automatic/")]
        self.article("guides/quartz-vs-automatic/", "კვარცი თუ ავტომატური: რომელი საათი ავირჩიოთ? | REALTIME",
                     "რით განსხვავდება კვარცის და ავტომატური საათი: სიზუსტე, მოვლა, ბატარეა და ვისთვის რომელი ჯობია.",
                     "კვარცი თუ ავტომატური: რომელი საათი აირჩიო?", self.img(P["t-goer-automatic-mechanical-watch"], 1, 960), f"""
<p class="lead">საათის „გული“ მისი მექანიზმია. ის განსაზღვრავს, რამდენად ზუსტია საათი, რა მოვლას საჭიროებს და რამდენ ხანს გაგიძლებს. ყველაზე ხშირად ორ ტიპს შეხვდები — კვარცს და ავტომატურს.</p>
<h2>კვარცის საათი</h2>
<p>კვარცის საათს ბატარეა ამუშავებს. ბატარეა ელექტრულ იმპულსს აწვდის პატარა კვარცის კრისტალს, რომელიც უცვლელი სიხშირით ირხევა — ეს რხევა კი წამებად გარდაიქმნება. ამიტომ კვარცის საათი ძალიან ზუსტია: ჩვეულებრივ, თვეში მხოლოდ რამდენიმე წამით ცდება.</p>
<ul><li>ზუსტია და თითქმის არ საჭიროებს მოვლას;</li><li>ბატარეა, როგორც წესი, რამდენიმე წელიწადში ერთხელ იცვლება;</li><li>უფრო მსუბუქი და ხელმისაწვდომია.</li></ul>
<h2>ავტომატური (მექანიკური) საათი</h2>
<p>ავტომატურ საათს ბატარეა არ სჭირდება. მას ზამბარა ამუშავებს, რომელსაც მაჯის მოძრაობისას შიგნით მოთავსებული როტორი თავად მოქაჩავს. ბევრ ასეთ საათს გამჭვირვალე უკანა მხარე ან „ჩონჩხისებრი“ ციფერბლატი აქვს — მექანიზმის მუშაობას საკუთარი თვალით ხედავ.</p>
<ul><li>ბატარეა არ სჭირდება, სანამ ატარებ;</li><li>თუ რამდენიმე დღე არ გაიკეთე, შეიძლება გაჩერდეს — საკმარისია თავსაკრავით მოქაჩო და დრო დააყენო;</li><li>კვარცზე ნაკლებად ზუსტია: დღეში რამდენიმე წამის ცდომილება ჩვეულებრივია.</li></ul>
<h2>რომელი აირჩიო?</h2>
<p>თუ გინდა ზუსტი საათი, რომელზეც ფიქრი არ მოგიწევს — აირჩიე კვარცი. თუ მექანიზმი გხიბლავს და საათს ყოველდღე ატარებ — ავტომატური გაგახარებს.</p>
<p class="mt6"><a class="btn" href="{self.u('shop/?mv=quartz')}">კვარცის საათები</a> <a class="btn ghost" href="{self.u('shop/?mv=automatic')}">ავტომატური საათები</a></p>""", c1)
        c2 = [("მთავარი", ""), ("გზამკვლევი", "guides/"), ("საათის მოვლა", "guides/watch-care/")]
        self.article("guides/watch-care/", "როგორ მოვუაროთ საათს — წყალი, წმენდა, სამაჯური | REALTIME",
                     "პრაქტიკული რჩევები საათის მოვლაზე: წყალგამძლეობის ნიშნები, წმენდა, ტყავის და მეტალის სამაჯური, ბატარეა.",
                     "როგორ მოვუაროთ საათს", self.img(P["kademan-sport"], 2, 960), f"""
<p class="lead">სწორი მოვლით საათი წლების განმავლობაში ინარჩუნებს იერსა და სიზუსტეს. აი, რა უნდა იცოდე.</p>
<h2>წყალი</h2>
<p>შეამოწმე, რა წერია საათის უკანა მხარეს ან ციფერბლატზე. „Water Resist“ 3 ATM (30 მ) ნიშნავს, რომ საათი წვიმას და ხელის დაბანისას შხეფებს უძლებს — მაგრამ არა ცურვას. საცურაოდ საჭიროა მინიმუმ 10 ATM (100 მ). წყალში ნუ დააჭერ ღილაკებს და ნუ ამოსწევ თავსაკრავს.</p>
<h2>წმენდა</h2>
<p>კორპუსი და შუშა რბილი, მშრალი ქსოვილით გაწმინდე. მეტალის სამაჯური შეგიძლია თბილი წყლითა და რბილი ჯაგრისით გარეცხო — მხოლოდ თუ საათი წყალგამძლეა — და შემდეგ კარგად გაამშრალო.</p>
<h2>ტყავის სამაჯური</h2>
<p>ტყავს წყალი და სუნამო აზიანებს. სუნამო წაისვი მანამ, სანამ საათს გაიკეთებ, ხოლო სველი სამაჯური ბუნებრივად, მზისა და გამათბობლისგან მოშორებით გააშრე.</p>
<h2>ბატარეა და მექანიზმი</h2>
<ul><li>კვარცის საათში დამჯდარი ბატარეა დროულად შეცვალე — დიდხანს დატოვებულმა შეიძლება გაჟონოს და მექანიზმი დააზიანოს;</li>
<li>საათს მოარიდე ძლიერი მაგნიტები, დარტყმა და ტემპერატურის მკვეთრი ცვლილება;</li>
<li>ავტომატური საათი, რომელსაც დიდხანს არ ატარებ, დროდადრო მოქაჩე.</li></ul>
<h2>შენახვა</h2>
<p>შეინახე მშრალ ადგილას, ყუთში ან ცალკე, რომ სხვა საგნებმა შუშა არ დაკაწროს.</p>
<p class="mt6">კითხვა გაქვს? <a href="tel:{SITE['phone_intl']}" style="text-decoration:underline">{SITE['phone']}</a></p>""", c2)

    def delivery(self):
        self.at("delivery/")
        body = f"""{self.crumbs([("მთავარი", ""), ("მიწოდება და გარანტია", "delivery/")])}
<article class="wrap article">
 <h1>მიწოდება და გარანტია</h1>
 <h2>მიწოდება</h2>
 <p>შეკვეთას მთელი საქართველოს მასშტაბით გიგზავნით. მიწოდების ვადასა და ღირებულებას შეკვეთის გაფორმებისას გეტყვით — ან დაგვირეკე წინასწარ: <a href="tel:{SITE['phone_intl']}" style="text-decoration:underline">{SITE['phone']}</a>.</p>
 <h2>გარანტია</h2>
 <p>ყველა საათს, რომელსაც ვყიდით, 12-თვიანი გარანტია აქვს. თუ საათს რამე დაემართა, დაგვიკავშირდი და გეტყვით, როგორ მოვაგვაროთ.</p>
 <h2>დაბრუნება და გაცვლა</h2>
 <p>დაბრუნებისა და გაცვლის პირობები იხილე <a href="{SITE['terms']}" style="text-decoration:underline">წესებსა და პირობებში</a>.</p>
 <h2>გადახდა</h2>
 <p>შეკვეთა და გადახდა ფორმდება ჩვენს ონლაინ კალათაში realtime.ge-ზე.</p>
</article>"""
        self.page("delivery/", "მიწოდება და გარანტია | REALTIME", "მიწოდება მთელ საქართველოში და 12-თვიანი გარანტია REALTIME-ის ყველა საათზე.", body, page="info")

    def wishlist(self):
        self.at("wishlist/")
        body = f"""{self.crumbs([("მთავარი", ""), ("სურვილების სია", "wishlist/")])}
<div class="wrap" style="padding-bottom:4.5rem">
 <div class="page-head"><h1>სურვილების სია</h1><p>საათები, რომლებიც გულით მონიშნე. სია ამ მოწყობილობაზე ინახება.</p></div>
 <div class="grid" id="grid"></div>
 <p class="empty" id="empty">სია ცარიელია. <a href="{self.u('shop/')}" style="text-decoration:underline">დაათვალიერე საათები</a> და მონიშნე ის, რაც მოგეწონება.</p>
</div>
<script type="application/json" id="products-data">{self.data_json()}</script>"""
        self.page("wishlist/", "სურვილების სია | REALTIME", "შენი მონიშნული საათები.", body, page="wishlist")

    def notfound(self):
        self.at("404.html")
        body = f'<div class="wrap article" style="padding-top:4.5rem"><h1>გვერდი ვერ მოიძებნა</h1><p>შესაძლოა, ბმული შეიცვალა.</p><p><a class="btn" href="{self.u("shop/")}">ყველა საათი</a></p></div>'
        self.page("404.html", "გვერდი ვერ მოიძებნა | REALTIME", "გვერდი ვერ მოიძებნა.", body, page="404")

    # ------------------------------------------------------------ run
    def build(self):
        if os.path.isdir(OUT):
            for name in os.listdir(OUT):
                if name != "img":
                    fp = os.path.join(OUT, name)
                    shutil.rmtree(fp) if os.path.isdir(fp) else os.remove(fp)
        os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
        src_img = os.path.join(ROOT, "docs", "img")
        if os.path.abspath(OUT) != os.path.join(ROOT, "docs") and os.path.isdir(src_img):
            shutil.copytree(src_img, os.path.join(OUT, "img"), dirs_exist_ok=True)
        for f in ("styles.css", "app.js"):
            shutil.copy(os.path.join(ROOT, "src", f), os.path.join(OUT, "assets", f))
        open(os.path.join(OUT, "favicon.svg"), "w").write(FAVICON)
        open(os.path.join(OUT, ".nojekyll"), "w").write("")
        self.pages = []
        self.home()
        self.listing("shop/", "ყველა საათი — კაცის და ქალის საათები | REALTIME", "ყველა საათი",
                     "კაცის და ქალის საათები ფასით ლარში. გაფილტრე ბრენდის, მექანიზმის, სამაჯურისა და ფასის მიხედვით.", {}, "shop",
                     [("მთავარი", ""), ("ყველა საათი", "shop/")])
        self.listing("men/", "კაცის საათები — ფასი ლარში | REALTIME", "კაცის საათები",
                     "კლასიკური, სპორტული და ავტომატური კაცის საათები. რეალური ფოტოები და 12-თვიანი გარანტია.", {"g": "men"}, "men",
                     [("მთავარი", ""), ("კაცის საათები", "men/")])
        self.listing("women/", "ქალის საათები — ფასი ლარში | REALTIME", "ქალის საათები",
                     "დახვეწილი ქალის საათები მეტალისა და ტყავის სამაჯურით. მიწოდება მთელ საქართველოში.", {"g": "women"}, "women",
                     [("მთავარი", ""), ("ქალის საათები", "women/")])
        for p in self.products:
            self.product(p)
        self.guides(); self.delivery(); self.wishlist(); self.notfound()
        sm = "".join(f"<url><loc>{self.abs(p)}</loc></url>" for p in self.pages if p not in ("404.html", "wishlist/"))
        open(os.path.join(OUT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
        open(os.path.join(OUT, "robots.txt"), "w").write(
            f"User-agent: *\nAllow: /\nSitemap: {self.abs('sitemap.xml')}\n" if self.prod else "User-agent: *\nDisallow: /\n")
        print(f"built {len(self.pages)} pages, {len(self.products)} products, base={self.base} prod={self.prod}")


import urllib.parse  # noqa: E402  (used in templates)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="/Realtime/")
    ap.add_argument("--site", default="https://rolada222.github.io/Realtime")
    ap.add_argument("--prod", action="store_true", help="allow search engines (only on the real domain)")
    ap.add_argument("--live", action="store_true", help="refresh price + stock from realtime.ge")
    ap.add_argument("--relative", action="store_true", help="relative links + index.html (claude.ai artifact preview)")
    ap.add_argument("--out", help="output folder (default docs/)")
    ap.add_argument("--today", help="pretend date YYYY-MM-DD (to preview a campaign window)")
    Site(ap.parse_args()).build()
