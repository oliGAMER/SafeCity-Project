# SafeCity

**Shade and help during Karachi's heatwaves.** SafeCity is a web app for outdoor workers in Karachi (rickshaw and delivery drivers, labourers, vendors) and the people around them. During a heatwave it shows where the nearest cooling centers are and whether they have room, warns workers when their area reaches dangerous heat, and lets anyone report a heat emergency, which goes straight to the nearest centers that can help.

IBA Software Engineering group project, Fall 2026 (theme: Environment and Sustainability).

**Live site:** https://safecity-yvcu.onrender.com/ (the free server sleeps when idle, so the first page can take about a minute)

## What it does

| Who | What they can do |
|---|---|
| **Anyone, even without an account** | Report a heat emergency in 3 taps (map pin, the person's condition, Send), in English or Urdu; follow the report's progress on a private status page; find nearby cooling centers |
| **Worker** | Everything above, plus heat warnings for their location or work area with the nearest open center, an "I'm OK / I need help" check-in, and the heat risk map |
| **Volunteer** | Register and manage cooling centers; update Open / Full / Closed and the people inside; flag low supplies; accept or decline emergency requests and mark them resolved |
| **Admin** | Approve or reject centers; manage risk zones and refresh their weather; see incidents, check-in rates and severity history (with CSV export); set the dispatch rules and the spam limit; archive centers, zones and reports |

Also: light and dark themes, and an "Are you sure?" dialog before archiving, editing or rejecting.

## Tech stack

| Part | Technology |
|---|---|
| Backend and pages | Python 3.12, Django 5.2 (server-rendered templates) |
| Frontend | Bootstrap 5.3, Bootstrap Icons, Leaflet maps with OpenStreetMap tiles, small vanilla JavaScript files |
| Database | MySQL 8 (Aiven in production), via PyMySQL |
| Hosting | Render (Gunicorn, WhiteNoise for static files) |
| External services | Open-Meteo weather API (no key needed) |
| CI and scheduled jobs | GitHub Actions: tests on every pull request; hourly weather fetch |
| Project board | Trello |

See [docs/design/architecture.md](docs/design/architecture.md) for the architecture diagram and design decisions, and [docs/design/erd.md](docs/design/erd.md) for the data model.

## Project structure

```
server/
  config/          settings and URLs
  accounts/        users, roles, organizations, login by email or phone
  cooling_points/  cooling centers, approval, live status, nearby map, low supplies
  risk_zones/      risk zones, weather, severity, heat map, alerts, check-ins, history
  incidents/       emergency reports, routing, accept / resolve / archive, spam limit, Urdu text
  core/            shared layout, home page, theme, confirm dialog
docs/
  design/          ERD and architecture
  testing/         test plan and test cases
  scrum-logs/      sprint planning, daily scrums, reviews and retrospectives
.github/workflows/ CI tests (and the hourly weather job)
```

## Running locally

You need Python 3.12+ and MySQL 8.

```bash
cd server
python -m venv venv
venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env       # macOS/Linux: cp .env.example .env
```

Edit `server/.env`: keep `DJANGO_DEBUG=True` and set `DB_PASSWORD` to your MySQL password. Then create the database and run the app:

```bash
mysql -u root -p -e "CREATE DATABASE safecity_db CHARACTER SET utf8mb4;"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/. To load weather for your risk zones, log in as an admin and press **Refresh weather** on Risk zones, or run `python manage.py fetch_weather`.

## Tests

```bash
cd server
python manage.py test
```

GitHub Actions runs every test on MySQL 8 for each pull request and push to `develop` and `main`. The test plan and all test cases, with their results, are in [docs/testing](docs/testing/).

## Deployment

The live site runs the `main` branch on Render, with the database on Aiven. To release:

1. Merge `develop` into `main` through a reviewed pull request.
2. Render deploys `main` (installs the requirements and collects static files).
3. Run `python manage.py migrate` against the Aiven database.
4. Run the deployment smoke tests (DEP-01 to DEP-07 in [test-cases.md](docs/testing/test-cases.md)).

Settings are environment variables on Render; `server/.env.example` lists them all.

## Branches

- `main`: stable, demo-ready. Only `develop` is merged into it.
- `develop`: integration branch for the current sprint.
- `feature/US-x.x-short-name`: one branch per user story, merged into `develop` through a reviewed pull request. Nobody merges their own PR.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow.

## Team

Ahmad Mustafa Khan, Omar Qazi and Junaid Ahmed (Section 102112). Scrum logs for both sprints are in [docs/scrum-logs](docs/scrum-logs/).
