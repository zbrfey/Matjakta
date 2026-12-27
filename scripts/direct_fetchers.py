"""Direct flyer fetchers for Norwegian grocery chains (minimal/zero Tjek dependency).

Supported direct platforms:
  - kiwi_api       : https://kiwi.no/api/kundeavis?postCode=0150 -> direct PDF
  - spar_web       : https://spar.no/kundeavis/ -> direct PDF (avoids seasonal Issuu booklets)
  - coop_viewer    : https://kundeavis.coop.no/aviser/?id=<store_id> -> direct PDF + dates (Extra, Matkroken/Marked)
  - ipaper         : https://kundeavis.meny.no/ & https://kundeavis-obs.coop.no/ost/ -> direct Zoom.jpg pages
  - flipsnack      : https://joker.no/api/kundeavis?postCode=0150 -> Flipsnack signed original JPEGs
  - tjek_pages_only: Isolated fallback ONLY for chains whose own official website uses Tjek
                     as their primary viewer (REMA 1000, Bunnpris). Fetches page images only;
                     hotspots are always extracted by our own standalone pipeline.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
import base64
import hashlib
import json
import re
import urllib.parse

import pymupdf
import requests
from PIL import Image

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}

MONTHS_NB = ["jan.", "feb.", "mar.", "apr.", "mai", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "des."]

# Public key embedded on rema.no/kampanjer/ (used only for REMA 1000 / Bunnpris page-only fallback)
TJEK_API_BASE = "https://api.etilbudsavis.dk/v2"
TJEK_PUBLIC_KEY = "00jcirhrd4ic6d13phb3ggz99suzddlu"
OSLO_LAT = 59.9139
OSLO_LNG = 10.7522
OSLO_RADIUS = 25000

NON_WEEKLY_WORDS = (
    "oppskrift", "lekekatalog", "julekatalog", "middagsdisken", "desembergleder",
    "fruktsjefen", "magasin", "vin&co", "spisetid", "bygg", "katalog",
)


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


def format_date_nb(d: date | datetime) -> tuple[str, str]:
    return (f"{d.day}. {MONTHS_NB[d.month - 1]}", d.strftime("%Y-%m-%d"))


def format_date_range_nb(d_from: date | datetime | None, d_till: date | datetime | None) -> tuple[str, str]:
    if d_from and d_till:
        till_short, till_iso = format_date_nb(d_till)
        if d_from.month == d_till.month:
            return (f"{d_from.day}.–{d_till.day}. {MONTHS_NB[d_till.month - 1]}", till_iso)
        from_short, _ = format_date_nb(d_from)
        return (f"{from_short}–{till_short}", till_iso)
    if d_till:
        return format_date_nb(d_till)
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return format_date_range_nb(monday, sunday)


def current_week_bounds(week_num: int | None = None) -> tuple[date, date, int]:
    """Return (monday, sunday, iso_week) for the active flyer week."""
    today = date.today()
    # On Sunday evening, flyers for next week often drop
    ref = today + timedelta(days=1) if today.weekday() == 6 else today
    iso_year, iso_week, _ = ref.isocalendar()
    if week_num is not None:
        iso_week = week_num
        # Handle year boundary (e.g. week 1 in late December or week 52/53 in early January)
        if today.month == 12 and week_num == 1:
            iso_year = today.year + 1
        elif today.month == 1 and week_num >= 52:
            iso_year = today.year - 1
    monday = date.fromisocalendar(iso_year, iso_week, 1)
    sunday = monday + timedelta(days=6)
    return monday, sunday, iso_week


def _save_cover(target: Path):
    first_page = target / "01.jpg"
    if not first_page.exists():
        return
    with Image.open(first_page) as first_im:
        cover = first_im.copy()
        cover.thumbnail((380, 540), Image.Resampling.LANCZOS)
        cover.save(target / "cover.jpg", quality=83)


def _existing_page_dims(target: Path) -> list[list[int]]:
    pages = sorted(target.glob("[0-9][0-9].jpg"))
    dims: list[list[int]] = []
    for p in pages:
        with Image.open(p) as im:
            dims.append(list(im.size))
    return dims


def _build_pdf_from_pages(target: Path, pdf_path: Path, page_count: int):
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    imgs = [Image.open(target / f"{n:02d}.jpg").convert("RGB") for n in range(1, page_count + 1)]
    try:
        imgs[0].save(pdf_path, save_all=True, append_images=imgs[1:], resolution=150)
    finally:
        for im in imgs:
            im.close()


def _render_pdf_to_pages(pdf_path: Path, target: Path, max_dim: int = 1500) -> list[list[int]]:
    for old in target.glob("*.jpg"):
        old.unlink()
    doc = pymupdf.open(pdf_path)
    dims: list[list[int]] = []
    try:
        for idx, page in enumerate(doc, start=1):
            rect = page.rect
            scale = float(max_dim) / max(rect.width, rect.height)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            im.save(target / f"{idx:02d}.jpg", quality=85)
            dims.append([pix.width, pix.height])
    finally:
        doc.close()
    _save_cover(target)
    return dims


def _download_images_to_pages(
    image_urls: list[str],
    target: Path,
    *,
    headers: dict | None = None,
    max_dim: int = 1500,
) -> list[list[int]]:
    for old in target.glob("*.jpg"):
        old.unlink()

    req_headers = headers or HEADERS

    def fetch_one(item: tuple[int, str]) -> list[int]:
        idx, url = item
        out_path = target / f"{idx + 1:02d}.jpg"
        resp = requests.get(url, headers=req_headers, timeout=35)
        resp.raise_for_status()
        im = Image.open(BytesIO(resp.content)).convert("RGB")
        if max(im.size) > max_dim:
            im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        im.save(out_path, quality=85)
        return list(im.size)

    with ThreadPoolExecutor(max_workers=6) as pool:
        dims = list(pool.map(fetch_one, enumerate(image_urls)))
    _save_cover(target)
    return dims


# ---------------------------------------------------------------------------
# Platform-specific resolvers
# ---------------------------------------------------------------------------

def _resolve_kiwi_pdf(spec: dict) -> dict:
    post_code = spec.get("post_code", "0150")
    resp = requests.get(
        f"https://kiwi.no/api/kundeavis?postCode={post_code}",
        headers=HEADERS,
        timeout=20,
    )
    resp.raise_for_status()
    rel = resp.json()["url"]
    url = rel if rel.startswith("http") else f"https://kiwi.no{rel}"
    file_hash = url.rstrip("/").split("/")[-1]
    d_from, d_till, iso_week = current_week_bounds()
    return {
        "kind": "pdf",
        "flyer_id": f"kiwi-{file_hash[:16]}",
        "pdf_url": url,
        "publication": url,
        "d_from": d_from,
        "d_till": d_till,
        "iso_week": iso_week,
    }


def _resolve_spar_pdf(spec: dict) -> dict:
    # Use SPAR's official /api/kundeavis endpoint (requires a real multi-page PDF;
    # seasonal Issuu links like Christmas recipe booklets are rejected so the previous
    # valid weekly flyer is preserved until the next weekly PDF drops).
    post_code = spec.get("post_code", "0150")
    api_resp = requests.get(
        f"https://spar.no/api/kundeavis?postCode={post_code}",
        headers=HEADERS,
        timeout=20,
    )
    api_resp.raise_for_status()
    rel = (api_resp.json().get("url") or "").strip()
    if not rel:
        raise ValueError("SPAR: /api/kundeavis returned empty url")
    pdf_url = rel if rel.startswith("http") else f"https://spar.no{rel}"
    head = requests.head(pdf_url, headers=HEADERS, timeout=15, allow_redirects=True)
    if head.status_code != 200 or "pdf" not in (head.headers.get("content-type") or "").lower():
        raise ValueError(f"SPAR: /api/kundeavis returned non-PDF ({pdf_url})")

    file_hash = pdf_url.rstrip("/").split("/")[-1]
    d_from, d_till, iso_week = current_week_bounds()
    return {
        "kind": "pdf",
        "flyer_id": f"spar-{file_hash[:16]}",
        "pdf_url": pdf_url,
        "publication": pdf_url,
        "d_from": d_from,
        "d_till": d_till,
        "iso_week": iso_week,
    }


def _resolve_coop_viewer_pdf(spec: dict) -> dict:
    store_id = spec["coop_store_id"]
    viewer_url = f"https://kundeavis.coop.no/aviser/?id={store_id}"
    resp = requests.get(viewer_url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    html = resp.text

    pdf_m = re.search(r'"pdf"\s*:\s*"([^"]+)"', html)
    if not pdf_m:
        raise ValueError(f"{spec['id']}: could not find pdf path in {viewer_url}")
    pdf_rel = pdf_m.group(1).lstrip("/")
    pdf_url = f"https://kundeavis.coop.no/aviser/{pdf_rel}"

    issue_m = re.search(r'"issue"\s*:\s*"(\d+)"', html)
    week_num = int(issue_m.group(1)) if issue_m else None

    d_from, d_till, iso_week = current_week_bounds(week_num)
    time_m = re.search(r'"time"\s*:\s*"(\d{2}\.\d{2}\.\d{4})\s*-\s*(\d{2}\.\d{2}\.\d{4})', html)
    if time_m:
        try:
            d_from = datetime.strptime(time_m.group(1), "%d.%m.%Y").date()
            d_till = datetime.strptime(time_m.group(2), "%d.%m.%Y").date()
            iso_week = d_till.isocalendar().week
        except ValueError:
            pass

    flyer_id = f"{spec['id']}-{re.sub(r'[^a-zA-Z0-9_-]', '-', pdf_rel)}"
    return {
        "kind": "pdf",
        "flyer_id": flyer_id,
        "pdf_url": pdf_url,
        "publication": pdf_url,
        "d_from": d_from,
        "d_till": d_till,
        "iso_week": iso_week,
    }


def _resolve_ipaper(spec: dict) -> dict:
    viewer_url = spec["ipaper_url"]
    resp = requests.get(viewer_url, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    html = resp.text

    guid_m = re.search(r"https://cdn\.ipaper\.io/iPaper/Papers/([0-9a-f-]+)/", html)
    if not guid_m:
        raise ValueError(f"{spec['id']}: could not find iPaper GUID at {viewer_url}")
    guid = guid_m.group(1)

    tokens = re.findall(
        r"token=(HS256-[A-Za-z0-9_-]+(?:\\u0026|&)token_ignore_params=true(?:\\u0026|&)token_path=[^\"'\s]+)",
        html,
    )
    pages_tok = None
    for tok in tokens:
        t_clean = tok.replace("\\u0026", "&")
        if "Pages" in t_clean or "Enrichments" not in t_clean:
            pages_tok = t_clean
            break
    if not pages_tok:
        raise ValueError(f"{spec['id']}: could not find iPaper Pages token at {viewer_url}")

    pc_m = re.search(r'"PageCount"\s*:\s*(\d+)|"pageCount"\s*:\s*(\d+)|Page1-(\d+)\.json', html)
    page_count = next((int(g) for g in pc_m.groups() if g), 0) if pc_m else 0
    if page_count <= 0:
        raise ValueError(f"{spec['id']}: could not determine iPaper page count at {viewer_url}")

    image_urls = [
        f"https://cdn.ipaper.io/iPaper/Papers/{guid}/Pages/{n}/Zoom.jpg?token={pages_tok}"
        for n in range(1, page_count + 1)
    ]

    # Try extracting week number from URL/meta if present
    wk_m = re.search(r"uke[-_\s]?(\d{1,2})|(?:ost|vest|midt|nord)-(\d{2})-", html, re.I)
    week_num = next((int(g) for g in wk_m.groups() if g), None) if wk_m else None
    d_from, d_till, iso_week = current_week_bounds(week_num)

    return {
        "kind": "images",
        "flyer_id": f"{spec['id']}-{guid[:16]}",
        "image_urls": image_urls,
        "publication": viewer_url,
        "d_from": d_from,
        "d_till": d_till,
        "iso_week": iso_week,
    }


def _resolve_joker_flipsnack(spec: dict) -> dict:
    post_code = spec.get("post_code", "0150")
    api_resp = requests.get(
        f"https://joker.no/api/kundeavis?postCode={post_code}",
        headers=HEADERS,
        timeout=20,
    )
    api_resp.raise_for_status()
    pub_url = api_resp.json()["url"]

    pub_html = requests.get(pub_url, headers=HEADERS, timeout=20).text
    hm = re.search(r'hash=([^&"\']+)', pub_html)
    if not hm:
        raise ValueError(f"Joker: could not find Flipsnack hash at {pub_url}")
    hash_val = urllib.parse.unquote(hm.group(1))
    acct, coll = base64.b64decode(hash_val).decode("utf-8").split("+")

    domain = urllib.parse.urlparse(pub_url).netloc or "publ.joker.no"
    auth = requests.get(
        "https://content-private.flipsnack.com/authorization",
        params={"hash": hash_val, "domain": domain, "getFeatures": "1"},
        headers={
            **HEADERS,
            "Origin": "https://d3ms8mre5rhtvu.cloudfront.net",
            "Referer": "https://d3ms8mre5rhtvu.cloudfront.net/",
        },
        timeout=20,
    )
    auth.raise_for_status()
    sig = auth.json()["signature"][coll]

    data_url = f"https://d3u72tnj701eui.cloudfront.net/{acct}/collections/{coll}/data.json?{sig}"
    dj = requests.get(data_url, headers=HEADERS, timeout=20).json()
    page_order = dj["pages"]["order"]
    image_urls = [
        f"https://d3u72tnj701eui.cloudfront.net/{acct}/collections/{coll}/covers/{pid}/original?{sig}"
        for pid in page_order
    ]

    title = (dj.get("properties") or {}).get("title") or pub_url
    wk_m = re.search(r"uke[-_\s]?(\d{1,2})", title, re.I)
    week_num = int(wk_m.group(1)) if wk_m else None
    d_from, d_till, iso_week = current_week_bounds(week_num)

    return {
        "kind": "images",
        "flyer_id": f"joker-{coll}",
        "image_urls": image_urls,
        "publication": pub_url,
        "d_from": d_from,
        "d_till": d_till,
        "iso_week": iso_week,
    }


def _resolve_tjek_pages_only(spec: dict) -> dict:
    """Isolated fallback for chains whose own official website uses Tjek (REMA 1000, Bunnpris).

    Fetches ONLY catalog metadata and page image URLs (no /hotspots).
    """
    dealer_id = spec["dealer_id"]
    now = datetime.now(timezone.utc)
    resp = requests.get(
        f"{TJEK_API_BASE}/catalogs",
        params={
            "api_key": TJEK_PUBLIC_KEY,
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
        resp = requests.get(
            f"{TJEK_API_BASE}/catalogs",
            params={"api_key": TJEK_PUBLIC_KEY, "dealer_ids": dealer_id, "limit": 25},
            timeout=25,
        )
        resp.raise_for_status()
        cats = resp.json()
    if not isinstance(cats, list) or not cats:
        raise ValueError(f"No catalogs found for dealer_id={dealer_id}")

    def score(cat: dict) -> tuple:
        d_from = parse_iso_dt(cat.get("run_from"))
        d_till = parse_iso_dt(cat.get("run_till"))
        label = (cat.get("label") or "").lower()
        pages = int(cat.get("page_count") or 0)
        not_expired = 1 if (d_till is None or d_till >= now - timedelta(hours=6)) else 0
        active_or_soon = 1 if (d_from is None or d_from <= now + timedelta(hours=36)) else 0
        duration_days = (d_till - d_from).days if (d_from and d_till) else 999
        is_weekly_len = 1 if 1 <= duration_days <= 16 else 0
        looks_weekly_label = 1 if ("uke" in label or "kundeavis" in label or label == "") else 0
        is_non_weekly = 1 if any(w in label for w in NON_WEEKLY_WORDS) else 0
        from_ts = d_from.timestamp() if d_from else 0.0
        return (not_expired, active_or_soon, is_weekly_len, 1 - is_non_weekly, looks_weekly_label, 1 if pages >= 4 else 0, from_ts, pages)

    best = max(cats, key=score)
    cid = best["id"]
    detail = requests.get(f"{TJEK_API_BASE}/catalogs/{cid}", params={"api_key": TJEK_PUBLIC_KEY}, timeout=25).json()
    pages_meta = requests.get(f"{TJEK_API_BASE}/catalogs/{cid}/pages", params={"api_key": TJEK_PUBLIC_KEY}, timeout=25).json()
    image_urls = [p.get("zoom") or p.get("view") for p in pages_meta if (p.get("zoom") or p.get("view"))]

    d_from_dt = parse_iso_dt(detail.get("run_from"))
    d_till_dt = parse_iso_dt(detail.get("run_till"))
    d_from = d_from_dt.date() if d_from_dt else None
    d_till = d_till_dt.date() if d_till_dt else None
    iso_week = (d_till or date.today()).isocalendar().week

    return {
        "kind": "images",
        "flyer_id": f"{spec['id']}-{cid}",
        "image_urls": image_urls,
        "publication": spec.get("source") or f"{TJEK_API_BASE}/catalogs/{cid}",
        "d_from": d_from,
        "d_till": d_till,
        "iso_week": iso_week,
    }


RESOLVERS = {
    "kiwi_api": _resolve_kiwi_pdf,
    "spar_web": _resolve_spar_pdf,
    "coop_viewer": _resolve_coop_viewer_pdf,
    "ipaper": _resolve_ipaper,
    "flipsnack": _resolve_joker_flipsnack,
    "tjek_pages_only": _resolve_tjek_pages_only,
}


def fetch_chain_pages(
    spec: dict,
    app_dir: Path,
    *,
    force: bool = False,
    build_pdf: bool = False,
) -> dict:
    """Download/render a chain's current weekly flyer directly and return flyer metadata.

    Returns a dict with:
      - source_entry: dict ready for data.js / extra-chains.js
      - flyer_id: stable ID for hotspot caching
      - target_dir: Path to app/assets/<chain_id>
      - pdf_path: Path | None (native PDF if downloaded directly)
      - page_dims: list[[w, h]]
      - till_short: str (e.g. '27. des.')
      - changed: bool
    """
    chain_id = spec["id"]
    fetcher_kind = spec["fetcher"]
    if fetcher_kind not in RESOLVERS:
        raise ValueError(f"Unknown fetcher '{fetcher_kind}' for chain '{chain_id}'")

    resolved = RESOLVERS[fetcher_kind](spec)
    flyer_id = resolved["flyer_id"]

    assets_dir = app_dir / "assets"
    target = assets_dir / chain_id
    target.mkdir(parents=True, exist_ok=True)
    pdfs_dir = app_dir / "pdfs"
    pdfs_dir.mkdir(parents=True, exist_ok=True)

    stamp_file = target / "catalog-id.txt"
    prev_id = stamp_file.read_text(encoding="utf-8").strip() if stamp_file.exists() else ""
    existing_pages = sorted(target.glob("[0-9][0-9].jpg"))
    changed = force or (prev_id != flyer_id) or not existing_pages

    native_pdf_path: Path | None = None
    pdf_path = pdfs_dir / f"{chain_id}.pdf"

    if resolved["kind"] == "pdf":
        native_pdf_path = pdf_path
        if changed or not pdf_path.exists() or pdf_path.read_bytes()[:4] != b"%PDF":
            pdf_resp = requests.get(resolved["pdf_url"], headers=HEADERS, timeout=60)
            pdf_resp.raise_for_status()
            if not pdf_resp.content.startswith(b"%PDF"):
                raise ValueError(f"{chain_id}: response from {resolved['pdf_url']} is not a PDF")
            with pymupdf.open(stream=pdf_resp.content, filetype="pdf") as check_doc:
                if len(check_doc) < 4:
                    raise ValueError(
                        f"{chain_id}: PDF from {resolved['pdf_url']} only has {len(check_doc)} page(s); skipping"
                    )
            pdf_path.write_bytes(pdf_resp.content)
            page_dims = _render_pdf_to_pages(pdf_path, target)
            changed = True
        else:
            page_dims = _existing_page_dims(target)
    else:
        if changed:
            page_dims = _download_images_to_pages(resolved["image_urls"], target)
        else:
            page_dims = _existing_page_dims(target)
        if build_pdf and (changed or not pdf_path.exists()):
            _build_pdf_from_pages(target, pdf_path, len(page_dims))

    stamp_file.write_text(flyer_id, encoding="utf-8")

    dates_str, till_iso = format_date_range_nb(resolved.get("d_from"), resolved.get("d_till"))
    till_short, _ = format_date_nb(resolved["d_till"]) if resolved.get("d_till") else (dates_str, till_iso)
    iso_week = resolved.get("iso_week") or date.today().isocalendar().week
    region_label = (spec.get("region") or f"Kundeavis · Uke {iso_week}").replace("{week}", str(iso_week))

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
        "catalogId": flyer_id,
        "publication": resolved["publication"],
    }
    if spec.get("source"):
        source_entry["source"] = spec["source"]

    if build_pdf or resolved["kind"] == "pdf":
        source_entry["pdf"] = f"pdfs/{chain_id}.pdf"
        if resolved["kind"] == "pdf":
            source_entry["format"] = f"Original PDF ({len(page_dims)} sider) hentet direkte fra {spec['label']}."
        else:
            source_entry["format"] = f"PDF satt sammen av {len(page_dims)} avissider fra ukens kundeavis."
    else:
        source_entry["pagePath"] = f"assets/{chain_id}/"
        source_entry["noPdf"] = True

    return {
        "source_entry": source_entry,
        "flyer_id": flyer_id,
        "target_dir": target,
        "pdf_path": native_pdf_path if (native_pdf_path and native_pdf_path.exists()) else None,
        "page_dims": page_dims,
        "till_short": till_short,
        "changed": changed,
    }
