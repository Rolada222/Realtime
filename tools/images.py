# R.G.FORGE | discord channel 1554904443055509504
"""Download the shop's own product photos and make consistent web images.

Non-destructive: the watch is never retouched. We only crop to a 4:5 frame
centred on the watch (found by edge energy, corner watermarks ignored),
resize, and save WebP. Per-photo focus overrides live in FOCUS below.

usage: python tools/images.py            (needs Pillow; originals cached in .cache/)
"""
import json, os, sys, urllib.request
from PIL import Image, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache", "orig")
OUT = os.path.join(ROOT, "docs", "img", "p")
API = "https://realtime.ge/wp-json/wc/store/products/{}"
SIZES = (480, 960)          # card / product page (4:5)
FULL = 1600                 # full-screen view, original aspect
RATIO = 4 / 5

# optional manual focus (x, y as 0..1 of the photo) when the automatic one misses
HERO = (2553, 2, 1.45, .5, .56)   # wc id, photo index, zoom, focus x, y
FOCUS = {"2192_0": (.5, .78), "2558_2": (.78, .55)}


def fetch_meta(wc):
    req = urllib.request.Request(API.format(wc), headers={"User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def original(wc, k, src):
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, f"{wc}_{k}{os.path.splitext(src)[1].lower() or '.jpg'}")
    if not os.path.exists(fn):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        with open(fn, "wb") as f:
            f.write(urllib.request.urlopen(req, timeout=120).read())
    return fn


def focus_point(im):
    """Edge-energy centroid, ignoring the outer 18% corners (watermark badges)."""
    sm = im.convert("L").resize((160, int(160 * im.height / im.width)))
    e = sm.filter(ImageFilter.FIND_EDGES)
    w, h = e.size
    px = e.load()
    cw, ch = int(w * .18), int(h * .18)
    sx = sy = tot = 0.0
    for y in range(h):
        for x in range(w):
            if (x < cw or x >= w - cw) and (y < ch or y >= h - ch):
                continue
            v = px[x, y]
            if v < 40:
                continue
            # favour the centre a little: product shots are roughly centred
            wgt = v * (1.0 - 0.6 * (abs(x / w - .5) + abs(y / h - .5)))
            sx += x * wgt; sy += y * wgt; tot += wgt
    if not tot:
        return .5, .5
    return sx / tot / w, sy / tot / h


def crop45(im, fx, fy):
    W, H = im.size
    if W / H > RATIO:
        cw, ch = int(H * RATIO), H
    else:
        cw, ch = W, int(W / RATIO)
    x = min(max(int(fx * W - cw / 2), 0), W - cw)
    y = min(max(int(fy * H - ch / 2), 0), H - ch)
    return im.crop((x, y, x + cw, y + ch))


def main():
    cat = json.load(open(os.path.join(ROOT, "data", "catalog.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    for p in cat["products"]:
        if not p.get("publish"):
            continue
        meta = fetch_meta(p["wc"])
        srcs = [i["src"] for i in meta["images"]]
        for n, k in enumerate(p["imgs"]):
            im = ImageOps.exif_transpose(Image.open(original(p["wc"], k, srcs[k]))).convert("RGB")
            fx, fy = FOCUS.get(f"{p['wc']}_{k}") or focus_point(im)
            c = crop45(im, fx, fy)
            for s in SIZES:
                c.resize((s, int(s / RATIO)), Image.LANCZOS).save(
                    os.path.join(OUT, f"{p['slug']}-{n}-{s}.webp"), "WEBP", quality=82, method=6)
            f = im.copy(); f.thumbnail((FULL, FULL), Image.LANCZOS)
            f.save(os.path.join(OUT, f"{p['slug']}-{n}-full.webp"), "WEBP", quality=84, method=6)
        print("ok", p["slug"], len(p["imgs"]))
    # hero: tighter crop on the watch so box print and corner badge fall outside
    hw, hk, zoom, fx, fy = HERO
    meta = fetch_meta(hw)
    im = ImageOps.exif_transpose(Image.open(original(hw, hk, meta["images"][hk]["src"]))).convert("RGB")
    W, H = im.size
    ch = int(H / zoom); cw = int(ch * RATIO)
    x = min(max(int(fx * W - cw / 2), 0), W - cw); y = min(max(int(fy * H - ch / 2), 0), H - ch)
    c = im.crop((x, y, x + cw, y + ch))
    for s in (640, 960, 1440):
        c.resize((s, int(s / RATIO)), Image.LANCZOS).save(os.path.join(ROOT, "docs", "img", f"hero-{s}.webp"), "WEBP", quality=82, method=6)
    print("ok hero")


if __name__ == "__main__":
    sys.exit(main())
