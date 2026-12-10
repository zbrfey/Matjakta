/**
 * Export a small "På nett" feed for Matjakta from Datohylla's catalog.
 *
 * Run from the Datohylla web folder so its own affiliate and store code is reused:
 *   npm run online   (see package.json; DATOHYLLA_WEB overrides the location)
 *
 * Writes app/online.js (window.MATJAKTA_ONLINE) and app/online/<image>.webp.
 * Affiliate offers come first, then the biggest discounts. Products without a real
 * image are never included.
 */
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const matjakta = resolve(here, "..");
const web = resolve(process.env.DATOHYLLA_WEB ?? join(matjakta, "..", "Datovarer", "web"));
const LIMIT = Number(process.env.ONLINE_LIMIT ?? 160);

type Offer = {
  storeId: string; price: number; ordinaryPrice?: number; url: string; bestBefore?: string;
  inStock?: boolean; sourceId?: string; lastSeen?: string;
};
type Product = {
  id: string; name: string; brand?: string; category: string; sizeLabel?: string;
  image?: string; offers: Offer[]; expiredAt?: string;
};

const { affiliateForOffer } = await import(pathToFileURL(join(web, "src/data/affiliate-links.ts")).href);
const { storeById } = await import(pathToFileURL(join(web, "src/data/stores.ts")).href);

// Datohylla categories -> Matjakta's chips (others show under "Alle").
const CATEGORY: Record<string, string> = {
  middag: "dinner", kjott: "dinner",
  meieri: "basics", palegg: "basics", dagligvarer: "basics", torrvarer: "basics", bakevarer: "basics",
  hermetikk: "basics", saus: "basics", krydder: "basics", kaffe: "basics", bulk: "basics", drikke: "basics",
  frukt: "produce",
};

const catalog = JSON.parse(readFileSync(join(web, "data/catalog.listed.json"), "utf8"));
const candidates = [];
for (const p of catalog.products as Product[]) {
  if (p.expiredAt || !p.image || !p.image.startsWith("/catalog/")) continue;
  const img320 = join(web, "public", p.image.replace(/-\d+\.webp$/, "-320.webp"));
  if (!existsSync(img320)) continue;
  for (const o of p.offers) {
    const store = storeById[o.storeId];
    if (!store || o.inStock === false || !(o.price > 0)) continue;
    const before = o.ordinaryPrice && o.ordinaryPrice > o.price ? o.ordinaryPrice : undefined;
    const affiliate = affiliateForOffer(o);
    const off = before ? 1 - o.price / before : 0;
    if (!affiliate && off < 0.15) continue; // without a deal, only show real discounts
    candidates.push({ p, o, store, before, off, url: affiliate?.trackingUrl ?? o.url, affiliate: !!affiliate, img320 });
  }
}
candidates.sort((a, b) => Number(b.affiliate) - Number(a.affiliate) || b.off - a.off);

// One offer per product, and keep any one shop from filling the whole feed.
const perShop = new Map<string, number>();
const seen = new Set<string>();
const picked = [];
for (const c of candidates) {
  if (picked.length >= LIMIT) break;
  if (seen.has(c.p.id) || (perShop.get(c.o.storeId) ?? 0) >= Math.ceil(LIMIT / 5)) continue;
  seen.add(c.p.id);
  perShop.set(c.o.storeId, (perShop.get(c.o.storeId) ?? 0) + 1);
  picked.push(c);
}

const outDir = join(matjakta, "app", "online");
if (existsSync(outDir)) rmSync(outDir, { recursive: true });
mkdirSync(outDir, { recursive: true });
const shops: Record<string, { name: string; shipping: string; focus: string; partner: boolean }> = {};
const items = picked.map(({ p, o, store, before, url, affiliate, img320 }) => {
  const file = img320.split(/[\\/]/).pop()!;
  copyFileSync(img320, join(outDir, file));
  shops[o.storeId] = { name: store.name, shipping: store.shipping ?? "", focus: store.focus ?? "", partner: !!store.affiliate };
  return {
    // Short, stable id: it travels in shared-list links.
    id: `n-${createHash("sha1").update(p.id).digest("base64url").slice(0, 8)}`,
    shop: o.storeId,
    name: p.name,
    brand: p.brand ?? "",
    pack: p.sizeLabel ?? "",
    price: Math.round(o.price * 100) / 100,
    ...(before ? { before: Math.round(before * 100) / 100 } : {}),
    ...(o.bestBefore ? { bestBefore: o.bestBefore } : {}),
    category: CATEGORY[p.category] ?? "other",
    image: `online/${file}`,
    url,
    affiliate,
  };
});

const feed = { retrieved: String(catalog.scrapedAt ?? "").slice(0, 10), shops, items };
writeFileSync(join(matjakta, "app", "online.js"), `window.MATJAKTA_ONLINE = ${JSON.stringify(feed)};\n`);
console.log(JSON.stringify({
  items: items.length, affiliate: items.filter((i) => i.affiliate).length,
  shops: Object.keys(shops).length, images: readdirSync(outDir).length,
}));
