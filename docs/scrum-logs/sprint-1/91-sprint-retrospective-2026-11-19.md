# Sprint 1 Retrospective: Thu 19 Nov 2026

| | |
|---|---|
| Sprint | Sprint 1 (5 Oct – 19 Nov 2026) |
| Type | Call (Google Meet), 20 min |
| Facilitator | Ahmad (Scrum Master) |
| Attended | 3 |

## What happened this sprint


- **Work came late.** most pull requests merged this sprint were merged in the last 2 weeks(4–18 Nov).
- **Reviews.** 17 of the 25 pull requests were opened and merged by the same account, usually within minutes. A review approval is recorded only on [#19](https://github.com/oliGAMER/SafeCity-Project/pull/19). [#20](https://github.com/oliGAMER/SafeCity-Project/pull/20) and [#21](https://github.com/oliGAMER/SafeCity-Project/pull/21) were merged by a teammate, but with no review recorded. Our working agreement says nobody merges their own PR.
- **Share of the work.** Commits from 5 Oct to 18 Nov: Omar 33, Ahmad 5, Junaid 3.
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
Getting a teammate’s approval on every PR before merging. Only 5 of 25 PRs had a recorded review.
Assigning owners at Sprint Planning and moving Trello cards on the day work starts.
Pushing small PRs through the sprint, with a mid-sprint check at Backlog Refinement.
Writing scrum notes the same day as the call or check-in.


## Stop
Merging our own PRs.
Leaving most work to the last week. 15 of 22 PRs were merged in the last 5 days, and nothing was committed from 10–21 Oct.
Working from two versions of the same document. One submitted file is the source of truth.


## Continue
PR descriptions that map each Trello checklist item to the code, with test steps and results.
Tests with every story. 192 automated tests, run by CI on every PR.
Deploying early, so problems like the Render build and the weather bug show up before the demo.


## Actions for Sprint 2

| Action | Owner | How we'll check it |
|Review and merge every PR within 72 hours; no self-merges | Ahmad (tech lead) |	Every merged PR shows an approval from someone else
|Run the Mon/Fri calls and post the scrum note the same day	| Omar (Scrum Master) |	One log file per scrum, dated that day
|Assign every card at planning and keep the board current |	Junaid (Product Owner) |	No card without an owner; In Progress matches open work
|Fix the live weather bug in week 1	| Omar |	TC-3.2-06 passes on the live site
|Spread the Must stories so everyone owns at least two |	Everyone |	Commits and PRs from all three members each week
