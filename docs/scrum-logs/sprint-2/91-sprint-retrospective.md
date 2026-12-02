# Sprint 2 Retrospective

| | |
|---|---|
| Date | 2nd Dec 2026|
| Sprint | Sprint 2 (21 Nov – 2 Dec 2026) |
| Type | |
| Facilitator | Omar (Scrum Master) |
| Attended | Ahmad, Omar, Junaid|

## What the data shows

- **Reviews.** All 16 story and fix pull requests merged this sprint ([#27](https://github.com/oliGAMER/SafeCity-Project/pull/27)–[#41](https://github.com/oliGAMER/SafeCity-Project/pull/41) and [#43](https://github.com/oliGAMER/SafeCity-Project/pull/43)) have a review recorded, up from 1 of 22 in Sprint 1. Most reviews asked for fixes, and the fixes were pushed before merging. The two release PRs to `main` ([#42](https://github.com/oliGAMER/SafeCity-Project/pull/42), [#44](https://github.com/oliGAMER/SafeCity-Project/pull/44)) have no recorded review.
- **Who merged.** 12 of the 16 were merged by a teammate. [#38](https://github.com/oliGAMER/SafeCity-Project/pull/38), [#39](https://github.com/oliGAMER/SafeCity-Project/pull/39), [#40](https://github.com/oliGAMER/SafeCity-Project/pull/40) and [#43](https://github.com/oliGAMER/SafeCity-Project/pull/43) were reviewed (by Junaid, and by Ahmad for #43) and then merged by their author, Omar, who also merged the two release PRs.
- **Review wait.** [#27](https://github.com/oliGAMER/SafeCity-Project/pull/27)–[#30](https://github.com/oliGAMER/SafeCity-Project/pull/30) waited about 4 to 6 days for their first review (opened 22 and 24 Nov, reviewed 28 Nov) and were merged on 30 Nov. From 1 Dec, PRs were reviewed the same day.
- **Opened vs merged.** The 18 PRs merged this sprint were opened across it: 22 Nov (1), 24 Nov (3), 28 Nov (2), 30 Nov (1), 1 Dec (3), 2 Dec (8). Merges bunched up later: 30 Nov (4), 1 Dec (3), 2 Dec (11).
- **Share of the work.** Commits on `develop` from 21 Nov to 2 Dec: Ahmad 17, Omar 10, Junaid 7. Every member owned and delivered stories.
- **When each member started.** Ahmad from 22 Nov (#27). Omar took his stories on 24 Nov (Trello, 22:02) and pushed them on 2 Dec. Junaid asked for work on 24 Nov (WhatsApp, 22:34) and started on 29 Nov.
- **Trello.** Owners were set at planning. Cards moved through In Progress and In Review with PR links, and decisions were written on the cards (re-approval, low supplies, spam limit). Some cards skipped In Progress (US-3.3, US-3.4, US-4.3, US-4.5, US-4.8).
- **Quality.** All 48 CI runs up to the Sprint 2 release passed. Tests grew from 192 to 516, and test cases from 61 to 158.
- **Live site.** Sprint 2 was released to `main` on the last evening ([#42](https://github.com/oliGAMER/SafeCity-Project/pull/42) at 18:55; [#44](https://github.com/oliGAMER/SafeCity-Project/pull/44), with the Urdu toggle and hourly weather, at 20:14), and the live site serves it. The hourly weather job ran on `main` at 20:39 and updated all 3 live zones. Omar and Junaid ran the live smoke tests (DEP-01 to DEP-07) that night, and all passed.

## Problems the team raised during the sprint

From the daily scrums and the WhatsApp group:

- **Merges piled up.** Building on unmerged work causes conflicts. There wasn't time on the same day to review each other's work.
- **Work wasn't shared out early.** Junaid asked for stories on 24 Nov. When he started, he found that US-3.4, 3.5 and 3.6 depended on US-3.3, which was still on Omar's name.
- **The board lagged behind the work.** Ahmad had to remind the team twice to move cards to In Progress and add themselves as members. Stories listed as done hadn't been pushed immediately on trello.
- **Scrums weren't written down at the time.** The daily scrums were held in person, but they were typed up from notes at the end of the sprint.

## Start

- **Writing each daily scrum down on the day:** one short message per person in the group (done / next / blockers), copied into the log that evening, so the log is made during the sprint.
- **Reviewing PRs within 24 hours.** Post "PR ready" in the group when you open one, and name a reviewer.
- **Giving everyone work from day one,** and checking dependencies at planning, so that a story like US-3.3 is started before the stories that need it (US-3.4–3.6).
- **Pushing work in progress every day** in small commits, and moving the card to In Progress (with your name on it) when you start.
- **Releasing `develop` to `main` and deploying during the sprint,** not only at the end, so the live site keeps up.

## Stop

- **Letting PRs wait several days for a review,** then merging them in a batch on the last days.
- **Leaving a story on someone's name when they aren't working on it** (US-3.3 sat on Omar's card until Junaid needed it).
- **Moving cards in batches at the end,** or straight from the backlog to In Review.
- **Merging your own PR** after the review (#38–#40, #43). The reviewer merges.

## Continue

- **Reviewing every PR before merging,** and pushing the fixes first (16 of 16 this sprint).
- **Writing decisions on the Trello cards** (re-approval, low supplies, spam limit).
- **Adding tests with every PR** (192 → 516 tests), and keeping CI green.
- **Using WhatsApp for blockers and review requests,** and meeting in person after class.
- **Agreeing a merge order for PRs that build on each other** (#27 → #30, #31 → #32, #33 → #34).

## Actions for next sprint

| Action | Owner | How we'll check it |
|---|---|---|
| Post a daily scrum message in the group (done / next / blockers) and copy it into that day's log the same evening | Omar (Scrum Master) | A log file for every scrum day, committed the same day |
| Review each PR within 24 hours: post "PR ready" in the group and name a reviewer | Everyone | GitHub: time from opening a PR to its first review |
| Give every member a story at planning, ordered by dependencies | Junaid (Product Owner), with Omar | Trello: each member has a card in In Progress by day 2 |
| Move your card to In Progress, with your name on it, when you start; push work in progress every day | Everyone | Trello history: no card goes straight from the backlog to In Review |
| The reviewer merges, never the author | Everyone | GitHub: "merged by" is never the PR's author |
| Release `develop` to `main` mid-sprint and at the end, then run the live smoke tests | Omar | DEP-01 to DEP-07 results recorded for each release |
