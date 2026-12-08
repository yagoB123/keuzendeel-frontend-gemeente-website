# Gemeente Opmeer - websiteprototype

Dit studieprototype combineert een publieke website met een Flask REST API, een SQLite-database en een CMS. De inhoud en inzendingen zijn bedoeld voor lokale demonstraties met verzonnen testgegevens; dit is geen officiële gemeentelijke dienst en geen productieklare gemeentelijke omgeving.

## Benodigd

- Python 3.10 of hoger
- Internetverbinding tijdens de eerste installatie van Flask

## Lokaal starten (Windows)

**Snelste manier:** dubbelklik op `start.bat`. Die maakt automatisch de virtual environment, installeert de packages, initialiseert de database, helpt je een CMS-account aan te maken als er nog geen is, en opent de site in je browser.

Handmatig (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python backend\app.py init-db
python backend\app.py create-user sitebeheer admin
python backend\app.py
```

Kies bij `create-user` een uniek wachtwoord van minimaal 12 tekens. Het wachtwoord wordt niet in de broncode opgeslagen. Open daarna <http://127.0.0.1:5000/>.

Gebruik voor de volledige website en de CMS-login deze Flask-server; open de site dus niet via VS Code Live Server. Live Server serveert alleen de HTML/CSS/JavaScript-bestanden en start de API en database niet. Er zijn expres geen standaard inloggegevens: maak eerst zelf een medewerkeraccount aan met `create-user`.

Maak desgewenst meer medewerkers aan met de rol `editor`:

```powershell
python backend\app.py create-user redacteur1 editor
```

De rollen `admin` en `editor` mogen inhoud beheren. Alleen `admin` mag inwonersinzendingen verwijderen. De database wordt automatisch aangemaakt in `instance\opmeer.sqlite3` en wordt niet naar GitHub gepusht.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Ingebouwde beveiligingsmaatregelen

- Wachtwoorden worden gehasht met Werkzeug scrypt; er zijn geen ingebouwde demo-inloggegevens.
- Login maakt een willekeurige, server-side opgeslagen sessie aan met een vervaltijd van acht uur.
- Wijzigende API-verzoeken vereisen een CSRF-token; sessie- en CSRF-cookies zijn `HttpOnly` en `SameSite=Strict`.
- SQL-query's gebruiken parameters. Content, formulierwaarden, rollen, statussen en datums worden server-side gevalideerd.
- Login- en inzendpogingen zijn per IP-adres beperkt. Inzendingen worden na 30 dagen verwijderd.
- Afbeeldingen worden beperkt tot JPG, PNG, GIF of WebP, maximaal 2 MB; SVG en externe afbeeldings-URL's zijn niet toegestaan.
- De app zet onder andere CSP-, `X-Frame-Options`-, `Referrer-Policy`- en `X-Content-Type-Options`-headers.

Dit is nog geen productiebeveiligingsreview. Publiceer de app niet zonder HTTPS, productieconfiguratie, privacy/juridische controle, back-up- en herstelbeleid, logging/monitoring en onafhankelijke beveiligingstests. Zet `OPMEER_COOKIE_SECURE=1` alleen aan achter een correct geconfigureerde HTTPS-verbinding.

## Opdracht- en beoordelingsdocumenten

Zie [docs/functioneel-ontwerp.md](docs/functioneel-ontwerp.md) voor de gebruikers, schermen, functionele eisen, flows en acceptatiecriteria. Zie [docs/briefing-uitwerking.md](docs/briefing-uitwerking.md) voor de eisenmatrix, doelgroep, backlog, sitemap, datamodel, API, Sprint 0-planning, SMART-doelen als concept en nog in te vullen reflecties.

Alleen code die je zelf kunt uitleggen en onderbouwen is geschikt voor je individuele beoordeling. Leg in je Simulise-documenten vast hoe AI is gebruikt en controleer de voorgestelde leerdoelen en ontwerpkeuzes met je opdrachtgever en docent.
