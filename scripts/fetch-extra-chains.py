"""Fetch Joker, Bunnpris, Matkroken, and Obs weekly flyers + clickable hotspots from eTilbudsavis.

Dynamically discovers each chain's active weekly catalog by dealer_id so weekly
scheduled runs always pull the latest flyers without hardcoded catalog IDs.

Writes:
  - app/assets/<chain>/01.jpg ... NN.jpg + cover.jpg
  - app/assets/offers/<offer-id>.jpg (cropped product thumbnails)
  - app/extra-chains.js (window.MATJAKTA_EXTRA_CHAINS)
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from etilbudsavis import fetch_chain_from_etilbudsavis  # noqa: E402

APP = ROOT / "app"
OUT_FILE = APP / "extra-chains.js"
FORCE = "--force" in sys.argv

CHAINS = [
    {
        "id": "obs",
        "dealer_id": "51dawm",
        "name": "Obs",
        "label": "Obs",
        "region": "Kundeavis · Uke {week}",
        "color": "#004b93",
    },
    {
        "id": "bunnpris",
        "dealer_id": "5b11sm",
        "name": "Bunnpris",
        "label": "Bunnpris",
        "region": "Kundeavis · Uke {week}",
        "color": "#e30613",
    },
    {
        "id": "joker",
        "dealer_id": "b3e8Fm",
        "name": "Joker",
        "label": "Joker",
        "region": "Kundeavis · Uke {week}",
        "color": "#d61a21",
    },
    {
        "id": "matkroken",
        "dealer_id": "2686gD",
        "name": "Matkroken",
        "label": "Matkroken",
        "region": "Kundeavis · Uke {week}",
        "color": "#2f6b2f",
    },
]


def cleanup_stale_extra_offer_images(active_offers: list[dict]):
    offers_dir = APP / "assets" / "offers"
    if not offers_dir.exists():
        return
    active_names = {Path(o["image"]).name for o in active_offers}
    prefixes = tuple(f"{c['id']}-" for c in CHAINS)
    removed = 0
    for img in offers_dir.glob("*.jpg"):
        if img.name in active_names:
            continue
        if img.name.startswith(prefixes):
            img.unlink()
            removed += 1
    if removed:
        print(f"Cleaned up {removed} stale extra-chain offer thumbnails.")


def main():
    print("Fetching Obs, Bunnpris, Joker, and Matkroken from eTilbudsavis...")
    sources = []
    offers = []
    for spec in CHAINS:
        s, o = fetch_chain_from_etilbudsavis(
            spec,
            APP,
            force=FORCE,
            build_pdf=False,
            featured_limit=24,
        )
        sources.append(s)
        offers.extend(o)

    cleanup_stale_extra_offer_images(offers)

    payload = {"sources": sources, "offers": offers}
    OUT_FILE.write_text(
        "window.MATJAKTA_EXTRA_CHAINS = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT_FILE.relative_to(ROOT)}: {len(sources)} chains, {len(offers)} clickable offers.")


if __name__ == "__main__":
    main()
