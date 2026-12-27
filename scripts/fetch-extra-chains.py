"""Fetch Obs, Bunnpris, Joker, and Matkroken weekly flyers directly + extract clickable hotspots.

Fetches Obs (iPaper), Joker (Flipsnack), and Matkroken (Coop viewer PDF) directly from
each chain's official source, with Bunnpris isolated on bunnpris.no's own Tjek publisher
endpoint. All clickable offers are extracted via our standalone hotspot pipeline.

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

from direct_fetchers import fetch_chain_pages  # noqa: E402
from extract_hotspots import extract_offers_for_chain  # noqa: E402

APP = ROOT / "app"
OUT_FILE = APP / "extra-chains.js"
FORCE = "--force" in sys.argv

CHAINS = [
    {
        "id": "obs",
        "fetcher": "ipaper",
        "ipaper_url": "https://kundeavis-obs.coop.no/ost/",
        "name": "Obs",
        "label": "Obs",
        "region": "Kundeavis · Uke {week}",
        "source": "https://kundeavis-obs.coop.no/ost/",
        "color": "#004b93",
    },
    {
        "id": "bunnpris",
        "fetcher": "tjek_pages_only",
        "dealer_id": "5b11sm",
        "name": "Bunnpris",
        "label": "Bunnpris",
        "region": "Kundeavis · Uke {week}",
        "source": "https://www.bunnpris.no/",
        "color": "#e30613",
    },
    {
        "id": "joker",
        "fetcher": "flipsnack",
        "post_code": "0150",
        "name": "Joker",
        "label": "Joker",
        "region": "Kundeavis · Uke {week}",
        "source": "https://joker.no/kundeavis/",
        "color": "#d61a21",
    },
    {
        "id": "matkroken",
        "fetcher": "coop_viewer",
        "coop_store_id": "1032",
        "name": "Matkroken",
        "label": "Matkroken",
        "region": "Kundeavis · Uke {week}",
        "source": "https://www.coop.no/coop-marked-matkroken/kundeavisen",
        "color": "#2f6b2f",
    },
]


def load_previous_extra() -> tuple[dict[str, dict], dict[str, list[dict]]]:
    if not OUT_FILE.exists():
        return {}, {}
    try:
        raw = OUT_FILE.read_text(encoding="utf-8")
        raw = raw.removeprefix("window.MATJAKTA_EXTRA_CHAINS = ").rstrip(";\r\n ")
        prev = json.loads(raw)
        prev_sources = {s["id"]: s for s in prev.get("sources") or []}
        prev_offers: dict[str, list[dict]] = {}
        for o in prev.get("offers") or []:
            prev_offers.setdefault(o["chain"], []).append(o)
        return prev_sources, prev_offers
    except Exception:
        return {}, {}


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
    print("Fetching Obs, Bunnpris, Joker, and Matkroken directly...")
    prev_sources, prev_offers = load_previous_extra()
    sources = []
    offers = []

    for spec in CHAINS:
        cid = spec["id"]
        try:
            fetched = fetch_chain_pages(spec, APP, force=FORCE, build_pdf=False)
            # Keep extra chains lightweight in the reader (no PDF link required)
            src = fetched["source_entry"]
            src.pop("pdf", None)
            src.pop("format", None)
            src["pagePath"] = f"assets/{cid}/"
            src["noPdf"] = True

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
            sources.append(src)
            offers.extend(chain_offers)
        except Exception as exc:
            if cid in prev_sources:
                print(f"  WARNING: {spec['name']} refresh failed ({exc}); keeping previous flyer.")
                sources.append(prev_sources[cid])
                offers.extend(prev_offers.get(cid, []))
            else:
                raise

    cleanup_stale_extra_offer_images(offers)

    payload = {"sources": sources, "offers": offers}
    OUT_FILE.write_text(
        "window.MATJAKTA_EXTRA_CHAINS = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT_FILE.relative_to(ROOT)}: {len(sources)} chains, {len(offers)} clickable offers.")


if __name__ == "__main__":
    main()
