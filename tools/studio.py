# R.G.FORGE | discord channel 1554904443055509504
"""Studio card photos: the shop's own photo, the watch cut out of the busy shop background
(boxes, pillows, pink corner badges) and set on one calm stone backdrop with a soft shadow.
The watch pixels themselves are untouched (only the background is replaced); the real photos
stay in the gallery. Output: docs/img/p/<slug>-s-{480,960}.webp (+ -full).

usage: <venv with rembg + Pillow>/python tools/studio.py [slug ...]
   per-photo choice in catalog.json: "studio": <photo index> (default = first card photo),
   "studio_model": "isnet-general-use" when BiRefNet (default) keeps bits of a display pillow.
   Run one watch per process (BiRefNet on CPU quits silently on long batches).
"""
import json, os, sys
from PIL import Image, ImageOps, ImageFilter, ImageDraw
from rembg import remove, new_session

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache", "orig")
OUT = os.path.join(ROOT, "docs", "img", "p")
BG = (236, 232, 224)          # --stone
MODEL = os.environ.get("STUDIO_MODEL", "birefnet-general")


def backdrop(w, h):
    """Stone with a gentle light from above (no visible gradient banding)."""
    bg = Image.new("RGB", (w, h), BG)
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse((-w * .2, -h * .35, w * 1.2, h * .75), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(w * .25))
    light = Image.new("RGB", (w, h), (246, 244, 239))
    return Image.composite(light, bg, glow.point(lambda v: int(v * .55)))


def clean(cut):
    """Drop stray specks: keep only blobs at least 4% the size of the biggest one."""
    import numpy as np
    from scipy import ndimage
    a = np.array(cut.split()[-1])
    lab, n = ndimage.label(a > 24, structure=np.ones((3, 3)))
    if n <= 1:
        return cut
    area = ndimage.sum_labels(np.ones_like(lab), lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, v in enumerate(area) if v >= area.max() * .04])
    a[~keep] = 0
    cut.putalpha(Image.fromarray(a))
    return cut


def compose(cut, W=1200, H=1500, fill=.80):
    cut = clean(cut)
    a = cut.split()[-1]
    bb = a.point(lambda v: 255 if v > 24 else 0).getbbox()
    cut = cut.crop(bb)
    fw = .94 if cut.width > cut.height * 1.2 else fill     # watch lying flat: let it use the width
    s = min(W * fw / cut.width, H * fill / cut.height)
    cut = cut.resize((max(1, int(cut.width * s)), max(1, int(cut.height * s))), Image.LANCZOS)
    x, y = (W - cut.width) // 2, int((H - cut.height) * .52)
    canvas = backdrop(W, H)
    # soft contact shadow from the silhouette
    sh = Image.new("L", (W, H), 0)
    sh.paste(cut.split()[-1].point(lambda v: int(v * .30)), (x + int(W * .012), y + int(H * .02)))
    sh = sh.filter(ImageFilter.GaussianBlur(W * .022))
    canvas = Image.composite(Image.new("RGB", (W, H), (70, 62, 52)), canvas, sh)
    canvas.paste(cut, (x, y), cut)
    return canvas


def main(only):
    cat = json.load(open(os.path.join(ROOT, "data", "catalog.json"), encoding="utf-8"))
    sessions = {}
    tag = os.environ.get("STUDIO_TAG", "s")
    for p in cat["products"]:
        if not p.get("publish") or (only and p["slug"] not in only) or p.get("studio") is False:
            continue
        k = p.get("studio", p["imgs"][0])
        src = next(os.path.join(CACHE, f) for f in os.listdir(CACHE) if f.startswith(f"{p['wc']}_{k}."))
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        im.thumbnail((1800, 1800), Image.LANCZOS)
        m = p.get("studio_model", MODEL)
        sessions.setdefault(m, new_session(m))
        cut = remove(im, session=sessions[m], post_process_mask=True)
        c = compose(cut)
        for size in (480, 960):
            c.resize((size, int(size * 1.25)), Image.LANCZOS).save(os.path.join(OUT, f"{p['slug']}-{tag}-{size}.webp"), "WEBP", quality=84, method=6)
        c.save(os.path.join(OUT, f"{p['slug']}-{tag}-full.webp"), "WEBP", quality=86, method=6)
        print("ok", p["slug"], "photo", k)


if __name__ == "__main__":
    main(sys.argv[1:])
