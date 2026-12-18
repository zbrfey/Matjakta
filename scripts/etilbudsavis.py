"""Shared eTilbudsavis v2 API helpers for discovering and fetching weekly Norwegian grocery flyers."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
import json
import re
import requests
from PIL import Image

from detect_discount_hotspots import detect_discount_offers_for_chain

API_KEY = "00jcirhrd4ic6d13phb3ggz99suzddlu"
API_BASE = "https://api.etilbudsavis.dk/v2"

# Oslo center coordinates for national / Østlandet catalog discovery
OSLO_LAT = 59.9139
OSLO_LNG = 10.7522
OSLO_RADIUS = 25000

NON_WEEKLY_WORDS = (
    "oppskrift",
    "lekekatalog",
    "julekatalog",
    "middagsdisken",
    "desembergleder",
    "fruktsjefen",
    "magasin",
    "vin&co",
    "spisetid",
    "bygg",
    "katalog",
)

DINNER_WORDS = (
    "kylling", "laks", "torsk", "fisk", "biff", "svin", "lam", "ribbe", "pinnekjott",
    "pinnekjøtt", "medister", "julepølse", "pølse", "kjøtt", "karbonade", "kjøttdeig",
    "pizza", "grandiosa", "lasagne", "suppe", "gryte", "pasta", "ris", "grøt", "taco",
    "burger", "fiske", "sei", "ørret", "kalkun", "and", "bacon", "skinke", "sild",
    "middag", "frikadell", "boller i", "snitzel", "schnitzel", "wok", "nudel",
    "steik", "stek", "kotelett", "entrecote", "indrefilet", "ytrefilet", "filet",
    "reker", "krabbe", "lutefisk", "rakfisk", "sodd", "lapskaus", "bolognese",
)
PRODUCE_WORDS = (
    "eple", "pære", "banan", "klementin", "appelsin", "druer", "bær", "jordbær",
    "blåbær", "bringebær", "sitron", "lime", "avokado", "tomat", "agurk", "salat",
    "paprika", "løk", "hvitløk", "potet", "gulrot", "kål", "brokkoli", "blomkål",
    "sopp", "frukt", "grønt", "grønnsak", "mango", "ananas", "kiwi", "melon",
    "mandarin", "plomme", "nektarin", "fersken", "spinat", "purre", "selleri",
)
BASICS_WORDS = (
    "melk", "ost", "norvegia", "jarlsberg", "brunost", "smør", "margarin", "yoghurt",
    "rømme", "fløte", "egg", "brød", "rundstykke", "knekkebrød", "mel", "sukker",
    "havregryn", "frokostblanding", "pålegg", "leverpostei", "kaviar", "makrell",
    "salami", "syltetøy", "honning", "majones", "ketchup", "olje", "juice",
    "kaffe", "te", "loff", "baguette", "lefse", "lompe", "tortilla", "bremykt",
)

SMALL_WORDS = {"i", "på", "av", "og", "med", "uten", "til", "fra", "for", "eller"}
MONTHS_NB = ["jan.", "feb.", "mar.", "apr.", "mai", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "des."]


def parse_iso_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    s = value.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def format_date_nb(iso_str: str | None) -> tuple[str, str]:
    """Return (short_label like '20. des.', iso_date like '2026-12-20')."""
    dt = parse_iso_dt(iso_str)
    if dt is None:
        today = datetime.now(timezone.utc)
        week = today.isocalendar().week
        return (f"Uke {week}", today.strftime("%Y-%m-%d"))
    return (f"{dt.day}. {MONTHS_NB[dt.month - 1]}", dt.strftime("%Y-%m-%d"))


def format_date_range_nb(run_from: str | None, run_till: str | None) -> tuple[str, str]:
    """Return (dates_str like '14.–20. des.', ends_iso like '2026-12-20')."""
    d_from = parse_iso_dt(run_from)
    d_till = parse_iso_dt(run_till)
    till_short, till_iso = format_date_nb(run_till)
    if d_from and d_till:
        if d_from.month == d_till.month:
            return (f"{d_from.day}.–{d_till.day}. {MONTHS_NB[d_till.month - 1]}", till_iso)
        from_short, _ = format_date_nb(run_from)
        return (f"{from_short}–{till_short}", till_iso)
    return (till_short, till_iso)


def clean_heading(raw: str) -> str:
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text:
        return ""
    if text.isupper():
        words = text.split(" ")
        out = []
        for i, w in enumerate(words):
            low = w.lower()
            if i > 0 and low in SMALL_WORDS:
                out.append(low)
            else:
                out.append("-".join(p[:1].upper() + p[1:] if p else "" for p in low.split("-")))
        return " ".join(out)
    return text


def classify_category(name: str) -> str:
    low = name.lower()
    if any(w in low for w in PRODUCE_WORDS):
        return "produce"
    if any(w in low for w in DINNER_WORDS):
        return "dinner"
    if any(w in low for w in BASICS_WORDS):
        return "basics"
    return "other"


def format_num(val: float) -> str:
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def format_pack_and_unit(offer_data: dict, price: float | None) -> tuple[str, str, str]:
    qty = offer_data.get("quantity") or {}
    unit = (qty.get("unit") or {}).get("symbol") or ""
    si = (qty.get("unit") or {}).get("si") or {}
    size = qty.get("size") or {}
    pieces = qty.get("pieces") or {}

    s_from = size.get("from")
    s_to = size.get("to")
    p_from = pieces.get("from") or 1
    p_to = pieces.get("to") or p_from

    pack_parts = []
    if p_from and p_from > 1:
        pack_parts.append(f"{int(p_from)} x" if p_from == p_to else f"{int(p_from)}–{int(p_to)} x")

    if s_from:
        if s_to and s_to != s_from:
            s_str = f"{format_num(s_from)}–{format_num(s_to)}"
        else:
            s_str = format_num(s_from)
        if unit and unit != "pcs":
            pack_parts.append(f"{s_str} {unit}")
        elif unit == "pcs" and s_from > 1:
            pack_parts.append(f"{s_str} stk")

    pack = " ".join(pack_parts).strip()

    amount = "kr/pk"
    if unit == "g" and s_from == 100 and s_to == 100 and p_from == 1:
        amount = "kr/hg"
        pack = "Pr. hg"
    elif unit == "kg" and s_from == 1 and s_to == 1 and p_from == 1:
        amount = "kr/kg"
        pack = "Pr. kg"
    elif unit == "pcs" and (not s_from or s_from == 1) and p_from == 1:
        amount = "kr/stk"
        pack = pack or "1 stk"

    unit_price = ""
    if price and s_from and si.get("symbol") in {"kg", "l"} and si.get("factor"):
        total_si = s_from * p_from * float(si["factor"])
        if total_si > 0:
            up = price / total_si
            unit_price = f"{up:,.2f}".replace(",", " ").replace(".", ",") + f" kr/{si['symbol']}"

    return (pack or "Se avis", amount, unit_price)


def pick_weekly_catalog(dealer_id: str, now: datetime | None = None) -> dict:
    """Query eTilbudsavis for active/upcoming catalogs of dealer_id and pick the main weekly flyer."""
    now = now or datetime.now(timezone.utc)
    resp = requests.get(
        f"{API_BASE}/catalogs",
        params={
            "api_key": API_KEY,
            "dealer_ids": dealer_id,
            "r_lat": OSLO_LAT,
            "r_lng": OSLO_LNG,
            "r_radius": OSLO_RADIUS,
            "limit": 25,
        },
        timeout=25,
    )
    resp.raise_for_status()
    cats = resp.json()
    if not isinstance(cats, list) or not cats:
        # Fallback without geo filter
        resp = requests.get(
            f"{API_BASE}/catalogs",
            params={"api_key": API_KEY, "dealer_ids": dealer_id, "limit": 25},
            timeout=25,
        )
        resp.raise_for_status()
        cats = resp.json()
    if not isinstance(cats, list) or not cats:
        raise ValueError(f"No catalogs found on eTilbudsavis for dealer_id={dealer_id}")

    def score(cat: dict) -> tuple:
        d_from = parse_iso_dt(cat.get("run_from"))
        d_till = parse_iso_dt(cat.get("run_till"))
        label = (cat.get("label") or "").lower()
        pages = int(cat.get("page_count") or 0)

        # Must not be expired
        not_expired = 1 if (d_till is None or d_till >= now - timedelta(hours=6)) else 0
        # Active now or starting within 36 hours (Sunday evening publish for Monday)
        active_or_soon = 1 if (d_from is None or d_from <= now + timedelta(hours=36)) else 0

        duration_days = (d_till - d_from).days if (d_from and d_till) else 999
        is_weekly_len = 1 if 1 <= duration_days <= 16 else 0
        looks_weekly_label = 1 if ("uke" in label or "kundeavis" in label or label == "") else 0
        is_non_weekly = 1 if any(w in label for w in NON_WEEKLY_WORDS) else 0
        from_ts = d_from.timestamp() if d_from else 0.0

        return (
            not_expired,
            active_or_soon,
            is_weekly_len,
            1 - is_non_weekly,
            looks_weekly_label,
            1 if pages >= 4 else 0,
            from_ts,
            pages,
        )

    best = max(cats, key=score)
    return best


def fetch_chain_from_etilbudsavis(
    spec: dict,
    app_dir: Path,
    *,
    force: bool = False,
    build_pdf: bool = False,
    featured_limit: int = 24,
) -> tuple[dict, list[dict]]:
    """Fetch a chain's active weekly catalog, page images, hotspots, and offer crops.

    Returns (source_entry, offers_list).
    """
    chain_id = spec["id"]
    dealer_id = spec["dealer_id"]
    cat = pick_weekly_catalog(dealer_id)
    cid = cat["id"]

    detail = requests.get(f"{API_BASE}/catalogs/{cid}", params={"api_key": API_KEY}, timeout=25).json()
    pages_meta = requests.get(f"{API_BASE}/catalogs/{cid}/pages", params={"api_key": API_KEY}, timeout=25).json()
    hotspots = requests.get(f"{API_BASE}/catalogs/{cid}/hotspots", params={"api_key": API_KEY}, timeout=25).json()

    assets_dir = app_dir / "assets"
    target = assets_dir / chain_id
    target.mkdir(parents=True, exist_ok=True)
    offers_dir = assets_dir / "offers"
    offers_dir.mkdir(parents=True, exist_ok=True)

    stamp_file = target / "catalog-id.txt"
    prev_cid = stamp_file.read_text(encoding="utf-8").strip() if stamp_file.exists() else ""
    catalog_changed = force or (prev_cid != cid)

    if catalog_changed:
        # Remove stale page images from previous week's flyer
        for old in target.glob("*.jpg"):
            old.unlink()

    def download_page(item):
        idx, page = item
        out_path = target / f"{idx + 1:02d}.jpg"
        if out_path.exists() and not catalog_changed:
            with Image.open(out_path) as im:
                return list(im.size)
        url = page.get("zoom") or page.get("view")
        resp = requests.get(url, timeout=35)
        resp.raise_for_status()
        im = Image.open(BytesIO(resp.content)).convert("RGB")
        if max(im.size) > 1500:
            im.thumbnail((1500, 1500), Image.Resampling.LANCZOS)
        im.save(out_path, quality=85)
        return list(im.size)

    with ThreadPoolExecutor(max_workers=6) as pool:
        page_dims = list(pool.map(download_page, enumerate(pages_meta)))

    first_page = target / "01.jpg"
    with Image.open(first_page) as first_im:
        cover = first_im.copy()
        cover.thumbnail((380, 540), Image.Resampling.LANCZOS)
        cover.save(target / "cover.jpg", quality=83)

    stamp_file.write_text(cid, encoding="utf-8")

    pdf_rel = None
    if build_pdf:
        pdfs_dir = app_dir / "pdfs"
        pdfs_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = pdfs_dir / f"{chain_id}.pdf"
        if catalog_changed or not pdf_path.exists():
            imgs = [Image.open(target / f"{n:02d}.jpg").convert("RGB") for n in range(1, len(page_dims) + 1)]
            try:
                imgs[0].save(pdf_path, save_all=True, append_images=imgs[1:], resolution=150)
            finally:
                for im in imgs:
                    im.close()
        pdf_rel = f"pdfs/{chain_id}.pdf"

    dates_str, till_iso = format_date_range_nb(detail.get("run_from"), detail.get("run_till"))
    till_short, _ = format_date_nb(detail.get("run_till"))
    iso_week = (parse_iso_dt(detail.get("run_till")) or datetime.now(timezone.utc)).isocalendar().week

    region_label = spec.get("region") or f"Kundeavis · Uke {iso_week}"
    region_label = region_label.replace("{week}", str(iso_week))

    source_entry = {
        "id": chain_id,
        "name": spec["name"],
        "label": spec["label"],
        "region": region_label,
        "dates": dates_str,
        "ends": till_iso,
        "color": spec["color"],
        "pages": len(page_dims),
        "cover": f"assets/{chain_id}/cover.jpg",
        "pageDimensions": page_dims,
        "catalogId": cid,
    }
    if spec.get("source"):
        source_entry["source"] = spec["source"]
    source_entry["publication"] = f"{API_BASE}/catalogs/{cid}"
    if pdf_rel:
        source_entry["pdf"] = pdf_rel
        source_entry["format"] = f"PDF satt sammen av {len(page_dims)} avissider fra ukens kundeavis."
    else:
        source_entry["pagePath"] = f"assets/{chain_id}/"
        source_entry["noPdf"] = True

    # Extract clickable offers from hotspots
    dims = detail.get("dimensions") or {"width": 1.0, "height": 1.4}
    dim_w = float(dims.get("width") or 1.0)
    dim_h = float(dims.get("height") or 1.4)

    offers_out = []
    seen_ids = set()
    page_images_cache: dict[int, Image.Image] = {}

    for hs in hotspots:
        if hs.get("type") != "offer":
            continue
        offer_data = hs.get("offer") or {}
        heading = clean_heading(offer_data.get("heading") or hs.get("heading") or "")
        if not heading:
            continue
        locs = hs.get("locations") or {}
        if not locs:
            continue

        page_str, poly = next(iter(locs.items()))
        try:
            page_num = int(page_str)
        except ValueError:
            continue
        if not (1 <= page_num <= len(page_dims)) or not poly:
            continue

        xs = [pt[0] / dim_w for pt in poly]
        ys = [pt[1] / dim_h for pt in poly]
        l = round(max(0.0, min(xs)), 4)
        t = round(max(0.0, min(ys)), 4)
        r = round(min(1.0, max(xs)), 4)
        b = round(min(1.0, max(ys)), 4)
        if r - l < 0.04 or b - t < 0.04:
            continue
        if (r - l) > 0.96 and (b - t) > 0.96:
            # Keep full-page offers clickable with clean margins instead of dropping them
            l, t, r, b = 0.04, 0.05, 0.96, 0.95

        pricing = offer_data.get("pricing") or {}
        price = pricing.get("price")
        pre_price = pricing.get("pre_price")
        if not isinstance(price, (int, float)) or price <= 0:
            price = None

        raw_id = re.sub(r"[^a-zA-Z0-9_-]", "", hs.get("id") or "")
        oid = f"{chain_id}-{raw_id[:16]}"
        if oid in seen_ids:
            continue
        seen_ids.add(oid)

        pack, amount, unit_price = format_pack_and_unit(offer_data, price)

        img_rel = f"assets/offers/{oid}.jpg"
        img_path = app_dir / img_rel
        if not img_path.exists() or catalog_changed:
            if page_num not in page_images_cache:
                page_images_cache[page_num] = Image.open(target / f"{page_num:02d}.jpg")
            pim = page_images_cache[page_num]
            pw, ph = pim.size
            box = (round(l * pw), round(t * ph), round(r * pw), round(b * ph))
            crop = pim.crop(box)
            crop.thumbnail((420, 420), Image.Resampling.LANCZOS)
            crop.save(img_path, quality=84)

        if isinstance(pre_price, (int, float)) and pre_price > (price or 0):
            note = f"Førpris {pre_price:,.2f}".replace(",", " ").replace(".", ",") + " kr."
        else:
            note = "Pris fra ukens kundeavis."

        entry = {
            "id": oid,
            "chain": chain_id,
            "name": heading,
            "brand": "",
            "pack": pack,
            "price": round(float(price), 2) if price is not None else None,
            "unitPrice": unit_price,
            "category": classify_category(heading),
            "page": page_num,
            "ends": till_short,
            "note": note,
            "amount": amount if price is not None else "",
            "bounds": [l, t, r, b],
            "image": img_rel,
        }
        if price is None:
            entry["offerLabel"] = "Se tilbud"
        offers_out.append(entry)

    # Detect unpriced discount offers (-XX%, 3 for 2, full-page promos) omitted by eTilbudsavis /hotspots
    ocr_detected = detect_discount_offers_for_chain(
        chain_id,
        target,
        len(page_dims),
        offers_out,
        catalog_id=cid,
        force=force,
    )
    for det in ocr_detected:
        oid = f"{chain_id}-{det['id_suffix']}"
        if oid in seen_ids:
            continue
        seen_ids.add(oid)
        page_num = det["page"]
        l, t, r, b = det["bounds"]
        img_rel = f"assets/offers/{oid}.jpg"
        img_path = app_dir / img_rel
        if not img_path.exists() or catalog_changed or force:
            if page_num not in page_images_cache:
                page_images_cache[page_num] = Image.open(target / f"{page_num:02d}.jpg")
            pim = page_images_cache[page_num]
            pw, ph = pim.size
            box = (round(l * pw), round(t * ph), round(r * pw), round(b * ph))
            crop = pim.crop(box)
            crop.thumbnail((420, 420), Image.Resampling.LANCZOS)
            crop.save(img_path, quality=84)

        label = det["offerLabel"]
        heading = det["name"]
        offers_out.append({
            "id": oid,
            "chain": chain_id,
            "name": heading,
            "brand": "",
            "pack": "Se avis",
            "price": None,
            "unitPrice": "",
            "category": classify_category(heading),
            "page": page_num,
            "ends": till_short,
            "note": f"{label} i ukens kundeavis.",
            "amount": "",
            "offerLabel": label,
            "bounds": [l, t, r, b],
            "image": img_rel,
        })

    for im in page_images_cache.values():
        im.close()

    # Remove overlapping boxes where one box's center lands inside a later box
    # (keeps every tappable product's center cleanly clickable)
    offers_out = _dedupe_overlapping_centers(offers_out)

    # Feature up to featured_limit priced offers, prioritizing dinner/produce/basics first
    # so every chain is represented in the default "Middag" view and category filters.
    cat_priority = {"dinner": 0, "produce": 1, "basics": 2, "other": 3}
    priced_indices = [i for i, o in enumerate(offers_out) if o["price"] is not None]
    priced_indices.sort(key=lambda i: (cat_priority.get(offers_out[i]["category"], 3), offers_out[i]["page"], i))
    featured_set = set(priced_indices[:featured_limit])
    for i, o in enumerate(offers_out):
        if i not in featured_set:
            o["flyerOnly"] = True

    print(
        f"  {spec['name']:15}: cid={cid} ({dates_str}) · {len(page_dims)} pages, "
        f"{len(offers_out)} clickable offers ({len(featured_set)} featured)"
    )
    return source_entry, offers_out


def _dedupe_overlapping_centers(offers: list[dict]) -> list[dict]:
    """Ensure no offer's bounding-box center is occluded by a later offer on the same page."""
    kept: list[dict] = []
    by_page: dict[int, list[dict]] = {}
    for offer in offers:
        page = offer["page"]
        l, t, r, b = offer["bounds"]
        cx, cy = (l + r) / 2.0, (t + b) / 2.0
        existing = by_page.setdefault(page, [])
        occluded = False
        for other in existing:
            ol, ot, or_, ob = other["bounds"]
            ocx, ocy = (ol + or_) / 2.0, (ot + ob) / 2.0
            if (ol <= cx <= or_ and ot <= cy <= ob) or (l <= ocx <= r and t <= ocy <= b):
                occluded = True
                break
        if not occluded:
            existing.append(offer)
            kept.append(offer)
    return kept
