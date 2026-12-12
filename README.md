# Me on Wheels: Android app project

Everything needed to build the Me on Wheels APK (WebView app + Firebase sync).

## Build (Linux, Java 17+)
Needs network access to dl.google.com (Android SDK download, first build only).

1. Put the Firebase web config in `firebase-config.json`, e.g.
   {"apiKey":"...","authDomain":"...","projectId":"...","storageBucket":"...","messagingSenderId":"...","appId":"..."}
2. `python3 build_app.py firebase-config.json`   (writes assets/index.html with the config)
   Note: build_app.py reads the page from /home/claude/taxi/index.html; copy web-artifact-index.html there first,
   or skip this step if assets/index.html already has the config.
3. `bash build_apk.sh`   (downloads SDK tools on first run, outputs out/Me on Wheels.apk)

Keep `release.keystore` (password meonwheels): app updates must be signed with the same key.

## Layout
- assets/            app page + bundled libs (Firebase, jsPDF, SheetJS)
- android/           manifest, Java (MainActivity WebView, ShareProvider), icons
- web/fb.js          Firebase sync layer source (bundled to assets/lib/fb.js with esbuild)
- build_app.py       converts the Claude artifact page into the app page
- build_apk.sh       aapt2/javac/d8/zipalign/apksigner build, no Gradle
