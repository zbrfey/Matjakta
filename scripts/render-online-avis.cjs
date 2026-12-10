/**
 * Render the "Nettavisa" flyer for the På nett feed: real flyer pages (JPEG, 1400×2080)
 * with tappable products, shown in the same reader as the chains' flyers.
 *
 *   node scripts/render-online-avis.cjs      (run by `npm run online` after the export)
 *
 * Reads app/online.js, writes app/online/pages/NN.jpg and adds `avis` plus each placed
 * item's `page` and `bounds` (fractions of the page, like the chains' offers) to online.js.
 */
const { chromium } = require('playwright-core');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const app = path.join(__dirname, '..', 'app');
const feedFile = path.join(app, 'online.js');
const pagesDir = path.join(app, 'online', 'pages');
const W = 1400, H = 2080, PER_PAGE = 12, HERO = 4, MIN_OWN_PAGE = 4;
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const feed = JSON.parse(fs.readFileSync(feedFile, 'utf8').replace(/^window\.MATJAKTA_ONLINE = /, '').replace(/;\s*$/, ''));
for (const item of feed.items) { delete item.page; delete item.bounds; }

const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const off = (i) => (i.before ? Math.round((1 - i.price / i.before) * 100) : 0);
const kr = (v) => v.toLocaleString('nb-NO', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const priceTag = (v) => { const [a, b] = kr(v).split(','); return `${a}<sup>${b}</sup>`; };
const day = (iso, opts) => new Date(iso + 'T12:00:00').toLocaleDateString('nb-NO', opts);
const PALETTE = ['#197144', '#0b5cad', '#b0122b', '#6b3fa0', '#c25e00', '#00777a', '#8a4b2a', '#2f4f9e'];
const shopColor = (id) => PALETTE[[...id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % PALETTE.length];

// ---- plan the pages --------------------------------------------------------------
const byDeal = (a, b) => off(b) - off(a) || a.price - b.price;
const items = [...feed.items].sort(byDeal);
// Cover: the biggest deals, one per shop, partners first.
const hero = [];
for (const item of [...items].sort((a, b) => Number(b.affiliate) - Number(a.affiliate) || byDeal(a, b))) {
  if (hero.length < HERO && !hero.some((h) => h.shop === item.shop) && item.before) hero.push(item);
}
const rest = items.filter((i) => !hero.includes(i));
const shopIds = [...new Set(rest.map((i) => i.shop))];
const shopItems = Object.fromEntries(shopIds.map((id) => [id, rest.filter((i) => i.shop === id)]));
// Partners first, then by how much they have on offer.
shopIds.sort((a, b) => Number(feed.shops[b].partner) - Number(feed.shops[a].partner) || shopItems[b].length - shopItems[a].length);
const pages = [{ kind: 'cover', items: hero }];
const small = [];
for (const id of shopIds) {
  if (shopItems[id].length >= MIN_OWN_PAGE) pages.push({ kind: 'shop', shop: id, items: shopItems[id].slice(0, PER_PAGE) });
  else small.push(...shopItems[id]);
}
for (let i = 0; i < small.length; i += PER_PAGE) pages.push({ kind: 'mixed', items: small.slice(i, i + PER_PAGE) });

// ---- page markup -----------------------------------------------------------------
const updated = feed.retrieved ? day(feed.retrieved, { day: 'numeric', month: 'long' }) : '';
const shopCount = Object.keys(feed.shops).length;
const css = `
*{box-sizing:border-box;margin:0;padding:0}
body{width:${W}px;font-family:Inter,"Segoe UI",Arial,sans-serif;color:#17201b;background:#fff}
.page{width:${W}px;height:${H}px;position:relative;overflow:hidden;background:#f4f1ea;display:flex;flex-direction:column}
.brand{font-weight:900;letter-spacing:-2px}
.ad{position:absolute;top:34px;right:40px;background:rgba(255,255,255,.92);color:#17201b;font-size:22px;font-weight:800;letter-spacing:2px;padding:8px 16px;border-radius:30px}
.head{padding:56px 56px 40px;color:#fff;position:relative}
.head h1{font-size:96px;line-height:.95;font-weight:900;letter-spacing:-3px}
.head p{font-size:30px;margin-top:16px;opacity:.95;max-width:1100px;line-height:1.25}
.head .ship{display:inline-block;margin-top:18px;background:rgba(0,0,0,.22);padding:10px 18px;border-radius:12px;font-size:26px;font-weight:650}
.grid{flex:1;min-height:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(4,minmax(0,1fr));gap:22px;padding:34px 40px}
.tile{min-height:0;background:#fff;border-radius:22px;position:relative;display:flex;flex-direction:column;padding:18px 20px 16px;box-shadow:0 3px 0 rgba(0,0,0,.06);overflow:hidden}
.tile .img{flex:1;min-height:0;position:relative}
.tile img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
.burst{position:absolute;top:14px;left:14px;width:104px;height:104px;border-radius:50%;background:#e3001b;color:#fff;font-weight:900;font-size:36px;display:flex;align-items:center;justify-content:center;letter-spacing:-1px;transform:rotate(-12deg);z-index:2}
.name{font-size:25px;font-weight:750;line-height:1.18;height:59px;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;margin-top:10px}
.meta{font-size:20px;color:#5b6660;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row{display:flex;align-items:flex-end;justify-content:space-between;margin-top:10px;gap:8px}
.tag{background:#ffd400;color:#111;font-weight:900;font-size:62px;line-height:1;padding:6px 14px 4px;border-radius:12px;letter-spacing:-2px;white-space:nowrap}
.tag sup{font-size:30px;vertical-align:top;position:relative;top:6px;margin-left:2px}
.before{font-size:22px;color:#5b6660;text-align:right;line-height:1.2}
.before s{font-weight:700}
.shopname{margin-top:10px;font-size:19px;font-weight:800;text-transform:uppercase;letter-spacing:1px}
.foot{height:76px;display:flex;align-items:center;justify-content:space-between;padding:0 44px;font-size:21px;color:#5b6660;border-top:2px solid #e4dfd3;background:#fff}
.foot .brand{font-size:34px;color:#197144}
.cover{background:#197144}
.cover .head{padding:70px 60px 30px}
.cover .head h1{font-size:180px;letter-spacing:-7px}
.cover .head p{font-size:40px}
.cover .grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:28px;padding:30px 50px 40px}
.cover .tile{padding:26px 28px 22px}
.cover .burst{width:150px;height:150px;font-size:52px}
.cover .name{font-size:34px;height:80px}
.cover .tag{font-size:92px}
.cover .tag sup{font-size:42px;top:10px}
.cover .meta{font-size:24px}
.cover .shops{color:#fff;padding:0 60px 40px;font-size:26px;line-height:1.5;opacity:.95}
`;
function tile(i, { shopLabel = false } = {}) {
  const shop = feed.shops[i.shop];
  const meta = [i.brand, i.pack].filter(Boolean).join(' · ');
  return `<div class="tile" data-id="${esc(i.id)}">${off(i) ? `<div class="burst">−${off(i)}%</div>` : ''}
    <div class="img"><img src="../../${esc(i.image)}" alt=""></div>
    ${shopLabel ? `<div class="shopname" style="color:${shopColor(i.shop)}">${esc(shop.name)}</div>` : ''}
    <div class="name"${shopLabel ? ' style="margin-top:2px"' : ''}>${esc(i.name)}</div>${meta ? `<div class="meta">${esc(meta)}</div>` : ''}
    <div class="row"><div class="tag">${priceTag(i.price)}</div><div class="before">${i.before ? `Før <s>${kr(i.before)}</s>` : ''}${i.bestBefore ? `<br>Best før ${day(i.bestBefore, { day: 'numeric', month: 'short', year: '2-digit' })}` : ''}</div></div></div>`;
}
const foot = (n) => `<div class="foot"><span class="brand">matjakta</span><span>Priser fra nettbutikkene ${esc(updated)}. Frakt kommer i tillegg.</span><span>Side ${n} av ${pages.length}</span></div>`;
function pageHTML(p, n) {
  const hasAd = p.items.some((i) => i.affiliate);
  const ad = hasAd ? '<div class="ad">ANNONSE</div>' : '';
  if (p.kind === 'cover') {
    const names = Object.values(feed.shops).map((s) => s.name);
    return `<section class="page cover">${ad}<div class="head"><h1 class="brand">Nettavisa</h1><p>Ukens beste kupp fra ${shopCount} nettbutikker · levert hjem eller til hentested</p></div>
      <div class="grid">${p.items.map((i) => tile(i, { shopLabel: true })).join('')}</div>
      <div class="shops">${esc(names.join(' · '))}</div>${foot(n)}</section>`;
  }
  if (p.kind === 'shop') {
    const s = feed.shops[p.shop];
    return `<section class="page">${ad}<div class="head" style="background:${shopColor(p.shop)}"><h1>${esc(s.name)}</h1>${s.focus ? `<p>${esc(s.focus)}</p>` : ''}${s.shipping ? `<span class="ship">🚚 ${esc(s.shipping)}</span>` : ''}</div>
      <div class="grid">${p.items.map((i) => tile(i)).join('')}</div>${foot(n)}</section>`;
  }
  return `<section class="page">${ad}<div class="head" style="background:#17201b"><h1>Flere nettbutikker</h1><p>Gode kupp fra mindre butikker. Frakt og levering står hos hver butikk.</p></div>
    <div class="grid">${p.items.map((i) => tile(i, { shopLabel: true })).join('')}</div>${foot(n)}</section>`;
}

// ---- render ----------------------------------------------------------------------
(async () => {
  fs.rmSync(pagesDir, { recursive: true, force: true });
  fs.mkdirSync(pagesDir, { recursive: true });
  const htmlFile = path.join(pagesDir, '_render.html');
  const browser = await chromium.launch({ headless: true, executablePath: CHROME });
  try {
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    for (const [index, p] of pages.entries()) {
      const n = index + 1;
      fs.writeFileSync(htmlFile, `<!doctype html><html lang="nb"><meta charset="utf-8"><style>${css}</style><body>${pageHTML(p, n)}</body></html>`);
      await page.goto(pathToFileURL(htmlFile).href);
      await page.evaluate(() => Promise.all([...document.images].map((img) => img.decode().catch(() => {}))));
      const rects = await page.$$eval('.tile', (tiles) => tiles.map((t) => { const r = t.getBoundingClientRect(); return { id: t.dataset.id, l: r.left, t: r.top, r: r.right, b: r.bottom }; }));
      for (const rect of rects) {
        const item = feed.items.find((i) => i.id === rect.id);
        item.page = n;
        item.bounds = [rect.l / W, rect.t / H, rect.r / W, rect.b / H].map((v) => Math.round(v * 10000) / 10000);
      }
      await page.screenshot({ path: path.join(pagesDir, `${String(n).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 84, clip: { x: 0, y: 0, width: W, height: H } });
    }
  } finally {
    await browser.close();
    fs.rmSync(htmlFile, { force: true });
  }
  feed.avis = { title: 'Nettavisa', pages: pages.length, size: [W, H], path: 'online/pages/' };
  fs.writeFileSync(feedFile, `window.MATJAKTA_ONLINE = ${JSON.stringify(feed)};\n`);
  console.log(JSON.stringify({ pages: pages.length, placed: feed.items.filter((i) => i.page).length, of: feed.items.length, kinds: pages.map((p) => p.kind === 'shop' ? feed.shops[p.shop].name : p.kind) }));
})().catch((error) => { console.error(error); process.exit(1); });
