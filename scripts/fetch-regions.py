"""Fetch and render the 6 regional grocery flyer editions outside Oslo/Østlandet.

Dynamically resolves current ISO week URLs for Coop Extra (Vest/Midt/Nord),
live KIWI/SPAR Nord-Norge API endpoints, and Helgø MENY.

Writes:
  - app/pdfs/<edition>.pdf
  - app/assets/<edition>/01.jpg ... NN.jpg + cover.jpg
  - app/regions.js (window.MATJAKTA_REGIONS)

Also compares each regional page visually against its base Oslo edition so
identical pages automatically inherit tappable product overlays.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import json
import subprocess
import sys
import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
PDFS = APP / "pdfs"
ASSETS = APP / "assets"
OUT_FILE = APP / "regions.js"

FORCE = "--force" in sys.argv


def candidate_iso_weeks() -> list[int]:
    """Return candidate ISO week numbers to try, preferring next week on Sunday evening."""
    today = date.today()
    cur_week = today.isocalendar().week
    next_week = (today + timedelta(days=7)).isocalendar().week
    prev_week = (today - timedelta(days=7)).isocalendar().week
    # On Sunday (weekday == 6), chains often publish next week's flyer first.
    if today.weekday() == 6:
        return [next_week, cur_week, prev_week]
    return [cur_week, prev_week, next_week]


EDITIONS = [
    {
        "id": "extra-vest",
        "chain": "extra",
        "name": "Extra",
        "region": "Regional utgave: Vest",
        "coop_region": "vest",
    },
    {
        "id": "extra-midt",
        "chain": "extra",
        "name": "Extra",
        "region": "Regional utgave: Midt",
        "coop_region": "midt",
    },
    {
        "id": "extra-nord",
        "chain": "extra",
        "name": "Extra",
        "region": "Regional utgave: Nord",
        "coop_region": "nord",
    },
    {
        "id": "kiwi-nord",
        "chain": "kiwi",
        "name": "KIWI",
        "region": "Nord-Norge · hentet med 9008",
        "api": ("https://kiwi.no/api/kundeavis?postCode=9008", "https://kiwi.no"),
    },
    {
        "id": "spar-nord",
        "chain": "spar",
        "name": "SPAR / EUROSPAR",
        "region": "Nord-Norge · hentet med 9008",
        "api": ("https://spar.no/api/kundeavis?postCode=9008", "https://spar.no"),
    },
    {
        "id": "meny-helgo",
        "chain": "meny",
        "name": "Helgø MENY",
        "region": "Helgø MENY · Vest / Rogaland",
        "url": "https://kundeavishelgo.meny.no/GetPDF.ashx",
    },
]

REGIONS = [
    {
        "id": "ost",
        "label": "Østlandet",
        "shortLabel": "Østlandet",
        "sample": "Oslo, Drammen, Jessheim, Fredrikstad, Hamar",
        "oda": True,
        "editions": {},
    },
    {
        "id": "sor",
        "label": "Sørlandet",
        "shortLabel": "Sørlandet",
        "sample": "Kristiansand, Arendal, Grimstad",
        "oda": False,
        "editions": {},
    },
    {
        "id": "vest",
        "label": "Vestlandet / Rogaland",
        "shortLabel": "Vestlandet",
        "sample": "Bergen, Stavanger, Haugesund, Ålesund",
        "oda": False,
        "editions": {"extra": "extra-vest", "meny": "meny-helgo"},
    },
    {
        "id": "midt",
        "label": "Midt-Norge",
        "shortLabel": "Midt-Norge",
        "sample": "Trondheim, Molde, Kristiansund, Steinkjer",
        "oda": False,
        "editions": {"extra": "extra-midt"},
    },
    {
        "id": "nord",
        "label": "Nord-Norge",
        "shortLabel": "Nord-Norge",
        "sample": "Tromsø, Bodø, Alta, Harstad",
        "oda": False,
        "editions": {"extra": "extra-nord", "kiwi": "kiwi-nord", "spar": "spar-nord"},
    },
]


def resolve_url_and_dates(spec: dict) -> tuple[str, str]:
    cur_week = date.today().isocalendar().week
    if "coop_region" in spec:
        region = spec["coop_region"]
        for week in candidate_iso_weeks():
            url = f"https://kundeavis.coop.no/aviser/extra/{region}/{region}-{week:02d}.pdf"
            try:
                head = requests.head(url, timeout=15, allow_redirects=True)
                if head.status_code == 200 and "pdf" in (head.headers.get("content-type") or "").lower():
                    return url, f"Uke {week}"
            except requests.RequestException:
                continue
        raise ValueError(f"{spec['id']}: could not find Coop Extra PDF for weeks {candidate_iso_weeks()}")
    if "url" in spec:
        return spec["url"], f"Uke {cur_week}"
    api_url, prefix = spec["api"]
    resp = requests.get(api_url, timeout=20)
    resp.raise_for_status()
    rel = resp.json()["url"]
    return (rel if rel.startswith("http") else prefix + rel), f"Uke {cur_week}"


def download_pdf(spec: dict) -> tuple[Path, str]:
    pdf_path = PDFS / f"{spec['id']}.pdf"
    url_file = PDFS / f"{spec['id']}.url.txt"
    url, dates_label = resolve_url_and_dates(spec)

    prev_url = url_file.read_text(encoding="utf-8").strip() if url_file.exists() else ""
    # For static URLs (like Helgø MENY GetPDF.ashx), always re-fetch when FORCE or weekly refresh;
    # for content-addressed URLs (KIWI/SPAR hash or Coop week-NN), skip only if URL unchanged and not FORCE.
    is_static_endpoint = "url" in spec
    if not FORCE and not is_static_endpoint and prev_url == url and pdf_path.exists() and pdf_path.read_bytes()[:4] == b"%PDF":
        print(f"  {spec['id']}: unchanged ({dates_label}, {pdf_path.stat().st_size:,} bytes)")
        return pdf_path, dates_label

    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    if not resp.content.startswith(b"%PDF"):
        raise ValueError(f"{spec['id']}: response from {url} is not a PDF")
    pdf_path.write_bytes(resp.content)
    url_file.write_text(url, encoding="utf-8")
    print(f"  {spec['id']}: downloaded {len(resp.content):,} bytes ({dates_label})")
    return pdf_path, dates_label


def render_pdf(edition_id: str, pdf_path: Path) -> list[list[int]]:
    target = ASSETS / edition_id
    target.mkdir(parents=True, exist_ok=True)
    stamp = f"{pdf_path.stat().st_size} {pdf_path.stat().st_mtime_ns}"
    stamp_file = target / "source-stamp.txt"

    if not FORCE and stamp_file.exists() and stamp_file.read_text() == stamp:
        pages = sorted(target.glob("[0-9][0-9].jpg"))
        if pages:
            dims = []
            for p in pages:
                with Image.open(p) as im:
                    dims.append(list(im.size))
            print(f"  {edition_id}: already rendered ({len(dims)} pages)")
            return dims

    for old in target.glob("*.jpg"):
        old.unlink()

    try:
        import fitz  # PyMuPDF
    except ImportError:
        fitz = None

    if fitz is not None:
        doc = fitz.open(pdf_path)
        dims = []
        for idx, page in enumerate(doc, start=1):
            rect = page.rect
            scale = 1500.0 / max(rect.width, rect.height)
            pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            im.save(target / f"{idx:02d}.jpg", quality=83)
            dims.append([pix.width, pix.height])
            if idx == 1:
                cover = im.copy()
                cover.thumbnail((380, 540))
                cover.save(target / "cover.jpg", quality=83)
        doc.close()
    else:
        subprocess.run(
            ["pdftoppm", "-jpeg", "-jpegopt", "quality=83", "-scale-to", "1500", str(pdf_path), str(target / "page")],
            check=True,
            capture_output=True,
        )
        raw_pages = sorted(target.glob("page-*.jpg"))
        for src in raw_pages:
            num = int(src.stem.split("-")[-1])
            dst = target / f"{num:02d}.jpg"
            if src != dst:
                src.replace(dst)
        pages = sorted(target.glob("[0-9][0-9].jpg"))
        with Image.open(pages[0]) as first:
            cover = first.copy()
            cover.thumbnail((380, 540))
            cover.save(target / "cover.jpg", quality=83)
        dims = []
        for p in pages:
            with Image.open(p) as im:
                dims.append(list(im.size))

    stamp_file.write_text(stamp)
    print(f"  {edition_id}: rendered {len(dims)} pages")
    return dims


def page_sig(path: Path) -> list[int]:
    with Image.open(path) as im:
        return list(im.convert("L").resize((16, 16), Image.Resampling.BILINEAR).getdata())


def build_page_map(base_chain: str, edition_id: str) -> dict[str, int]:
    """Map regional page numbers (1-based str) to visually identical base edition pages."""
    base_dir = ASSETS / base_chain
    reg_dir = ASSETS / edition_id
    base_pages = sorted(base_dir.glob("[0-9][0-9].jpg"))
    reg_pages = sorted(reg_dir.glob("[0-9][0-9].jpg"))
    base_sigs = [(i + 1, page_sig(p)) for i, p in enumerate(base_pages)]

    mapping: dict[str, int] = {}
    for r_idx, rp in enumerate(reg_pages, start=1):
        rsig = page_sig(rp)
        best_page = None
        best_diff = 999.0
        for b_idx, bsig in base_sigs:
            diff = sum(abs(a - b) for a, b in zip(rsig, bsig)) / len(rsig)
            if diff < best_diff:
                best_diff = diff
                best_page = b_idx
        if best_page is not None and best_diff <= 10.0:
            mapping[str(r_idx)] = best_page
    return mapping


def main():
    PDFS.mkdir(exist_ok=True)
    print("Downloading regional PDFs...")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip([e["id"] for e in EDITIONS], pool.map(download_pdf, EDITIONS)))

    print("Rendering regional flyer pages...")
    editions_out = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {e["id"]: pool.submit(render_pdf, e["id"], results[e["id"]][0]) for e in EDITIONS}
        for e in EDITIONS:
            dims = futures[e["id"]].result()
            dates_label = results[e["id"]][1]
            pmap = build_page_map(e["chain"], e["id"])
            print(f"  {e['id']}: {len(pmap)}/{len(dims)} pages match base {e['chain']} edition")
            editions_out[e["id"]] = {
                "id": e["id"],
                "chain": e["chain"],
                "name": e["name"],
                "region": e["region"],
                "dates": dates_label,
                "pdf": f"pdfs/{e['id']}.pdf",
                "pages": len(dims),
                "cover": f"assets/{e['id']}/cover.jpg",
                "pagePath": f"assets/{e['id']}/",
                "pageDimensions": dims,
                "pageMap": pmap,
            }

    payload = {
        "regions": REGIONS,
        "editions": editions_out,
    }
    OUT_FILE.write_text(
        "window.MATJAKTA_REGIONS = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT_FILE.relative_to(ROOT)} ({len(REGIONS)} regions, {len(editions_out)} regional editions).")


if __name__ == "__main__":
    main()
