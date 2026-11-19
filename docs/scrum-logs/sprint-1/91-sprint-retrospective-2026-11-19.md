# Sprint 1 Retrospective: Thu 19 Nov 2026

| | |
|---|---|
| Sprint | Sprint 1 (5 Oct – 19 Nov 2026) |
| Type | Call (Google Meet), 20 min |
| Facilitator | Ahmad (Scrum Master) |
| Attended | |

## What happened this sprint

- **Timeline.** Sprint 1 was planned to end on 30 Oct and ended on 19 Nov. There were no commits or board changes from 10 to 21 Oct, or from 29 Oct to 3 Nov.
- **Work came late.** 15 of the 22 pull requests merged this sprint were merged in the last five days (14–18 Nov).
- **Reviews.** 17 of the 22 pull requests were opened and merged by the same account, usually within minutes. A review approval is recorded only on [#19](https://github.com/oliGAMER/SafeCity-Project/pull/19). [#20](https://github.com/oliGAMER/SafeCity-Project/pull/20) and [#21](https://github.com/oliGAMER/SafeCity-Project/pull/21) were merged by a teammate, but with no review recorded. Our working agreement says nobody merges their own PR.
- **Share of the work.** Commits from 5 Oct to 18 Nov: Omar 33, Ahmad 5, Junaid 3.
- **Trello.** No card had an owner until 17 Nov, and In Progress and In Review were unused until then. Most cards moved to Done in one batch on 17 Nov.
- **Two Sprint 0 versions.** The Trello stories followed one version (React, Node, PostGIS) while the code followed the submitted one (Django, MySQL). This was reconciled on 17 Nov, when risk zones were changed to circles and US-4.8 was added.
- **Quality.** CI was added on 8 Nov. Since then, 36 of 38 test runs passed. The 2 failures were on `develop` right after [#4](https://github.com/oliGAMER/SafeCity-Project/pull/4) and [#5](https://github.com/oliGAMER/SafeCity-Project/pull/5) were merged on 9 Nov, and every run after that passed. There were 192 automated tests by 18 Nov.
- **Deployment.** The `mysqlclient` package wouldn't install on Render, so [#22](https://github.com/oliGAMER/SafeCity-Project/pull/22) switched to PyMySQL with the Aiven MySQL. The site went live on 18 Nov at https://safecity-yvcu.onrender.com/.

## Roles in practice

Our working agreement planned these Sprint 1 roles: Ahmad as Scrum Master, Omar as Product Owner voice and Trello keeper, and Junaid as tech lead and repo/CI keeper. In practice, the work split differently:

| Role | Planned | In practice | What shows it |
|---|---|---|---|
| Scrum Master | Ahmad | Ahmad | Ran the scrums; set up the workflow guide, Definition of Done and `develop` branch |
| Product Owner voice / Trello keeper | Omar | Ahmad | Wrote the stories and acceptance criteria (2 Oct), reorganized the board and reconciled the two Sprint 0 versions (17 Nov) |
| Tech lead / repo and CI keeper | Junaid | Omar | Built most stories, merged most PRs, fixed the deployment and released to `main` |
| Developers | All three | All three | Omar: US-1.1–1.5, 2.1–2.3. Ahmad: US-2.6, wireframes, CI setup. Junaid: US-3.1, 3.2 |

The Scrum Master and Product Owner roles normally belong to different people. For Sprint 2 the agreement rotates the roles to Omar as Scrum Master, Junaid as Product Owner voice, and Ahmad as tech lead and repo/CI keeper.

## Start



## Stop



## Continue



## Actions for Sprint 2

| Action | Owner | How we'll check it |
|---|---|---|
| | | |
