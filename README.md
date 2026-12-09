# Matjakta

Weekly grocery flyers (REMA 1000, KIWI, Extra, MENY, SPAR) with tappable products, highlighted offers and a shared shopping list. Plain HTML/JS, no framework. Next step: wrap it as an Android app.

Originally prototyped by Codex; moved here from its scratch folder on 2026-12-09.

## Layout

- `app/` – the app itself (`index.html`, `data.js`, flyer page images in `assets/`, original PDFs in `pdfs/`) plus the data scripts (`fetch-flyers.py`, `prepare-app-data.py`, catalog builders) and the browser tests (`check-*.cjs`).
- `build.py` – copies the app into `dist/`, the deployable static site.

## Commands

```
npm install
npm run build   # app/ -> dist/
npm run serve   # http://127.0.0.1:4319/
npm test        # popup/flyer, zoom and full-app checks (uses installed Google Chrome)
```

The tests open `app/index.html` directly and need Chrome at `C:/Program Files/Google/Chrome/Application/chrome.exe`.
