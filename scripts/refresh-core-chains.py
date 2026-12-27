"""Refresh the 5 core Norwegian grocery chains (REMA 1000, KIWI, Extra, MENY, SPAR).

Fetches flyers directly from each chain's official source (with REMA 1000 isolated on
rema.no's own publisher endpoint), extracts clickable offers via our standalone
Gemini Vision + local PyMuPDF/RapidOCR hotspot pipeline, crops thumbnails, and writes
app/data.js and app/sources.json.
"""
from datetime import date
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from direct_fetchers import fetch_chain_pages  # noqa: E402
from extract_hotspots import extract_offers_for_chain  # noqa: E402

APP = ROOT / "app"
FORCE = "--force" in sys.argv

CORE_CHAINS = [
    {
        "id": "rema",
        "fetcher": "tjek_pages_only",
        "dealer_id": "faa0Ym",
        "name": "REMA 1000",
        "label": "REMA 1000",
        "region": "Nasjonal avis · Uke {week}",
        "source": "https://www.rema.no/kampanjer/",
        "color": "#0649a4",
    },
    {
        "id": "kiwi",
        "fetcher": "kiwi_api",
        "post_code": "0150",
        "name": "KIWI",
        "label": "KIWI",
        "region": "Kundeavis · Uke {week}",
        "source": "https://kiwi.no/kundeavis/",
        "color": "#278300",
    },
    {
        "id": "extra",
        "fetcher": "coop_viewer",
        "coop_store_id": "1003",
        "name": "Extra",
        "label": "Extra",
        "region": "Regional utgave: Øst · Uke {week}",
        "source": "https://kundeavis.coop.no/aviser/extra/ost/",
        "color": "#e41233",
    },
    {
        "id": "meny",
        "fetcher": "ipaper",
        "ipaper_url": "https://kundeavis.meny.no/",
        "name": "MENY",
        "label": "MENY",
        "region": "Publisert standardutgave · Uke {week}",
        "source": "https://kundeavis.meny.no/",
        "color": "#a61925",
    },
    {
        "id": "spar",
        "fetcher": "spar_web",
        "post_code": "0150",
        "name": "SPAR / EUROSPAR",
        "label": "SPAR",
        "region": "Riksutgave · Uke {week}",
        "source": "https://spar.no/kundeavis/",
        "color": "#d30d20",
    },
]


def load_previous_core() -> tuple[dict[str, dict], dict[str, list[dict]]]:
    src_file = APP / "sources.json"
    if not src_file.exists():
        return {}, {}
    try:
        prev = json.loads(src_file.read_text(encoding="utf-8"))
        prev_sources = {s["id"]: s for s in prev.get("sources") or []}
        prev_offers: dict[str, list[dict]] = {}
        for o in prev.get("offers") or []:
            prev_offers.setdefault(o["chain"], []).append(o)
        return prev_sources, prev_offers
    except Exception:
        return {}, {}


def interleave_featured_offers(offers_by_chain: dict[str, list[dict]], chain_order: list[str]) -> list[dict]:
    """Order offers so the first featured dinner offers represent all core chains evenly."""
    featured_dinner = {
        cid: [o for o in offers_by_chain.get(cid, []) if not o.get("flyerOnly") and o.get("category") == "dinner"]
        for cid in chain_order
    }
    used: set[str] = set()
    ordered: list[dict] = []

    max_len = max((len(v) for v in featured_dinner.values()), default=0)
    for i in range(max_len):
        for cid in chain_order:
            items = featured_dinner[cid]
            if i < len(items):
                ordered.append(items[i])
                used.add(items[i]["id"])

    featured_other = {
        cid: [o for o in offers_by_chain.get(cid, []) if not o.get("flyerOnly") and o["id"] not in used]
        for cid in chain_order
    }
    max_other = max((len(v) for v in featured_other.values()), default=0)
    for i in range(max_other):
        for cid in chain_order:
            items = featured_other[cid]
            if i < len(items):
                ordered.append(items[i])
                used.add(items[i]["id"])

    for cid in chain_order:
        for o in offers_by_chain.get(cid, []):
            if o["id"] not in used:
                ordered.append(o)
                used.add(o["id"])

    return ordered


def cleanup_stale_core_offer_images(active_offers: list[dict]):
    """Delete old cropped offer thumbnails for core chains that are no longer referenced."""
    offers_dir = APP / "assets" / "offers"
    if not offers_dir.exists():
        return
    active_names = {Path(o["image"]).name for o in active_offers}
    prefixes = tuple(f"{c['id']}-" for c in CORE_CHAINS) + ("expand-", "cov-")
    removed = 0
    for img in offers_dir.glob("*.jpg"):
        if img.name in active_names:
            continue
        if img.name.startswith(prefixes) or "-" not in img.stem:
            img.unlink()
            removed += 1
    if removed:
        print(f"Cleaned up {removed} stale core offer thumbnails.")


def main():
    print("Refreshing core chains (REMA 1000, KIWI, Extra, MENY, SPAR) directly...")
    prev_sources, prev_offers = load_previous_core()
    sources = []
    offers_by_chain: dict[str, list[dict]] = {}
    chain_order = [spec["id"] for spec in CORE_CHAINS]

    for spec in CORE_CHAINS:
        cid = spec["id"]
        try:
            fetched = fetch_chain_pages(spec, APP, force=FORCE, build_pdf=True)
            chain_offers = extract_offers_for_chain(
                cid,
                fetched["flyer_id"],
                fetched["target_dir"],
                APP,
                len(fetched["page_dims"]),
                fetched["till_short"],
                pdf_path=fetched["pdf_path"],
                force=FORCE or fetched["changed"],
                featured_limit=24,
            )
            sources.append(fetched["source_entry"])
            offers_by_chain[cid] = chain_offers
        except Exception as exc:
            if cid in prev_sources:
                print(f"  WARNING: {spec['name']} refresh failed ({exc}); keeping previous flyer.")
                sources.append(prev_sources[cid])
                offers_by_chain[cid] = prev_offers.get(cid, [])
            else:
                raise

    offers = interleave_featured_offers(offers_by_chain, chain_order)
    cleanup_stale_core_offer_images(offers)

    payload = {
        "retrieved": date.today().isoformat(),
        "area": "Oslo / Østlandet",
        "sources": sources,
        "offers": offers,
        "coverage": {},
    }
    (APP / "data.js").write_text(
        "window.MATKUPP_DATA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    (APP / "sources.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Prepared {len(sources)} core publications, "
        f"{sum(s['pages'] for s in sources)} pages, {len(offers)} clickable offers."
    )


if __name__ == "__main__":
    main()
