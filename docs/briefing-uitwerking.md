# Briefinguitwerking - Website en beheerdersomgeving Gemeente Opmeer

**Bron:** Briefing 4 - Beide Keuzedelen (K0722 & K0505) - Website Gemeente, versie 1.0, 19 november 2026.  
**Projectperiode:** 19 november 2026 t/m 14 januari 2027.  
**Status:** werkdocument. Laat dit door de opdrachtgever/docent controleren en vul bewijs en persoonlijke reflecties zelf aan.

## 1. Eisen uit de briefing en projectstatus

| Briefingeis | Uitwerking in dit project | Nog zelf aantonen of afronden |
|---|---|---|
| Moderne, publiek toegankelijke gemeentelijke frontend | Publieke homepage, zoeken, inhoudelijke pagina's, dienstenfilters, nieuws, projecten, bekendmakingen/werken-bij en aanvraagformulier | Responsive en toegankelijkheid handmatig testen; echte gebruikerstest |
| Logo en huisstijl van de eigen woongemeente | Officieel Opmeer-logo lokaal opgenomen; kleuren gebaseerd op de officiële Opmeer-site | Opdrachtgever/docent laten bevestigen dat gebruik voor deze schoolopdracht passend is |
| Homepage met taken, actualiteit en dynamische databasezoekfunctie | Nieuws, diensten, projecten, bekendmakingen en zoekresultaten laden via de API uit SQLite | Zoekresultaten en content laten toetsen door opdrachtgever |
| Digitaal loket: producten/diensten met filters | Dienstencatalogus filtert op thema en doelgroep; CMS beheert de inhoud | Inhoudelijke volledigheid en eventuele aanvullende filters valideren |
| Interactieve burgerflow gekoppeld aan database | Formulier voor melding openbare ruimte en afspraakaanvraag; server-side validatie en statusbeheer | Formulieren testen met gebruikers; echte gemeentelijke workflow valt buiten dit prototype |
| Projecten, nieuws/bekendmakingen en werken-bij/contact beheerd via CMS | CMS heeft CRUD voor nieuws, diensten, projecten en overige pagina's, inclusief status en afbeelding | Werkelijke content, vacatures, publicaties en afbeeldingen toevoegen |
| Veilige login, authenticatie en autorisatie | Scrypt-wachtwoordhashes, server-side sessietokens, rollen `admin`/`editor`, CSRF-controle | HTTPS, productiegeheimen, logging, externe security review en accountbeleid in productie |
| Volledige CRUD voor nieuws, diensten en projecten, inclusief afbeeldingen/status | API en CMS ondersteunen toevoegen, bekijken, bewerken, verwijderen, concept/publicatie en veilige afbeeldingsupload | Upload- en CMS-flow in de browser testen; herstel-/back-upbeleid bepalen |
| Inzendingen bekijken en afhandelen | CMS-inbox met statussen ontvangen/in behandeling/afgehandeld/afgewezen en verwijderen | Medewerkerproces met opdrachtgever bespreken |
| WCAG 2.2, responsive en toegankelijkheid aantoonbaar maken | Semantische HTML, labels, skip-links, toetsenbordfocus, live-meldingen, responsive CSS en reduced-motion ondersteuning | Geen conformiteit claimen vóór handmatige WCAG-test, screenreadercheck en Lighthouse-rapport |
| Eigen SMART-leerdoelen | Vier conceptdoelen staan hieronder | Kies doelen die echt bij je eigen startsituatie passen; bespreek ze en voeg bewijs toe |
| Architectuur en frameworkkeuze | Flask, REST-API en SQLite; ontwerp hieronder | Bevestigen met opdrachtgever/docent; definitieve Go/No-Go vastleggen |
| Security & privacy (AVG) | Hashing, SQL-parameters, validatie, CSRF, beperkte sessies en bewaartermijn voor demo-inzendingen | Dit maakt het systeem niet AVG-productiegeschikt; laat grondslag, privacyverklaring, verwerkersrol en bewaartermijnen beoordelen |
| Individueel werk, GitHub en Simulise | Broncode hoort op GitHub; project-, sprint-, test- en reflectieverslagen in Simulise | Zelf je commits, voortgang, AI-gebruik en sprintretrospectives bijhouden |
| Eindpresentatie en CGI | Technische onderwerpen en demo zijn opgenomen als opleverchecklist | Zelf uitvoeren en je keuzes mondeling kunnen uitleggen |

### Voorstel voor SMART-leerdoelen (personaliseer vóór inleveren)

Dit zijn **concepten**, geen bewijs dat jij de doelen al hebt behaald. Pas de formulering aan op wat je al kunt en bespreek ze in Sprint 0.

1. **Backend/API:** uiterlijk 17 december 2026 bouw en demonstreer ik met Flask en SQLite minimaal drie CRUD-flows (nieuws, diensten en projecten) en kan ik de datastroom van formulier tot database uitleggen.
2. **Toegankelijk frontend:** uiterlijk 17 december 2026 test ik de homepage, zoekpagina, detailpagina, aanvraagflow en CMS op minimaal drie schermbreedtes en volledig met toetsenbord; ik leg gevonden problemen en oplossingen vast.
3. **Security:** uiterlijk 3 januari 2027 schrijf en voer ik minimaal acht geautomatiseerde backendtests uit voor login, rollen, CSRF, validatie, concept/publicatiestatus, inzendingen en zoekinvoer; ik licht de resultaten toe.
4. **Reflectie/documentatie:** uiterlijk 13 januari 2027 lever ik in Simulise een bijgewerkte eisenmatrix, architectuur/datamodel, testresultaten en een kritische reflectie met bewijs per SMART-doel op.

## 2. Doelgroepen en gebruikersbehoeften

| Doelgroep | Behoefte | Belangrijke ontwerpkeuze |
|---|---|---|
| Inwoners | Snel een gemeentelijke dienst vinden en begrijpen wat nodig is | Directe taken, duidelijke zoekfunctie, korte samenvattingen en detailpagina |
| Bezoekers | Praktische informatie, openingstijden en contact vinden | Herkenbare navigatie, contact- en openingstijdenpagina |
| Ondernemers | Relevante informatie kunnen vinden | Doorzoekbare inhoud en doelgroepveld |
| Redacteuren | Nieuws, diensten en projecten zonder programmeerkennis beheren | CMS-formulier, conceptstatus, filters en voorbeeldweergave via publieke detailpagina |
| Medewerker die inzendingen afhandelt | Meldingen/afspraakverzoeken terugvinden en voortgang registreren | Afgeschermde inbox en afhandelstatus |
| Beheerder | Accounts en privacygevoelige inzendingen kunnen beheren | Rolgebaseerde toegang; verwijderrechten voor inzendingen beperkt tot admin |

### Gebruikersverhalen en acceptatiecriteria

- Als inwoner wil ik op een onderwerp zoeken, zodat ik relevante gepubliceerde gemeentelijke informatie vind. **Acceptatie:** de resultaten komen uit de database, concepten verschijnen niet openbaar en lege resultaten geven een duidelijke melding.
- Als inwoner wil ik diensten filteren op thema en doelgroep, zodat ik een passende dienst kan vinden. **Acceptatie:** beide filters werken afzonderlijk en gecombineerd; detailpagina toont dezelfde gepubliceerde inhoud.
- Als inwoner wil ik een melding of afspraakverzoek indienen, zodat een medewerker het verzoek kan behandelen. **Acceptatie:** client- en servervalidatie controleren verplichte velden; expliciete prototype/privacybevestiging is nodig; succesvolle aanvraag krijgt een referentie.
- Als redacteur wil ik nieuws, diensten, projecten en pagina's toevoegen, wijzigen, publiceren en verwijderen. **Acceptatie:** alleen ingelogde redacteuren/beheerders kunnen schrijven; concepten blijven privé; conflicterende slugs en ongeldige invoer geven een foutmelding.
- Als medewerker wil ik inzendingen bekijken en een status aanpassen, zodat de afhandeling zichtbaar is. **Acceptatie:** inbox vereist login; status wordt server-side gevalideerd; alleen admin mag inzendingen verwijderen.
- Als gebruiker met toetsenbord of screenreader wil ik de belangrijkste taken kunnen afronden. **Acceptatie:** logische koppen/labels, zichtbare focus, skip-links en live statusmeldingen; dit moet nog handmatig worden getest.

## 3. Productbacklog (voor Trello/Jira/GitHub Projects)

| ID | User story / taak | Prioriteit | Sprint | Status / bewijs |
|---|---|---:|---|---|
| P-01 | Publieke homepage, navigatie, zoeken en Opmeer-huisstijl | Must | 0-1 | Frontend aanwezig; zoekfunctie nu op API aansluiten |
| P-02 | Datamodel, SQLite en REST API | Must | 0-1 | Implementatie aanwezig; migratie- en integratietests uitbreiden |
| P-03 | Veilige medewerkerslogin en rollen | Must | 1 | API/CMS aanwezig; account via CLI aanmaken en browserflow testen |
| P-04 | CMS CRUD nieuws/diensten/projecten/pagina's en afbeeldingen | Must | 2-3 | Implementatie aanwezig; volledige browserdemo en autorisatietest |
| P-05 | Melding openbare ruimte en afspraakaanvraag | Must | 3 | Formulier/API aanwezig; gebruikerstest en inhoud opdrachtgever |
| P-06 | Inbox en statusbeheer inzendingen | Must | 3-4 | Implementatie aanwezig; proces met medewerker valideren |
| P-07 | WCAG 2.2, responsive, Lighthouse en SEO | Must | 4-6 | Nog te meten; issues registreren en hertesten |
| P-08 | Cross-browser, backend-security en onderhoudsdocumentatie | Must | 6-7 | Nog te plannen/uitvoeren |
| P-09 | Sprintretrospectives en kritische SMART-reflectie | Must | Elke sprint / 7 | Alleen invullen na echte sprint en met eigen bewijs |
| P-10 | CGI, live eindpresentatie en herstelronde | Must | Eind | 14 januari 2027; inhoud zelf voorbereiden |

Zet deze backlog ook in de door je opleiding gebruikte GitHub Projects/Trello/Jira-omgeving; deze tabel is geen vervanging van dat bewijs.

## 4. Sitemap en wireframebeschrijving

```text
Publieke website
├── Home
│   ├── Zoekfunctie en veelgezochte diensten (filter op thema/doelgroep)
│   ├── Nieuws
│   ├── Projecten
│   └── Bekendmakingen / werken bij
├── Producten en diensten
│   └── Detailpagina per onderwerp
├── Melding openbare ruimte / afspraak aanvragen
├── Openingstijden en contact
└── Medewerkerlogin
    └── CMS (afgeschermd)
        ├── Nieuws beheren
        ├── Diensten beheren
        ├── Projecten beheren
        ├── Pagina's/bekendmakingen beheren
        └── Inwonersinzendingen + status
```

### Wireframe per paginatype (tekstuele startversie)

- **Home:** skip-link; toegankelijkheidsopties; utility-navigatie; Opmeer-logo en hoofdnavigatie; zoekpaneel; dienstfilters en kaarten; actuele nieuwskaarten; projectkaarten; publicaties/werken-bij; contactfooter.
- **Zoekresultaten:** skip-link; logo; teruglink; zoekveld met label; live-resultaattelling; semantische resultatensectie.
- **Inhoudelijke detailpagina:** logo en teruglink; categorie; H1; samenvatting; optionele afbeelding; volledige tekst; terug naar overzicht.
- **Aanvraagformulier:** duidelijke prototype- en privacyuitleg; keuzelijst melding/afspraak; alleen relevante velden zichtbaar/verplicht; validatiefout of referentie in live-region.
- **Medewerkerlogin:** expliciete prototypemelding; gebruikersnaam/wachtwoord; foutmeldingen; geen default account.
- **CMS:** medewerkersrol; tabbladen content/inbox; contentformulier met status/datum/afbeelding; beheeracties; inzendingsoverzicht met status.

Maak voor Sprint 0 ook echte visuele wireframes (bijvoorbeeld Figma/papier) van elk paginatype, inclusief mobiel en beheergedeelte; de tekst hierboven is alleen de inhoudelijke schets.

## 5. Techniek, datamodel en API

### Frameworkkeuze

- **Frontend:** bestaande HTML, CSS en JavaScript behouden; dat voorkomt een onnodige frameworkmigratie.
- **Backend:** Flask (Python), omdat Python beschikbaar is in de werkomgeving en Flask een kleine REST-backend mogelijk maakt.
- **Database:** SQLite voor lokaal onderwijsprototype; geen aparte database-server nodig.
- **API:** JSON REST-endpoints onder `/api`.
- **Afbeeldingen:** lokale uploadmap met allowlist, typehandtekeningcontrole en limiet van 2 MB.

SQLite is niet bedoeld voor een publiek productieplatform met meerdere servers of gemeentelijke persoonsgegevens. Bespreek voor productie een beheerde relationele database en hosting.

### ERD (logisch)

```text
users (1) ───────< sessions

content
  id, type, slug, title, summary, category, keywords, body,
  target_group, status, published_at, image_url, created_at, updated_at
  type ∈ news | services | projects | pages
  UNIQUE(type, slug)

submissions
  id, type, name, email, phone, location, message, requested_date,
  status, privacy_accepted, created_at, updated_at
  type ∈ report | appointment
  status ∈ received | in_progress | completed | rejected
```

`users` bevat een gehashte wachtwoordwaarde en rol (`admin`/`editor`), nooit een leesbaar wachtwoord. `sessions` slaat alleen hashes van sessie- en CSRF-tokens op. Publieke API-antwoorden bevatten alleen gepubliceerde content; concepten en inzendingen vereisen autorisatie.

### API-overzicht

| Methode en pad | Toegang | Doel |
|---|---|---|
| `GET /api/health` | publiek | Lokale serverstatus |
| `GET /api/session` | publiek | CSRF-token ophalen en ingelogde rol opvragen |
| `POST /api/login`, `POST /api/logout` | CSRF | In-/uitloggen |
| `GET /api/content/{news,services,projects,pages}` | publiek | Gepubliceerde content; `?all=1` alleen voor medewerkers |
| `GET /api/content/by-slug/{slug}` | publiek | Een gepubliceerde detailpagina |
| `GET /api/search?q=...` | publiek | Doorzoekbare gepubliceerde content |
| `POST /api/content/{resource}` | editor/admin + CSRF | Content aanmaken |
| `PUT /api/content/{resource}/{id}` | editor/admin + CSRF | Content wijzigen |
| `DELETE /api/content/{resource}/{id}` | editor/admin + CSRF | Content verwijderen |
| `POST /api/admin/images` | editor/admin + CSRF | Veilige afbeeldingsupload |
| `POST /api/submissions` | publiek + CSRF | Melding of afspraakverzoek opslaan |
| `GET /api/admin/submissions` | medewerker | Inzendingen bekijken |
| `PATCH /api/admin/submissions/{id}` | medewerker + CSRF | Afhandelstatus wijzigen |
| `DELETE /api/admin/submissions/{id}` | admin + CSRF | Inzending definitief verwijderen |

Alle mutaties valideren gegevens server-side. SQL-waarden worden geparametriseerd; publieke inhoud wordt in de frontend met `textContent` opgebouwd, niet als ongecontroleerde HTML geïnterpreteerd.

## 6. Sprintindeling uit de briefing

| Sprint | Periode/bedoeling | Oplevering en bewijs |
|---|---|---|
| Sprint 0 | Week 1, start 19 november; scope/debrief, ontwerp en verdiepen | Weekplanning; 3-4 gepersonaliseerde SMART-doelen; doelgroepanalyse; user stories/backlog; sitemap; wireframes; datamodel/ERD/API; gekozen stack en risico's; Go/No-Go met Bart Ros uiterlijk 26 november |
| Ontwikkelsprints | Week 2 t/m week 5, end-to-end opleveren richting 17 december | Per sprint werkende verticale slice, tests en review; na iedere sprint retrospectief/contactverslag in Simulise |
| Hardening | Week 6 en week 7; geen nieuwe user stories | WCAG/Lighthouse, SEO, cross-browser- en backend-securitytests; onderhoudsdocumentatie; kritische SMART-reflectie |
| Eindafronding | Uiterlijk 14 januari 2027 | Broncode op GitHub; ontwerp-, sprint-, test- en reflectiedocumenten in Simulise; live presentatie publieke website + CMS; CGI over code, architectuur en toegankelijkheid |

### Retrospective-sjabloon (per sprint invullen na afloop)

- Sprint en datum:
- Wat was het afgesproken doel? Wat is daadwerkelijk opgeleverd? Bewijs/link:
- Wat ging goed en waarom?
- Wat ging niet goed / welke blokkade ontstond?
- Feedback opdrachtgever/gebruiker:
- Wat heb ik geleerd en welk SMART-doel raakt dit?
- Concrete verbeteractie, eigenaar en deadline:

### Kritische reflectie (zelf invullen met werkelijk bewijs)

Vul per SMART-doel in: beginsituatie, acties/keuzes, concreet bewijs (commit, test, ontwerp, feedback), resultaat ten opzichte van de meetbare norm, wat niet lukte, oorzaak en volgende stap. Verzin geen sprintresultaten of gebruikersfeedback.

## 7. Privacy, aannames en open beslissingen

- De publieke formulieren vragen beperkte contactgegevens om een demo-inzending behandelbaar te maken. Test alleen met fictieve waarden.
- Inzendingen worden lokaal in SQLite bewaard, na 30 dagen automatisch verwijderd en via het CMS verwijderbaar gemaakt. Er wordt geen e-mail verstuurd.
- Dit prototype is geen AVG-beoordeling, privacyverklaring, gemeentelijke authenticator of productievoorziening.
- De inhoud en openingstijden zijn voorbeelden; controleer ze voor een presentatie en presenteer fictieve berichten niet als officiële actuele bekendmakingen.
- Bespreek vóór verder bouwen: toegestane afbeeldings/licentiebron, gewenste rolverdeling, bewaartermijn, echte inhoud, productiehosting en welke WCAG/Lighthouse-norm de opdrachtgever verwacht.

## 8. AI-gebruik en individuele beoordeling

AI is gebruikt als programmeerhulp bij code en conceptdocumentatie. Controleer iedere wijziging, pas de doelen en aannames aan je eigen situatie aan en noteer in Simulise welke delen met AI-hulp zijn gemaakt, hoe je ze hebt nagekeken en wat je zelf hebt aangepast. Je moet de volledige datastroom, beveiligingskeuzes, tests en ontwerpbeslissingen zelf kunnen uitleggen tijdens het CGI.
