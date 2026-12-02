# SafeCity Test Plan

| | |
|---|---|
| Project | SafeCity: heatwave safety platform (Karachi pilot) |
| Team | Ahmad Mustafa Khan, Omar Qazi, Junaid Ahmed (Section 102112) |
| Version | Sprint 2, 2 Dec 2026 (Sprint 1: 18 Nov 2026) |
| Test cases | [test-cases.md](test-cases.md) |

## 1. Purpose

This plan explains how we check that each user story meets its acceptance criteria and our Definition of Done, and how the results are recorded. It covers Sprints 1 and 2 and is updated each sprint.

## 2. Scope

**In scope for Sprint 1** (stories on the Trello board):

| Epic | Stories |
|---|---|
| Account and Profile | US-1.1 Register, US-1.2 Login / Logout, US-1.3 Reset and change password, US-1.4 Manage profile, US-1.5 Role-based access |
| Cooling Center Management | US-2.1 Register a center, US-2.2 Admin verification, US-2.3 Edit and archive, US-2.6 Find nearby centers |
| Predictive Heat Island Mapping | US-3.1 Manage risk zones, US-3.2 Ingest weather data |
| Whole system | Shared layout and navigation, deployment to Render |

**In scope for Sprint 2:** US-2.4 Live status, US-2.5 Flag low supplies, US-3.3 Auto-update severity, US-3.4 Threshold alerts, US-3.5 Zone history, US-4.1 Report an emergency, US-4.2 Auto-route, US-4.3 Accept a dispatch, US-4.5 Resolve, US-4.8 Archive incident; re-approval after edits, the anonymous report limit, confirm before critical actions, light / dark mode, and the Urdu / English toggle.

**Out of scope:** US-3.6 Web push and US-4.7 Photo upload (not in v1), US-4.4 and US-4.6 (not built). Load testing beyond the checks in section 7. Browsers other than those in section 5.

## 3. Approach

We test at three levels.

| Level | What it checks | How | When |
|---|---|---|---|
| **Automated tests** | Each acceptance criterion, permissions (who gets 403), validation, and edge cases | Django `TestCase` / `SimpleTestCase`, one test class per feature, test names written as sentences | Written with every story; run locally before pushing and by GitHub Actions on every pull request |
| **Manual tests** | What automated tests can't see: the map, phone location, layout on desktop and phone | Steps in [test-cases.md](test-cases.md), run in Chrome on desktop and in Chrome device mode | Before a PR is opened (noted in the PR), and before each Sprint Review |
| **Deployment smoke tests** | The live site works: pages load, HTTPS, database, static files, debug off | Open the live site and run the "DEP" cases | After each release to `main` |

**External services in automated tests.** The Open-Meteo weather API is replaced with a fake response, so tests don't need the internet and the failure cases (no network, bad data) can be tested on purpose.

## 4. Tools

| Tool | Use |
|---|---|
| Django test framework (`manage.py test`) | Automated tests |
| GitHub Actions ([`.github/workflows/tests.yml`](../../.github/workflows/tests.yml)) | Runs `check`, `makemigrations --check` and all tests against MySQL 8 on every pull request and push to `develop` and `main` |
| Chrome DevTools (device mode, Lighthouse) | Phone layout, tap-target size and contrast checks |
| Trello | Each story's checklist holds its acceptance criteria |

## 5. Environments

| Environment | Database | Used for |
|---|---|---|
| Local | MySQL 8 on each developer's machine | Development and manual tests |
| CI (GitHub Actions) | MySQL 8.0 service container | Automated tests on every PR |
| Live: https://safecity-yvcu.onrender.com/ | MySQL on Aiven, deployed from `main` | Deployment smoke tests and the Sprint Review demo |

Browsers: latest Chrome on desktop, and Chrome on Android (or Chrome device mode), as in our compatibility requirement.

## 6. Entry and exit criteria

**A story is ready to test when:** its acceptance criteria are on the Trello card, and its code is on a feature branch with a PR open into `develop`.

**A story passes testing when:**
- every automated test passes in GitHub Actions on its PR
- `check` and `makemigrations --check` are clean
- its manual test cases pass on desktop and phone size, and the PR says what was checked
- no critical or high-severity bug is open against it

This matches our Definition of Done (pinned on the Trello board).

## 7. Non-functional checks

| Requirement (Deliverable 2) | How we check it | Sprint 1 status |
|---|---|---|
| HTTPS only | DEP-02: HTTP redirects to HTTPS on the live site | Checked 18 Nov |
| Passwords hashed, CSRF on | Django defaults; forms submit with CSRF tokens | Built in |
| Role checks on the server | Automated 403 tests for every protected page | Automated |
| Privacy: exact locations not public | Only approved center addresses are shown; no worker locations are stored | Reviewed |
| Usability: tap targets ≥ 44 px, contrast ≥ 4.5:1 | Lighthouse accessibility audit on the main pages | ✏️ To run |
| Performance: home page < 5 s on Fast 3G; nearest-center query < 500 ms with ~1,000 centers | Chrome network throttling; time the nearby page with seeded centers | ✏️ To run |

## 8. Roles

| Who | Responsibility |
|---|---|
| Story author | Writes the automated tests with the story and runs the manual cases before opening the PR |
| Reviewer (another team member) | Reads the tests, runs the "How to test" steps from the PR, approves and merges |
| Tech lead / repo keeper | Keeps CI green, runs the deployment smoke tests after each release |

## 9. Defects

Bugs are added as Trello cards (or as a comment on the story's card) with steps to reproduce, then fixed on a `fix/short-name` branch through a PR with a test that would have caught the bug. Sprint 1 examples: blocked map tiles ([#18](https://github.com/oliGAMER/SafeCity-Project/pull/18)), centers deletable from Django admin ([#17](https://github.com/oliGAMER/SafeCity-Project/pull/17)), and the app not building on Render ([#22](https://github.com/oliGAMER/SafeCity-Project/pull/22)).

## 10. Risks

| Risk | Effect on testing | What we do |
|---|---|---|
| Open-Meteo is down or slow | Weather tests could fail for reasons outside our code | Automated tests use a fake response; manual weather checks note the time and result |
| Free Render server sleeps | The first page load on the live site can take about a minute | Open the site before demos and smoke tests |
| Tests pass on SQLite but not MySQL | A bug could reach the live site | CI runs on MySQL 8, the same as the live database |

## 11. Results summary (Sprint 1)

| | |
|---|---|
| Automated tests | 192, all passing on `develop` (GitHub Actions, 18 Nov 2026) |
| Manual and deployment cases | See the Result column in [test-cases.md](test-cases.md) |


## 12. Results summary (Sprint 2)

| | |
|---|---|
| Automated tests | 516, all passing on `develop` and `main` (GitHub Actions and a local run, 2 Dec 2026, after the Urdu toggle and hourly weather); 192 at the end of Sprint 1 |
| CI runs, 21 Nov – 2 Dec | 48, all passing |
| Test cases | 158, plus the 7 deployment smoke tests: 136 before this update, 14 added for US-3.3, 3.4 and 3.5, and 8 for the Urdu toggle |
| Manual cases run on 2 Dec (local copy of `develop`) | 11 run: 9 pass, 1 partly (TC-4.3-10, SQLite only), 1 fail (TC-THEME-05, contrast); plus 3 new browser checks for US-3.3, 3.4 and 3.5, all pass |
| Urdu toggle, manual (2 Dec) | TC-URDU-06 to 08 pass: the Urdu text checked by a fluent reader, a report sent in Urdu, and switching language keeps what's been entered |
| Not run | TC-2.6-07 and TC-4.1-07 need a real phone that shares its location |
| On the live site | TC-3.2-07 partly: the hourly weather job ran by hand on `main` (2 Dec) and updated all 3 zones |
| Next, on the live site (Sprint 2 live since 2 Dec) | TC-3.2-06, the hourly part of TC-3.2-07, TC-SPAM-06, TC-4.3-10 on MySQL, and the deployment smoke tests DEP-01 to DEP-07 |
| Bugs found | 3 (see "Bugs found by the Sprint 2 manual tests" in [test-cases.md](test-cases.md)) |
