# SafeCity Architecture

Describes the system as built at the end of Sprint 2 (`develop` and `main`, 2 Dec 2026). It updates the Sprint 0 Architecture Document to match the code. The editable diagrams are in [architecture.drawio](architecture.drawio) (open it in draw.io / diagrams.net); GitHub also draws the simpler diagrams below.

## 1. System overview

SafeCity is a server-rendered web app. Django renders every page as HTML on the server. A little JavaScript adds maps and refreshes some pages every 10 seconds. There is no separate frontend app and no mobile app: phones use the same site in the browser.

```mermaid
flowchart LR
    subgraph Users["Users' browsers (phone or desktop)"]
        W[Guest / worker]
        V[Volunteer]
        A[Admin]
    end

    subgraph Render["Render (web service, free plan)"]
        CF[Cloudflare edge: HTTPS] --> G[Gunicorn]
        G --> D[Django 5.2 app]
        D --> S[WhiteNoise: CSS, JS, images]
    end

    subgraph Aiven["Aiven (managed MySQL 8)"]
        DB[(safecity database)]
    end

    subgraph GitHub
        R[Repository: develop and main]
        CI[Actions: tests on every PR]
        H[Actions: hourly weather fetch]
    end

    OM[Open-Meteo weather API]
    MAIL[SMTP email: password reset]
    OSM[OpenStreetMap tiles]
    CDN["CDNs: jsDelivr (Bootstrap, icons, Urdu font), unpkg (Leaflet)"]

    W & V & A -- HTTPS --> CF
    D -- "PyMySQL over TLS" --> DB
    D -- "Refresh weather (admin)" --> OM
    D -- "reset link" --> MAIL
    H -- "fetch_weather every hour" --> OM
    H -- "PyMySQL over TLS" --> DB
    Users -- map tiles --> OSM
    Users -- libraries --> CDN
    R -- "deploy from main" --> Render
    R --> CI
```

| Part | Technology | Hosted on | Role |
|---|---|---|---|
| Web app | Django 5.2 (Python 3.12), Django templates, Bootstrap 5.3, Leaflet maps | Render web service (Gunicorn), behind Cloudflare | All pages, forms, permissions and business rules |
| Static files | WhiteNoise | Render (same service) | Serves CSS, JavaScript and images, compressed |
| Database | MySQL 8, through PyMySQL with TLS | Aiven | All data (see [erd.md](erd.md)) |
| Weather | Open-Meteo (free, no key) | External | Temperature and humidity for each risk zone |
| Maps | OpenStreetMap tiles in Leaflet | External | Center, report, heat and zone maps |
| Libraries | Bootstrap, Bootstrap Icons and the Urdu font from jsDelivr; Leaflet from unpkg (all with integrity hashes) | External CDNs | Loaded by the browser |
| Email | SMTP when `EMAIL_HOST` is set; otherwise printed to the server log | External (provider not confirmed yet) | Password-reset links |
| Scheduled job | GitHub Actions (`fetch-weather.yml`) | GitHub | Runs `fetch_weather` every hour at :17, because Render's free plan has no cron jobs |
| Tests | GitHub Actions (`tests.yml`) with a MySQL 8 service | GitHub | Runs every test on each PR and push to `develop` and `main` |

## 2. Inside the Django app

```mermaid
flowchart TB
    core["core: layout, home page, theme, confirm dialog, role_required, distance"]
    accounts["accounts: users, roles, organizations, login by email or phone"]
    cooling["cooling_points: centers, approval, live status, nearby map, low supplies"]
    zones["risk_zones: zones, weather, severity, heat map, alerts, check-ins, history"]
    incidents["incidents: reports, routing, accept / decline, resolve, archive, spam limit, Urdu text"]

    accounts --> core
    core --> cooling
    cooling --> accounts
    zones --> accounts
    zones --> cooling
    zones --> core
    incidents --> cooling
    incidents --> zones
    incidents --> accounts
    incidents --> core
```

Arrows show which app imports which.

| App | Main models | Main features |
|---|---|---|
| `accounts` | User, Organization | Register, log in by email or phone, profile, password reset, roles (worker, volunteer, admin) |
| `cooling_points` | CoolingCenter | Register and edit centers, admin approval and re-approval, live status and people inside, low supplies, nearby map |
| `risk_zones` | RiskZone, SeverityChange, CheckIn | Zones as circles, weather and heat index, automatic severity, heat risk map, heat warnings and check-ins, severity history and CSV export |
| `incidents` | IncidentReport, DispatchPing, DispatchSettings | Report an emergency (with or without an account), route to the 3 nearest available centers, accept / decline, resolve, archive, anonymous report limit, Urdu / English on the report screens |
| `core` | — | Shared layout, home page, light / dark theme, "Are you sure?" dialog, role checks (`role_required`), shared distance function |

## 3. Main flow: an emergency report

```mermaid
sequenceDiagram
    actor B as Bystander (no account)
    participant S as SafeCity (Django)
    participant DB as MySQL
    actor V as Volunteer
    B->>S: Report: map pin, status, optional note and phone
    S->>S: Anonymous limit per network (cache)
    S->>DB: Save report, find its risk zone
    S->>DB: Ping up to 3 nearest open, approved centers with room
    S-->>B: Status page with a private link (checks every 10 s)
    V->>S: Emergency requests page (checks every 10 s)
    V->>S: Accept: send a team, or receive the person
    S->>DB: Lock the report; first acceptance wins; other pings marked taken
    S-->>B: "Help is coming: <center> accepted your report"
    V->>S: Resolve with an outcome
    S->>DB: Save outcome and response time
```

## 4. Design decisions

"Written down" means the reason is recorded in the code, a commit, a pull request or the scrum logs. "Not written down" means the alternative is the obvious one, but the reason wasn't recorded at the time.

### Architecture

| # | Decision | Alternative we rejected | Why |
|---|---|---|---|
| 1 | Server-rendered Django pages, plus small vanilla JavaScript files | A separate React (single-page) frontend talking to an API | One codebase that all three of us know; nothing to build or deploy separately |
| 2 | Live updates by polling JSON every 10 seconds, paused while the tab is hidden | WebSockets | Meets the 15-second update requirement; no extra WebSocket server on the free plan |
| 3 | Risk zones as circles, with the "is this point inside?" check done in Python | A spatial database (PostGIS) with polygons | No spatial database needed; circles are easy for admins to draw |
| 4 | Distance by straight line (haversine), in one shared function | Driving distance from a maps API | No API key or cost; good enough inside one city; every feature measures distance the same way |

### Backend

| # | Decision | Alternative we rejected | Why |
|---|---|---|---|
| 5 | First acceptance wins, using a database row lock | Letting several centers accept the same report | Stops two teams going to the same person; the lock order avoids deadlocks |
| 6 | Archive, never delete (protected relationships, no delete in admin) | Deleting records | Keeps the history needed for reports and response times |
| 7 | A random UUID link for each report's status page | Report numbers in the link | Privacy: nobody can open other people's reports by guessing numbers |
| 8 | Spam limit: count the report before saving it, per network, with the IP address hashed | Counting after saving | A burst of reports can't all slip past the check; IP addresses are never stored |
| 9 | Log in by email or phone number (custom authentication backend) | Usernames | Suits the users; a failed login takes as long as a real one, so it doesn't reveal which accounts exist |
| 10 | Severity from the US National Weather Service heat-index bands, kept in one table, with a history row for every change | Cut-offs scattered through the code; keeping only the current value | One place to change the thresholds; the history drives the history page and the check-in prompts |
| 11 | A report is saved even if routing it fails | Saving and routing in one transaction | The reporter always gets the confirmation and the "call 1122" message |
| 12 | Only changes to a center's name, address or map pin send it back for approval | Re-approving after every edit | Those are the fields workers rely on; capacity, hours and amenities change often |
| 13 | Dispatch rules in a single settings record that admins edit (critical supplies, deprioritize or exclude, spam limit) | Rules hard-coded in the code | Admins can change them without a release (not written down) |
| 14 | A `role_required` decorator on every view | Checking roles inside each view, or Django's permission system | One line per view; matches our three fixed roles (not written down) |

### Frontend

| # | Decision | Alternative we rejected | Why |
|---|---|---|---|
| 15 | The theme choice is saved in the browser and applied in `<head>`, before the page draws | Applying it after the page loads | No flash of the wrong theme |
| 16 | One shared "Are you sure?" dialog for critical actions, with Cancel focused | The browser's `confirm()` pop-up, or a dialog per page | Looks the same everywhere; pressing Enter by mistake doesn't confirm |
| 17 | Text from the server is inserted with `textContent`, never `innerHTML` | Building HTML strings in JavaScript | Center and zone names can't inject HTML |
| 18 | Urdu / English text in one Python file (`incidents/translations.py`) | Django's gettext toolkit | Needs no extra tools on Windows or Render; only the report screens are translated |
| 19 | The Urdu font (Noto Nastaliq) covers Arabic letters only | Loading the whole font for the page | English words and numbers keep the site's font |
| 20 | Libraries from CDNs, with integrity hashes | Copying them into the project | Nothing to build or update by hand; the hash stops a changed file from running (not written down) |

### Hosting and process

| # | Decision | Alternative we rejected | Why |
|---|---|---|---|
| 21 | Render for the app and Aiven for MySQL | One provider for both | Render has no managed MySQL |
| 22 | PyMySQL as the MySQL driver | `mysqlclient` | `mysqlclient` needs C build tools that failed on Render; PyMySQL is pure Python |
| 23 | Hourly weather from GitHub Actions (at :17 past the hour) | A Render cron job | Render's free plan has no cron jobs, and Render's servers couldn't reach Open-Meteo; :17 avoids GitHub's busy hour mark |
| 24 | Tests in CI run on MySQL 8 | SQLite | The same database engine as production |
| 25 | All secrets in environment variables; the app refuses to start without a secret key unless in debug mode | Settings written in the code | No secrets in Git; production can't start insecurely by accident |
| 26 | WhiteNoise serves static files from the same Render service | A separate static host or CDN | One free service to run (not written down) |

## 5. Security

- HTTPS only, secure session and CSRF cookies, and `DEBUG` off on Render.
- Every POST form has a CSRF token. Pages check the user's role (`role_required`) and ownership (a volunteer only sees their own centers and requests).
- The reporter's status page uses a random `public_id`, so reports can't be found by guessing numbers.
- The emergency report and the worker's heat check send the location by POST, so it stays out of URLs and server logs. (Nearby centers puts the chosen point in the URL to sort the list.)
- Anonymous reports are limited per network (address hashed, never stored).
- Database values are escaped in every page; JavaScript inserts text with `textContent`.

## 6. Branching and deployment

| Branch | Purpose |
|---|---|
| `feature/US-x.x-name` | One branch per Trello card |
| `develop` | Integration branch; every change arrives through a reviewed pull request, and CI must pass |
| `main` | What the live site runs; only `develop` is merged into it, at the end of a sprint |

**How an update reaches the live site:**
1. Open a PR from the feature branch into `develop`. CI runs every test on MySQL 8, and a teammate reviews and merges it.
2. At the end of a sprint, open a PR from `develop` into `main`, reviewed by a teammate.
3. Render deploys `main` (installs `requirements.txt` and collects static files). The build and start commands are set in the Render dashboard; there is no `render.yaml` in the repo.
4. Run `python manage.py migrate` against the Aiven database. So far this has been done by hand after each deploy.
5. Run the deployment smoke tests (DEP-01 to DEP-07 in [test-cases.md](../testing/test-cases.md)).

Settings come from environment variables on Render (listed in `server/.env.example`): `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_HTTPS`, the `DB_*` settings (including `DB_SSL_CA` for Aiven), and the `EMAIL_*` settings for password-reset emails. The hourly weather job reads the `DB_*` values and `DB_SSL_CA_PEM` from GitHub secrets.

## 7. Known limits

- **Render's free plan sleeps** when idle, so the first request takes about a minute.
- **The spam counter lives in each server process's memory,** so with several Gunicorn workers the real limit is higher, and it resets when the app restarts or sleeps.
- **Refresh weather depends on Render reaching Open-Meteo.** It failed on 18 Nov because Render couldn't reach it, and worked again on 2 Dec. The hourly GitHub job doesn't depend on Render either way.
- **Migrations are run by hand** after a deploy.
- **No email provider is confirmed,** so password-reset emails may only reach the server log.
