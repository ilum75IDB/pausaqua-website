# PausAqua — sito web

Sito di presentazione di **PausAqua**, l'app che ricorda di bere acqua e di alzarsi dalla scrivania, per iPhone, iPad, Mac e Apple Watch.

Una pagina sola in 10 lingue (italiano, inglese USA e Regno Unito, spagnolo, tedesco, francese, portoghese di Portogallo e Brasile, rumeno, olandese). Racconta come funziona l'app e i benefici dell'acqua, con le fonti scientifiche. Riporta anche la privacy e l'avvertenza che PausAqua **non è un dispositivo medico**.

Pubblicato con GitHub Pages su https://pausaqua.app (dominio registrato su name.com; HTTPS con certificato di GitHub Pages)

## Struttura

```
build.py              # genera public/ (solo Python 3, nessuna dipendenza)
site.config.json      # indirizzo del sito, editore, email di supporto, link App Store, lingue
src/
├── i18n/<lingua>.json  # testi; it.json è il riferimento
├── sources.json        # fonti scientifiche (uguali per tutte le lingue)
└── assets/             # style.css, icone, immagini
.github/workflows/pages.yml   # a ogni push su main: build.py e pubblicazione
```

## Anteprima locale

```bash
python3 build.py
python3 -m http.server 8015 --bind 127.0.0.1 -d public
open http://localhost:8015/it/
```

Serve il server locale. Se apri `index.html` direttamente dal disco (`file://`), il cambio di lingua non funziona: i link puntano alle cartelle (`../en/`) e solo un server apre da sé il loro `index.html`.

## Regole per i testi

- `build.py` controlla che ogni lingua abbia le stesse chiavi e le stesse citazioni dell'italiano. Una lingua che non torna viene saltata.
- Avvisa anche quando `meta.title` supera 65 caratteri o `meta.description` ne supera 160.
- Le citazioni si scrivono `[[id]]` subito dopo la frase, con l'`id` di `sources.json`. Nella pagina diventano numeri collegati all'elenco delle fonti, nell'ordine in cui compaiono.
- Un'affermazione sulla salute si aggiunge solo con una fonte verificata.
- Un testo cambiato in `it.json` va cambiato anche nelle altre 9 lingue, con una traduzione adattata e non parola per parola.

## Indicizzazione

- Ogni lingua ha la sua pagina (`/it/`, `/en/`, `/en-gb/`, …) con `canonical`, `hreflang` (e `x-default` sull'inglese), Open Graph e dati strutturati (`WebPage`, `SoftwareApplication`, `FAQPage`).
- Ci sono anche `sitemap.xml` e `robots.txt`.
- La radice `/` porta alla lingua del browser e non viene indicizzata.
- Il sito non usa cookie, non ha strumenti di analisi e non carica risorse da altri siti.

---

Apple, iPhone, iPad, Mac, Apple Watch, iCloud e App Store sono marchi di Apple Inc.
