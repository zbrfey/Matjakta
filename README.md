# Matjakta

Weekly grocery flyers (REMA 1000, KIWI, Extra, MENY, SPAR) with tappable products, highlighted offers and a shared shopping list. Plain HTML/JS, no framework. Next step: wrap it as an Android app.

Originally prototyped by Codex; moved here from its scratch folder on 2026-12-09.

## Layout

- `app/` – the app itself (`index.html`, `data.js`, flyer page images in `assets/`, original PDFs in `pdfs/`) plus the data scripts (`fetch-flyers.py`, `prepare-app-data.py`, catalog builders) and the browser tests (`check-*.cjs`).
- `build.py` – copies the app into `dist/`, the deployable static site.

## Commands

```
npm install
pip install -r requirements.txt
npm run refresh # fetch latest weekly flyers, hotspots, regions, Oda matches -> dist/
npm run build   # app/ -> dist/
npm run serve   # http://127.0.0.1:4319/
npm test        # popup/flyer, zoom and full-app checks (uses installed Google Chrome)
```

The tests open `app/index.html` directly and auto-detect Google Chrome on Windows, Linux, and macOS (or set `CHROME_PATH`).

## Scheduled updates (GitHub Actions & GitHub Pages)

`.github/workflows/update-flyers.yml` automatically refreshes all chains (REMA 1000, KIWI, Extra, MENY, SPAR, Obs, Bunnpris, Joker, Matkroken, plus the 6 regional editions and Oda price matches), runs `npm test`, and deploys `dist/` to GitHub Pages:

- **Daily at 05:00 UTC** (06:00 CET / 07:00 CEST)
- **Sunday at 19:00 UTC** (20:00 CET / 21:00 CEST) when next week's flyers drop
- **Monday at 08:00 UTC** (09:00 CET / 10:00 CEST) catch-up
- Manually anytime via **Actions → Update flyers and deploy → Run workflow**

To enable it on GitHub: push this repository, then go to **Settings → Pages → Build and deployment → Source** and select **GitHub Actions**.

### Push notifications (Firebase Cloud Messaging)

After each deploy, the workflow checks whether any chain published a new weekly flyer compared to the previous live `sources.json`. When new flyers are detected (or when triggered manually with `send_notification`), `scripts/notify-fcm.py` sends an FCM HTTP v1 push to the `weekly_flyers` topic subscribed by the Android app.

To activate push notifications:
1. In Firebase Console (**Project Settings → Service accounts**), click **Generate new private key** to download the service account JSON.
2. In GitHub (**Settings → Secrets and variables → Actions**), add a repository secret named `FIREBASE_SERVICE_ACCOUNT` containing that JSON.

## Android app

`android/` is a small native wrapper: a WebView that serves the built web app from
the APK's assets at `https://appassets.androidplatform.net` (works offline), with the
system share sheet for the shopping list and the back button wired to the web app's
history. Same toolchain as Datovarer's Android app: AGP 9.4.1, Gradle 9.8, compileSdk 37,
Android Studio's bundled JDK.

```
npm run build                      # web app -> dist/ (the APK bundles dist/, minus PDFs)
cd android
./gradlew :app:assembleDebug       # or open android/ in Android Studio and press Run
```

Set `JAVA_HOME` to `C:/Program Files/Android/Android Studio/jbr` when building outside Studio.

## Sharing the shopping list

The share button sends plain text (grouped by store, ☐ per item, rough total) plus a link
`https://<site>/l/#liste=v1.<data>`. The list itself is inside the link after `#`, so no
server stores it and it never reaches one. Opening the link shows the list with a
"Lagre i min liste" button. `app/l/index.html` forwards `/l/` links to the app page;
later, Android App Links can claim `/l/` so the link opens the app when installed.

Two settings at the top of the sharing code in `app/index.html` to fill in later:

- `SHARE_ORIGIN` – the hosted site, e.g. `https://matjakta.no`. Until set, links use the
  current web address, and the Android app (which runs from local files) shares text only.
- `PLAY_URL` – the Google Play listing; when set, recipients without the app see a
  "Hent Matjakta-appen" banner.

## På nett (online shops)

"På nett" is shown as one more store next to the chains. Its offers come from Datohylla's
catalog: `npm run online` (needs `../Datovarer/web`, or set `DATOHYLLA_WEB`) writes
`app/online.js` and `app/online/*.webp`, then `npm run build` copies them to `dist/`.
Affiliate offers come first (links made by Datohylla's own `affiliateForOffer`), then the
biggest discounts; at most a fifth of the feed per shop, and never products without an image.
Affiliate links are marked "Annonse" and open with `rel="sponsored"`.

The shops publish no flyers of their own (only Natur has a Christmas PDF), so `npm run online`
also renders **Nettavisa** with `scripts/render-online-avis.cjs`: a cover with the best deal
from four shops, one page per shop with at least 4 offers (partners first, 12 per page) and
"Flere nettbutikker" pages for the rest. Pages are JPEGs in `app/online/pages/`, and each placed
offer gets `page` + `bounds`, so it opens in the normal reader with tappable products.

### Shops' own catalogs

When a shop does publish a catalog, it is shown as its own paper next to the chains:
`npm run catalog -- natur path/to/julekatalog-2026.pdf` (needs `pip install pymupdf`) renders
the pages to `app/catalogs/natur/`, finds each product tile (a link area with a price on the
page), crops its photo and writes `app/catalogs.js`. The products join "På nett" under the shop
(links get the shop's affiliate parameter) and carry `paper` + `page` + `bounds`, so they are
tappable in the catalog. A product printed on two pages is listed once (`repeat`). A catalog
disappears by itself after its `validUntil` date. New papers start switched on, also for
users whose store choices were saved before the paper existed.
