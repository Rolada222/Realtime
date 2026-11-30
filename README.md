# REALTIME — watch storefront (realtime.ge)

Version 0.0.1 · built by **R.G.FORGE** (discord channel 1554904443055509504)

A new Georgian-first storefront for REALTIME. It is a fast static site served by
GitHub Pages. Buying still happens in the existing WooCommerce shop on realtime.ge:
every "კალათაში დამატება" button sends the watch to that cart. Orders, payments,
stock and customer accounts are therefore untouched.

## What is in it
- Home, catalogue (`shop/`, `men/`, `women/`) with filters and search that work without
  page reloads (gender, brand, movement, strap, price; Georgian and English search terms).
- One page per watch: gallery with full-screen view, specs, delivery/warranty, a
  question-by-phone/email box, related watches, and a sticky buy bar on phones.
- Wishlist (stored on the visitor's device), two buying guides, delivery & warranty page.
- SEO: unique titles/descriptions, canonical URLs, Product/Breadcrumb/Store structured
  data, sitemap. **The preview is `noindex`** so it never competes with realtime.ge.

## Product rules
`data/catalog.json` lists only watches whose brand and price we can stand behind.
Specs come from the shop's own descriptions; nothing is invented. Missing facts (case
size, water resistance) are shown as "ask us", not guessed. `publish: false` hides a watch.

## Build
```
python3 tools/images.py        # needs Pillow: shop photos -> 4:5 WebP (watch never retouched)
python3 tools/build.py --live  # refresh price/stock from realtime.ge, write docs/
```
Checks (need Playwright + Chromium):
```
node tools/shoot.js  http://127.0.0.1:8099/Realtime/ out   # 12 pages x 8 widths: overflow, images, errors, SEO tags
node tools/clicktest.js http://127.0.0.1:8099/Realtime/    # filters, search, wishlist, gallery, menu, buy links
```
Moving to the real domain later: `python3 tools/build.py --live --prod --base / --site https://realtime.ge`.

## Layout
`data/` catalogue · `src/` styles.css (design tokens + components) and app.js · `tools/` build,
images, checks · `docs/` the built site (what GitHub Pages serves).
