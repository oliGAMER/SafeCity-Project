# How we work

**One Trello card = one branch = one pull request.** Nobody commits directly to `develop` or `main`, and nobody merges their own PR.

```
Trello card → branch from develop → code + commit → push → PR into develop
→ tests pass + teammate reviews → teammate merges → card to Done
```

## Branches

| Branch | Purpose |
|--------|---------|
| `main` | Stable and demo-ready. Only `develop` is merged into it, at the end of each sprint. |
| `develop` | Integration branch for the current sprint. All PRs go here. |
| `feature/US-x.x-short-name` | One user story, e.g. `feature/US-2.3-edit-archive-center` |
| `fix/short-name` | A bug fix, e.g. `fix/login-redirect` |
| `docs/short-name` | Scrum logs, test plan and other documents, e.g. `docs/sprint1-retro` |

## Trello board

Columns: **Product Backlog → Sprint Backlog → In Progress → In Review → Done**

- Each person has at most **2 cards** in In Progress.
- Update your card the same day it changes.

## Working on a card

### 1. Pick the card
Assign yourself and move it to **In Progress**.

### 2. Start from the latest `develop`
```bash
git switch develop
git pull
git switch -c feature/US-2.3-edit-archive-center
```

### 3. Code and commit
Commit small and often. Add files by name rather than `git add .`, so nothing unexpected gets committed.

```bash
git add server/cooling_points/views.py server/cooling_points/urls.py
git commit -m "feat(cooling-points): add edit center view (US-2.3)"
```

Commit message format: `type(area): what changed (US-x.x)`

| Type | Use for |
|------|---------|
| `feat` | New feature |
| `fix` | Bug fix |
| `test` | Adding or changing tests |
| `docs` | Documents, README, scrum logs |
| `refactor` | Code change that doesn't change behavior |
| `chore` | Setup, settings, dependencies |

### 4. Check before pushing
If you changed a model, create the migration and commit it too. Then run the tests:

```bash
cd server
python manage.py makemigrations
python manage.py test
```

### 5. Push
```bash
git push -u origin feature/US-2.3-edit-archive-center
```

### 6. Open a pull request
Open it when the story meets all of its acceptance criteria.

- **Base:** `develop` (never `main`)
- **Title:** `US-2.3: Edit and archive cooling center`
- **Description:**
  - What you built
  - How to test it (steps a teammate can follow)
  - A screenshot of the page
  - A link to the Trello card
  - That you checked it on desktop **and** mobile view (Chrome device mode counts)
- Add a reviewer, move the card to **In Review**, and paste the PR link into the card.

### 7. Review
- GitHub Actions runs the tests automatically. **They must pass** (green check) before merging.
- A teammate reviews within **72 hours** (sooner if someone is blocked).
- If changes are requested, fix them on the **same branch**, then commit and push. The PR updates by itself.

### 8. Merge
- The **reviewer** merges, never the author.
- Keep the branch after merging, so each story's history stays visible. Don't click GitHub's "Delete branch" button.

### 9. Wrap up
- Move the card to **Done** with the PR link.
- Everyone runs `git pull` on `develop` before starting their next card.

## If `develop` changed while you were working

```bash
git switch develop
git pull
git switch feature/US-2.3-edit-archive-center
git merge develop
```

Fix any conflicts, run the tests again, commit, and push.

## End of each sprint

Before the Sprint Review demo, open one PR from **`develop` → `main`**. A teammate reviews and merges it, so `main` holds exactly what we demo.

## Definition of Done

A card is only **Done** when all of these are true:

- [ ] Meets every acceptance criterion on the Trello card
- [ ] Merged into `develop` through a PR reviewed by another team member
- [ ] Tested on a desktop browser and a mobile browser, noted in the PR
- [ ] No open critical or high-severity bugs against it
- [ ] No secrets committed; database changes included as migrations
- [ ] Deployed and working in the deployed environment
- [ ] Trello card moved to Done with a link to the PR
- [ ] A teammate can use the feature without the developer explaining it

## Never

- Commit directly to `main` or `develop`
- Merge your own PR
- Merge a PR with failing tests
- Commit `.env`, passwords or API keys
