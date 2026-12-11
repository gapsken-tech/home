#!/usr/bin/env python3
"""Generate the static GitHub Pages site in docs/ from content/apps.json.

Usage: python3 build.py
"""
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from html import escape as e
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content" / "apps.json"
ASSETS = ROOT / "src" / "assets"
OUT = ROOT / "docs"

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_APP_FIELDS = ["slug", "name", "tagline", "description", "category",
                       "platforms", "status", "colors", "features", "privacy", "terms"]
THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"


def asset_version():
    """Short content hash of the CSS and JS, appended to their URLs so browsers fetch new copies."""
    h = hashlib.sha256()
    for f in sorted((ROOT / "src" / "assets").glob("*/*.*")):
        if f.suffix in (".css", ".js"):
            h.update(f.read_bytes())
    return h.hexdigest()[:10]


V = asset_version()

warnings = []


def fail(msg):
    sys.exit(f"error: {msg}")


def load():
    data = json.loads(CONTENT.read_text(encoding="utf-8"))
    site, apps = data["site"], data["apps"]
    seen = set()
    for app in apps:
        missing = [f for f in REQUIRED_APP_FIELDS if f not in app]
        if missing:
            fail(f"app {app.get('slug', '?')} is missing fields: {', '.join(missing)}")
        if not SLUG_RE.match(app["slug"]):
            fail(f"slug '{app['slug']}' must be lowercase letters, digits and hyphens")
        if app["slug"] in seen:
            fail(f"duplicate slug '{app['slug']}'")
        seen.add(app["slug"])
        for key in ("privacy", "terms"):
            d = app[key].get("effectiveDate", "")
            try:
                date.fromisoformat(d)
            except ValueError:
                fail(f"{app['slug']}: {key}.effectiveDate must be YYYY-MM-DD (got '{d}')")
    if not site.get("contactEmail"):
        warnings.append("site.contactEmail is empty: legal pages will point to GitHub issues. "
                        "Google Play expects a contact email in privacy policies.")
    return site, apps


def human_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def prefix(depth):
    return "../" * depth if depth else "./"


def app_icon(app, p, size=64):
    for ext in ("png", "svg", "webp"):
        if (ASSETS / "img" / "apps" / f"{app['slug']}.{ext}").exists():
            return (f'<img class="app-icon" src="{p}assets/img/apps/{app["slug"]}.{ext}" '
                    f'width="{size}" height="{size}" alt="{e(app["name"])} icon">')
    c1, c2 = app["colors"][0], app["colors"][-1]
    gid = f"g-{app['slug']}"
    return (f'<svg class="app-icon" width="{size}" height="{size}" viewBox="0 0 64 64" role="img" '
            f'aria-label="{e(app["name"])} icon"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{e(c1)}"/><stop offset="1" stop-color="{e(c2)}"/></linearGradient></defs>'
            f'<rect width="64" height="64" rx="16" fill="url(#{gid})"/>'
            f'<text x="32" y="42" text-anchor="middle" font-family="Plus Jakarta Sans, system-ui, sans-serif" '
            f'font-size="28" font-weight="700" fill="#fff">{e(app["name"][0].upper())}</text></svg>')


_svg_ids = iter(range(1, 10**6))


def inline_svg(name, cls):
    svg = (ASSETS / "img" / f"{name}.svg").read_text(encoding="utf-8").strip()
    svg = svg.replace(' role="img" aria-label="Gapsken"', "").replace('fill="#F4F4F8"', 'fill="currentColor"').replace('fill="#F5F7FA"', 'fill="currentColor"')
    # Gradient ids must stay unique when the same SVG is inlined more than once on a page.
    svg = svg.replace("gk-", f"gk{next(_svg_ids)}-")
    return svg.replace("<svg ", f'<svg class="{cls}" aria-hidden="true" focusable="false" ', 1)


def sun(orbit_html=""):
    """The hero centrepiece: GAPSKEN engraved into a glowing sun, at the centre of a 3D
    solar system whose planets are the apps (see orbits())."""
    svg = (ASSETS / "img" / "wordmark.svg").read_text(encoding="utf-8")
    vb = re.search(r'viewBox="([^"]+)"', svg).group(1)
    d = re.search(r' d="([^"]+)"', svg).group(1)
    # Engraving: the letters are cut below the surface, so with light from the top left the
    # upper-left inner walls fall into shadow and the lower-right walls catch the light.
    engraved = (
        f'<svg class="engraved" viewBox="{vb}" aria-hidden="true" focusable="false"><defs>'
        f'<linearGradient id="eg-floor" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="#0a2463"/><stop offset="1" stop-color="#12378a"/></linearGradient>'
        f'<filter id="eg-cut" x="-5%" y="-20%" width="110%" height="140%">'
        f'<feOffset in="SourceAlpha" dx="2.6" dy="3.4" result="sh"/>'
        f'<feComposite in="SourceAlpha" in2="sh" operator="out" result="shEdge"/>'
        f'<feGaussianBlur in="shEdge" stdDeviation="1.1" result="shBlur"/>'
        f'<feFlood flood-color="#020a2a" flood-opacity=".95"/>'
        f'<feComposite in2="shBlur" operator="in" result="shadow"/>'
        f'<feOffset in="SourceAlpha" dx="-1.6" dy="-2" result="hi"/>'
        f'<feComposite in="SourceAlpha" in2="hi" operator="out" result="hiEdge"/>'
        f'<feGaussianBlur in="hiEdge" stdDeviation=".6" result="hiBlur"/>'
        f'<feFlood flood-color="#bfe9ff" flood-opacity=".85"/>'
        f'<feComposite in2="hiBlur" operator="in" result="light"/>'
        f'<feOffset in="SourceAlpha" dx="0" dy="1.6" result="rimOff"/>'
        f'<feComposite in="rimOff" in2="SourceAlpha" operator="out" result="rimEdge"/>'
        f'<feFlood flood-color="#bfe9ff" flood-opacity=".55"/>'
        f'<feComposite in2="rimEdge" operator="in" result="rim"/>'
        f'<feMerge><feMergeNode in="rim"/><feMergeNode in="SourceGraphic"/>'
        f'<feMergeNode in="shadow"/><feMergeNode in="light"/></feMerge></filter></defs>'
        f'<path fill="url(#eg-floor)" filter="url(#eg-cut)" d="{d}"/></svg>')
    sun = ('<span class="sun" aria-hidden="true"><span class="sun-corona"></span>'
           f'<span class="sun-disc"><span class="sun-surface"></span>{engraved}</span></span>')
    return f'<span class="scene3d">{sun}{orbit_html}</span>'


ROCK_SHAPES = 3  # asteroid outline variants for the belt in style.css


def orbits(apps, p):
    """Apps as planets orbiting the GAPSKEN sun: each app icon is shaded into a sphere whose lit
    side always faces the sun. They share the sun's 3D space, so each passes in front of it and
    then behind it. Up to three orbits; more apps share them. An asteroid belt adds texture."""
    rings = min(3, len(apps))
    if not rings:
        return ""

    per_ring = [apps[k::rings] for k in range(rings)]
    html = []
    for k, ring_apps in enumerate(per_ring):
        sats = []
        for j, app in enumerate(ring_apps):
            phase = (j / len(ring_apps) + k * 0.37) % 1
            sats.append(
                f'<span class="sat-spin" style="--p:{phase:.3f}"><span class="sat-arm">'
                f'<a class="sat" href="{p}apps/{app["slug"]}/" tabindex="-1" title="{e(app["name"])}" '
                f'style="{app_vars(app)}">'
                f'<span class="sat-body"><span class="planet">{app_icon(app, p, 64)}'
                f'<span class="planet-shade"></span></span></span>'
                f'</a></span></span>')
        html.append(f'<span class="orbit" style="--k:{k}">{"".join(sats)}</span>')

    # Decorative asteroid belt between the first two orbits.
    belt = "".join(
        f'<span class="sat-spin" style="--p:{(n / 11 + (n % 3) * .013):.3f}"><span class="sat-arm">'
        f'<span class="sat pebble-wrap"><span class="pebble rock-{n % ROCK_SHAPES}" '
        f'style="--z:{4 + (n * 7) % 7}px"></span></span></span></span>'
        for n in range(11))
    html.append(f'<span class="orbit belt" style="--k:.55">{belt}</span>')
    return f'<span class="orbits" aria-hidden="true">{"".join(html)}</span>'


def brand_link(p):
    return (f'<a class="brand" href="{p}" aria-label="Gapsken Tech home">'
            f'{inline_svg("mark", "brand-mark")}{inline_svg("wordmark", "wordmark")}</a>')


def contact_html(site):
    if site.get("contactEmail"):
        em = e(site["contactEmail"])
        return f'<a href="mailto:{em}">{em}</a>'
    return f'<a href="{e(site["repoUrl"])}/issues" rel="noopener">our GitHub issues page</a>'


def app_vars(app):
    c1, c2 = app["colors"][0], app["colors"][-1]
    return f'--c1:{e(c1)};--c2:{e(c2)}'


def layout(site, apps, *, title, description, body, depth, path, scripts="", body_class=""):
    p = prefix(depth)
    canonical = f"{site['url']}/{path}"
    full_title = f"{title} | {site['name']}" if title != site["name"] else site["name"]
    legal_links = "".join(
        f'<li><a href="{p}apps/{a["slug"]}/privacy-policy/">{e(a["name"])} Privacy</a></li>' for a in apps)
    app_links = "".join(f'<li><a href="{p}apps/{a["slug"]}/">{e(a["name"])}</a></li>' for a in apps)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta name="theme-color" content="#07070d">
<link rel="icon" href="{p}assets/img/logo.svg?v=2" type="image/svg+xml">
<link rel="icon" href="{p}assets/img/favicon-32.png?v=2" type="image/png" sizes="32x32">
<link rel="icon" href="{p}assets/img/favicon-192.png?v=2" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="{p}assets/img/apple-touch-icon.png?v=2">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Exo+2:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{p}assets/css/style.css?v={V}">
</head>
<body class="{body_class}">
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  {brand_link(p)}
  <nav aria-label="Main">
    <a href="{p}#apps">Apps</a>
    <a href="{p}#about">About</a>
    <a href="{p}#legal">Legal</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="footer-grid">
    <div>
      {brand_link(p)}
      <p class="muted">{e(site["tagline"])}</p>
    </div>
    <div><h2>Apps</h2><ul>{app_links}</ul></div>
    <div><h2>Legal</h2><ul>{legal_links}<li><a href="{p}#legal">All policies</a></li></ul></div>
  </div>
  <p class="muted small">&copy; <span data-year>{date.today().year}</span> {e(site["name"])}. All rights reserved.</p>
</footer>
<script src="{p}assets/js/site.js?v={V}" defer></script>
{scripts}
</body>
</html>
"""


# ---------- Home ----------

def app_card(app, p):
    status_cls = "live" if app["status"].lower() == "available" else "soon"
    chips = "".join(f'<li>{e(x)}</li>' for x in app["platforms"])
    play = (f'<a class="btn btn-small btn-ghost" href="{e(app["playStoreUrl"])}" rel="noopener">Google Play</a>'
            if app.get("playStoreUrl") else "")
    return f"""<article class="app-card" style="{app_vars(app)}" data-tilt>
  <div class="app-card-glow" aria-hidden="true"></div>
  <div class="app-card-top">
    {app_icon(app, p)}
    <span class="status status-{status_cls}">{e(app["status"])}</span>
  </div>
  <h3><a href="{p}apps/{app["slug"]}/">{e(app["name"])}</a></h3>
  <p class="app-category">{e(app["category"])}</p>
  <p>{e(app["tagline"])}</p>
  <ul class="chips" aria-label="Platforms">{chips}</ul>
  <div class="app-card-actions">
    <a class="btn btn-small" href="{p}apps/{app["slug"]}/">View app</a>
    {play}
    <a class="btn btn-small btn-ghost" href="{p}apps/{app["slug"]}/privacy-policy/">Privacy</a>
  </div>
</article>"""


def legal_rows(site, apps, p):
    rows = []
    for a in apps:
        priv = f"{site['url']}/apps/{a['slug']}/privacy-policy/"
        terms = f"{site['url']}/apps/{a['slug']}/terms/"
        rows.append(f"""<tr>
  <th scope="row"><span class="legal-app">{app_icon(a, p, 32)}{e(a["name"])}</span></th>
  <td data-label="Privacy Policy"><a href="{p}apps/{a["slug"]}/privacy-policy/">Privacy Policy</a>
    <button class="copy" type="button" data-copy="{e(priv)}" aria-label="Copy {e(a["name"])} privacy policy URL">Copy URL</button></td>
  <td data-label="Terms"><a href="{p}apps/{a["slug"]}/terms/">Terms &amp; Conditions</a>
    <button class="copy" type="button" data-copy="{e(terms)}" aria-label="Copy {e(a["name"])} terms URL">Copy URL</button></td>
</tr>""")
    return "\n".join(rows)


def build_home(site, apps):
    p = prefix(0)
    cards = "\n".join(app_card(a, p) for a in apps)
    platforms = sorted({pl for a in apps for pl in a["platforms"]})
    body = f"""<section class="hero" aria-labelledby="hero-title">
  <canvas id="hero-canvas" aria-hidden="true"></canvas>
  <div class="hero-content">
    <h1 id="hero-title" class="hero-title" aria-label="{e(site["name"])}"><span class="hero-wordmark">{sun(orbit_html=orbits(apps, p))}</span></h1>
    <p class="hero-tagline">{e(site["tagline"])}</p>
    <div class="hero-actions">
      <a class="btn" href="#apps">Explore our apps</a>
      <a class="btn btn-ghost" href="#legal">Privacy &amp; terms</a>
    </div>
    <dl class="hero-stats">
      <div><dt>Apps</dt><dd>{len(apps)}</dd></div>
      <div><dt>Platforms</dt><dd>{e(", ".join(platforms))}</dd></div>
    </dl>
  </div>
  <a class="scroll-cue" href="#apps" aria-label="Scroll to apps"><span></span></a>
</section>

<section id="apps" class="section">
  <div class="section-head">
    <p class="eyebrow">Portfolio</p>
    <h2>Our apps</h2>
    <p class="muted">Each app is small, focused and respectful of your privacy.</p>
  </div>
  <div class="app-grid">
{cards}
  </div>
</section>

<section id="about" class="section about">
  <div class="about-grid">
    <div>
      <p class="eyebrow">About</p>
      <h2>Built with care</h2>
    </div>
    <div class="about-points">
      <div><h3>Privacy first</h3><p class="muted">Our apps keep your data on your device wherever possible. No accounts, no unnecessary tracking.</p></div>
      <div><h3>Simple by design</h3><p class="muted">Every app does one job well, with a clean interface that stays out of your way.</p></div>
      <div><h3>Always improving</h3><p class="muted">We keep refining our apps and adding new ones to the Gapsken Tech family.</p></div>
    </div>
  </div>
</section>

<section id="legal" class="section">
  <div class="section-head">
    <p class="eyebrow">Legal</p>
    <h2>Privacy policies &amp; terms</h2>
    <p class="muted">Every app has its own privacy policy and terms &amp; conditions.</p>
  </div>
  <div class="table-wrap">
    <table class="legal-table">
      <thead><tr><th scope="col">App</th><th scope="col">Privacy Policy</th><th scope="col">Terms</th></tr></thead>
      <tbody>
{legal_rows(site, apps, p)}
      </tbody>
    </table>
  </div>
</section>"""
    scripts = (
               f'<script type="module" src="{p}assets/js/hero3d.js?v={V}" data-three="{THREE_URL}"></script>')
    return layout(site, apps, title=site["name"], description=site["description"], body=body,
                  depth=0, path="", scripts=scripts, body_class="home")


# ---------- App detail ----------

def build_app(site, apps, app):
    p = prefix(2)
    features = "".join(f"<li>{e(f)}</li>" for f in app["features"])
    play = (f'<a class="btn" href="{e(app["playStoreUrl"])}" rel="noopener">Get it on Google Play</a>'
            if app.get("playStoreUrl") else '<span class="btn btn-disabled" aria-disabled="true">Google Play link coming soon</span>')
    body = f"""<section class="app-hero" style="{app_vars(app)}">
  <div class="app-hero-inner">
    {app_icon(app, p, 112)}
    <div>
      <p class="eyebrow">{e(app["category"])}</p>
      <h1>{e(app["name"])}</h1>
      <p class="lead">{e(app["tagline"])}</p>
      <div class="hero-actions">{play}</div>
    </div>
  </div>
</section>
<section class="section narrow" style="{app_vars(app)}">
  <p class="lead-body">{e(app["description"])}</p>
  <h2>Features</h2>
  <ul class="feature-list">{features}</ul>
  <h2>Details</h2>
  <dl class="details">
    <div><dt>Category</dt><dd>{e(app["category"])}</dd></div>
    <div><dt>Platforms</dt><dd>{e(", ".join(app["platforms"]))}</dd></div>
    <div><dt>Status</dt><dd>{e(app["status"])}</dd></div>
    <div><dt>Developer</dt><dd>{e(site["name"])}</dd></div>
  </dl>
  <h2>Legal</h2>
  <div class="hero-actions">
    <a class="btn btn-ghost" href="privacy-policy/">Privacy Policy</a>
    <a class="btn btn-ghost" href="terms/">Terms &amp; Conditions</a>
  </div>
</section>"""
    return layout(site, apps, title=app["name"], description=f'{app["name"]}: {app["tagline"]}',
                  body=body, depth=2, path=f"apps/{app['slug']}/")


# ---------- Legal documents ----------

def doc_page(site, apps, app, *, kind, title, effective, sections, depth):
    p = prefix(depth)
    toc = "".join(f'<li><a href="#s{i}">{e(h)}</a></li>' for i, (h, _) in enumerate(sections, 1))
    secs = "".join(f'<section id="s{i}"><h2>{i}. {e(h)}</h2>{b}</section>' for i, (h, b) in enumerate(sections, 1))
    other = ("terms/", "Terms &amp; Conditions") if kind == "privacy" else ("privacy-policy/", "Privacy Policy")
    body = f"""<article class="doc" style="{app_vars(app)}">
  <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="{p}">Home</a> / <a href="../">{e(app["name"])}</a> / <span>{e(title)}</span></nav>
  <header class="doc-head">
    {app_icon(app, p, 56)}
    <div><h1>{e(title)}</h1><p class="muted">{e(app["name"])} &middot; Effective {e(human_date(effective))}</p></div>
  </header>
  <nav class="toc" aria-label="Contents"><h2>Contents</h2><ol>{toc}</ol></nav>
  {secs}
  <p class="doc-foot muted">See also: <a href="../{other[0]}">{e(app["name"])} {other[1]}</a></p>
</article>"""
    path = f"apps/{app['slug']}/{'privacy-policy' if kind == 'privacy' else 'terms'}/"
    return layout(site, apps, title=f'{app["name"]} {title}', description=f'{title} for {app["name"]} by {site["name"]}.',
                  body=body, depth=depth, path=path, body_class="doc-page")


def extra(sections, items):
    for item in items or []:
        sections.append((item["heading"], "".join(f"<p>{e(par)}</p>" for par in item["paragraphs"])))


def build_privacy(site, apps, app):
    pv = app["privacy"]
    name, company = e(app["name"]), e(site["name"])
    s = []
    s.append(("Introduction", f"""<p>This Privacy Policy explains how {name} (the "App"), developed by {company}
("we", "us" or "our"), handles information when you use the App. By using the App, you agree to the practices
described in this policy.</p>"""))

    if pv["dataCollected"]:
        items = "".join(f'<li><strong>{e(d["type"])}</strong>: {e(d["purpose"])}</li>' for d in pv["dataCollected"])
        collect = ("<p>The App does not require an account, and the content you create or open in it stays on your "
                   f"device. The App collects only the following information:</p><ul>{items}</ul>")
    else:
        collect = ("<p>The App does not require an account, and we do not collect personal information or store it "
                   "on our servers. Content you create or open in the App stays on your device unless you choose to "
                   "use a feature described below that sends it elsewhere.</p>")
    s.append(("Information we collect", collect))

    if pv["permissions"]:
        items = "".join(f'<li><strong>{e(x["name"])}</strong>: {e(x["purpose"])}</li>' for x in pv["permissions"])
        perms = (f"<p>The App may ask for the following device permissions. Each one is used only for the purpose "
                 f"described:</p><ul>{items}</ul><p>You can grant or revoke permissions at any time in your "
                 f"device settings. Some features may not work without the related permission.</p>")
    else:
        perms = "<p>The App does not request any sensitive device permissions.</p>"
    s.append(("Device permissions", perms))

    s.append(("How we use information", """<p>Your files and content are processed on your device. Any information
described in this policy is used only to provide, maintain and improve the App. We do not use your information for
advertising or profiling, and we never sell it.</p>"""))

    if pv["thirdParties"]:
        def third_item(t):
            link = (f' (<a href="{e(t["policyUrl"])}" rel="noopener">privacy policy</a>)'
                    if t.get("policyUrl") else "")
            return f'<li><strong>{e(t["name"])}</strong>: {e(t["purpose"])}{link}</li>'
        items = "".join(third_item(t) for t in pv["thirdParties"])
        third = (f"<p>The App uses the following third-party services. Information sent to them is handled under "
                 f"their own privacy policies:</p><ul>{items}</ul>")
    else:
        third = "<p>The App does not include third-party analytics, advertising or tracking services.</p>"
    s.append(("Third-party services", third))

    s.append(("Sharing of information", """<p>We do not sell, trade or rent your information. Apart from the
services listed above, we disclose information only if required by law, or to protect the rights and safety of our
users or others.</p>"""))

    retention = ("<p>Data stored by the App stays on your device. You can delete it at any time by clearing the "
                 "App's data in your device settings or by uninstalling the App.</p>")
    retention += "".join(f"<p>{e(par)}</p>" for par in pv.get("retentionNotes", []))
    if pv["dataCollected"]:
        retention += (f"<p>To ask us to delete any information we hold about you, contact us at "
                      f"{contact_html(site)}. We will respond within 30 days.</p>")
    s.append(("Data retention and deletion", retention))

    s.append(("Security", """<p>We take reasonable measures to protect information handled by the App. However,
no method of electronic storage or transmission is completely secure, and we cannot guarantee absolute
security.</p>"""))

    s.append(("Children's privacy", """<p>The App is not directed to children under the age of 13, and we do not
knowingly collect personal information from children. If you believe a child has provided us with personal
information, please contact us and we will delete it.</p>"""))

    extra(s, pv.get("extraSections"))

    s.append(("Changes to this policy", """<p>We may update this Privacy Policy from time to time. Changes will be
posted on this page with an updated effective date. Continued use of the App after changes means you accept the
updated policy.</p>"""))

    s.append(("Contact us", f"<p>If you have questions about this Privacy Policy, contact us at {contact_html(site)}.</p>"))

    return doc_page(site, apps, app, kind="privacy", title="Privacy Policy",
                    effective=pv["effectiveDate"], sections=s, depth=3)


def build_terms(site, apps, app):
    t = app["terms"]
    name, company = e(app["name"]), e(site["name"])
    s = []
    s.append(("Acceptance of terms", f"""<p>These Terms and Conditions ("Terms") govern your use of {name}
(the "App"), developed by {company} ("we", "us" or "our"). By downloading or using the App, you agree to these
Terms. If you do not agree, please do not use the App.</p>"""))
    s.append(("License to use the App", """<p>We grant you a personal, non-exclusive, non-transferable, revocable
license to use the App on devices you own or control, for personal and non-commercial purposes, in line with
these Terms and the terms of the store you downloaded it from.</p>"""))
    s.append(("Restrictions", """<p>You agree not to:</p><ul>
<li>copy, modify, distribute, sell or lease any part of the App;</li>
<li>reverse engineer or attempt to extract the App's source code, except where the law allows it;</li>
<li>use the App for any unlawful purpose or in a way that could harm the App or other users.</li></ul>"""))
    s.append(("Your content", """<p>You keep all rights to the content you create, open or store with the App. You
are responsible for your content and for keeping your own backups.</p>"""))
    s.append(("Intellectual property", f"""<p>The App, including its name, design, graphics and code, is owned by
{company} and protected by intellectual property laws. These Terms do not give you any rights to our trademarks or
branding.</p>"""))
    s.append(("Privacy", f"""<p>Your use of the App is also governed by our
<a href="../privacy-policy/">{name} Privacy Policy</a>.</p>"""))
    s.append(("Updates and availability", """<p>We may update, change or discontinue the App or any feature at any
time. We are not obliged to provide support, maintenance or updates.</p>"""))
    s.append(("Disclaimer of warranties", """<p>The App is provided "as is" and "as available", without
warranties of any kind, either express or implied, including fitness for a particular purpose and
non-infringement. We do not guarantee that the App will be error-free or uninterrupted.</p>"""))
    s.append(("Limitation of liability", f"""<p>To the fullest extent permitted by law, {company} will not be liable
for any indirect, incidental, special or consequential damages, or for any loss of data, arising from your use of,
or inability to use, the App.</p>"""))
    s.append(("Termination", """<p>We may suspend or end your right to use the App if you breach these Terms. You
may stop using the App at any time by uninstalling it.</p>"""))
    extra(s, t.get("extraSections"))
    if t.get("governingLaw"):
        s.append(("Governing law", f"<p>These Terms are governed by the laws of {e(t['governingLaw'])}.</p>"))
    s.append(("Changes to these Terms", """<p>We may revise these Terms from time to time. Changes will be posted on
this page with an updated effective date. Continued use of the App after changes means you accept the revised
Terms.</p>"""))
    s.append(("Contact us", f"<p>If you have questions about these Terms, contact us at {contact_html(site)}.</p>"))
    return doc_page(site, apps, app, kind="terms", title="Terms & Conditions",
                    effective=t["effectiveDate"], sections=s, depth=3)


# ---------- Extras ----------

def build_404(site, apps):
    base = urlparse(site["url"]).path.rstrip("/") + "/"
    body = f"""<section class="section narrow notfound">
  <p class="eyebrow">404</p>
  <h1>Page not found</h1>
  <p class="muted">The page you're looking for doesn't exist or has moved.</p>
  <div class="hero-actions"><a class="btn" href="{base}">Back to home</a><a class="btn btn-ghost" href="{base}#legal">Privacy &amp; terms</a></div>
</section>"""
    html = layout(site, apps, title="Page not found", description="Page not found.", body=body, depth=0, path="404.html")
    # GitHub Pages serves 404.html at any depth, so links must be absolute.
    return html.replace('href="./', f'href="{base}').replace('src="./', f'src="{base}')


def build_sitemap(site, apps):
    today = date.today().isoformat()
    urls = [f"{site['url']}/"]
    for a in apps:
        urls += [f"{site['url']}/apps/{a['slug']}/{x}" for x in ("", "privacy-policy/", "terms/")]
    items = "".join(f"<url><loc>{e(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>\n'


def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    site, apps = load()
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ASSETS, OUT / "assets")
    write(".nojekyll", "")
    write("index.html", build_home(site, apps))
    write("404.html", build_404(site, apps))
    for app in apps:
        base = f"apps/{app['slug']}"
        write(f"{base}/index.html", build_app(site, apps, app))
        write(f"{base}/privacy-policy/index.html", build_privacy(site, apps, app))
        write(f"{base}/terms/index.html", build_terms(site, apps, app))
    write("sitemap.xml", build_sitemap(site, apps))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site['url']}/sitemap.xml\n")

    print(f"Built {len(apps)} apps into {OUT.relative_to(ROOT)}/")
    for app in apps:
        print(f"  {app['name']}")
        print(f"    privacy: {site['url']}/apps/{app['slug']}/privacy-policy/")
        print(f"    terms:   {site['url']}/apps/{app['slug']}/terms/")
    for w in warnings:
        print(f"warning: {w}")


if __name__ == "__main__":
    main()
