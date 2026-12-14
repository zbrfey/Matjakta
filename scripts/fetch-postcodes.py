"""Download Bring's official Norwegian postnummer register and write app/postcodes.js.

Produces a compact offline map { "2050": "Jessheim", "6600": "Sunndalsøra", ... }
so Matjakta can resolve any Norwegian postcode with zero runtime network requests.
"""
from pathlib import Path
import json
import re
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = ROOT / "app" / "postcodes.js"
URL = "https://www.bring.no/postnummerregister-ansi.txt"

SMALL_WORDS = {"i", "pa", "på", "av", "og", "ved", "til", "fra", "over", "under", "med", "for"}


def title_place(raw: str) -> str:
    """Convert ALL-CAPS Norwegian poststed (e.g. 'MO I RANA', 'SUNNDALSØRA') to natural casing."""
    def cap_part(part: str, is_first: bool) -> str:
        low = part.lower()
        if not is_first and low in SMALL_WORDS:
            return low
        # Handle hyphenated parts like NORD-ODAL or ST. HANSHAUGEN
        return "-".join(p[:1].upper() + p[1:] if p else "" for p in low.split("-"))

    words = re.split(r"\s+", raw.strip())
    return " ".join(cap_part(w, i == 0) for i, w in enumerate(words) if w)


def main():
    resp = requests.get(URL, timeout=20)
    resp.raise_for_status()
    lines = resp.content.decode("cp1252").splitlines()
    postcodes = {}
    for line in lines:
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        code = parts[0].strip()
        place = parts[1].strip()
        if re.fullmatch(r"\d{4}", code) and place:
            postcodes[code] = title_place(place)

    OUT_FILE.write_text(
        "window.MATJAKTA_POSTCODES = " + json.dumps(postcodes, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT_FILE.relative_to(ROOT)}: {len(postcodes)} postcodes ({OUT_FILE.stat().st_size:,} bytes).")
    for sample in ("0150", "2050", "5003", "6600", "7010", "8600", "9008"):
        print(f"  {sample} -> {postcodes.get(sample)}")


if __name__ == "__main__":
    main()
