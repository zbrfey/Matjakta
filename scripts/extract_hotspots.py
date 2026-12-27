"""Standalone hotspot & offer extraction pipeline for Matjakta (zero Tjek dependency).

Extracts clickable product tiles (name, price, before-price, pack, unit price,
category, discount label, and normalized [l, t, r, b] bounds) directly from
downloaded flyer pages.

Two extraction backends:
  1. Gemini Vision LLM (primary when GEMINI_API_KEY is set):
     Uses Gemini 2.5 Flash native 2D bounding boxes (`box_2d`) + structured JSON
     for high-accuracy Norwegian grocery flyer parsing.
  2. Local PyMuPDF + RapidOCR fallback (zero API keys required):
     Uses native PDF vector text blocks when a PDF is present, or RapidOCR on
     rendered page images, plus `detect_discount_hotspots.py` for -XX% / 3-for-2
     promotions.

Results are cached per chain in `app/assets/<chain>/hotspots-cache.json` keyed
by `flyer_id`, so unchanged weekly flyers incur zero LLM/OCR work.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import base64
import hashlib
import json
import os
import re
import time

import pymupdf
import requests
from PIL import Image

from detect_discount_hotspots import (
    BOILERPLATE_RE,
    NB_FIXES,
    PROMO_PAGE_RE,
    _run_ocr_page,
    detect_discount_offers_for_chain,
)

CACHE_VERSION = 2
DEFAULT_GEMINI_MODEL = "gemini-flash-lite-latest"
ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Load KEY=VALUE pairs from repo root .env into os.environ (without overwriting existing vars)."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v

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

PRICE_FULL_RE = re.compile(r"^(?:kr\.?\s*)?(\d{1,4})[.,](\d{2})(?:\s*kr)?$", re.I)
PRICE_DASH_RE = re.compile(r"^(?:kr\.?\s*)?(\d{1,4})\s*[,.-]\s*[-–—]$", re.I)
PRICE_KR_RE = re.compile(r"^(\d{1,4})\s*kr\.?$", re.I)
PRICE_INT_RE = re.compile(r"^(\d{1,4})$")
PRICE_ORE_RE = re.compile(r"^(\d{2})$")
PACK_RE = re.compile(
    r"(\d+\s*[x×]\s*\d+(?:[.,]\d+)?\s*(?:kg|g|hg|l|dl|cl|ml|stk|pk)|"
    r"\d+(?:[.,]\d+)?(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?\s*(?:kg|g|hg|l|dl|cl|ml|stk|pk)|"
    r"pr\.?\s*(?:kg|hg|stk|pk|l))",
    re.I,
)
UNIT_PRICE_RE = re.compile(r"(\d[\d\s]*[.,]\d{2}\s*kr/(?:kg|l|stk))", re.I)
PRE_PRICE_RE = re.compile(r"f[oø]r(?:pris)?\s*(?:kr\.?\s*)?(\d{1,4}(?:[.,]\d{2})?)", re.I)

GEMINI_PROMPT = """You are extracting grocery offers from a single Norwegian supermarket flyer page ("kundeavis").
Identify EVERY distinct product offer or discount promotion on this page:
- Fixed-price offers (e.g. "49,90", "29,-", "Pr. kg 149,-", "89,00 + pant")
- Multi-buy offers (e.g. "2 for 36,-", "2 for 45,-", "3 for 100,-", "3 for 2") -> set price to the numeric price if given (e.g. 36.0) and offerLabel to e.g. "2 for 36,-"
- Percentage-off promos (e.g. "-40%", "-30%") -> set price to null and offerLabel to "-40%"

Bounding box rules ("box_2d": [ymin, xmin, ymax, xmax] integers in 0..1000):
- Every distinct product/price group MUST be its own separate object with a tight box enclosing BOTH its product photo/packaging AND its price tag/title. Never merge multiple separate products into one box.
- If the entire page is a single-product full-page ad (e.g. one product shown large with one price tag), make box_2d enclose BOTH the large product photo and the price tag (most of the page, e.g. [50, 50, 940, 950]), NOT just the small price tag.
- Ignore store logos, legal footer disclaimers, opening hours, and app-download ads.
- If the page truly has no grocery offers (pure recipe or store info page), return [].
"""

GEMINI_RESPONSE_SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "name": {"type": "STRING"},
            "price": {"type": "NUMBER", "nullable": True},
            "prePrice": {"type": "NUMBER", "nullable": True},
            "pack": {"type": "STRING"},
            "amount": {"type": "STRING"},
            "unitPrice": {"type": "STRING"},
            "offerLabel": {"type": "STRING"},
            "category": {
                "type": "STRING",
                "enum": ["dinner", "produce", "basics", "other"],
            },
            "box_2d": {
                "type": "ARRAY",
                "items": {"type": "INTEGER"},
            },
        },
        "required": ["name", "price", "pack", "amount", "category", "box_2d"],
    },
}


def classify_category(name: str) -> str:
    low = (name or "").lower()
    if any(w in low for w in PRODUCE_WORDS):
        return "produce"
    if any(w in low for w in DINNER_WORDS):
        return "dinner"
    if any(w in low for w in BASICS_WORDS):
        return "basics"
    return "other"


def clean_heading(raw: str) -> str:
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text:
        return ""
    for pat, repl in NB_FIXES:
        text = pat.sub(repl, text)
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


def _dedupe_overlapping_centers(offers: list[dict]) -> list[dict]:
    """Ensure no offer's bounding-box center is occluded by another offer on the same page."""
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


def _normalize_bounds(l: float, t: float, r: float, b: float) -> list[float] | None:
    l = round(max(0.0, min(1.0, float(l))), 4)
    t = round(max(0.0, min(1.0, float(t))), 4)
    r = round(max(0.0, min(1.0, float(r))), 4)
    b = round(max(0.0, min(1.0, float(b))), 4)
    if r <= l or b <= t:
        return None
    if (r - l) < 0.04 or (b - t) < 0.04:
        return None
    if (r - l) > 0.96 and (b - t) > 0.96:
        return [0.04, 0.05, 0.96, 0.95]
    return [l, t, r, b]


def _stable_offer_id(chain_id: str, page_num: int, name: str, bounds: list[float]) -> str:
    key = f"{chain_id}:{page_num}:{name.lower()}:{bounds[0]:.2f}:{bounds[1]:.2f}"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    return f"{chain_id}-{digest}"


# ---------------------------------------------------------------------------
# Backend 1: Gemini Vision LLM
# ---------------------------------------------------------------------------

def _extract_page_gemini(img_path: Path, page_num: int, api_key: str, model: str) -> list[dict]:
    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        if max(rgb.size) > 1024:
            rgb.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        buf = BytesIO()
        rgb.save(buf, format="JPEG", quality=82)
        b64_img = base64.b64encode(buf.getvalue()).decode("ascii")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": GEMINI_PROMPT},
                    {"inlineData": {"mimeType": "image/jpeg", "data": b64_img}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseSchema": GEMINI_RESPONSE_SCHEMA,
        },
    }

    last_err = None
    for attempt in range(5):
        try:
            resp = requests.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=payload,
                timeout=60,
            )
            if resp.status_code in (429, 500, 502, 503, 504):
                retry_after = resp.headers.get("Retry-After")
                wait_s = float(retry_after) if (retry_after and retry_after.isdigit()) else (4.0 * (attempt + 1))
                time.sleep(min(wait_s, 30.0))
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                # Defensive unwrap if model wraps list in an object
                parsed = next((v for v in parsed.values() if isinstance(v, list)), [])
            if not isinstance(parsed, list):
                return []
            out: list[dict] = []
            for item in parsed:
                if not isinstance(item, dict):
                    continue
                name = clean_heading(str(item.get("name") or ""))
                box = item.get("box_2d")
                if not name or not isinstance(box, list) or len(box) != 4:
                    continue
                # Gemini box_2d is [ymin, xmin, ymax, xmax] in 0..1000
                ymin, xmin, ymax, xmax = [float(v) / 1000.0 for v in box]
                bounds = _normalize_bounds(xmin, ymin, xmax, ymax)
                if not bounds:
                    continue

                price = item.get("price")
                if isinstance(price, (int, float)) and 0 < price < 10000:
                    price = round(float(price), 2)
                else:
                    price = None

                pre_price = item.get("prePrice")
                if isinstance(pre_price, (int, float)) and pre_price > (price or 0):
                    pre_price = round(float(pre_price), 2)
                else:
                    pre_price = None

                cat = str(item.get("category") or "").lower()
                if cat not in {"dinner", "produce", "basics", "other"}:
                    cat = classify_category(name)

                pack = str(item.get("pack") or "").strip() or "Se avis"
                amount = str(item.get("amount") or "").strip()
                if price is not None and amount not in {"kr/pk", "kr/kg", "kr/hg", "kr/stk"}:
                    amount = "kr/kg" if "kg" in pack.lower() and "pr" in pack.lower() else "kr/pk"
                if price is None:
                    amount = ""

                unit_price = str(item.get("unitPrice") or "").strip()
                offer_label = str(item.get("offerLabel") or "").strip()
                if price is not None and re.match(r"^(?:kr\.?\s*)?\d+(?:[.,]\d{2}|,-)?(?:\s*\+\s*pant)?$", offer_label, re.I):
                    offer_label = ""
                if price is None and not offer_label:
                    offer_label = "Se tilbud"

                out.append({
                    "page": page_num,
                    "name": name,
                    "price": price,
                    "prePrice": pre_price,
                    "pack": pack,
                    "amount": amount,
                    "unitPrice": unit_price,
                    "offerLabel": offer_label,
                    "category": cat,
                    "bounds": bounds,
                })
            return out
        except Exception as exc:
            last_err = exc
            time.sleep(1.0 * (attempt + 1))

    raise RuntimeError(f"Gemini extraction failed for page {page_num}: {last_err}")


# ---------------------------------------------------------------------------
# Backend 2: Local PyMuPDF + RapidOCR Fallback
# ---------------------------------------------------------------------------

def _tokens_from_pdf_page(doc: pymupdf.Document, page_index: int) -> list[dict]:
    page = doc[page_index]
    pw, ph = float(page.rect.width or 1.0), float(page.rect.height or 1.0)
    raw = page.get_text("dict")
    tokens: list[dict] = []
    for blk in raw.get("blocks", []):
        if blk.get("type") != 0:
            continue
        for line in blk.get("lines", []):
            spans = line.get("spans", [])
            if not spans:
                continue
            line_text = re.sub(r"\s+", " ", "".join(s.get("text", "") for s in spans)).strip()
            if not line_text:
                continue
            x0, y0, x1, y1 = line["bbox"]
            l, t, r, b = max(0.0, x0 / pw), max(0.0, y0 / ph), min(1.0, x1 / pw), min(1.0, y1 / ph)
            if r <= l or b <= t:
                continue
            max_font = max((float(s.get("size") or 0) for s in spans), default=0.0)
            tokens.append({
                "l": l, "t": t, "r": r, "b": b,
                "w": r - l, "h": b - t,
                "cx": (l + r) / 2.0, "cy": (t + b) / 2.0,
                "text": line_text,
                "font": max_font,
            })
    return tokens


def _tokens_from_ocr_page(img_path: Path) -> list[dict]:
    items = _run_ocr_page(img_path, max_dim=1050)
    for it in items:
        it["font"] = it["h"] * 1000.0
    return items


def _find_price_anchors(tokens: list[dict]) -> list[dict]:
    """Locate price tags (e.g. 49,90 / 29,- / 49 + superscript 90) among text tokens."""
    anchors: list[dict] = []
    used: set[int] = set()

    # Pass 1: single-token prices ("49,90", "29,-", "149 kr")
    for i, tok in enumerate(tokens):
        txt = tok["text"].strip()
        if tok["h"] < 0.012:
            continue
        if UNIT_PRICE_RE.search(txt) or PRE_PRICE_RE.search(txt):
            continue
        m_full = PRICE_FULL_RE.match(txt)
        m_dash = PRICE_DASH_RE.match(txt)
        m_kr = PRICE_KR_RE.match(txt)
        price_val: float | None = None
        if m_full:
            price_val = float(f"{m_full.group(1)}.{m_full.group(2)}")
        elif m_dash:
            price_val = float(m_dash.group(1))
        elif m_kr and tok["h"] >= 0.018:
            price_val = float(m_kr.group(1))

        if price_val is not None and 2.0 <= price_val <= 4999.0:
            anchors.append({
                "price": round(price_val, 2),
                "l": tok["l"], "t": tok["t"], "r": tok["r"], "b": tok["b"],
                "cx": tok["cx"], "cy": tok["cy"], "h": tok["h"],
            })
            used.add(i)

    # Pass 2: split integer + superscript øre (e.g. large "49" next to smaller "90")
    ore_indices = [
        i for i, tok in enumerate(tokens)
        if i not in used and PRICE_ORE_RE.match(tok["text"].strip())
    ]
    for i, tok in enumerate(tokens):
        if i in used or tok["h"] < 0.022:
            continue
        m_int = PRICE_INT_RE.match(tok["text"].strip())
        if not m_int:
            continue
        int_val = int(m_int.group(1))
        if not (5 <= int_val <= 1999):
            continue
        for j in ore_indices:
            ot = tokens[j]
            dx = ot["l"] - tok["r"]
            if -0.012 <= dx <= 0.035 and ot["t"] >= tok["t"] - 0.015 and ot["b"] <= tok["b"] + 0.015 and ot["h"] <= tok["h"] * 0.85:
                price_val = float(f"{int_val}.{ot['text'].strip()}")
                anchors.append({
                    "price": round(price_val, 2),
                    "l": tok["l"], "t": min(tok["t"], ot["t"]),
                    "r": ot["r"], "b": max(tok["b"], ot["b"]),
                    "cx": (tok["l"] + ot["r"]) / 2.0,
                    "cy": (min(tok["t"], ot["t"]) + max(tok["b"], ot["b"])) / 2.0,
                    "h": max(tok["h"], ot["h"]),
                })
                used.add(i)
                used.add(j)
                break

    # Pass 3: Norwegian superscript-øre merged by OCR (e.g. "4990" -> 49.90, "19900" -> 199.00)
    for i, tok in enumerate(tokens):
        if i in used or tok["h"] < 0.024:
            continue
        txt = tok["text"].strip()
        if not re.match(r"^\d{4,5}$", txt):
            continue
        if txt.startswith(("19", "20")) and len(txt) == 4 and int(txt) in range(1900, 2099):
            continue
        if txt[-2:] not in {"00", "50", "80", "90", "95"}:
            continue
        price_val = int(txt[:-2]) + int(txt[-2:]) / 100.0
        if 5.0 <= price_val <= 999.95:
            anchors.append({
                "price": round(price_val, 2),
                "l": tok["l"], "t": tok["t"], "r": tok["r"], "b": tok["b"],
                "cx": tok["cx"], "cy": tok["cy"], "h": tok["h"],
            })
            used.add(i)

    return anchors


def _is_price_or_noise(txt: str) -> bool:
    s = txt.strip()
    if len(s) < 3:
        return True
    if not re.search(r"[a-zA-ZæøåÆØÅ]{2,}", s):
        return True
    if PRICE_FULL_RE.match(s) or PRICE_DASH_RE.match(s) or PRICE_KR_RE.match(s):
        return True
    if UNIT_PRICE_RE.search(s) or PRE_PRICE_RE.search(s):
        return True
    if BOILERPLATE_RE.search(s):
        return True
    return False


def _extract_page_local(
    img_path: Path,
    page_num: int,
    pdf_doc: pymupdf.Document | None = None,
) -> list[dict]:
    """Extract priced offers from a single page using PyMuPDF text layer or RapidOCR."""
    tokens: list[dict] = []
    if pdf_doc is not None and (page_num - 1) < len(pdf_doc):
        tokens = _tokens_from_pdf_page(pdf_doc, page_num - 1)
    anchors = _find_price_anchors(tokens) if len(tokens) >= 4 else []
    # If PDF has no usable text layer or outlined price fonts (e.g. KIWI), fall back to OCR
    if not anchors:
        tokens = _tokens_from_ocr_page(img_path)
        anchors = _find_price_anchors(tokens)

    if not tokens:
        return []

    full_text = " ".join(t["text"] for t in tokens)
    if PROMO_PAGE_RE.search(full_text) and len(tokens) < 35:
        return []

    if not anchors:
        return []

    offers: list[dict] = []
    for idx, anc in enumerate(anchors):
        ax, ay = anc["cx"], anc["cy"]

        # Find nearest neighbor anchor to bound this tile cleanly
        near_dx = 0.24
        near_dy = 0.22
        for j, other in enumerate(anchors):
            if j == idx:
                continue
            dx = abs(other["cx"] - ax)
            dy = abs(other["cy"] - ay)
            if dy < 0.14 and dx > 0.05:
                near_dx = min(near_dx, dx * 0.48)
            if dx < 0.16 and dy > 0.05:
                near_dy = min(near_dy, dy * 0.48)

        # Collect nearby heading & metadata tokens around the price anchor
        title_candidates: list[tuple[float, dict]] = []
        pack_str = ""
        unit_price = ""
        pre_price: float | None = None

        for tok in tokens:
            dx = abs(tok["cx"] - ax)
            dy = tok["cy"] - ay
            if dx > max(near_dx, 0.20) or dy < -max(near_dy, 0.18) or dy > 0.12:
                continue
            txt = tok["text"].strip()
            if not pack_str:
                pm = PACK_RE.search(txt)
                if pm:
                    pack_str = pm.group(1).strip()
            if not unit_price:
                um = UNIT_PRICE_RE.search(txt)
                if um:
                    unit_price = um.group(1).strip()
            if pre_price is None:
                prm = PRE_PRICE_RE.search(txt)
                if prm:
                    try:
                        val = float(prm.group(1).replace(",", "."))
                        if val > anc["price"]:
                            pre_price = round(val, 2)
                    except ValueError:
                        pass
            if _is_price_or_noise(txt):
                continue
            dist = ((dx * 1.1) ** 2 + (dy * 1.4) ** 2) ** 0.5
            # Slight preference for text directly above or right next to the price
            if dy <= 0.04:
                dist *= 0.85
            title_candidates.append((dist, tok))

        if not title_candidates:
            continue

        title_candidates.sort(key=lambda x: x[0])
        chosen = [t for _, t in title_candidates[:2]]
        chosen.sort(key=lambda t: (round(t["t"], 2), t["l"]))
        raw_name = " ".join(t["text"] for t in chosen)
        name = clean_heading(raw_name)
        if len(name) < 3:
            continue

        # Construct a clean tile box enclosing the title, price, and product visual area
        all_boxes = chosen + [anc]
        l = min(b["l"] for b in all_boxes) - 0.03
        r = max(b["r"] for b in all_boxes) + 0.03
        t = min(b["t"] for b in all_boxes) - min(0.11, near_dy * 0.55)
        b = max(b["b"] for b in all_boxes) + 0.025
        # Ensure minimum tappable tile size
        if (r - l) < 0.18:
            pad = (0.18 - (r - l)) / 2.0
            l -= pad
            r += pad
        if (b - t) < 0.14:
            t -= (0.14 - (b - t))
        bounds = _normalize_bounds(l, t, r, b)
        if not bounds:
            continue

        amount = "kr/pk"
        low_pack = pack_str.lower()
        if "pr. kg" in low_pack or "pr kg" in low_pack:
            amount = "kr/kg"
        elif "pr. hg" in low_pack or "pr hg" in low_pack:
            amount = "kr/hg"
        elif "pr. stk" in low_pack or "1 stk" in low_pack:
            amount = "kr/stk"

        offers.append({
            "page": page_num,
            "name": name,
            "price": anc["price"],
            "prePrice": pre_price,
            "pack": pack_str or "Se avis",
            "amount": amount,
            "unitPrice": unit_price,
            "offerLabel": "",
            "category": classify_category(name),
            "bounds": bounds,
        })

    # If local fallback found a single offer on a full-page ad, make the whole page tappable
    if len(offers) == 1 and len(anchors) == 1:
        offers[0]["bounds"] = [0.05, 0.06, 0.95, 0.94]

    return offers


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def extract_offers_for_chain(
    chain_id: str,
    flyer_id: str,
    target_dir: Path,
    app_dir: Path,
    page_count: int,
    till_short: str,
    *,
    pdf_path: Path | None = None,
    force: bool = False,
    featured_limit: int = 24,
) -> list[dict]:
    """Extract, crop, and return clickable offers for a chain's current flyer."""
    _load_dotenv()
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    gemini_model = (os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()
    gemini_workers = max(1, int(os.environ.get("GEMINI_WORKERS") or "2"))
    desired_mode = "gemini" if api_key else "local"

    cache_path = target_dir / "hotspots-cache.json"
    raw_offers: list[dict] | None = None
    used_mode = desired_mode

    if not force and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            same_flyer = cached.get("flyer_id") == flyer_id and cached.get("version") == CACHE_VERSION
            # Reuse cache unless we now have GEMINI_API_KEY and the cache was local-only
            if same_flyer and (cached.get("mode") == desired_mode or cached.get("mode") == "gemini"):
                raw_offers = cached.get("offers") or []
                used_mode = cached.get("mode", desired_mode)
        except Exception:
            raw_offers = None

    if raw_offers is None:
        raw_offers = []
        pdf_doc = pymupdf.open(pdf_path) if (pdf_path and pdf_path.exists()) else None
        try:
            if api_key:
                def run_gemini_page(page_num: int) -> list[dict]:
                    img_path = target_dir / f"{page_num:02d}.jpg"
                    if not img_path.exists():
                        return []
                    try:
                        res = _extract_page_gemini(img_path, page_num, api_key, gemini_model)
                        if not res:
                            # Safety net: if Gemini returns empty on a page with visible prices, fall back locally
                            local_res = _extract_page_local(img_path, page_num, pdf_doc)
                            if local_res:
                                return local_res
                        return res
                    except Exception as exc:
                        print(f"    WARNING: {chain_id} p.{page_num} Gemini failed ({exc}); using local fallback.")
                        return _extract_page_local(img_path, page_num, pdf_doc)

                with ThreadPoolExecutor(max_workers=gemini_workers) as pool:
                    for page_offers in pool.map(run_gemini_page, range(1, page_count + 1)):
                        raw_offers.extend(page_offers)
            else:
                for page_num in range(1, page_count + 1):
                    img_path = target_dir / f"{page_num:02d}.jpg"
                    if img_path.exists():
                        raw_offers.extend(_extract_page_local(img_path, page_num, pdf_doc))
        finally:
            if pdf_doc is not None:
                pdf_doc.close()

        # Always run OCR discount detector for any uncovered -XX% / 3-for-2 promos
        ocr_detected = detect_discount_offers_for_chain(
            chain_id,
            target_dir,
            page_count,
            raw_offers,
            catalog_id=flyer_id,
            force=force,
        )
        for det in ocr_detected:
            raw_offers.append({
                "page": det["page"],
                "name": det["name"],
                "price": None,
                "prePrice": None,
                "pack": "Se avis",
                "amount": "",
                "unitPrice": "",
                "offerLabel": det["offerLabel"],
                "category": classify_category(det["name"]),
                "bounds": det["bounds"],
            })

        cache_path.write_text(
            json.dumps(
                {
                    "flyer_id": flyer_id,
                    "mode": used_mode,
                    "version": CACHE_VERSION,
                    "offers": raw_offers,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    # Convert to app schema, dedupe overlapping centers, and crop offer thumbnails
    offers_dir = app_dir / "assets" / "offers"
    offers_dir.mkdir(parents=True, exist_ok=True)
    page_images_cache: dict[int, Image.Image] = {}
    offers_out: list[dict] = []
    seen_ids: set[str] = set()

    for raw in raw_offers:
        page_num = int(raw["page"])
        if not (1 <= page_num <= page_count):
            continue
        bounds = raw["bounds"]
        oid = _stable_offer_id(chain_id, page_num, raw["name"], bounds)
        if oid in seen_ids:
            continue
        seen_ids.add(oid)

        img_rel = f"assets/offers/{oid}.jpg"
        img_path = app_dir / img_rel
        if not img_path.exists() or force:
            page_file = target_dir / f"{page_num:02d}.jpg"
            if page_file.exists():
                if page_num not in page_images_cache:
                    page_images_cache[page_num] = Image.open(page_file)
                pim = page_images_cache[page_num]
                pw, ph = pim.size
                l, t, r, b = bounds
                box = (round(l * pw), round(t * ph), round(r * pw), round(b * ph))
                crop = pim.crop(box)
                crop.thumbnail((420, 420), Image.Resampling.LANCZOS)
                crop.save(img_path, quality=84)

        price = raw.get("price")
        pre_price = raw.get("prePrice")
        label = raw.get("offerLabel") or ""
        if isinstance(pre_price, (int, float)) and pre_price > (price or 0):
            note = f"Førpris {pre_price:,.2f}".replace(",", " ").replace(".", ",") + " kr."
        elif price is None and label:
            note = f"{label} i ukens kundeavis."
        else:
            note = "Pris fra ukens kundeavis."

        entry = {
            "id": oid,
            "chain": chain_id,
            "name": raw["name"],
            "brand": "",
            "pack": raw.get("pack") or "Se avis",
            "price": round(float(price), 2) if price is not None else None,
            "unitPrice": raw.get("unitPrice") or "",
            "category": raw.get("category") or classify_category(raw["name"]),
            "page": page_num,
            "ends": till_short,
            "note": note,
            "amount": raw.get("amount") or ("kr/pk" if price is not None else ""),
            "bounds": bounds,
            "image": img_rel,
        }
        if label:
            entry["offerLabel"] = label
        elif price is None:
            entry["offerLabel"] = "Se tilbud"
        offers_out.append(entry)

    for im in page_images_cache.values():
        im.close()

    offers_out = _dedupe_overlapping_centers(offers_out)

    # Feature up to featured_limit priced offers, prioritizing dinner/produce/basics
    cat_priority = {"dinner": 0, "produce": 1, "basics": 2, "other": 3}
    priced_indices = [i for i, o in enumerate(offers_out) if o["price"] is not None]
    priced_indices.sort(key=lambda i: (cat_priority.get(offers_out[i]["category"], 3), offers_out[i]["page"], i))
    featured_set = set(priced_indices[:featured_limit])
    for i, o in enumerate(offers_out):
        if i not in featured_set:
            o["flyerOnly"] = True

    print(
        f"  {chain_id:12}: mode={used_mode:6} · {page_count:2d} pages, "
        f"{len(offers_out):3d} clickable offers ({len(featured_set)} featured)"
    )
    return offers_out
