# PausAqua — sito web

Sito di presentazione di **PausAqua**, l'app che ricorda di bere acqua e di alzarsi dalla scrivania, per iPhone, iPad, Mac e Apple Watch.

Il sito è in 10 lingue: italiano, inglese USA e Regno Unito, spagnolo, tedesco, francese, portoghese di Portogallo e Brasile, rumeno, olandese. Per ogni lingua ci sono quattro pagine:

- **pagina principale** (`/it/`): come funziona l'app, benefici dell'acqua con le citazioni e avvertenza che PausAqua **non è un dispositivo medico**;
- **`/it/privacy/`**: informativa sulla privacy;
- **`/it/faq/`**: domande frequenti e contatto del supporto (`support@pausaqua.app`);
- **`/it/sources/`**: fonti scientifiche, collegate dalle citazioni numerate.

Pubblicato con GitHub Pages su https://pausaqua.app. Il dominio è registrato su name.com; l'HTTPS usa il certificato di GitHub Pages, che si rinnova da solo.

Indirizzi per App Store Connect:

| Campo | Indirizzo |
|---|---|
| Marketing | `https://pausaqua.app` |
| Supporto | `https://pausaqua.app/it/faq/` |
| Privacy | `https://pausaqua.app/it/privacy/` |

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
- Le citazioni si scrivono `[[id]]` subito dopo la frase, con l'`id` di `sources.json`. Nel sito diventano numeri collegati alla pagina delle fonti, numerati nell'ordine in cui compaiono. Passando sopra un numero col mouse compare il riferimento.
- Nelle risposte, `{email}` diventa il link all'email di supporto (`supportEmail` in `site.config.json`).
- Un'affermazione sulla salute si aggiunge solo con una fonte verificata.
- Un testo cambiato in `it.json` va cambiato anche nelle altre 9 lingue, con una traduzione adattata e non parola per parola.

## Indicizzazione

- Ogni pagina di ogni lingua (`/it/`, `/en/privacy/`, `/de/faq/`, …) ha `canonical`, `hreflang` (con `x-default` sull'inglese), titolo e descrizione propri (`pages` nei file delle lingue), Open Graph e dati strutturati: `WebPage` ovunque, `SoftwareApplication` nella principale, `FAQPage` nelle domande.
- Ci sono anche `sitemap.xml` (tutte le 40 pagine con le lingue alternative) e `robots.txt`.
- La radice `/` porta alla lingua del browser e non viene indicizzata.
- Il sito non usa cookie, non ha strumenti di analisi e non carica risorse da altri siti.

---

Apple, iPhone, iPad, Mac, Apple Watch, iCloud e App Store sono marchi di Apple Inc.
