# Break/Fix Challenges and Quick Quiz

Every AVIDFLICK post ends with practice sections: **5 Break/Fix
challenges** followed by a **5-question Quick Quiz**, both relevant to
the post content. There are no frontmatter flags for these — the
sections exist because they are written in the Markdown. Present in
the file = shown on the page; absent = not shown. Nothing can fall
out of sync.

Placement: after the article text, before tags/author bio/comments.
Both headings appear in the "On this page" table of contents.
Hint, solution and answer are click-to-reveal (`<details>`, no
JavaScript), hidden by default.

## Syntax

```markdown
## Break / Fix Challenges

> [!CHALLENGE] The service won't start (Easy)
> Scenario and task. State the broken state and what "fixed" means.
> [!HINT] One nudge, without spoiling the fix.
> [!SOLUTION] Commands and explanation.

## Quick Quiz

> [!QUIZ] What does DevOps primarily change?
> - A) The tools a team buys
> - B) How dev and ops work together
> - C) The programming language
> - D) Server hardware
> [!ANSWER] B — one-line explanation.
```

On GitHub these render as readable blockquotes; on the website they
render as styled cards with reveal sections.

## Editorial rules

- 5 challenges graded 2 Easy, 2 Medium, 1 Hard (label in the title).
- 5 quiz questions: 3 recall, 2 scenario/application; 4 options each.
- Hands-on topics (Linux, Docker, Kubernetes, ...): real break/fix in
  a lab. Always state the lab setup, a reset path, and "never run
  this on production".
- Theory topics (Understanding DevOps): scenario challenges —
  "release failed Friday 6pm, what is your first move and why".
- Verify every challenge by actually breaking and fixing it before
  publishing; verify every quiz answer against the post content.
