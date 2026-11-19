# Sprint 1 Review

| | |
|---|---|
| Date | |
| Sprint | Sprint 1 (5 Oct – 19 Nov 2026) |
| Type | In-class demo, 30 min |
| Attended | |

## Sprint goal

Planned: US-1 , 2.1, 2.2, 2.3, 2.6, 3.1, 3.2 

Met: all except 3.2(1/4) because render only refreshed every hour on the paid version.

## Completed

All checklist items ticked, merged into `develop` and released to `main` in [#23](https://github.com/oliGAMER/SafeCity-Project/pull/23).

| Story | Points | Built by | Pull requests |
|---|---|---|---|
| US-1.1 Register | 3 | Omar | [#3](https://github.com/oliGAMER/SafeCity-Project/pull/3), [#11](https://github.com/oliGAMER/SafeCity-Project/pull/11) |
| US-1.2 Login / Logout | 2 | Omar | [#3](https://github.com/oliGAMER/SafeCity-Project/pull/3) |
| US-1.4 Manage profile | 2 | Omar | [#12](https://github.com/oliGAMER/SafeCity-Project/pull/12) |
| US-1.5 Role-based access | 3 | Omar | [#3](https://github.com/oliGAMER/SafeCity-Project/pull/3), [#9](https://github.com/oliGAMER/SafeCity-Project/pull/9) |
| US-2.1 Register a cooling center | 5 | Omar | [#15](https://github.com/oliGAMER/SafeCity-Project/pull/15), [#18](https://github.com/oliGAMER/SafeCity-Project/pull/18) |
| US-2.2 Admin verification | 3 | Omar, Ahmad | [#16](https://github.com/oliGAMER/SafeCity-Project/pull/16), [#19](https://github.com/oliGAMER/SafeCity-Project/pull/19) |
| US-2.3 Edit and delete listing | 3 | Omar, Ahmad | [#6](https://github.com/oliGAMER/SafeCity-Project/pull/6), [#17](https://github.com/oliGAMER/SafeCity-Project/pull/17), [#19](https://github.com/oliGAMER/SafeCity-Project/pull/19) |
| US-2.6 Find nearby centers | 3 | Ahmad | [#19](https://github.com/oliGAMER/SafeCity-Project/pull/19) |
| US-3.1 Manage zones | 5 | Junaid | [#20](https://github.com/oliGAMER/SafeCity-Project/pull/20) |
| US-1.3 Reset and change password (Should, built early) | 3 | Omar | [#14](https://github.com/oliGAMER/SafeCity-Project/pull/14) |

Also finished: wireframes ([#2](https://github.com/oliGAMER/SafeCity-Project/pull/2)), base layout from the wireframes ([#9](https://github.com/oliGAMER/SafeCity-Project/pull/9), [#10](https://github.com/oliGAMER/SafeCity-Project/pull/10)), settings, CI and workflow guide ([#4](https://github.com/oliGAMER/SafeCity-Project/pull/4), [#5](https://github.com/oliGAMER/SafeCity-Project/pull/5)), deployment fix for Render ([#22](https://github.com/oliGAMER/SafeCity-Project/pull/22)), test plan and test cases ([#24](https://github.com/oliGAMER/SafeCity-Project/pull/24)).

**Live site:** https://safecity-yvcu.onrender.com/ (Render, deployed from `main`, with MySQL on Aiven).

## Not completed

| Story or task | What's left | Next step |
|---|---|---|
| US-3.2 Ingest weather data (3 pts) | Items 1–3 done in [#21](https://github.com/oliGAMER/SafeCity-Project/pull/21). Item 4: run automatically every hour on the deployed site | Carried over to Sprint 2 |
| Update the ERD | Organization, new cooling-center columns, and the circle-based RiskZone with weather columns | Carried over to Sprint 2, to update once with the incident tables |

## Numbers

| | |
|---|---|
| Planned points (Must) | 32 |
| Completed points (Must) | 29 (all except US-3.2) |
| Extra points (Should) | 3 (US-1.3) |
| Pull requests merged during the sprint | 22 ([#2](https://github.com/oliGAMER/SafeCity-Project/pull/2)–[#25](https://github.com/oliGAMER/SafeCity-Project/pull/25)) |
| Automated tests | 192, all passing |
| Commits by person (5 Oct – 18 Nov) | Omar 33, Ahmad 5, Junaid 3 |

## Demo

Shown on the live site (https://safecity-yvcu.onrender.com/), in this order:

1. **Volunteer registers cooling centers (US-2.1).** Logged in as a demo volunteer (organization "Edhi Foundation", pending verification), registered four centers: Gulshan Community Center, Edhi Point Saddar, Al-Noor Mosque Shade Point and Clifton Beach Rest Stop. Each has hours, amenities and a pin placed by clicking the map inside the Karachi boundary. Each one showed "Cooling center submitted for approval" and appeared on **My centers** as Pending and Closed.
2. **Archive asks first (US-2.3).** Clicking Archive on a center asked "Workers will no longer see it", and Cancel kept the center.
3. **Profile (US-1.4).** The volunteer's profile page, with editable name, phone and work area and a read-only email.
4. **Admin verification (US-2.2, US-1.5).** Logged in as admin: the sidebar shows Pending centers, Risk zones and Django admin. The pending queue lists each center with the volunteer, organization and amenities. All four were approved with a reason, and the queue showed "Nothing to review".
5. **Risk zones (US-3.1).** Created Saddar (2 km) by clicking its center on the map. The app warned that it overlaps the existing Cantt zone and marked both in the list. Created Korangi Industrial Area (3 km) with no warning.
6. **Weather (US-3.2).** Clicked **Refresh weather**: the live site showed "Could not reach the weather service. The last readings were kept." The fallback worked as designed, but no reading was fetched (see Feedback).
7. **Nearby centers (US-2.6).** The approved centers on the map and in a list, nearest first, with Open / Full / Closed badges, distance, hours, amenities and Get directions.

A recording of the steps above is kept by the team (too large for the repository).

## Feedback

**Raised by the team during the demo:**
- Refresh weather fails on the live site, although the same request works locally. Logged as a bug at the top of the Sprint 2 backlog.
- All new centers start as Closed until the open/full/closed toggle (US-2.4) is built in Sprint 2.
- A second "Gulshan Community Centre" entered earlier while testing should be archived before the next demo.

**From the instructor and evaluators:**



## Backlog changes

- Story criteria brought in line with the Deliverable 2 stack (Django, MySQL): risk zones are circles, live updates within 15 seconds.
- Added US-4.8 Archive incident (Must, 2 points) to Sprint 2. It was missing, and it completes CRUD for Incident Report.
- Labelled US-3.6 Web push and US-4.7 Photo upload "Not in v1 scope".
- Carried US-3.2 (hourly run) and the ERD update over to Sprint 2.
