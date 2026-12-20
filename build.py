#!/usr/bin/env python3
"""Genera il sito di PausAqua in tutte le lingue.

Uso:  python3 build.py [--style foto|illustrazione]
Legge  site.config.json, src/i18n/<lingua>.json, src/sources.json, src/releases.json, src/guide.json, src/roadmap.json
Scrive public/: per ogni lingua la pagina principale e le pagine privacy/, faq/, sources/, releases/, guide/ e roadmap/,
più sitemap.xml, robots.txt, version.json, pagina di scelta della lingua e 404.
Solo libreria standard di Python: nessuna dipendenza.
"""
import datetime
import hashlib
import html
import json
import re
import shutil
import urllib.parse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "public"

CONFIG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
SOURCES = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
SOURCE_NUM = {s["id"]: i + 1 for i, s in enumerate(SOURCES)}
SOURCE_BY_ID = {s["id"]: s for s in SOURCES}
# Versioni dell'app, dalla più recente (pagina «Novità» e version.json, issue #1).
RELEASES = json.loads((SRC / "releases.json").read_text(encoding="utf-8"))
# Manuale: capitoli, dispositivi di ogni sezione e screenshot (issue #3).
GUIDE = json.loads((SRC / "guide.json").read_text(encoding="utf-8"))
# Roadmap: tappe e funzioni (icona, Gratis/Pro); i testi stanno in i18n (issue #4).
ROADMAP = json.loads((SRC / "roadmap.json").read_text(encoding="utf-8"))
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
# Pagine di ogni lingua e loro percorso sotto /<lingua>/.
PAGES = {"home": "", "privacy": "privacy/", "faq": "faq/", "sources": "sources/", "releases": "releases/", "guide": "guide/", "roadmap": "roadmap/"}
# Dove puntano le citazioni [[id]] dalla pagina in costruzione (impostato da render_page).
CITE_HREF = "sources/"
IMG_EXT = (".webp", ".jpg", ".jpeg", ".png")

CITE_RE = re.compile(r"\[\[([a-z0-9]+)\]\]")
TAG_RE = re.compile(r"<[^>]+>")


def cite(text, ui):
    """Sostituisce [[id]] con il numero della fonte, collegato alla pagina delle fonti."""
    def repl(m):
        sid = m.group(1)
        if sid not in SOURCE_NUM:
            raise SystemExit(f"Fonte sconosciuta: {sid}")
        n = SOURCE_NUM[sid]
        title = plain(SOURCE_BY_ID[sid]["citation"])
        return (f'<sup class="cite"><a href="{CITE_HREF}#src-{sid}" title="{esc(title)}" '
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


def render_page(lang, t, langs, page="home"):
    """Una pagina del sito: home, privacy, faq o sources, con testata e piede comuni."""
    global CITE_HREF
    ui = t["ui"]
    home = page == "home"
    sub = PAGES[page]
    prefix = "../" if home else "../../"     # verso la radice del sito (assets, altre lingue)
    home_rel = "" if home else "../"         # verso la home della stessa lingua
    CITE_HREF = {"home": "sources/", "sources": ""}.get(page, "../sources/")
    url = f"{SITE}/{lang['path']}/{sub}"
    store = CONFIG.get("appStoreUrl") or ""
    email = CONFIG.get("supportEmail") or ""

    if home:
        title, description, og_title = t["meta"]["title"], t["meta"]["description"], t["meta"]["ogTitle"]
    else:
        title = t["pages"][page]["title"]
        description = t["pages"][page]["description"]
        og_title = title

    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{l["hreflang"]}" href="{SITE}/{l["path"]}/{sub}">' for l in langs)
    default = next(l for l in langs if l["code"] == CONFIG["defaultLanguage"])
    alternates += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}/{default["path"]}/{sub}">'

    og_img = f"{SITE}/assets/img/og-image.png" if (SRC / "assets/img/og-image.png").exists() \
        else f"{SITE}/assets/icons/icon-512.png"
    og_locales = "\n".join(f'<meta property="og:locale:alternate" content="{l["ogLocale"]}">'
                           for l in langs if l["code"] != lang["code"])

    OWNER_LD = {"@type": "Organization", "name": CONFIG["owner"], "url": CONFIG["ownerUrl"]}
    graph = [{"@type": "WebPage", "@id": url, "url": url, "name": title,
              "description": description, "inLanguage": lang["htmlLang"],
              "isPartOf": {"@type": "WebSite", "name": CONFIG["appName"], "url": f"{SITE}/"}}]
    if home:
        graph.append({"@type": "SoftwareApplication", "name": CONFIG["appName"],
                      "applicationCategory": "HealthApplication",
                      "operatingSystem": "iOS 17, iPadOS 17, macOS 15, watchOS 10",
                      "description": t["meta"]["description"],
                      "author": {"@type": "Person", "name": CONFIG["creator"]},
                      "publisher": OWNER_LD, "copyrightHolder": OWNER_LD,
                      "inLanguage": [l["htmlLang"] for l in langs],
                      **({"downloadUrl": store, "installUrl": store} if store else {})})
    if page == "faq":
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(i["q"]),
             "acceptedAnswer": {"@type": "Answer", "text": plain(i["a"])}} for i in t["faq"]["items"]]})
    if page == "guide":
        graph.append({"@type": "TechArticle", "headline": t["guide"]["title"], "description": description,
                      "url": url, "inLanguage": lang["htmlLang"],
                      "about": {"@type": "SoftwareApplication", "name": CONFIG["appName"],
                                "operatingSystem": "iOS 17, iPadOS 17, macOS 15, watchOS 10"},
                      "author": {"@type": "Person", "name": CONFIG["creator"]}, "publisher": OWNER_LD,
                      "hasPart": [{"@type": "WebPageElement", "name": ch["title"], "url": f"{url}#{m['id']}"}
                                  for m, ch in zip(GUIDE, t["guide"]["chapters"])]})
    ld = {"@context": "https://schema.org", "@graph": graph}

    def lang_label(l):
        """Nome della lingua; nelle pillole del piede, su schermi stretti, la forma breve."""
        if l.get("short"):
            return (f'<span class="full">{esc(l["label"])}</span>'
                    f'<span class="short">{esc(l["short"])}</span>')
        return esc(l["label"])

    def lang_href(l):
        return f'{prefix}{l["path"]}/{sub}'

    current = lambda l: ' aria-current="page"' if l["code"] == lang["code"] else ""
    foot_langs = "\n".join(
        f'<li><a href="{lang_href(l)}" hreflang="{l["hreflang"]}" lang="{l["htmlLang"]}"{current(l)}>'
        f'{flag(l["flag"])}{lang_label(l)}</a></li>' for l in langs)
    lang_links = "\n".join(
        f'<li><a href="{lang_href(l)}" hreflang="{l["hreflang"]}" lang="{l["htmlLang"]}"{current(l)}>'
        f'{flag(l["flag"])}{esc(l["label"])}</a></li>' for l in langs)

    nav_items = [(f"{home_rel}#app", t["nav"]["app"], False),
                 (f"{home_rel}#why", t["nav"]["why"], False),
                 (f"{home_rel}#pressure", t["nav"]["pressure"], False),
                 (f"{home_rel}#weight", t["nav"]["weight"], False),
                 (f"{home_rel}roadmap/", t["nav"]["roadmap"], page == "roadmap"),
                 (f"{home_rel}faq/", t["nav"]["faq"], page == "faq")]
    # Privacy solo nel footer (dove c'è già il link), non nel menu in alto.
    nav = "\n".join(f'<li><a href="{h}"{" aria-current=\"page\"" if cur else ""}>{esc(label)}</a></li>'
                    for h, label, cur in nav_items)

    if store:
        cta = f'<a class="btn primary" href="{esc(store)}">{esc(t["hero"]["ctaStore"])}</a>'
    else:
        cta = f'<span class="btn primary soon" aria-disabled="true">{esc(t["hero"]["ctaSoon"])}</span>'

    if home:
        body = home_body(t, ui, prefix, cta)
    elif page == "privacy":
        contact = ""
        if email:
            contact = (f'<p>{esc(t["privacy"]["contact"])} '
                       f'<a href="mailto:{esc(email)}">{esc(email)}</a>.</p>')
        body = page_body(t["privacy"]["title"], home_rel, f"""
    {paragraphs(t['privacy']['paragraphs'], ui)}
    {contact}
    <p class="note">{esc(t['privacy']['updated'])}</p>""")
    elif page == "releases":
        body = releases_body(t["releases"], lang)
    elif page == "guide":
        body = guide_body(t["guide"], ui, prefix)
    elif page == "roadmap":
        body = roadmap_body(t["roadmap"], cta, email, home_rel)
    elif page == "faq":
        faq = "\n".join(
            f'<details class="qa"><summary>{esc(i["q"])}</summary><p>{cite(i["a"], ui)}</p></details>'
            for i in t["faq"]["items"])
        body = page_body(t["faq"]["title"], home_rel, faq)
    else:
        sources = "\n".join(
            f'<li id="src-{s["id"]}">{s["citation"]} '
            f'<a href="{esc(s["url"])}" rel="noopener" lang="en">{esc(s["url"].replace("https://", ""))}</a></li>'
            for s in SOURCES)
        body = page_body(t["sources"]["title"], home_rel, f"""
    <p class="lead">{esc(t['sources']['lead'])}</p>
    <ol class="sources">{sources}</ol>""")

    year = datetime.date.today().year
    support = (f'<li><a href="mailto:{esc(email)}">{esc(t["footer"]["support"])}: {esc(email)}</a></li>'
               if email else "")

    return f"""<!doctype html>
<html lang="{lang['htmlLang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#e0f7fb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a1d26" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{url}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{CONFIG['appName']}">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(description)}">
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
    <a class="brand" href="{'#top' if home else home_rel}"><img src="{prefix}assets/icons/brand-mark.png" alt="" width="40" height="40">{CONFIG['appName']}</a>
    <nav aria-label="{esc(ui['menu'])}"><ul class="nav">{nav}</ul></nav>
    <details class="lang">
      <summary aria-label="{esc(ui['language'])}: {esc(lang['label'])}">{flag(lang['flag'])}<span>{esc(lang['label'])}</span><svg class="chev" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><path d="m6 9 6 6 6-6"/></svg></summary>
      <ul>{lang_links}</ul>
    </details>
  </div>
</header>

<main id="main">
{body}
</main>

<footer class="foot">
  <div class="wrap">
    <p class="brand"><img src="{prefix}assets/icons/brand-mark.png" alt="" width="34" height="34">{CONFIG['appName']}</p>
    <p>{esc(t['footer']['tagline'])}</p>
    <ul class="foot-links">
      <li><a href="{home_rel}faq/">{esc(t['faq']['title'])}</a></li>
      <li><a href="{home_rel}privacy/">{esc(t['nav']['privacy'])}</a></li>
      <li><a href="{home_rel}#disclaimer">{esc(t['disclaimer']['title'])}</a></li>
      <li><a href="{home_rel}sources/">{esc(t['sources']['title'])}</a></li>
      <li><a href="{home_rel}releases/"{' aria-current="page"' if page == "releases" else ""}>{esc(t['nav']['releases'])}</a></li>
      <li><a href="{home_rel}guide/"{' aria-current="page"' if page == "guide" else ""}>{esc(t['nav']['guide'])}</a></li>
      <li><a href="{home_rel}roadmap/"{' aria-current="page"' if page == "roadmap" else ""}>{esc(t['nav']['roadmap'])}</a></li>
      {support}
      <li><a href="#main">{esc(ui['backToTop'])}</a></li>
    </ul>
    <ul class="foot-langs">{foot_langs}</ul>
    <p class="small">© {year} <a href="{esc(CONFIG['ownerUrl'])}">{esc(CONFIG['owner'])}</a> · {esc(t['footer']['createdBy'].replace('{creator}', CONFIG['creator']))}</p>
    <p class="small">{esc(t['footer']['trademarks'])}</p>
  </div>
</footer>
</body>
</html>
"""


def release_date(r, rt, short=False):
    """Data (o intervallo) di una versione nel formato della lingua."""
    def ymd(iso):
        y, m, d = (int(x) for x in iso.split("-"))
        return y, m, d
    y1, m1, d1 = ymd(r["from"])
    months = rt["monthsShort"] if short else rt["months"]
    if r.get("to"):
        y2, m2, d2 = ymd(r["to"])
        if (y1, m1) == (y2, m2):
            pattern = rt["shortRange"] if short else rt["dateRange"]
            return pattern.format(d1=d1, d2=d2, month=months[m1 - 1], mon=months[m1 - 1], y=y1)
    pattern = rt["short"] if short else rt["date"]
    return pattern.format(d=d1, month=months[m1 - 1], mon=months[m1 - 1], y=y1)


def release_builds(r, rt):
    b = r["builds"]
    return f'{rt["build"]} {b[0]}' + (f"–{b[-1]}" if len(b) > 1 else "")


RELEASES_JS = """<script>
/* Novità: banner fisso che si compatta, indice sincronizzato con lo scorrimento,
   versioni a blocchi di 5. Senza script la pagina mostra tutte le versioni. */
(function(){
  var head=document.querySelector('.rel-head'), top=document.querySelector('.top');
  var items=[].slice.call(document.querySelectorAll('.tl-item'));
  var links=[].slice.call(document.querySelectorAll('.rel-idx a,.rel-row a'));
  var row=document.querySelector('.rel-row');
  var mores=[].slice.call(document.querySelectorAll('.rel-more button,.idx-more'));
  var STEP=5, shown=items.length, last='';
  function topH(){ return top?top.offsetHeight:60; }
  function layout(){
    head.style.top=topH()+'px';
    var h=topH()+head.offsetHeight+16;
    document.documentElement.style.setProperty('--rel-idx-top',h+'px');
  }
  function current(){
    var line=topH()+head.offsetHeight+40, cur=items[0];
    items.slice(0,shown).forEach(function(it){ if(it.getBoundingClientRect().top<=line) cur=it; });
    if(window.innerHeight+window.scrollY>=document.documentElement.scrollHeight-2) cur=items[shown-1]||cur;
    return cur.dataset.v;
  }
  function sync(){
    head.classList.toggle('compact', window.scrollY>40);
    layout();
    var v=current(); if(v===last) return; last=v;
    links.forEach(function(a){ a.classList.toggle('on', a.dataset.v===v); });
    var chip=row&&row.querySelector('a[data-v="'+v+'"]');
    if(chip&&getComputedStyle(row).display!=='none'){ row.scrollTo({left:chip.offsetLeft-row.clientWidth/2+chip.clientWidth/2,behavior:'smooth'}); }
  }
  function show(n){
    shown=Math.min(n,items.length);
    items.forEach(function(it,i){ it.hidden=i>=shown; });
    links.forEach(function(a){ var i=items.findIndex(function(it){return it.dataset.v===a.dataset.v;}); a.hidden=i>=shown; });
    mores.forEach(function(b){ b.hidden=shown>=items.length; });
    last=''; sync();
  }
  function go(el){
    head.classList.add('compact'); layout();
    window.scrollTo({top:el.getBoundingClientRect().top+window.scrollY-(topH()+head.offsetHeight+16),behavior:'smooth'});
  }
  links.forEach(function(a){ a.addEventListener('click',function(ev){
    ev.preventDefault(); var t=document.getElementById(a.getAttribute('href').slice(1));
    go(t); history.replaceState(null,'',a.getAttribute('href'));
  }); });
  mores.forEach(function(b){ b.addEventListener('click',function(){ var first=items[shown]; show(shown+STEP); if(first) go(first); }); });
  var start=STEP, m=location.hash.match(/^#v(.+)$/);
  if(m){ var ti=items.findIndex(function(it){return it.dataset.v===m[1];}); if(ti>=STEP) start=Math.ceil((ti+1)/STEP)*STEP; }
  window.addEventListener('scroll',sync,{passive:true}); window.addEventListener('resize',sync);
  show(start);
  if(m){ var tg=document.getElementById('v'+m[1]); if(tg) setTimeout(function(){ go(tg); },50); }
})();
</script>"""


ROADMAP_JS = """<script>
/* Roadmap: la barra delle tappe segue lo scorrimento. Senza script restano le ancore. */
(function(){
  var bar=document.querySelector('.rm-steps'), top=document.querySelector('.top');
  var links=[].slice.call(bar.querySelectorAll('a'));
  var stops=links.map(function(a){ return document.getElementById(a.getAttribute('href').slice(1)); });
  function sync(){
    var h=top?top.offsetHeight:60; bar.style.top=h+'px';
    var line=h+bar.offsetHeight+80, k=0;
    stops.forEach(function(s,i){ if(s.getBoundingClientRect().top<=line) k=i; });
    if(window.innerHeight+window.scrollY>=document.documentElement.scrollHeight-2) k=stops.length-1;
    links.forEach(function(a,i){ a.classList.toggle('on',i===k); if(i===k) a.setAttribute('aria-current','step'); else a.removeAttribute('aria-current'); });
  }
  window.addEventListener('scroll',sync,{passive:true}); window.addEventListener('resize',sync); sync();
})();
</script>"""


def roadmap_body(rm, cta, email, home_rel):
    """Pagina «Roadmap»: tappe dopo il lancio, bisogno e soluzione per ogni funzione (issue #4)."""
    q1, q2 = rm["quotes"]
    tag = {"free": ("free", rm["free"]), "pro": ("pro", rm["pro"]), "idea": ("idea", rm["idea"])}
    subject = urllib.parse.quote(rm["ideaSubject"])
    mail = f"mailto:{esc(email)}?subject={subject}" if email else ""
    idea_btn = f'<a class="btn ghost" href="{mail}">{esc(rm["ctaIdea"])}</a>' if mail else ""
    legend = esc(rm["legend"]).replace("{free}", f'<span class="tag free">{esc(rm["free"])}</span>') \
        .replace("{pro}", f'<span class="tag pro">{esc(rm["pro"])}</span>')
    steps = "".join(f'<li><a href="#{s["id"]}"{" class=\"on\"" if i == 0 else ""}>{esc(rm["stages"][s["id"]]["short"])}</a></li>'
                    for i, s in enumerate(ROADMAP["stages"]))
    stops = []
    for i, s in enumerate(ROADMAP["stages"]):
        st = rm["stages"][s["id"]]
        cards = []
        for f in s["features"]:
            ft = rm["features"][f["id"]]
            cls, label = tag[f["tier"]]
            cards.append(f"""<article class="fcard"><div class="fcard-top"><span class="ico" aria-hidden="true">{f['icon']}</span><h3>{esc(ft['title'])}</h3><span class="tag {cls}">{esc(label)}</span></div>
<p class="need">{esc(q1 + ft['need'] + q2)}</p><p class="arrow">{esc(rm['solution'])}</p><p class="sol">{esc(ft['solution'])}</p></article>""")
        stops.append(f"""<section class="stop{' now' if i == 0 else ''}" id="{s['id']}" aria-labelledby="{s['id']}-t">
  <div class="stop-when"><p class="k">{esc(st['kicker'])}</p><h2 class="l" id="{s['id']}-t">{esc(st['label'])}</h2></div>
  <div class="stop-body"><p class="intro">{esc(st['intro'])}</p><div class="fcards">{''.join(cards)}</div></div>
</section>""")
    propose = ""
    if mail:
        propose = f"""<a class="btn" href="{mail}">{esc(rm['proposeButton']).replace('{email}', esc(email))}</a>"""
    fine = esc(rm["fineprint"]).replace("{link}", f'<a href="{home_rel}#disclaimer">{esc(rm["fineprintLink"])}</a>')
    return f"""<section class="rm-hero"><div class="wrap">
  <p class="eyebrow">{esc(rm['eyebrow'])}</p>
  <h1>{esc(rm['title'])}</h1>
  <p class="sub">{esc(rm['subtitle'])}</p>
  <div class="ctas">{cta}{idea_btn}</div>
  <p class="legend">{legend}</p>
</div><svg class="hero-waves" viewBox="0 0 1200 60" preserveAspectRatio="none" aria-hidden="true"><path d="M0 30 C 200 0 400 60 600 30 S 1000 0 1200 30 V60 H0z"/></svg></section>
<nav class="rm-steps" aria-label="{esc(rm['stagesLabel'])}"><ol>{steps}</ol></nav>
<section class="sec rm"><div class="wrap"><div class="journey">
{chr(10).join(stops)}
</div></div></section>
<section class="sec rm-end"><div class="wrap narrow">
  <div class="propose"><h2>{esc(rm['proposeTitle'])}</h2><p>{esc(rm['proposeText'])}</p>{propose}</div>
  <p class="fineprint">{fine}</p>
</div></section>
{ROADMAP_JS}"""


def releases_body(rt, lang):
    """Pagina «Novità»: banner fisso, indice delle versioni e cronologia (mockup D, issue #1)."""
    links = "".join(
        f'<a href="#v{esc(r["version"])}" data-v="{esc(r["version"])}">{esc(r["version"])}'
        f'<small>{esc(release_date(r, rt, short=True))}</small></a>' for r in RELEASES)
    items = []
    for i, r in enumerate(RELEASES):
        v = r["version"]
        it = rt["items"][v]
        badges = ""
        if i == 0:
            badges += f' <span class="pill new">{esc(rt["latest"])}</span>'
        if r.get("firstTestflight"):
            badges += f' <span class="pill">{esc(rt["firstTestflight"])}</span>'
        intro = f'<p>{esc(it["intro"])}</p>' if it.get("intro") else ""
        groups = "".join(
            f'<h3>{esc(gr["title"])}</h3><ul>' + "".join(f"<li>{esc(pt)}</li>" for pt in gr["points"]) + "</ul>"
            for gr in it["groups"])
        items.append(f"""<div class="tl-item{' first' if i == 0 else ''}" id="v{esc(v)}" data-v="{esc(v)}"><article class="tl-card rel">
  <h2>{esc(v)}{badges}</h2>
  <p class="meta"><time datetime="{r['from']}">{esc(release_date(r, rt))}</time> · {esc(release_builds(r, rt))}</p>
  {intro}{groups}
</article></div>""")
    return f"""<section class="page-head rel-head">
  <div class="wrap">
    <p class="eyebrow"><a href="../">{CONFIG['appName']}</a></p>
    <h1>{esc(rt['title'])}</h1>
    <p class="lead">{esc(rt['lead'])}</p>
    <nav class="rel-row" aria-label="{esc(rt['versions'])}">{links}<button class="idx-more" type="button" hidden>{esc(rt['moreChip'])}</button></nav>
  </div>
</section>
<section class="sec page">
  <div class="wrap">
    <div class="rel-grid">
      <nav class="rel-idx" aria-label="{esc(rt['versions'])}"><p>{esc(rt['versions'])}</p>{links}<button class="idx-more" type="button" hidden>{esc(rt['moreIndex'])}</button></nav>
      <div>
        <div class="tl">
{chr(10).join(items)}
        </div>
        <div class="rel-more"><button type="button" hidden>{esc(rt['more'])}</button></div>
      </div>
    </div>
  </div>
</section>
{RELEASES_JS}"""


GUIDE_JS = """<script>
/* Manuale: una sola scheda aperta; i riquadri aprono il loro argomento; #id apre l'argomento.
   Senza script le schede funzionano lo stesso (con l'attributo name restano esclusive). */
(function(){
  var all=[].slice.call(document.querySelectorAll('.chb')), top=document.querySelector('.top'), ready=false;
  function go(d){ scrollTo({top:d.getBoundingClientRect().top+scrollY-((top?top.offsetHeight:60)+12),behavior:'smooth'}); }
  setTimeout(function(){ ready=true; },400);
  all.forEach(function(d){ d.addEventListener('toggle',function(){
    if(d.open&&ready){ all.forEach(function(o){ if(o!==d&&o.open) o.open=false; }); requestAnimationFrame(function(){ go(d); }); }
  }); });
  [].slice.call(document.querySelectorAll('.tile')).forEach(function(t){ t.addEventListener('click',function(ev){
    ev.preventDefault(); var d=document.querySelector(t.getAttribute('href')); if(!d) return;
    if(!d.open) d.open=true; else go(d); history.replaceState(null,'',t.getAttribute('href'));
  }); });
  /* Ancore italiane della prima versione: portano alle ancore stabili in inglese (usate dall'app, issue #2). */
  var OLD={'primi-passi':'getting-started','promemoria':'reminders','bicchieri':'glasses','oggi-storico':'today-history','obiettivo':'goal','esporta':'export-import','watch':'apple-watch','widget':'widgets','impostazioni':'settings','aiuto':'troubleshooting'};
  var k=location.hash.slice(1); if(OLD[k]) history.replaceState(null,'','#'+OLD[k]);
  var h=location.hash&&document.getElementById(location.hash.slice(1));
  if(h&&h.classList.contains('chb')){ all.forEach(function(o){ o.open=(o===h); }); setTimeout(function(){ go(h); },60); }
})();
/* Galleria degli screenshot: un dispositivo alla volta, una schermata alla volta. */
[].slice.call(document.querySelectorAll('.gal')).forEach(function(g){
  g.classList.add('js');
  var dev=g.querySelector('.gal-dev.on').dataset.d, idx=0;
  var prev=g.querySelector('.gal-prev'), next=g.querySelector('.gal-next'), dots=g.querySelector('.gal-dots'), count=g.querySelector('.gal-count');
  function figs(){ return [].slice.call(g.querySelectorAll('.gal-set[data-d="'+dev+'"] .shot')); }
  function draw(){
    var f=figs(), n=f.length;
    [].slice.call(g.querySelectorAll('.gal-dev')).forEach(function(b){ var on=b.dataset.d===dev; b.classList.toggle('on',on); b.setAttribute('aria-pressed',on); });
    [].slice.call(g.querySelectorAll('.gal-set')).forEach(function(s){ s.classList.toggle('on', s.dataset.d===dev); });
    f.forEach(function(x,i){ x.classList.toggle('on', i===idx); });
    g.querySelector('.gal-nav').hidden = n<2;
    dots.innerHTML=''; f.forEach(function(_,i){ var d=document.createElement('button'); d.type='button'; d.className='gal-dot'+(i===idx?' on':''); d.setAttribute('aria-label',(i+1)+' / '+n); d.onclick=function(){ idx=i; draw(); }; dots.appendChild(d); });
    count.textContent=(idx+1)+' / '+n; prev.disabled=idx===0; next.disabled=idx===n-1;
  }
  [].slice.call(g.querySelectorAll('.gal-dev')).forEach(function(b){ b.addEventListener('click',function(){ dev=b.dataset.d; idx=0; draw(); }); });
  prev.addEventListener('click',function(){ if(idx>0){ idx--; draw(); } });
  next.addEventListener('click',function(){ if(idx<figs().length-1){ idx++; draw(); } });
  draw();
});
</script>"""


SHOT_EXT = (".png", ".jpg", ".jpeg", ".webp", ".svg")


def shot_file(name):
    """Screenshot del manuale in src/assets/img/guide/ (None se non c'è ancora)."""
    for ext in SHOT_EXT:
        if (SRC / "assets" / "img" / "guide" / f"{name}{ext}").exists():
            return f"{name}{ext}"
    return None


def guide_gallery(meta, ch, gt, prefix):
    """Screenshot di un capitolo: selettore del dispositivo sopra, sequenza con ‹ › e pallini sotto.
    Compaiono solo i dispositivi con almeno un file; senza file nessuna galleria."""
    devices = gt["devices"]
    sets = {}
    for shot, caption in zip(meta["shots"], ch["shots"]):
        f = shot_file(shot["name"])
        if f:
            sets.setdefault(shot["device"], []).append((f, caption))
    if not sets:
        return ""
    order = [d for d in "PDMW" if d in sets]
    tabs = "".join(f'<button type="button" class="gal-dev{" on" if i == 0 else ""}" data-d="{d}" aria-pressed="{"true" if i == 0 else "false"}">{esc(devices[d])}</button>'
                   for i, d in enumerate(order))
    views = ""
    for i, d in enumerate(order):
        figs = "".join(
            f'<figure class="shot{" on" if j == 0 else ""}"><div class="fr {d}"><img src="{prefix}assets/img/guide/{f}" alt="{esc(c)}" loading="lazy"></div>'
            f'<figcaption>{esc(c)}</figcaption></figure>' for j, (f, c) in enumerate(sets[d]))
        views += f'<div class="gal-set{" on" if i == 0 else ""}" data-d="{d}">{figs}</div>'
    return f"""<div class="gal">
  <div class="gal-devs" role="group" aria-label="{esc(gt['deviceLabel'])}">{tabs}</div>
  <div class="gal-view">{views}</div>
  <div class="gal-nav"><button type="button" class="gal-prev" aria-label="{esc(gt['prevShot'])}">‹</button><span class="gal-dots"></span><span class="gal-count"></span><button type="button" class="gal-next" aria-label="{esc(gt['nextShot'])}">›</button></div>
</div>"""


def guide_body(gt, ui, prefix):
    """Pagina «Manuale»: riquadri degli argomenti e schede che si aprono una alla volta (mockup B, issue #3)."""
    devices = gt["devices"]

    def tags(code):
        return '<span class="devs">' + "".join(f"<span>{esc(devices[c])}</span>" for c in code) + "</span>"

    tiles, chapters = [], []
    for i, (meta, ch) in enumerate(zip(GUIDE, gt["chapters"])):
        cid = meta["id"]
        tiles.append(f'<a class="tile" href="#{cid}"><span class="i" aria-hidden="true">{meta["icon"]}</span>'
                     f'<b>{esc(ch["title"])}</b><span>{esc(ch["intro"])}</span></a>')
        body = ""
        for code, sec in zip(meta["sections"], ch["sections"]):
            body += f'<h3>{esc(sec["title"])}{tags(code)}</h3>'
            body += "".join(f"<p>{cite(x, ui)}</p>" for x in sec["text"])
            if sec["steps"]:
                body += '<ol class="passi">' + "".join(f"<li>{cite(x, ui)}</li>" for x in sec["steps"]) + "</ol>"
            body += "".join(f"<p>{cite(x, ui)}</p>" for x in sec["after"])
        shots_html = guide_gallery(meta, ch, gt, prefix)
        chapters.append(f"""<details class="chb" name="guide" id="{cid}"{' open' if i == 0 else ''}>
  <summary><span aria-hidden="true">{meta['icon']}</span> {esc(ch['title'])}<small>{esc(ch['intro'])}</small></summary>
  <div class="chb-body{' has-shots' if shots_html else ''}"><div>{body}</div>{shots_html}</div>
</details>""")
    return f"""<section class="page-head">
  <div class="wrap narrow">
    <p class="eyebrow"><a href="../">{CONFIG['appName']}</a></p>
    <h1>{esc(gt['title'])}</h1>
    <p class="lead guide-lead">{esc(gt['lead'])}</p>
  </div>
</section>
<section class="sec page">
  <div class="wrap">
    <div class="tiles">{''.join(tiles)}</div>
{chr(10).join(chapters)}
  </div>
</section>
{GUIDE_JS}"""


def render_version_json(langs):
    """Versione più recente per piattaforma, letta dall'app (#74) e pagina delle novità per lingua."""
    r = RELEASES[0]
    platforms = ("ios", "ipados", "macos", "watchos")
    data = {
        "latest": {p: r["version"] for p in platforms},
        "build": {p: r["builds"][-1] for p in platforms},
        "date": r.get("to") or r["from"],
        "notesURL": {l["code"]: f"{SITE}/{l['path']}/releases/" for l in langs},
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def page_body(h1, home_rel, content):
    """Corpo delle pagine dedicate (privacy, domande, fonti)."""
    return f"""<section class="page-head">
  <div class="wrap narrow">
    <p class="eyebrow"><a href="{home_rel}">{CONFIG['appName']}</a></p>
    <h1>{esc(h1)}</h1>
  </div>
</section>
<section class="sec page">
  <div class="wrap narrow">
    {content}
  </div>
</section>"""


def home_body(t, ui, prefix, cta):
    """Corpo della pagina principale."""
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
    moments = cards(t["moments"]["items"], ui, cls="card moment")
    closing_cta = cta.replace('class="btn primary', 'class="btn primary big')

    return f"""<section class="hero" id="top">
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

<section id="disclaimer" class="sec alt">
  <div class="wrap narrow">
    <div class="warning">
      <h2>{esc(t['disclaimer']['title'])}</h2>
      {paragraphs(t['disclaimer']['paragraphs'], ui)}
    </div>
  </div>
</section>

<section id="closing" class="sec closing">
  <div class="wrap narrow center">
    <h2>{esc(t['closing']['title'])}</h2>
    <blockquote class="story"><p>{esc(t['closing']['story'])}</p>
      <footer>— {esc(t['closing']['signature'])}</footer></blockquote>
    <div class="ctas center">{closing_cta}</div>
  </div>
</section>"""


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
<p class="brand"><img src="assets/icons/brand-mark.png" alt="" width="48" height="48">{CONFIG['appName']}</p>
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
<p class="brand"><img src="{SITE}/assets/icons/brand-mark.png" alt="" width="48" height="48">{CONFIG['appName']}</p>
<p>404</p><ul class="foot-langs">{links}</ul></main></body></html>
"""


def render_sitemap(langs):
    default = next(l for l in langs if l["code"] == CONFIG["defaultLanguage"])
    urls = []
    for page, sub in PAGES.items():
        alts = "\n".join(f'    <xhtml:link rel="alternate" hreflang="{l["hreflang"]}" href="{SITE}/{l["path"]}/{sub}"/>'
                         for l in langs)
        alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/{default["path"]}/{sub}"/>'
        for l in langs:
            urls.append(f"""  <url>
    <loc>{SITE}/{l['path']}/{sub}</loc>
    <lastmod>{TODAY}</lastmod>
{alts}
  </url>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
{chr(10).join(urls)}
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
    rm_missing = [f["id"] for s in ROADMAP["stages"] for f in s["features"] if f["id"] not in ref["roadmap"]["features"]]
    rm_missing += [s["id"] for s in ROADMAP["stages"] if s["id"] not in ref["roadmap"]["stages"]]
    if rm_missing:
        raise SystemExit(f"Roadmap senza testi in it.json: {rm_missing}")
    # Manuale: le ancore sono stabili (l'app ci punta, issue #2) e i testi devono corrispondere a guide.json.
    ids = [m["id"] for m in GUIDE]
    if len(set(ids)) != len(ids) or not all(re.fullmatch(r"[a-z][a-z-]*", i) for i in ids):
        raise SystemExit(f"Ancore del Manuale doppie o non valide: {ids}")
    chs = ref["guide"]["chapters"]
    bad = [] if len(chs) == len(GUIDE) else [f"{len(chs)} capitoli in it.json, {len(GUIDE)} in guide.json"]
    for m, ch in zip(GUIDE, chs):
        if len(m["sections"]) != len(ch["sections"]) or len(m["shots"]) != len(ch["shots"]):
            bad.append(m["id"])
    if bad:
        raise SystemExit(f"Manuale: guide.json e it.json non corrispondono: {bad}")
    missing = [r["version"] for r in RELEASES if r["version"] not in ref["releases"]["items"]]
    if missing:
        raise SystemExit(f"Versioni senza testi in it.json: {missing}")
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
        for block in [t["meta"]] + [t["pages"][p] for p in PAGES if p != "home"]:
            for key, limit in SEO_LIMITS.items():
                n = len(block[key])
                if n > limit:
                    print(f"  {lang['code']}: '{block[key][:30]}…' lungo {n} caratteri (massimo {limit})")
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
        for page, sub in PAGES.items():
            d = OUT / lang["path"] / sub
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(render_page(lang, texts[lang["code"]], langs, page), encoding="utf-8")
        print(f"  {lang['path']}/ + {', '.join(p for p in PAGES.values() if p)}")
    (OUT / "index.html").write_text(render_root(langs), encoding="utf-8")
    (OUT / "404.html").write_text(render_404(langs), encoding="utf-8")
    (OUT / "sitemap.xml").write_text(render_sitemap(langs), encoding="utf-8")
    (OUT / "version.json").write_text(render_version_json(langs), encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Sito generato in {OUT} ({len(langs)} lingue, immagini: {STYLE}).")


if __name__ == "__main__":
    main()
