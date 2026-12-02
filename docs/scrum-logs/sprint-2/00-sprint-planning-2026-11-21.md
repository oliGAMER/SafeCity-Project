# Sprint 2 Planning: Sat 21 Nov 2026

| | |
|---|---|
| Sprint | Sprint 2 (21 Nov – 2 Dec 2026) |
| Type | In person, after class |
| Facilitator | Omar (Scrum Master this sprint) |
| Product Owner voice | Junaid |
| Tech lead | Ahmad |
| Attended | Ahmad, Omar, Junaid |

Roles rotated from Sprint 1, as our working agreement planned. Owners were set on the Trello cards the same day (21 Nov, 12:50–12:54).

Deadlines: the Sprint 2 delivery is due on Wed 2 Dec (end of day), and the final demo is on Fri 4 Dec.

## Sprint goal

Finish every remaining **Must** story, so the full emergency flow works end to end: a bystander reports, the nearest cooling centers are pinged, a volunteer accepts and resolves it, and an admin can archive it. Fit in as many **Should** and **Could** stories as possible, fix the known bugs, and make sure the whole site works.

We also agreed to add three features we learned about in class:
- an **Urdu / English toggle**, on as many pages as possible, and at minimum on the **Report an emergency** flow
- a **confirmation step ("Are you sure?")** before major decisions such as archiving or editing
- **light and dark themes**

## Carried in from Sprint 1

- **Weather refresh fails on the live site** (found on 18 Nov). The same request works locally, so something on Render is blocking it: most likely Open-Meteo rate-limiting Render's shared IP addresses, or blocking Python's default "Python-urllib" identifier.
- Render's free plan doesn't run scheduled jobs, which affects US-3.2's hourly weather fetch. We'll also need an email provider for password-reset emails.
- From the Sprint 1 retrospective (19 Nov): Sprint 1's first two weeks produced almost nothing and most stories landed in the last week, so this sprint we start stories early and spread the work out.

## Working pattern

| Member | Availability |
|---|---|
| Ahmad | Daily scrum in person after class on Tuesday, Thursday, Friday and Saturday; on other days we check in on WhatsApp |
| Omar | Same |
| Junaid | Same |

On WhatsApp we post requirements, problems and requests for PR reviews as they come up.

## Selected stories

**Must** (the rest of the Sprint 1 backlog):

| Story | Priority | Points | Owner | Notes |
|---|---|---|---|---|
| US-2.4 Live status and capacity | Must | 5 | Ahmad | |
| US-3.2 Ingest weather data (item 4: run every hour on the live site) | Must | 3 | Omar | Carried over, with the weather bug on Render |
| US-3.3 Auto-update severity | Must | 5 | Omar, then Junaid | Junaid took it on 30 Nov |
| US-4.1 Report an emergency | Must | 3 | Omar, then Ahmad | Ahmad took it on 24 Nov, together with US-4.2 |
| US-4.2 Auto-route to nearest centers | Must | 8 | Ahmad | Needs US-4.1 |
| US-4.3 Accept a dispatch | Must | 5 | Omar | Taken 24 Nov; needs US-4.2 |
| US-4.5 Resolve incident | Must | 3 | Omar | Taken 24 Nov; needs US-4.3 |
| US-4.8 Archive incident | Must | 2 | Omar | Taken 24 Nov |

**Must total:** 34 points.

**Should and Could** (as many as we can):

| Story | Priority | Points | Owner | Notes |
|---|---|---|---|---|
| US-2.5 Flag low supplies | Should | 2 | Ahmad | |
| US-3.4 Threshold alerts and check-ins | Should | 3 | Junaid | Taken 29 Nov; needs US-3.3 |
| US-3.5 Zone history | Should | 3 | Junaid | Taken 29 Nov; needs US-3.3 |
| US-4.4 Timed escalation | Should | 5 | | |
| US-4.6 Incident log | Should | 3 | | |
| US-3.6 Web push notifications | Could | 3 | Junaid | Taken 29 Nov; labelled "Not in v1 scope" in Sprint 1 |
| US-4.7 Attach a photo to a report | Could | 2 | | Labelled "Not in v1 scope" in Sprint 1 |

## Other work this sprint

- **Urdu / English toggle** (Should), **confirm before critical actions** (Should) and **light / dark mode** (Could). Their Trello cards were added when each one started.
- **Re-approve centers after address or pin changes** (Ahmad): an edited center should go back to an admin.
- **Bug: Refresh weather fails on the live site.**
- **Update the ERD** to match the code (Ahmad), carried over from Sprint 1.
- Sprint 2 scrum logs, Review and Retrospective, and the final demo.

## Risks and dependencies

- The emergency stories form a chain: US-4.1 → US-4.2 → US-4.3 → US-4.5 and US-4.8. A delay early on holds up the rest.
- US-3.4, US-3.5 and US-3.6 need US-3.3, which needs weather readings, and weather refresh fails on the live site.
- The sprint is 12 days long, and every PR needs a teammate's review before it's merged, so PRs should be opened and reviewed early.
- The Urdu text needs a fluent team member to check it, especially the medical and safety wording.

## Decisions

- The sprint goal and story list above.
- Roles for Sprint 2: Omar is Scrum Master, Junaid is Product Owner voice, and Ahmad is tech lead and repo/CI keeper.
- Daily scrums in person after class on Tuesday, Thursday, Friday and Saturday, and a WhatsApp check-in on the other days.
- Every change goes through a PR into `develop` and is reviewed by a teammate. Nobody merges their own PR.
