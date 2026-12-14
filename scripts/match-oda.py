"""Match Matjakta flyer offers against oda.com and write app/oda.js.

Uses Oda's public search API once at build time so the web app and Android APK
stay completely offline-capable with zero runtime external requests.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
import json
import re
import unicodedata
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "app" / "sources.json"
OUT_FILE = ROOT / "app" / "oda.js"
API_URL = "https://oda.com/api/v1/search/mixed/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Matjakta/1.0",
    "Accept": "application/json",
    "Accept-Language": "nb-NO,nb;q=0.9",
}

# Chain-exclusive private labels that Oda (Reitan/REMA-supplied) does not carry.
OTHER_CHAIN_EMV = {
    "first price", "eldorado", "folkets", "unik", "xtra", "coop",
    "anglamark", "jacobs utvalgte", "meny", "rema 1000", "kiwi", "spar",
}

STOPWORDS = {
    "med", "uten", "fra", "til", "for", "og", "eller", "av", "i", "pa",
    "pr", "ca", "stk", "pk", "pakke", "pose", "boks", "glass", "flaske",
    "fersk", "fryst", "frosne", "utvalgte", "div", "diverse", "flere",
    "varianter", "typer", "smaker", "original", "ekstra", "stor", "liten",
    "maks", "nedsatt", "pris", "tilbud", "salg", "nyhet",
}

PACK_RE = re.compile(
    r"(?:(\d+)\s*[x×]\s*)?(\d+(?:[.,]\d+)?)\s*(?:[–-]\s*(\d+(?:[.,]\d+)?)\s*)?(kg|hg|g|l|dl|cl|ml|pk|stk)\b",
    re.I,
)


def fold(text: str) -> str:
    text = (text or "").lower().replace("ø", "o").replace("æ", "ae").replace("å", "a")
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", fold(text))
    return {w for w in words if len(w) >= 2 and w not in STOPWORDS and not w.isdigit()}


def parse_measure(text: str):
    """Return (family, amount_in_base_unit) where base is g, ml, or count, or None."""
    if not text:
        return None
    best = None
    for m in PACK_RE.finditer(text.lower()):
        mult = int(m.group(1)) if m.group(1) else 1
        lo = float(m.group(2).replace(",", "."))
        hi = float(m.group(3).replace(",", ".")) if m.group(3) else lo
        val = mult * ((lo + hi) / 2.0)
        unit = m.group(4)
        if unit == "kg":
            cand = ("weight", val * 1000.0)
        elif unit == "hg":
            cand = ("weight", val * 100.0)
        elif unit == "g":
            cand = ("weight", val)
        elif unit == "l":
            cand = ("volume", val * 1000.0)
        elif unit == "dl":
            cand = ("volume", val * 100.0)
        elif unit == "cl":
            cand = ("volume", val * 10.0)
        elif unit == "ml":
            cand = ("volume", val)
        else:
            cand = ("count", val)
        # Prefer weight/volume over plain count if both appear
        if best is None or (best[0] == "count" and cand[0] != "count"):
            best = cand
    return best


def clean_brand(brand: str) -> str:
    if not brand:
        return ""
    # Strip trailing descriptive notes after comma, e.g. "Lerøy, med skinn" -> "Lerøy"
    part = brand.split(",")[0].split("·")[0].strip()
    if fold(part) in {"losvekt", "utvalgte", "diverse", "div", "flere", "norsk", "norske"}:
        return ""
    return part


def build_queries(offer: dict) -> list[str]:
    name = offer.get("name", "").strip()
    brand = clean_brand(offer.get("brand", ""))
    pack = offer.get("pack", "").strip()
    is_other_emv = fold(brand) in OTHER_CHAIN_EMV

    queries = []
    if brand and not is_other_emv and fold(brand) not in fold(name):
        queries.append(f"{brand} {name}")
    queries.append(name)
    # If pack has a concrete weight/volume and name is short, try adding it
    if len(name.split()) <= 2 and pack and not pack.lower().startswith("pr."):
        q_pack = f"{brand} {name} {pack}".strip() if (brand and not is_other_emv) else f"{name} {pack}".strip()
        if q_pack not in queries:
            queries.append(q_pack)
    return queries[:2]


def search_oda(query: str, size: int = 6) -> list[dict]:
    params = urllib.parse.urlencode({"q": query, "size": size, "type": "product"})
    req = urllib.request.Request(f"{API_URL}?{params}", headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []
    out = []
    for item in payload.get("items", []):
        if item.get("type") == "product" and isinstance(item.get("attributes"), dict):
            out.append(item["attributes"])
    return out


def format_unit_price(attrs: dict) -> str:
    up = attrs.get("gross_unit_price")
    unit = attrs.get("unit_price_quantity_abbreviation")
    if not up or not unit:
        return ""
    try:
        val = float(up)
    except ValueError:
        return ""
    return f"{val:,.2f}".replace(",", " ").replace(".", ",") + f" kr/{unit}"


def clean_oda_pack(attrs: dict) -> str:
    extra = (attrs.get("name_extra") or "").strip()
    if not extra:
        return ""
    # Strip promo prefixes like "Maks 3 til nedsatt pris, ..."
    parts = [p.strip() for p in extra.split(",") if p.strip()]
    kept = [p for p in parts if not re.match(r"^maks\s+\d+", p, re.I)]
    return ", ".join(kept) if kept else extra


def score_candidate(offer: dict, attrs: dict):
    """Score an Oda candidate against a flyer offer. Returns (score, match_type, price, amount) or None."""
    avail = attrs.get("availability") or {}
    if avail.get("is_available") is False:
        return None

    offer_price = offer.get("price")
    offer_amount = (offer.get("amount") or "").strip().lower()
    if not isinstance(offer_price, (int, float)) or offer_price <= 0:
        return None

    try:
        oda_gross = float(attrs.get("gross_price") or 0)
        oda_unit = float(attrs.get("gross_unit_price") or 0)
    except ValueError:
        return None
    if oda_gross <= 0:
        return None

    oda_unit_abbr = (attrs.get("unit_price_quantity_abbreviation") or "").lower()

    # Determine comparable price & unit
    if offer_amount == "kr/kg":
        if oda_unit_abbr != "kg" or oda_unit <= 0:
            return None
        comp_price = round(oda_unit, 2)
        comp_amount = "kr/kg"
        is_weight_priced = True
    elif offer_amount == "kr/hg":
        if oda_unit_abbr != "kg" or oda_unit <= 0:
            return None
        comp_price = round(oda_unit / 10.0, 2)
        comp_amount = "kr/hg"
        is_weight_priced = True
    else:
        comp_price = round(oda_gross, 2)
        comp_amount = "kr"
        is_weight_priced = False

    # Reject extreme price ratios (usually pack vs multi-pack or wrong product)
    price_ratio = comp_price / offer_price
    if price_ratio > 3.5 or price_ratio < 0.35:
        return None

    offer_name_toks = tokens(offer.get("name", ""))
    offer_brand_clean = clean_brand(offer.get("brand", ""))
    offer_brand_fold = fold(offer_brand_clean)
    offer_brand_toks = tokens(offer_brand_clean)
    is_other_emv = offer_brand_fold in OTHER_CHAIN_EMV

    oda_full = f"{attrs.get('brand') or ''} {attrs.get('full_name') or ''} {attrs.get('name_extra') or ''}"
    oda_toks = tokens(oda_full)
    oda_brand_fold = fold(attrs.get("brand") or "")

    if not offer_name_toks:
        return None

    # Token overlap (full-word prefix match for Norwegian inflections, e.g. klementin/klementiner)
    matched_name = 0.0
    for t in offer_name_toks:
        if t in oda_toks:
            matched_name += 1.0
        elif len(t) >= 5 and any(
            (ot.startswith(t) or t.startswith(ot)) and min(len(t), len(ot)) >= 5
            for ot in oda_toks
        ):
            matched_name += 0.75
    name_recall = matched_name / len(offer_name_toks)
    if name_recall < 0.5:
        return None

    # Brand comparison
    brand_match = False
    offer_name_fold = fold(offer.get("name", ""))
    if offer_brand_fold and not is_other_emv:
        if offer_brand_fold == oda_brand_fold or (
            len(offer_brand_fold) >= 3 and (offer_brand_fold in oda_brand_fold or oda_brand_fold in offer_brand_fold)
        ):
            brand_match = True
        elif offer_brand_toks and (offer_brand_toks & oda_toks):
            brand_match = True
    if not brand_match and not is_other_emv and len(oda_brand_fold) >= 4 and oda_brand_fold in offer_name_fold:
        brand_match = True

    # Pack size comparison (only for per-pack/per-item offers)
    pack_score = 0.0
    pack_close = True
    if not is_weight_priced:
        o_meas = parse_measure(f"{offer.get('pack', '')} {offer.get('name', '')}")
        c_meas = parse_measure(f"{attrs.get('name_extra', '')} {attrs.get('full_name', '')}")
        if o_meas and c_meas:
            if o_meas[0] != c_meas[0]:
                return None
            ratio = c_meas[1] / max(o_meas[1], 1e-6)
            if ratio > 1.55 or ratio < 0.65:
                return None
            if 0.85 <= ratio <= 1.18:
                pack_score = 2.0
                pack_close = True
            else:
                pack_score = 0.5
                pack_close = False
        elif o_meas or c_meas:
            pack_close = False

    # Compute total score
    score = name_recall * 5.0 + pack_score
    if brand_match:
        score += 3.0
    if is_weight_priced:
        score += 0.5

    # Prefer closer prices slightly when tie-breaking between variants
    score -= abs(1.0 - price_ratio) * 0.4

    if score < 4.0:
        return None

    if brand_match and name_recall >= 0.75 and pack_close:
        match_type = "exact"
    elif not offer_brand_fold and name_recall >= 0.85 and pack_close and is_weight_priced:
        match_type = "exact"
    else:
        match_type = "similar"

    return (score, match_type, comp_price, comp_amount)


def match_offer(offer: dict, query_cache: dict[str, list[dict]]):
    queries = build_queries(offer)
    candidates = {}
    for q in queries:
        for attrs in query_cache.get(q, []):
            pid = attrs.get("id")
            if pid and pid not in candidates:
                candidates[pid] = attrs

    best = None
    for attrs in candidates.values():
        res = score_candidate(offer, attrs)
        if res is None:
            continue
        if best is None or res[0] > best[0][0]:
            best = (res, attrs)

    if best is None:
        return None

    (score, match_type, comp_price, comp_amount), attrs = best
    slug = attrs.get("slug") or ""
    pid = attrs.get("id")
    url = f"https://oda.com/no/products/{pid}-{slug}/" if slug else f"https://oda.com/no/products/{pid}/"
    entry = {
        "name": attrs.get("full_name") or attrs.get("name") or "",
        "pack": clean_oda_pack(attrs),
        "price": comp_price,
        "amount": comp_amount,
        "url": url,
        "match": match_type,
    }
    up = format_unit_price(attrs)
    if up:
        entry["unitPrice"] = up
    if attrs.get("brand"):
        entry["brand"] = attrs["brand"]
    return entry


def main():
    data = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    all_offers = list(data["offers"])
    extra_file = ROOT / "app" / "extra-chains.js"
    if extra_file.exists():
        raw = extra_file.read_text(encoding="utf-8").removeprefix("window.MATJAKTA_EXTRA_CHAINS = ").rstrip(";\r\n ")
        extra_data = json.loads(raw)
        all_offers.extend(extra_data.get("offers", []))
    offers = [o for o in all_offers if isinstance(o.get("price"), (int, float)) and o["price"] > 0]

    # Collect unique queries
    unique_queries = []
    seen_q = set()
    for o in offers:
        for q in build_queries(o):
            if q and q not in seen_q:
                seen_q.add(q)
                unique_queries.append(q)

    print(f"Querying Oda for {len(offers)} priced offers ({len(unique_queries)} unique queries)...")
    query_cache: dict[str, list[dict]] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(search_oda, q): q for q in unique_queries}
        done = 0
        for fut in as_completed(futures):
            q = futures[fut]
            query_cache[q] = fut.result()
            done += 1
            if done % 100 == 0 or done == len(unique_queries):
                print(f"  {done}/{len(unique_queries)} queries done")

    matches = {}
    exact_count = 0
    similar_count = 0
    for o in offers:
        m = match_offer(o, query_cache)
        if m:
            matches[o["id"]] = m
            if m["match"] == "exact":
                exact_count += 1
            else:
                similar_count += 1

    payload = {
        "retrieved": date.today().isoformat(),
        "matches": matches,
    }
    OUT_FILE.write_text(
        "window.MATJAKTA_ODA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT_FILE.relative_to(ROOT)}: {len(matches)}/{len(offers)} matched ({exact_count} exact, {similar_count} similar).")

    # Print sample of featured matches for quick sanity inspection
    featured_ids = [o["id"] for o in offers if not o.get("flyerOnly")][:15]
    by_id = {o["id"]: o for o in offers}
    print("\nSample featured matches:")
    for oid in featured_ids:
        o = by_id[oid]
        m = matches.get(oid)
        if m:
            print(f"  [OK {m['match']:7}] {o['name']} ({o.get('brand','')}, {o.get('pack','')}) {o['price']} {o.get('amount','')}  ==>  {m['name']} ({m.get('pack','')}) {m['price']} {m['amount']}")
        else:
            print(f"  [  miss   ] {o['name']} ({o.get('brand','')}, {o.get('pack','')}) {o['price']} {o.get('amount','')}")


if __name__ == "__main__":
    main()
