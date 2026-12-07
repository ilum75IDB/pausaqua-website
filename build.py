#!/usr/bin/env python3
"""Genera il sito one-page di PausAqua in tutte le lingue.

Uso:  python3 build.py [--style foto|illustrazione]
Legge  site.config.json, src/i18n/<lingua>.json, src/sources.json
Scrive public/ (una pagina per lingua, sitemap.xml, robots.txt, pagina di scelta lingua, 404).
Solo libreria standard di Python: nessuna dipendenza.
"""
import datetime
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "public"

CONFIG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
SOURCES = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
SOURCE_NUM = {s["id"]: i + 1 for i, s in enumerate(SOURCES)}
SITE = CONFIG["siteUrl"].rstrip("/")
TODAY = datetime.date.today().isoformat()
# Firma del CSS nell'indirizzo: a ogni modifica i browser scaricano subito la versione nuova
# (GitHub Pages fa tenere i file in memoria per 10 minuti).
CSS_VER = hashlib.sha1((SRC / "assets" / "style.css").read_bytes()).hexdigest()[:8]

# Immagini delle sezioni (3:2): nome del file senza estensione, in src/assets/img/<stile>/.
# Se il file non c'è la pagina mostra un riquadro "Immagine in arrivo".
IMAGES = {
    "why": "acqua-scrivania",
    "pressure": "camminata-borraccia",
    "weight": "acqua-pasto",
    "move": "pausa-in-piedi",
}
STYLES = ("foto", "illustrazione")
STYLE = CONFIG.get("imageStyle", "foto")
if "--style" in sys.argv:
    STYLE = sys.argv[sys.argv.index("--style") + 1]
if STYLE not in STYLES:
    raise SystemExit(f"Stile sconosciuto: {STYLE} (usa {' o '.join(STYLES)})")
SEO_LIMITS = {"title": 65, "description": 160}
IMG_EXT = (".webp", ".jpg", ".jpeg", ".png")

CITE_RE = re.compile(r"\[\[([a-z0-9]+)\]\]")
TAG_RE = re.compile(r"<[^>]+>")


def cite(text, ui):
    """Sostituisce [[id]] con il numero della fonte, collegato all'elenco in fondo."""
    def repl(m):
        sid = m.group(1)
        if sid not in SOURCE_NUM:
            raise SystemExit(f"Fonte sconosciuta: {sid}")
        n = SOURCE_NUM[sid]
        return (f'<sup class="cite"><a href="#src-{sid}" '
                f'aria-label="{html.escape(ui["sourceLabel"])} {n}">{n}</a></sup>')
    text = CITE_RE.sub(repl, text)
    email = CONFIG.get("supportEmail") or ""
    return text.replace("{email}", f'<a href="mailto:{email}">{email}</a>')


def plain(text):
    """Testo senza tag né citazioni (per meta e dati strutturati)."""
    text = text.replace("{email}", CONFIG.get("supportEmail") or "")
    return html.unescape(TAG_RE.sub("", CITE_RE.sub("", text))).strip()


def esc(text):
    return html.escape(text, quote=True)


ICONS = {
    "devices": '<rect x="3" y="4" width="13" height="9" rx="1.5"/><path d="M7 16h5"/><rect x="17" y="8" width="5" height="10" rx="1.2"/>',
    "glass": '<path d="M6 3h12l-1.6 16.2A2 2 0 0 1 14.4 21H9.6a2 2 0 0 1-2-1.8L6 3z"/><path d="M6.6 9h10.8"/>',
    "widget": '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="8" rx="2"/><rect x="3" y="13" width="18" height="8" rx="2"/>',
    "goal": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 3 2.5 15 0 18M12 3c-2.5 3-2.5 15 0 18"/>',
}


# Bandiere in SVG (le emoji delle bandiere su Windows compaiono come lettere).
FLAGS = {
    "it": ('0 0 3 2', '<path fill="#009246" d="M0 0h1v2H0z"/><path fill="#fff" d="M1 0h1v2H1z"/><path fill="#ce2b37" d="M2 0h1v2H2z"/>'),
    "fr": ('0 0 3 2', '<path fill="#0055a4" d="M0 0h1v2H0z"/><path fill="#fff" d="M1 0h1v2H1z"/><path fill="#ef4135" d="M2 0h1v2H2z"/>'),
    "ro": ('0 0 3 2', '<path fill="#002b7f" d="M0 0h1v2H0z"/><path fill="#fcd116" d="M1 0h1v2H1z"/><path fill="#ce1126" d="M2 0h1v2H2z"/>'),
    "de": ('0 0 5 3', '<path fill="#000" d="M0 0h5v1H0z"/><path fill="#dd0000" d="M0 1h5v1H0z"/><path fill="#ffce00" d="M0 2h5v1H0z"/>'),
    "nl": ('0 0 9 6', '<path fill="#ae1c28" d="M0 0h9v2H0z"/><path fill="#fff" d="M0 2h9v2H0z"/><path fill="#21468b" d="M0 4h9v2H0z"/>'),
    "es": ('0 0 3 2', '<path fill="#aa151b" d="M0 0h3v2H0z"/><path fill="#f1bf00" d="M0 .5h3v1H0z"/>'),
    "pt": ('0 0 30 20', '<path fill="#ff0000" d="M0 0h30v20H0z"/><path fill="#006600" d="M0 0h12v20H0z"/><circle cx="12" cy="10" r="4" fill="#ffcc00"/><circle cx="12" cy="10" r="2.4" fill="#ff0000"/>'),
    "br": ('0 0 30 21', '<path fill="#009c3b" d="M0 0h30v21H0z"/><path fill="#ffdf00" d="M15 2.5 27.5 10.5 15 18.5 2.5 10.5z"/><circle cx="15" cy="10.5" r="4.6" fill="#002776"/>'),
    "gb": ('0 0 60 30', '<path fill="#012169" d="M0 0h60v30H0z"/><path d="M0 0l60 30M60 0 0 30" stroke="#fff" stroke-width="6"/><path d="M0 0l60 30M60 0 0 30" stroke="#c8102e" stroke-width="2"/><path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/><path d="M30 0v30M0 15h60" stroke="#c8102e" stroke-width="6"/>'),
    "us": ('0 0 19 10', '<path fill="#b22234" d="M0 0h19v10H0z"/><path stroke="#fff" stroke-width=".77" d="M0 1.15h19M0 2.69h19M0 4.23h19M0 5.77h19M0 7.31h19M0 8.85h19"/><path fill="#3c3b6e" d="M0 0h7.6v5.38H0z"/>'),
}


def flag(code):
    vb, body = FLAGS[code]
    return (f'<svg class="flag" viewBox="{vb}" preserveAspectRatio="xMidYMid slice" '
            f'aria-hidden="true">{body}</svg>')


def icon(name):
    return (f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


DROP_SVG = """<svg class="drop" viewBox="0 0 200 260" role="img" aria-label="{label}">
  <defs>
    <linearGradient id="dg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#74e8fa"/><stop offset=".55" stop-color="#2cc6f5"/><stop offset="1" stop-color="#14aeea"/>
    </linearGradient>
    <linearGradient id="wg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#22bdf2"/><stop offset=".45" stop-color="#0c9fe0"/><stop offset="1" stop-color="#0174bf"/>
    </linearGradient>
    <clipPath id="dc"><path d="M100 8C100 8 22 104 22 166a78 78 0 0 0 156 0C178 104 100 8 100 8z"/></clipPath>
  </defs>
  <path d="M100 8C100 8 22 104 22 166a78 78 0 0 0 156 0C178 104 100 8 100 8z" fill="url(#dg)"/>
  <g clip-path="url(#dc)">
    <path class="wave w1" d="M-200 150q25-12 50 0t50 0t50 0t50 0t50 0t50 0t50 0t50 0t50 0V270H-200z" fill="url(#wg)" opacity=".55"/>
    <path class="wave w2" d="M-200 160q25 10 50 0t50 0t50 0t50 0t50 0t50 0t50 0t50 0t50 0V270H-200z" fill="url(#wg)"/>
  </g>
  <ellipse cx="70" cy="110" rx="10" ry="22" fill="#fff" opacity=".35" transform="rotate(25 70 110)"/>
  <text x="100" y="198" text-anchor="middle" class="drop-num">1250</text>
  <text x="100" y="220" text-anchor="middle" class="drop-unit">ml · {label}</text>
</svg>"""


def figure(section, t, ui, prefix):
    name = IMAGES[section]
    alt = t[section]["imageAlt"]
    for ext in IMG_EXT:
        f = SRC / "assets" / "img" / STYLE / f"{name}{ext}"
        if f.exists():
            return (f'<figure class="photo {STYLE}"><img src="{prefix}assets/img/{STYLE}/{name}{ext}" alt="{esc(alt)}" '
                    f'width="1536" height="1024" loading="lazy" decoding="async"></figure>')
    return (f'<figure class="photo placeholder" role="img" aria-label="{esc(alt)}">'
            f'<span>{esc(ui["imagePending"])}</span></figure>')


def paragraphs(items, ui):
    return "\n".join(f"<p>{cite(p, ui)}</p>" for p in items)


def cards(items, ui, cls="card"):
    return "\n".join(
        f'<article class="{cls}"><h3>{esc(i["title"])}</h3><p>{cite(i["text"], ui)}</p></article>'
        for i in items)


def render_page(lang, t, langs):
    ui = t["ui"]
    prefix = "../"
    url = f"{SITE}/{lang['path']}/"
    store = CONFIG.get("appStoreUrl") or ""
    email = CONFIG.get("supportEmail") or ""

    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{l["hreflang"]}" href="{SITE}/{l["path"]}/">' for l in langs)
    default = next(l for l in langs if l["code"] == CONFIG["defaultLanguage"])
    alternates += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}/{default["path"]}/">'

    og_img = f"{SITE}/assets/img/og-image.png" if (SRC / "assets/img/og-image.png").exists() \
        else f"{SITE}/assets/icons/icon-512.png"
    og_locales = "\n".join(f'<meta property="og:locale:alternate" content="{l["ogLocale"]}">'
                           for l in langs if l["code"] != lang["code"])

    faq_ld = [{"@type": "Question", "name": plain(i["q"]),
               "acceptedAnswer": {"@type": "Answer", "text": plain(i["a"])}} for i in t["faq"]["items"]]
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": url, "url": url, "name": t["meta"]["title"],
             "description": t["meta"]["description"], "inLanguage": lang["htmlLang"],
             "isPartOf": {"@type": "WebSite", "name": CONFIG["appName"], "url": f"{SITE}/"}},
            {"@type": "SoftwareApplication", "name": CONFIG["appName"],
             "applicationCategory": "HealthApplication",
             "operatingSystem": "iOS 17, iPadOS 17, macOS 15, watchOS 10",
             "description": t["meta"]["description"],
             "author": {"@type": "Person", "name": CONFIG["publisher"]},
             "inLanguage": [l["htmlLang"] for l in langs],
             **({"downloadUrl": store, "installUrl": store} if store else {})},
            {"@type": "FAQPage", "mainEntity": faq_ld},
        ],
    }

    def lang_label(l):
        """Nome della lingua; nelle pillole del piede, su schermi stretti, la forma breve."""
        if l.get("short"):
            return (f'<span class="full">{esc(l["label"])}</span>'
                    f'<span class="short">{esc(l["short"])}</span>')
        return esc(l["label"])

    foot_langs = "\n".join(
        f'<li><a href="{prefix}{l["path"]}/" hreflang="{l["hreflang"]}" lang="{l["htmlLang"]}"'
        f'{" aria-current=\"page\"" if l["code"] == lang["code"] else ""}>{flag(l["flag"])}{lang_label(l)}</a></li>'
        for l in langs)
    lang_links = "\n".join(
        f'<li><a href="{prefix}{l["path"]}/" hreflang="{l["hreflang"]}" lang="{l["htmlLang"]}"'
        f'{" aria-current=\"page\"" if l["code"] == lang["code"] else ""}>{flag(l["flag"])}{esc(l["label"])}</a></li>'
        for l in langs)

    nav_ids = ["app", "why", "pressure", "weight", "privacy", "faq"]
    nav = "\n".join(f'<li><a href="#{k}">{esc(t["nav"][k])}</a></li>' for k in nav_ids)

    if store:
        cta = f'<a class="btn primary" href="{esc(store)}">{esc(t["hero"]["ctaStore"])}</a>'
    else:
        cta = f'<span class="btn primary soon" aria-disabled="true">{esc(t["hero"]["ctaSoon"])}</span>'

    stats = "\n".join(
        f'<div class="stat"><strong>{esc(s["value"])}</strong><span>{esc(s["label"])}</span></div>'
        for s in t["why"]["stats"])

    steps = "\n".join(
        f'<li class="step"><span class="num">{n}</span><div><h3>{esc(s["title"])}</h3>'
        f'<p>{cite(s["text"], ui)}</p></div></li>'
        for n, s in enumerate(t["app"]["steps"], 1))
    features = "\n".join(
        f'<article class="feature">{icon(f["icon"])}<h3>{esc(f["title"])}</h3><p>{cite(f["text"], ui)}</p></article>'
        for f in t["app"]["features"])

    contact = ""
    if email:
        contact = (f'<p>{esc(t["privacy"]["contact"])} '
                   f'<a href="mailto:{esc(email)}">{esc(email)}</a>.</p>')

    faq = "\n".join(
        f'<details class="qa"><summary>{esc(i["q"])}</summary><p>{cite(i["a"], ui)}</p></details>'
        for i in t["faq"]["items"])

    sources = "\n".join(
        f'<li id="src-{s["id"]}">{s["citation"]} '
        f'<a href="{esc(s["url"])}" rel="noopener" lang="en">{esc(s["url"].replace("https://", ""))}</a></li>'
        for s in SOURCES)

    year = datetime.date.today().year

    moments = cards(t["moments"]["items"], ui, cls="card moment")
    closing_cta = cta.replace('class="btn primary', 'class="btn primary big')

    return f"""<!doctype html>
<html lang="{lang['htmlLang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(t['meta']['title'])}</title>
<meta name="description" content="{esc(t['meta']['description'])}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#e0f7fb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a1d26" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{url}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{CONFIG['appName']}">
<meta property="og:title" content="{esc(t['meta']['ogTitle'])}">
<meta property="og:description" content="{esc(t['meta']['description'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta property="og:locale" content="{lang['ogLocale']}">
{og_locales}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="{prefix}assets/icons/favicon-32.png">
<link rel="apple-touch-icon" href="{prefix}assets/icons/apple-touch-icon.png">
<link rel="stylesheet" href="{prefix}assets/style.css?v={CSS_VER}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">{esc(ui['skip'])}</a>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="#top"><img src="{prefix}assets/icons/icon-192.png" alt="" width="32" height="32">{CONFIG['appName']}</a>
    <nav aria-label="{esc(ui['menu'])}"><ul class="nav">{nav}</ul></nav>
    <details class="lang">
      <summary aria-label="{esc(ui['language'])}: {esc(lang['label'])}">{flag(lang['flag'])}<span>{esc(lang['label'])}</span><svg class="chev" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><path d="m6 9 6 6 6-6"/></svg></summary>
      <ul>{lang_links}</ul>
    </details>
  </div>
</header>

<main id="main">
<section class="hero" id="top">
  <div class="wrap hero-grid">
    <div class="hero-text">
      <p class="eyebrow">{esc(t['hero']['eyebrow'])}</p>
      <h1>{esc(t['hero']['title'])}</h1>
      <p class="sub">{esc(t['hero']['subtitle'])}</p>
      <div class="ctas">{cta}<a class="btn ghost" href="#app">{esc(t['hero']['ctaSecondary'])}</a></div>
      <p class="badge"><a href="#disclaimer">{esc(t['hero']['badge'])}</a></p>
    </div>
    <div class="hero-visual">{DROP_SVG.format(label=esc(t['hero']['dropLabel']))}</div>
  </div>
  <svg class="hero-waves" viewBox="0 0 1440 80" preserveAspectRatio="none" aria-hidden="true"><path d="M0 40q180-40 360 0t360 0t360 0t360 0V80H0z"/></svg>
</section>

<section id="moments" class="sec">
  <div class="wrap">
    <h2 class="center">{esc(t['moments']['title'])}</h2>
    <div class="grid3">{moments}</div>
  </div>
</section>

<section id="app" class="sec alt">
  <div class="wrap">
    <h2>{esc(t['app']['title'])}</h2>
    <p class="lead">{cite(t['app']['lead'], ui)}</p>
    <ol class="steps">{steps}</ol>
    <div class="features">{features}</div>
    <p class="note center">{esc(t['app']['requirements'])}</p>
  </div>
</section>

<section id="why" class="sec">
  <div class="wrap split">
    <div>
      <h2>{esc(t['why']['title'])}</h2>
      <p class="lead">{cite(t['why']['lead'], ui)}</p>
      {paragraphs(t['why']['paragraphs'], ui)}
    </div>
    {figure('why', t, ui, prefix)}
  </div>
  <div class="wrap">
    <div class="stats">{stats}</div>
    <p class="note">{cite(t['why']['note'], ui)}</p>
  </div>
</section>

<section id="benefits" class="sec alt">
  <div class="wrap">
    <h2>{esc(t['benefits']['title'])}</h2>
    <p class="lead">{cite(t['benefits']['lead'], ui)}</p>
    <div class="grid3">{cards(t['benefits']['items'], ui)}</div>
  </div>
</section>

<section id="move" class="sec">
  <div class="wrap split rev">
    <div>
      <h2>{esc(t['move']['title'])}</h2>
      <p class="lead">{cite(t['move']['lead'], ui)}</p>
      {paragraphs(t['move']['paragraphs'], ui)}
    </div>
    {figure('move', t, ui, prefix)}
  </div>
</section>

<section id="pressure" class="sec alt">
  <div class="wrap split">
    <div>
      <h2>{esc(t['pressure']['title'])}</h2>
      <p class="lead">{cite(t['pressure']['lead'], ui)}</p>
    </div>
    {figure('pressure', t, ui, prefix)}
  </div>
  <div class="wrap">
    <div class="grid3">{cards(t['pressure']['items'], ui)}</div>
    <aside class="callout">{cite(t['pressure']['callout'], ui)}</aside>
  </div>
</section>

<section id="weight" class="sec">
  <div class="wrap split rev">
    <div>
      <h2>{esc(t['weight']['title'])}</h2>
      <p class="lead">{cite(t['weight']['lead'], ui)}</p>
      <div class="stack">{cards(t['weight']['items'], ui)}</div>
    </div>
    {figure('weight', t, ui, prefix)}
  </div>
  <div class="wrap"><aside class="callout">{cite(t['weight']['callout'], ui)}</aside></div>
</section>

<section id="privacy" class="sec alt">
  <div class="wrap narrow">
    <h2>{esc(t['privacy']['title'])}</h2>
    {paragraphs(t['privacy']['paragraphs'], ui)}
    {contact}
    <p class="note">{esc(t['privacy']['updated'])}</p>
  </div>
</section>

<section id="disclaimer" class="sec">
  <div class="wrap narrow">
    <div class="warning">
      <h2>{esc(t['disclaimer']['title'])}</h2>
      {paragraphs(t['disclaimer']['paragraphs'], ui)}
    </div>
  </div>
</section>

<section id="faq" class="sec alt">
  <div class="wrap narrow">
    <h2>{esc(t['faq']['title'])}</h2>
    {faq}
  </div>
</section>

<section id="closing" class="sec closing">
  <div class="wrap narrow center">
    <h2>{esc(t['closing']['title'])}</h2>
    <blockquote class="story"><p>{esc(t['closing']['story'])}</p>
      <footer>— {esc(t['closing']['signature'])}</footer></blockquote>
    <div class="ctas center">{closing_cta}</div>
  </div>
</section>

<section id="sources" class="sec">
  <div class="wrap narrow">
    <h2>{esc(t['sources']['title'])}</h2>
    <p>{esc(t['sources']['lead'])}</p>
    <ol class="sources">{sources}</ol>
  </div>
</section>
</main>

<footer class="foot">
  <div class="wrap">
    <p class="brand"><img src="{prefix}assets/icons/icon-192.png" alt="" width="28" height="28">{CONFIG['appName']}</p>
    <p>{esc(t['footer']['tagline'])}</p>
    <ul class="foot-links">
      <li><a href="#privacy">{esc(t['nav']['privacy'])}</a></li>
      <li><a href="#disclaimer">{esc(t['disclaimer']['title'])}</a></li>
      <li><a href="#sources">{esc(t['sources']['title'])}</a></li>
      {f'<li><a href="mailto:{esc(email)}">{esc(t["footer"]["support"])}: {esc(email)}</a></li>' if email else ''}
      <li><a href="#top">{esc(ui['backToTop'])}</a></li>
    </ul>
    <ul class="foot-langs">{foot_langs}</ul>
    <p class="small">© {year} {esc(CONFIG['publisher'])} · {esc(t['footer']['trademarks'])}</p>
  </div>
</footer>
</body>
</html>
"""


def render_root(langs):
    """Pagina di scelta della lingua: porta subito alla lingua del browser."""
    default = next(l for l in langs if l["code"] == CONFIG["defaultLanguage"])
    links = "\n".join(f'<li><a href="{l["path"]}/" hreflang="{l["hreflang"]}" lang="{l["htmlLang"]}">'
                      f'{flag(l["flag"])}{esc(l["label"])}</a></li>' for l in langs)
    table = json.dumps({l["code"].lower(): l["path"] for l in langs})
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{CONFIG['appName']}</title>
<meta name="robots" content="noindex,follow">
<meta name="color-scheme" content="light dark">
<link rel="icon" type="image/png" sizes="32x32" href="assets/icons/favicon-32.png">
<link rel="stylesheet" href="assets/style.css?v={CSS_VER}">
<script>
(function () {{
  var map = {table}, prefs = navigator.languages || [navigator.language || ""];
  for (var i = 0; i < prefs.length; i++) {{
    var p = (prefs[i] || "").toLowerCase();
    if (map[p]) {{ location.replace(map[p] + "/"); return; }}
    if (p === "pt-ao" || p === "pt-mz") {{ location.replace(map["pt-pt"] + "/"); return; }}
    if (p.indexOf("en-") === 0 && p !== "en-us") {{ location.replace(map["en-gb"] + "/"); return; }}
    var base = p.split("-")[0];
    if (base === "pt") {{ location.replace(map["pt-br"] + "/"); return; }}
    if (map[base]) {{ location.replace(map[base] + "/"); return; }}
  }}
  location.replace("{default['path']}/");
}})();
</script>
</head>
<body class="chooser">
<main class="wrap narrow">
<p class="brand"><img src="assets/icons/icon-192.png" alt="" width="48" height="48">{CONFIG['appName']}</p>
<ul class="foot-langs">{links}</ul>
</main>
</body>
</html>
"""


def render_404(langs):
    links = "\n".join(f'<li><a href="{SITE}/{l["path"]}/" lang="{l["htmlLang"]}">{flag(l["flag"])}{esc(l["label"])}</a></li>'
                      for l in langs)
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{CONFIG['appName']} · 404</title><meta name="robots" content="noindex">
<link rel="stylesheet" href="{SITE}/assets/style.css?v={CSS_VER}"></head>
<body class="chooser"><main class="wrap narrow">
<p class="brand"><img src="{SITE}/assets/icons/icon-192.png" alt="" width="48" height="48">{CONFIG['appName']}</p>
<p>404</p><ul class="foot-langs">{links}</ul></main></body></html>
"""


def render_sitemap(langs):
    alts = "\n".join(f'    <xhtml:link rel="alternate" hreflang="{l["hreflang"]}" href="{SITE}/{l["path"]}/"/>'
                     for l in langs)
    default = next(l for l in langs if l["code"] == CONFIG["defaultLanguage"])
    alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/{default["path"]}/"/>'
    urls = "\n".join(f"""  <url>
    <loc>{SITE}/{l['path']}/</loc>
    <lastmod>{TODAY}</lastmod>
{alts}
  </url>""" for l in langs)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
{urls}
</urlset>
"""


def check(lang_code, t, ref):
    """Le traduzioni devono avere le stesse chiavi e le stesse citazioni dell'italiano."""
    def keys(o, p=""):
        if isinstance(o, dict):
            return {k for kk, v in o.items() for k in keys(v, f"{p}.{kk}")} | {p}
        if isinstance(o, list):
            return {k for i, v in enumerate(o) for k in keys(v, f"{p}[{i}]")} | {p}
        return {p}
    missing = keys(ref) - keys(t)
    extra = keys(t) - keys(ref)
    cites_ref = sorted(CITE_RE.findall(json.dumps(ref, ensure_ascii=False)))
    cites_t = sorted(CITE_RE.findall(json.dumps(t, ensure_ascii=False)))
    problems = []
    if missing:
        problems.append(f"chiavi mancanti {sorted(missing)[:5]}")
    if extra:
        problems.append(f"chiavi in più {sorted(extra)[:5]}")
    if cites_ref != cites_t:
        problems.append("citazioni diverse dall'italiano")
    if problems:
        raise SystemExit(f"{lang_code}: " + "; ".join(problems))


def main():
    ref = json.loads((SRC / "i18n" / "it.json").read_text(encoding="utf-8"))
    # Fonti numerate nell'ordine in cui compaiono nella pagina (testo italiano di riferimento).
    order = []
    for sid in CITE_RE.findall(json.dumps(ref, ensure_ascii=False)):
        if sid not in order:
            order.append(sid)
    by_id = {s["id"]: s for s in SOURCES}
    unknown = [sid for sid in order if sid not in by_id]
    if unknown:
        raise SystemExit(f"Fonti citate ma non in sources.json: {unknown}")
    unused = [s["id"] for s in SOURCES if s["id"] not in order]
    if unused:
        print(f"  fonti non citate (escluse dall'elenco): {unused}")
    SOURCES[:] = [by_id[sid] for sid in order]
    SOURCE_NUM.clear()
    SOURCE_NUM.update({sid: i + 1 for i, sid in enumerate(order)})
    langs, texts = [], {}
    for lang in CONFIG["languages"]:
        f = SRC / "i18n" / f"{lang['code']}.json"
        if not f.exists():
            print(f"  manca {f.name}: lingua saltata")
            continue
        t = json.loads(f.read_text(encoding="utf-8"))
        try:
            check(lang["code"], t, ref)
        except SystemExit as e:
            print(f"  {e}: lingua saltata")
            continue
        for key, limit in SEO_LIMITS.items():
            n = len(t["meta"][key])
            if n > limit:
                print(f"  {lang['code']}: meta.{key} lungo {n} caratteri (massimo {limit})")
        langs.append(lang)
        texts[lang["code"]] = t
    if not any(l["code"] == CONFIG["defaultLanguage"] for l in langs):
        CONFIG["defaultLanguage"] = langs[0]["code"]

    if OUT.exists():
        shutil.rmtree(OUT)
    other_styles = [st for st in STYLES if st != STYLE]  # pubblica solo le immagini dello stile scelto
    shutil.copytree(SRC / "assets", OUT / "assets",
                    ignore=shutil.ignore_patterns(".DS_Store", "README*", *other_styles))

    for lang in langs:
        d = OUT / lang["path"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(render_page(lang, texts[lang["code"]], langs), encoding="utf-8")
        print(f"  {lang['path']}/index.html")
    (OUT / "index.html").write_text(render_root(langs), encoding="utf-8")
    (OUT / "404.html").write_text(render_404(langs), encoding="utf-8")
    (OUT / "sitemap.xml").write_text(render_sitemap(langs), encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Sito generato in {OUT} ({len(langs)} lingue, immagini: {STYLE}).")


if __name__ == "__main__":
    main()
