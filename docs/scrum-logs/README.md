# Scrum Logs

One Markdown file per Scrum event.

```
docs/scrum-logs/
  templates/          daily scrum, planning, review and retrospective templates
  sprint-1/
    README.md         index of every event in the sprint
    00-sprint-planning-YYYY-MM-DD.md
    scrum-YYYY-MM-DD.md     one per call or written check-in
    90-sprint-review.md
    91-sprint-retrospective-YYYY-MM-DD.md
```

Each daily scrum lists the activity since the previous scrum (commits, pull requests and Trello changes) and each member's update: what they did, what they'll do next, and any blockers.

## Each sprint

1. Copy `templates/` into a new `sprint-N/` folder.
2. Write the planning file on the first day.
3. Add a scrum file after each call or check-in.
4. Write the review and retrospective on the last day.
5. Commit through a `docs/...` branch and a reviewed pull request.
