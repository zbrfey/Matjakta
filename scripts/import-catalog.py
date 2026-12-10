"""Import an online shop's own PDF catalog as a flyer in the reader.

    python -I scripts/import-catalog.py natur path/to/julekatalog-2026.pdf

Renders every page to app/catalogs/<id>/NN.jpg, finds the product tiles (a link
area on the page that holds a price), crops each product photo, and writes
app/catalogs.js (window.MATJAKTA_CATALOGS). The products join "På nett" under the
shop, and their positions point at the catalog pages, so they are tappable in the
reader just like the chains' flyers. Needs PyMuPDF (pip install pymupdf).
"""
import hashlib, base64, json, re, shutil, sys, unicodedata
from pathlib import Path
from urllib.parse import urlsplit, urlencode, parse_qsl, urlunsplit
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
WIDTH = 1400  # same page width as the chain flyers

# One entry per shop catalog. Affiliate params match Datohylla's affiliate-links.ts.
CATALOGS = {
    "natur": {
        "shop": "natur",
        "shopName": "Natur.no",
        "shipping": "Fri frakt over 1 500 kr.",
        "title": "Natur julekatalog",
        "dates": "Julepris til 31. des.",
        "validUntil": "2026-12-31",
        "region": "Nettbutikk · Hærland",
        "affiliate": {"host": "natur.no", "param": "aff_id", "value": "1238"},
        # Pages 3-4 are the Christmas kitchen (baking and dried fruit); the rest is gifts and health.
        "category": lambda page: "basics" if page in (3, 4) else "other",
    }
}

PRICE = re.compile(r"(\d[\d\s  ]*,\d{2})\s*kr")


def money(text):
    return float(re.sub(r"[\s  ]", "", text).replace(",", "."))


def tracked(url, aff):
    if not aff:
        return url
    parts = urlsplit(url)
    if not parts.hostname or not parts.hostname.endswith(aff["host"]):
        return url
    query = dict(parse_qsl(parts.query))
    query[aff["param"]] = aff["value"]
    return urlunsplit(parts._replace(query=urlencode(query)))


def short_id(key):
    return "k-" + base64.urlsafe_b64encode(hashlib.sha1(key.encode()).digest()).decode()[:8]


def clean(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).replace("­", "")).strip()


def tiles(page):
    """Yield (rect, uri, [text blocks inside], image rect) for each link area with a price."""
    blocks = [b for b in page.get_text("blocks") if b[6] == 0]
    images = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
    for link in page.get_links():
        uri = link.get("uri")
        if not uri:
            continue
        r = pymupdf.Rect(link["from"])
        inside = [b for b in blocks if r.contains(pymupdf.Rect(b[:4]))]
        if not any(PRICE.search(b[4]) for b in inside):
            continue
        img = next((i for i in images if r.contains(i)), None)
        yield r, uri, inside, img


def main(cid, pdf_path):
    cfg = CATALOGS[cid]
    out = APP / "catalogs" / cid
    if out.exists():
        shutil.rmtree(out)
    (out / "img").mkdir(parents=True)
    doc = pymupdf.open(pdf_path)
    zoom = WIDTH / doc[0].rect.width
    size = [WIDTH, round(doc[0].rect.height * zoom)]
    items, seen, listed = [], set(), set()
    for n, page in enumerate(doc, start=1):
        page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(out / f"{n:02d}.jpg", jpg_quality=82)
        W, H = page.rect.width, page.rect.height
        for r, uri, inside, img in tiles(page):
            texts = [clean(b[4]) for b in sorted(inside, key=lambda b: (b[1], b[0]))]
            price_text = next(t for t in texts if PRICE.search(t))
            prices = [money(p) for p in PRICE.findall(price_text)]
            title = texts[0]
            name, _, pack = title.partition(" – ")
            blurb = next((t for t in texts[1:] if t != price_text and not t.endswith("→")), "")
            iid = short_id(f"{cid}:{n}:{title}")
            if iid in seen:
                continue
            seen.add(iid)
            image = None
            if img:
                image = f"catalogs/{cid}/img/{iid}.jpg"
                page.get_pixmap(matrix=pymupdf.Matrix(4, 4), clip=img).save(APP / image, jpg_quality=86)
            item = {
                "id": iid,
                "shop": cfg["shop"],
                "name": name.strip(),
                "brand": "",
                "pack": pack.strip(),
                "price": prices[0],
                "category": cfg["category"](n),
                "image": image or f"catalogs/{cid}/{n:02d}.jpg",
                "url": tracked(uri, cfg.get("affiliate")),
                "affiliate": bool(cfg.get("affiliate")),
                "paper": cid,
                "page": n,
                "bounds": [round(r.x0 / W, 4), round(r.y0 / H, 4), round(r.x1 / W, 4), round(r.y1 / H, 4)],
            }
            if len(prices) > 1 and prices[1] > prices[0]:
                item["before"] = prices[1]
            if price_text.lower().startswith("fra "):
                item["fromPrice"] = True
            if blurb:
                item["blurb"] = blurb
            # A product shown on two pages is tappable on both but listed once.
            if (item["name"], item["pack"]) in listed:
                item["repeat"] = True
            listed.add((item["name"], item["pack"]))
            items.append(item)
    catalog = {
        "id": cid,
        "shop": cfg["shop"],
        "shopName": cfg["shopName"],
        "shipping": cfg["shipping"],
        "title": cfg["title"],
        "dates": cfg["dates"],
        "validUntil": cfg["validUntil"],
        "region": cfg["region"],
        "pages": len(doc),
        "size": size,
        "path": f"catalogs/{cid}/",
        "items": items,
    }
    target = APP / "catalogs.js"
    catalogs = {}
    if target.exists():
        raw = target.read_text(encoding="utf-8")
        catalogs = {c["id"]: c for c in json.loads(raw[raw.index("[") : raw.rindex("]") + 1])}
    catalogs[cid] = catalog
    target.write_text(
        "/* Generated by scripts/import-catalog.py: shops' own catalogs shown as flyers. */\n"
        "window.MATJAKTA_CATALOGS = " + json.dumps(list(catalogs.values()), ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )
    print(f"{cid}: {len(doc)} pages, {len(items)} products, {sum('before' in i for i in items)} with before-price")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], sys.argv[2])
