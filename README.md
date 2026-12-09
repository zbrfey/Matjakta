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
