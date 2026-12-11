# Gapsken Tech — Home

Portfolio site for apps built by Gapsken Tech, published with GitHub Pages at
**https://gapsken-tech.github.io/home/**.

Every app gets its own pages, generated from one data file:

| Page | URL |
| --- | --- |
| App details | `/home/apps/<slug>/` |
| Privacy policy (use for Google Play) | `/home/apps/<slug>/privacy-policy/` |
| Terms & conditions | `/home/apps/<slug>/terms/` |

## Project layout

```
content/apps.json   # site settings + every app (the only file you normally edit)
src/assets/         # CSS, JS (3D hero), brand logos, app icons
  img/mark.svg                  # cyan slanted bar over a chevron "7" (from tools/src-art/mark.png)
  img/wordmark.svg              # GAPSKEN, traced from tools/src-art/wordmark.png
  img/logo-on-dark.svg          # horizontal lockup, dark backgrounds
  img/logo-on-light.svg         # horizontal lockup, light backgrounds
  img/logo-stacked-on-*.svg     # mark above wordmark
  img/logo.svg                  # favicon / app-icon tile
tools/trace_wordmark.py  # re-traces the wordmark PNG into wordmark.svg (needs Pillow)
tools/logo.py       # regenerates the mark, lockups and favicon (python3 tools/logo.py)
build.py            # generates the site into docs/
docs/               # generated output served by GitHub Pages; do not edit by hand
```

Requires only Python 3 (no packages).

## Add a new app

1. Add an entry to the `apps` array in `content/apps.json`:

   ```json
   {
     "slug": "my-new-app",
     "name": "My New App",
     "tagline": "One-line pitch.",
     "description": "A short paragraph about the app.",
     "category": "Tools",
     "platforms": ["Android"],
     "status": "Available",
     "colors": ["#22d3ee", "#7c5cff"],
     "playStoreUrl": "https://play.google.com/store/apps/details?id=...",
     "features": ["Feature one", "Feature two"],
     "privacy": {
       "effectiveDate": "2026-12-03",
       "dataCollected": [],
       "permissions": [{ "name": "Camera", "purpose": "To take photos." }],
       "thirdParties": []
     },
     "terms": { "effectiveDate": "2026-12-03" }
   }
   ```

2. Optionally, add a 512×512 icon at `src/assets/img/apps/<slug>.png`. Without one, a gradient icon is generated.
3. Run `python3 build.py` and commit both `content/` and `docs/`.

The landing page, 3D scene (one orbiting satellite per app), legal table, footer and sitemap update automatically.

### Privacy policy fields

These must match what the app actually does and what you declare in the Play Console **Data safety** form.

- `dataCollected`: `[{ "type": "Crash logs", "purpose": "..." }]`. Leave it empty if the app collects nothing.
- `permissions`: every sensitive Android permission the app requests, with its purpose.
- `thirdParties`: SDKs such as AdMob, Firebase Analytics or Crashlytics: `[{ "name": "...", "purpose": "...", "policyUrl": "..." }]`.
- `retentionNotes` (optional): `["..."]` extra paragraphs for the *Data retention and deletion* section.
- `extraSections` (optional, also on `terms`): `[{ "heading": "...", "paragraphs": ["..."] }]` for app-specific clauses.
- `terms.governingLaw` (optional): for example `"India"`.

When you change a policy, update its `effectiveDate`.

## Preview locally

```bash
python3 build.py
```

```bash
python3 -m http.server 8765 --directory docs
```

Then open http://localhost:8765.

## GitHub Pages setup (one time)

Repository **Settings → Pages → Build and deployment**: Source *Deploy from a branch*, Branch `main`, folder `/docs`.
