"""Refresh the 5 core Norwegian grocery chains (REMA 1000, KIWI, Extra, MENY, SPAR).

Discovers each chain's active weekly flyer on eTilbudsavis, downloads page images,
builds compact PDFs, extracts clickable product hotspots, crops thumbnails, and writes
app/data.js and app/sources.json.
"""
from datetime import date
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from etilbudsavis import fetch_chain_from_etilbudsavis  # noqa: E402

APP = ROOT / "app"
FORCE = "--force" in sys.argv

CORE_CHAINS = [
    {
        "id": "rema",
        "dealer_id": "faa0Ym",
        "name": "REMA 1000",
        "label": "REMA 1000",
        "region": "Nasjonal avis · Uke {week}",
        "source": "https://www.rema.no/kampanjer/",
        "color": "#0649a4",
    },
    {
        "id": "kiwi",
        "dealer_id": "257bxm",
        "name": "KIWI",
        "label": "KIWI",
        "region": "Kundeavis · Uke {week}",
        "source": "https://kiwi.no/kundeavis/",
        "color": "#278300",
    },
    {
        "id": "extra",
        "dealer_id": "80742m",
        "name": "Extra",
        "label": "Extra",
        "region": "Regional utgave: Øst · Uke {week}",
        "source": "https://kundeavis.coop.no/aviser/extra/ost/",
        "color": "#e41233",
    },
    {
        "id": "meny",
        "dealer_id": "4333pm",
        "name": "MENY",
        "label": "MENY",
        "region": "Publisert standardutgave · Uke {week}",
        "source": "https://kundeavis.meny.no/",
        "color": "#a61925",
    },
    {
        "id": "spar",
        "dealer_id": "c062vm",
        "name": "SPAR / EUROSPAR",
        "label": "SPAR",
        "region": "Riksutgave · Uke {week}",
        "source": "https://spar.no/kundeavis/",
        "color": "#d30d20",
    },
]


def interleave_featured_offers(offers_by_chain: dict[str, list[dict]], chain_order: list[str]) -> list[dict]:
    """Order offers so the first featured dinner offers represent all core chains evenly."""
    featured_dinner = {
        cid: [o for o in offers_by_chain[cid] if not o.get("flyerOnly") and o.get("category") == "dinner"]
        for cid in chain_order
    }
    used: set[str] = set()
    ordered: list[dict] = []

    # Round-robin featured dinner offers across all 5 chains first
    max_len = max((len(v) for v in featured_dinner.values()), default=0)
    for i in range(max_len):
        for cid in chain_order:
            items = featured_dinner[cid]
            if i < len(items):
                ordered.append(items[i])
                used.add(items[i]["id"])

    # Then round-robin remaining featured offers
    featured_other = {
        cid: [o for o in offers_by_chain[cid] if not o.get("flyerOnly") and o["id"] not in used]
        for cid in chain_order
    }
    max_other = max((len(v) for v in featured_other.values()), default=0)
    for i in range(max_other):
        for cid in chain_order:
            items = featured_other[cid]
            if i < len(items):
                ordered.append(items[i])
                used.add(items[i]["id"])

    # Finally append flyerOnly offers grouped by chain
    for cid in chain_order:
        for o in offers_by_chain[cid]:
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
    print("Refreshing core chains (REMA 1000, KIWI, Extra, MENY, SPAR) from eTilbudsavis...")
    sources = []
    offers_by_chain: dict[str, list[dict]] = {}
    chain_order = [spec["id"] for spec in CORE_CHAINS]

    for spec in CORE_CHAINS:
        source_entry, chain_offers = fetch_chain_from_etilbudsavis(
            spec,
            APP,
            force=FORCE,
            build_pdf=True,
            featured_limit=24,
        )
        sources.append(source_entry)
        offers_by_chain[spec["id"]] = chain_offers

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
