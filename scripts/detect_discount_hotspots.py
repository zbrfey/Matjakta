"""Detect unpriced discount offers (-30%, -40%, 3 for 2, full-page promos) on flyer pages via OCR.

eTilbudsavis's v2 /hotspots API only includes offers with a fixed numeric price, omitting
percentage-off and multi-buy promotions (including full-page -30%/-40% offers).
This module scans uncovered regions of downloaded flyer page images with RapidOCR,
locates prominent discount badges, computes non-overlapping clickable bounding boxes,
and extracts clean Norwegian offer headings.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from PIL import Image
import numpy as np

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError:
    RapidOCR = None  # type: ignore[assignment]

_OCR_ENGINE = None

VALID_PCTS = {10, 15, 20, 25, 30, 33, 35, 40, 45, 50, 60, 70}

PROMO_PAGE_RE = re.compile(
    r"(google\s*play|app\s*store|last\s*ned.*app|nedprisede\s*datovarer|joker-?appen)",
    re.I,
)

BOILERPLATE_RE = re.compile(
    r"(joker\.no|spar\.no|meny\.no|kiwi\.no|rema\.no|coop\.no|obs\.no|bunnpris\.no|matkroken\.no|"
    r"bes[oø]k|f[oø]lg\s*oss|utvalget\s*kan\s*variere|prisen[e]?\s*gjelder|"
    r"f[oø]rpris|enh\.?\s*pris|maks\s*\d|pr\.?\s*(?:kunde|kg|stk|pk|hg)|"
    r"helgekupp|fredag\s*til\s*s[oø]ndag|ukens\s*(?:joker|beste|br[oø]d|kupp|tilbud)|"
    r"den\s*gode\s*naboen|kundeavisen\s*gjelder|hvis\s*ikke\s*annet|vi\s*tar\s*forbehold|"
    r"smaken\s*av\s*norge|nyhet!?|et\s*stort\s*utvalg|et\s*utvalg\b|gjelder\s*t\.?o\.?m|"
    r"trekkes\s*fra\s*i\s*kassen|\+?\s*pant|frokost$|middag$|[oø]vrige\s*varer|"
    r"frukt\s*[&og]+\s*gr[oø]nt|fast\s*julepris|jule-?vibber|juletilbeh[oø]r|juledessert|"
    r"sosiale\s*medier|@joker|til\s*private\s*husholdninger|se\s*oppskrift|"
    r"tips!|lag\s*en\s*varmende|desember$|godt\s*til(\s*julemiddag)?$|"
    r"the\s*perfect\s*gift|doesn.t\s*exi|julegavene\s*alle|setter\s*pris\s*p[aå]|"
    r"plukk\s*[&og]+\s*miks|import,\s*\d|l[oø]svekt$|julemiddag$)",
    re.I,
)

# Common OCR merges / dropped diacritics in Norwegian grocery flyers
NB_FIXES = [
    (re.compile(r"\bPalegg\b", re.I), "Pålegg"),
    (re.compile(r"\bAlttil([a-zæøå]+)\b", re.I), r"Alt til \1"),
    (re.compile(r"\bAlttil\b", re.I), "Alt til"),
    (re.compile(r"\bAlkoholfridrikke\b", re.I), "Alkoholfri drikke"),
    (re.compile(r"\bAltd[wu]trengertilostebordet\b", re.I), "Alt til ostebordet"),
    (re.compile(r"\bEtutvalg\s*b[aeæ]r\b", re.I), "Et utvalg bær"),
    (re.compile(r"\bEtutvalg([a-zæøå]+)\b", re.I), r"Et utvalg \1"),
    (re.compile(r"\bEtutvalg\b", re.I), "Et utvalg"),
    (re.compile(r"\bSnacksoggodteri\b", re.I), "Snacks og godteri"),
    (re.compile(r"\bPoteter\s*/\s*Gronnsaker\b", re.I), "Poteter / Grønnsaker"),
    (re.compile(r"\bGronnsaker\b", re.I), "Grønnsaker"),
    (re.compile(r"\bEpler,\s*p[ae]rer\b", re.I), "Epler, pærer"),
    (re.compile(r"\bGodt\s*juletilbehor\b", re.I), "Godt juletilbehør"),
    (re.compile(r"\bJule\s*tilbehor\b", re.I), "Juletilbehør"),
    (re.compile(r"\bOvrige\b", re.I), "Øvrige"),
    (re.compile(r"\bFerskribbe\b", re.I), "Fersk ribbe"),
    (re.compile(r"\bSmaatomater\b|\bSmatomater\b", re.I), "Småtomater"),
    (re.compile(r"\bKaffe\b", re.I), "Kaffe"),
    (re.compile(r"\bSmaagodt\b|\bSmagodt\b", re.I), "Smågodt"),
    (re.compile(r"\bBrodbakst\b", re.I), "Brødbakst"),
    (re.compile(r"\bGrovbrod\b", re.I), "Grovbrød"),
    (re.compile(r"\bKnekkebrod\b", re.I), "Knekkebrød"),
    (re.compile(r"\bSjokolade/Godteri\b", re.I), "Sjokolade / Godteri"),
]


def _get_ocr():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        if RapidOCR is None:
            return None
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _run_ocr_page(img_path: Path, max_dim: int = 900) -> list[dict]:
    engine = _get_ocr()
    if engine is None:
        return []
    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        if max(rgb.size) > max_dim:
            rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        w, h = rgb.size
        res, _ = engine(np.array(rgb))
    items: list[dict] = []
    for box, txt, score in (res or []):
        if score < 0.55:
            continue
        text = re.sub(r"\s+", " ", (txt or "").strip())
        if not text:
            continue
        xs = [pt[0] / w for pt in box]
        ys = [pt[1] / h for pt in box]
        l, t, r, b = max(0.0, min(xs)), max(0.0, min(ys)), min(1.0, max(xs)), min(1.0, max(ys))
        items.append({
            "l": l, "t": t, "r": r, "b": b,
            "w": r - l, "h": b - t,
            "cx": (l + r) / 2.0, "cy": (t + b) / 2.0,
            "text": text, "score": float(score),
        })
    return items


def _inside_any(cx: float, cy: float, boxes: list[list[float]], margin: float = 0.0) -> bool:
    for l, t, r, b in boxes:
        if (l - margin) <= cx <= (r + margin) and (t - margin) <= cy <= (b + margin):
            return True
    return False


def _detect_badges(items: list[dict], existing_bounds: list[list[float]]) -> list[dict]:
    badges: list[dict] = []
    used: set[int] = set()

    # Pass 1: single-box percentage badges (e.g. "-40%", "40%", "-30%")
    for i, it in enumerate(items):
        if _inside_any(it["cx"], it["cy"], existing_bounds):
            continue
        compact = it["text"].replace(" ", "")
        m = re.match(r"^[-−–]?(\d{2})[°oO]?%$", compact)
        if m and int(m.group(1)) in VALID_PCTS and it["h"] >= 0.028:
            badges.append({
                "label": f"-{int(m.group(1))}%",
                "l": it["l"], "t": it["t"], "r": it["r"], "b": it["b"],
                "cx": it["cx"], "cy": it["cy"], "h": it["h"],
            })
            used.add(i)

    # Pass 2: split-box percentage badges (large "30" / "-30°" + adjacent superscript "%")
    pct_indices = [
        i for i, it in enumerate(items)
        if i not in used and re.match(r"^[°oO]?%$", it["text"].replace(" ", ""))
    ]
    for i, it in enumerate(items):
        if i in used or _inside_any(it["cx"], it["cy"], existing_bounds):
            continue
        compact = it["text"].replace(" ", "")
        m = re.match(r"^[-−–]?(\d{2})[°oO]?$", compact)
        if not m or int(m.group(1)) not in VALID_PCTS or it["h"] < 0.028:
            continue
        for j in pct_indices:
            if j in used:
                continue
            p = items[j]
            if (it["r"] - 0.04) <= p["l"] <= (it["r"] + 0.06) and (it["t"] - 0.03) <= p["t"] <= (it["b"] + 0.01):
                l = min(it["l"], p["l"])
                t = min(it["t"], p["t"])
                r = max(it["r"], p["r"])
                b = max(it["b"], p["b"])
                badges.append({
                    "label": f"-{int(m.group(1))}%",
                    "l": l, "t": t, "r": r, "b": b,
                    "cx": (l + r) / 2.0, "cy": (t + b) / 2.0, "h": b - t,
                })
                used.add(i)
                used.add(j)
                break

    # Pass 3: multi-buy badges ("3 for 2", "2 for 1", or "3:2" near "33,33%" / "trekkes")
    for i, it in enumerate(items):
        if i in used or _inside_any(it["cx"], it["cy"], existing_bounds):
            continue
        txt = it["text"].strip()
        m = re.match(r"^([2-6])\s*(?:for|FOR)\s*([1-5])$", txt)
        if m and int(m.group(1)) > int(m.group(2)) and it["h"] >= 0.024:
            badges.append({
                "label": f"{m.group(1)} for {m.group(2)}",
                "l": it["l"], "t": it["t"], "r": it["r"], "b": it["b"],
                "cx": it["cx"], "cy": it["cy"], "h": it["h"],
            })
            used.add(i)
            continue
        if re.match(r"^3[:\s/]?2$", txt) and it["h"] >= 0.030:
            near = any(
                abs(o["cx"] - it["cx"]) < 0.14 and -0.02 <= (o["t"] - it["b"]) < 0.07
                and ("33,33" in o["text"] or "trekkes" in o["text"].lower() or "betal" in o["text"].lower())
                for o in items
            )
            if near:
                badges.append({
                    "label": "3 for 2",
                    "l": it["l"], "t": it["t"], "r": it["r"], "b": it["b"],
                    "cx": it["cx"], "cy": it["cy"], "h": it["h"],
                })
                used.add(i)
                continue
        if "33,33" in txt and ("%" in txt or "trekkes" in txt.lower()):
            # Fallback when stylized "3 FOR 2" graphic wasn't read as "3:2"
            badges.append({
                "label": "3 for 2",
                "l": it["l"], "t": max(0.0, it["t"] - 0.05), "r": it["r"], "b": it["b"],
                "cx": it["cx"], "cy": max(0.0, it["cy"] - 0.025), "h": max(it["h"], 0.045),
            })
            used.add(i)
            continue
        if re.match(r"^halv\s*pris!?$", txt, re.I) and it["h"] >= 0.024:
            badges.append({
                "label": "-50%",
                "l": it["l"], "t": it["t"], "r": it["r"], "b": it["b"],
                "cx": it["cx"], "cy": it["cy"], "h": it["h"],
            })
            used.add(i)

    # Deduplicate badges very close to each other
    badges.sort(key=lambda b: -b["h"])
    dedup: list[dict] = []
    for b in badges:
        if any(abs(b["cx"] - d["cx"]) < 0.09 and abs(b["cy"] - d["cy"]) < 0.09 for d in dedup):
            continue
        dedup.append(b)
    return dedup


def _compute_bounds_for_badges(
    badges: list[dict],
    existing_bounds: list[list[float]],
) -> list[list[float]]:
    """Compute clean, non-overlapping [l, t, r, b] rectangles for detected discount badges."""
    if not badges:
        return []

    # Full-page offer: no existing hotspots and a single discount badge on the page
    if not existing_bounds and len(badges) == 1:
        return [[0.04, 0.05, 0.96, 0.95]]

    # Sort badges top-to-bottom, left-to-right for deterministic partitioning
    results: list[list[float]] = []
    pad = 0.008

    for idx, badge in enumerate(badges):
        bx0, by0, bx1, by1 = badge["l"], badge["t"], badge["r"], badge["b"]
        bcx, bcy = badge["cx"], badge["cy"]

        # Check if this badge is in a clear full-width top/bottom band relative to all existing hotspots
        # and other badges
        other_badges = [b for j, b in enumerate(badges) if j != idx]
        same_row_existing = [
            eb for eb in existing_bounds
            if eb[3] > by0 + 0.01 and eb[1] < by1 - 0.01
        ]
        same_row_badges = [
            ob for ob in other_badges
            if abs(ob["cy"] - bcy) < 0.14
        ]

        # Horizontal bounds: constrained by same-row existing hotspots and same-row other badges
        left = 0.04
        right = 0.96

        for eb in same_row_existing:
            ecx = (eb[0] + eb[2]) / 2.0
            if ecx < bcx and eb[2] < bx1:
                left = max(left, eb[2] + pad)
            elif ecx > bcx and eb[0] > bx0:
                right = min(right, eb[0] - pad)

        for ob in same_row_badges:
            if ob["cx"] < bcx:
                left = max(left, (ob["cx"] + bcx) / 2.0 + pad / 2)
            else:
                right = min(right, (ob["cx"] + bcx) / 2.0 - pad / 2)

        # Ensure badge itself stays inside [left, right]
        left = min(left, max(0.04, bx0 - 0.03))
        right = max(right, min(0.96, bx1 + 0.03))

        # Vertical bounds: constrained by existing hotspots and other badges overlapping [left, right]
        top = 0.06
        bottom = 0.94

        for eb in existing_bounds:
            # Horizontal overlap check
            if min(right, eb[2]) - max(left, eb[0]) > 0.06:
                ecy = (eb[1] + eb[3]) / 2.0
                if ecy < bcy and eb[3] < by1:
                    top = max(top, eb[3] + pad)
                elif ecy > bcy and eb[1] > by0:
                    bottom = min(bottom, eb[1] - pad)

        for ob in other_badges:
            if ob in same_row_badges:
                continue
            # Check if other badge is roughly in the same horizontal column
            if left - 0.08 <= ob["cx"] <= right + 0.08:
                if ob["cy"] < bcy:
                    top = max(top, (ob["cy"] + bcy) / 2.0 + pad / 2)
                else:
                    bottom = min(bottom, (ob["cy"] + bcy) / 2.0 - pad / 2)

        # If sharing a row with existing hotspots (e.g. bottom row of page 1), align top/bottom
        # cleanly with row neighbors so the card doesn't stretch all the way to the top of the page
        if same_row_existing:
            row_top = min(eb[1] for eb in same_row_existing)
            row_bottom = max(eb[3] for eb in same_row_existing)
            top = max(top, row_top - 0.02)
            bottom = min(bottom, max(row_bottom + 0.02, by1 + 0.14))

        # Clamp around badge if still overly tall for a small badge in an otherwise crowded page
        if badge["h"] < 0.07 and (bottom - top) > 0.45 and existing_bounds:
            top = max(top, by0 - 0.14)
            bottom = min(bottom, by1 + 0.16)

        top = min(top, max(0.05, by0 - 0.03))
        bottom = max(bottom, min(0.95, by1 + 0.03))

        # Final safety clip against any existing hotspot that still overlaps
        for eb in existing_bounds:
            if min(right, eb[2]) > max(left, eb[0]) and min(bottom, eb[3]) > max(top, eb[1]):
                # Clip along the axis with smaller overlap
                ol = max(left, eb[0])
                or_ = min(right, eb[2])
                ot = max(top, eb[1])
                ob_ = min(bottom, eb[3])
                if (or_ - ol) < (ob_ - ot):
                    if (eb[0] + eb[2]) / 2.0 < bcx:
                        left = max(left, eb[2] + pad)
                    else:
                        right = min(right, eb[0] - pad)
                else:
                    if (eb[1] + eb[3]) / 2.0 < bcy:
                        top = max(top, eb[3] + pad)
                    else:
                        bottom = min(bottom, eb[1] - pad)

        results.append([
            round(max(0.02, left), 4),
            round(max(0.03, top), 4),
            round(min(0.98, right), 4),
            round(min(0.97, bottom), 4),
        ])

    return results


def _clean_ocr_heading(raw: str) -> str:
    text = re.sub(r"\s+", " ", (raw or "").strip())
    # Strip stray leading/trailing punctuation
    text = text.strip(".,;:-–—•|\"'!? ")
    for pat, repl in NB_FIXES:
        text = pat.sub(repl, text)
    # Remove any non-Latin / CJK artifacts
    text = re.sub(r"[^\w\sæøåÆØÅäöÄÖéÉ/&.,'-]", "", text).strip()
    if len(text) > 48:
        text = text[:47].rsplit(" ", 1)[0]
    return text


def _extract_heading(items: list[dict], bounds: list[float], badge: dict) -> str:
    l, t, r, b = bounds
    bl, bt, br, bb = badge["l"], badge["t"], badge["r"], badge["b"]

    candidates: list[tuple[float, str, dict]] = []
    for it in items:
        # Must be inside the offer box (with tiny tolerance)
        if not (l - 0.02 <= it["cx"] <= r + 0.02 and t - 0.02 <= it["cy"] <= b + 0.02):
            continue
        # Exclude badge region itself
        if (bl - 0.01 <= it["cx"] <= br + 0.01 and bt - 0.01 <= it["cy"] <= bb + 0.01):
            continue
        txt = it["text"]
        if len(txt) < 3 or it["h"] < 0.012:
            continue
        # Exclude mostly non-letters or pure weights/numbers/prices
        letters = sum(c.isalpha() and ord(c) < 0x250 for c in txt)
        if letters < 3 or letters / max(1, len(txt)) < 0.5:
            continue
        # Exclude pack/weight subtext lines (e.g. "Finsbråten, 120-250 g" or "150g") and brand lists ("Gilde/Toro/Nora/...")
        if re.search(r"\d+\s*(?:[-–]\s*\d+\s*)?(?:g|kg|ml|dl|cl|l|stk|pk)\b", txt, re.I):
            continue
        if txt.count("/") >= 3:
            continue
        if BOILERPLATE_RE.search(txt):
            continue

        cleaned = _clean_ocr_heading(txt)
        if len(cleaned) < 3:
            continue
        # Norwegian offer headings start with an uppercase letter (filters packaging fragments like 'khol', 'naww')
        if cleaned[0].islower():
            continue

        # Score candidate: strongly prefer clean flyer headings near the top of the box & above badge
        score = min(it["h"], 0.042) * 120.0
        rel_y = (it["cy"] - t) / max(0.05, b - t)
        if rel_y < 0.25:
            score += 8.0
        elif rel_y < 0.42:
            score += 4.0
        elif rel_y < 0.58:
            score += 1.0
        if it["cy"] < bt:
            score += 3.0
        # Prefer mixed-case flyer titles over ALL-CAPS packaging labels
        if not cleaned.isupper():
            score += 3.5
        if len(cleaned) <= 3:
            score -= 1.0
        candidates.append((score, cleaned, it))

    if not candidates:
        return f"Tilbud {badge['label']}"

    candidates.sort(key=lambda x: -x[0])
    best_score, best_text, best_it = candidates[0]

    # Combine side-by-side peer headings (e.g. "Ost" + "Kjeks") without overlapping X
    for sc, txt, it in candidates[1:5]:
        if txt.lower() == best_text.lower():
            continue
        same_line = abs(it["cy"] - best_it["cy"]) < 0.015
        no_x_overlap = min(it["r"], best_it["r"]) - max(it["l"], best_it["l"]) < 0.01
        similar_size = 0.7 <= (it["h"] / max(0.001, best_it["h"])) <= 1.4
        if same_line and no_x_overlap and similar_size and not txt.isupper() and len(best_text) + len(txt) <= 36:
            pair = sorted([(best_it["l"], best_text), (it["l"], txt)], key=lambda p: p[0])
            return f"{pair[0][1]} / {pair[1][1]}"

    # If the best candidate is an ALL-CAPS brand name (like "CASTELLO"), title-case it
    if best_text.isupper():
        best_text = best_text.title()

    return best_text


def detect_discount_offers_for_chain(
    chain_id: str,
    target_dir: Path,
    page_count: int,
    existing_offers: list[dict],
    *,
    catalog_id: str,
    force: bool = False,
) -> list[dict]:
    """Scan flyer pages for uncovered -XX% / multi-buy / full-page offers.

    Returns a list of raw detected offer dicts:
        [{"id_suffix": str, "page": int, "name": str, "offerLabel": str, "bounds": [l, t, r, b]}]
    Results are cached per catalog_id in target_dir / "ocr-offers.json".
    """
    cache_path = target_dir / "ocr-offers.json"
    if not force and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("catalogId") == catalog_id and isinstance(cached.get("offers"), list):
                return cached["offers"]
        except Exception:
            pass

    if _get_ocr() is None:
        print(f"  [ocr] rapidocr-onnxruntime not installed; skipping discount detection for {chain_id}.")
        return []

    by_page: dict[int, list[list[float]]] = {}
    for o in existing_offers:
        if o.get("bounds"):
            by_page.setdefault(o["page"], []).append(o["bounds"])

    detected: list[dict] = []
    for page_num in range(1, page_count + 1):
        img_path = target_dir / f"{page_num:02d}.jpg"
        if not img_path.exists():
            continue
        existing = by_page.get(page_num, [])
        coverage = sum((r - l) * (b - t) for l, t, r, b in existing)
        if coverage >= 0.80:
            continue

        items = _run_ocr_page(img_path, max_dim=900)
        if not items:
            continue

        # Skip app-download / informational promo pages
        page_text = " ".join(it["text"] for it in items)
        if not existing and PROMO_PAGE_RE.search(page_text):
            continue

        badges = _detect_badges(items, existing)
        if not badges:
            continue

        # Guard against decorative promo graphics with many scattered percentages
        if not existing and len(badges) >= 6 and max(b["h"] for b in badges) < 0.12:
            continue

        bounds_list = _compute_bounds_for_badges(badges, existing)
        for idx, (badge, bounds) in enumerate(zip(badges, bounds_list), start=1):
            l, t, r, b = bounds
            if (r - l) < 0.09 or (b - t) < 0.09:
                continue
            heading = _extract_heading(items, bounds, badge)
            detected.append({
                "id_suffix": f"ocr-p{page_num:02d}-{idx}",
                "page": page_num,
                "name": heading,
                "offerLabel": badge["label"],
                "bounds": bounds,
            })

    cache_path.write_text(
        json.dumps({"catalogId": catalog_id, "offers": detected}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return detected
