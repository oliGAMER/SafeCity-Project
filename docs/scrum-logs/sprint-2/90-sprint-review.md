# Sprint 2 Review

| | |
|---|---|
| Date | Team review: Wed 2 Dec 2026, from 15:30. Final demo to the class: Fri 4 Dec 2026 |
| Sprint | Sprint 2 (21 Nov – 2 Dec 2026) |
| Type | Team review on Google Meet; in-class final demo, 15 min |
| Attended | Ahmad, Omar, Junaid |

On 2 Dec the team met on Google Meet before the delivery deadline and went through the increment: the merged stories, the open PRs, the documentation and the architecture diagram. The increment is shown to the class at the final demo on 4 Dec; that feedback goes in "Feedback" below.

## Sprint goal

Planned: finish every remaining Must story so the full emergency flow works end to end, fit in as many Should and Could stories as possible, fix the known bugs, and add an Urdu / English toggle (at minimum on the report flow), confirmation before major decisions, and light / dark themes.

Met? Yes. Every Must story is done, including US-3.2's hourly weather run, which was merged on the evening of 2 Dec after the team review. Three Should stories and all three extra features are done. The Urdu toggle covers the report flow and a button on the home page. Sprint 2 was released to the live site the same evening.

## Completed

Merged into `develop` through reviewed pull requests.

| Story | Priority | Points | Built by | Pull requests |
|---|---|---|---|---|
| US-2.4 Live status and capacity | Must | 5 | Ahmad | [#27](https://github.com/oliGAMER/SafeCity-Project/pull/27) |
| US-3.3 Auto-update severity | Must | 5 | Junaid | [#33](https://github.com/oliGAMER/SafeCity-Project/pull/33) |
| US-4.1 Report an emergency | Must | 3 | Ahmad | [#29](https://github.com/oliGAMER/SafeCity-Project/pull/29) |
| US-4.2 Auto-route to nearest centers | Must | 8 | Ahmad | [#30](https://github.com/oliGAMER/SafeCity-Project/pull/30) |
| US-4.3 Accept a dispatch | Must | 5 | Omar | [#38](https://github.com/oliGAMER/SafeCity-Project/pull/38) |
| US-4.5 Resolve incident | Must | 3 | Omar | [#39](https://github.com/oliGAMER/SafeCity-Project/pull/39) |
| US-4.8 Archive incident | Must | 2 | Omar | [#40](https://github.com/oliGAMER/SafeCity-Project/pull/40) |
| US-3.2 Ingest weather data, item 4: hourly run | Must | 3 | Omar | [#43](https://github.com/oliGAMER/SafeCity-Project/pull/43) |
| US-2.5 Flag low supplies | Should | 2 | Ahmad | [#31](https://github.com/oliGAMER/SafeCity-Project/pull/31) |
| US-3.4 Threshold alerts and check-ins | Should | 3 | Junaid | [#34](https://github.com/oliGAMER/SafeCity-Project/pull/34) |
| US-3.5 Zone history | Should | 3 | Junaid | [#37](https://github.com/oliGAMER/SafeCity-Project/pull/37) |

Also finished:
- **Re-approval after edits:** an edited center goes back to an admin ([#28](https://github.com/oliGAMER/SafeCity-Project/pull/28), Ahmad).
- **Spam limit for anonymous reports** ([#32](https://github.com/oliGAMER/SafeCity-Project/pull/32), Ahmad).
- **Light / dark mode** (Could) ([#35](https://github.com/oliGAMER/SafeCity-Project/pull/35), Ahmad).
- **"Are you sure?" before critical actions** (Should) ([#36](https://github.com/oliGAMER/SafeCity-Project/pull/36), Ahmad). On 2 Dec it was updated so the Decline and Archive-report prompts from US-4.3 and US-4.8 use the same dialog.
- **Urdu / English toggle** (Should) on the report flow (form, status page, limit page) plus a home-page button ([#41](https://github.com/oliGAMER/SafeCity-Project/pull/41), Ahmad). The Urdu was checked by Ahmad. Merged on the evening of 2 Dec after Omar's review.
- **Release to the live site:** `develop` merged into `main` twice on 2 Dec ([#42](https://github.com/oliGAMER/SafeCity-Project/pull/42) for #27–#40, [#44](https://github.com/oliGAMER/SafeCity-Project/pull/44) for the Urdu toggle and the hourly weather), by Omar.

## Not completed

| Story or task | What's left | Next step |
|---|---|---|
| Refresh weather on the live site (bug) | Render's servers can't reach Open-Meteo, so the admin's Refresh weather button fails there. Since 2 Dec the hourly job updates the weather instead | Keep the bug card open |
| US-4.4 Timed escalation (Should, 5) and US-4.6 Incident log (Should, 3) | Not started | Product Backlog |
| US-3.6 Web push (Could, 3) | Junaid took it on 29 Nov; dropped on 2 Dec because it's not in v1 scope | Product Backlog |
| US-4.7 Photo upload (Could, 2) | Not started; labelled "Not in v1 scope" | Product Backlog |
| Live smoke tests (DEP-01 to DEP-07) | Not run on the live site since the Sprint 2 release | Run before the demo on 4 Dec |

## Numbers

| | |
|---|---|
| Planned points (Must) | 34 |
| Completed points (Must) | 34 (all, including US-3.2's hourly run) |
| Extra points (Should) | 8 (US-2.5, US-3.4, US-3.5) |
| Pull requests merged during the sprint | 18 ([#27](https://github.com/oliGAMER/SafeCity-Project/pull/27)–[#44](https://github.com/oliGAMER/SafeCity-Project/pull/44)): 16 stories and fixes, each with a review recorded, and 2 releases to `main` |
| Automated tests | 516 on `develop` and `main` (192 at the end of Sprint 1) |
| Test cases | 158 in `docs/testing/test-cases.md` (61 at the end of Sprint 1) |
| CI runs (GitHub Actions, 21 Nov – 2 Dec, up to the release) | 48, all passing |
| Commits on `develop` by person (21 Nov – 2 Dec) | Ahmad 17, Omar 10, Junaid 7 |

## Demo



## Feedback



## Backlog changes

- Added during the sprint: re-approval after edits, the spam limit, the Urdu / English toggle, light / dark mode, and confirm before critical actions.
- Folded into US-4.3 (decided 1 Dec): the optional callback number, "Try again" when no center is available, and the new-request alert on the volunteer's other pages.
- For after the demo: the combined volunteer dashboard from wireframe 08.
- Dropped from this sprint (2 Dec): US-3.6 web push.
- Added for the delivery (2 Dec): an architecture diagram, and smoke tests on the merged `develop` (Omar).
