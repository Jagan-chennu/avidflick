# Tech News Sources and Editorial Rules

Reference for the AVIDFLICK Tech News section. Kept in this repo so the
workflow still works without any AI tool: a person can check the same
sources, choose the same way, and publish through the normal pull
request flow. Nothing in `docs/` appears on avidflick.com.

## The idea

Tech News is a weekly, human-edited roundup plus an occasional
big-story explainer. Automation may help discover candidates, but it
never rewrites publisher articles and never posts by itself.

The rule is: **automation watches, Jagan judges, drafting helps, Jagan
approves and merges.**

Lightly rewording RSS or news articles for “uniqueness” is not allowed.
Facts can be reported in original words with attribution and links.
Selection, explanation, judgement and practical advice are what make a
post original.

## Format

- One Saturday roundup with 5–7 items.
- At most one separate big-story explainer in a weekend, only when a
  story changes how DevOps engineers work, is a major release/security
  issue, or is a viral AI story that needs hype correction.
- Roughly 70% tool/DevOps updates and 30% general AI/tech stories.
  In a typical six-item week: four tool/DevOps items and at most two
  general items. Do not force the ratio in a slow week.
- Casual, human tone. Explain simply, give a clear opinion, and answer
  follow-up questions such as what users should do now.
- No video for Tech News posts. Social reuse is carousel slides only;
  five slides is the default shape, but the count follows the content.

## Categories and types

Every post has one primary category and one type.

- Category answers “What is this about?” Examples: `Linux`, `AWS`,
  `Ansible`, or `Tech News` for general AI/tech stories.
- Type answers “What kind of post is it?” Use `tutorial`, `news` or
  `roundup`.
- A weekly roundup uses `categories: [Tech News]` and `type: roundup`.
- A tool update uses its tool category and `type: news`; it appears on
  `/tech-news/` and as Latest updates on that topic page, while staying
  out of the numbered learning roadmap.

See `docs/frontmatter-guide.md` for the exact frontmatter.

## Sources to check

### Tier 1: primary sources

Check these first and link to them in posts whenever possible.

- AWS What's New
- Kubernetes blog and release notes
- CNCF blog
- Docker blog and release notes
- GitHub Changelog
- Ubuntu releases and security notices
- Red Hat / Ansible announcements
- HashiCorp blog and security bulletins
- Anthropic news and support notices
- OpenAI news

### Tier 2: engineer discovery

Use these to spot stories, then find the primary source before
selecting an item.

- Hacker News
- The Register
- Ars Technica

### Tier 3: general and trending discovery

Use only for the general AI/tech part of the mix. These are leads, not
copy sources.

- BBC Technology
- The Verge
- TechCrunch AI
- MIT Technology Review

No paid news API is needed.

## Selection rules

Select an item only if at least one of these is true:

- It changes what a DevOps, Linux or cloud engineer should do.
- It is a major release, deprecation, pricing change or security issue.
- It teaches a useful lesson about reliability, privacy, trust or
  engineering practice.
- It is a significant AI advancement or an unusual trending story that
  readers will ask about and that can be explained honestly.

Reject or park an item when:

- It is vendor marketing with no practical change.
- The only source is a rumour, social post or rewritten press release.
- Jagan has no genuine view on it. No view means the item does not go
  in.
- It is interesting but evergreen; park it as a tutorial idea instead
  of forcing it into news.

For security or privacy stories, separate three things clearly:

1. What the company says happened.
2. What independent researchers showed the code or system could do.
3. What is still unknown.

Do not turn “no evidence found” into “nothing happened”, and do not
turn capability into proof of collection.

## Weekly workflow

1. Friday evening: collect about 10 candidates from the tiers above.
   For each candidate note the date, what happened, why it might
   matter, the primary-source link, and the suggested category/type.
2. Jagan selects 5–7 roundup items, flags any big story, and gives his
   view on each selected item in a few lines or a voice note.
3. Create one planner story for the week's roundup. A big story gets
   its own ticket. Rejected candidates do not enter the planner.
4. Research selected items against primary sources. Draft in a casual,
   human voice with source links and practical next steps.
5. Open a pull request. Checks must pass.
6. Jagan reads the full draft, requests fixes if needed, and merges.
   No skim-and-merge.
7. After publishing, prepare carousel slides only. Social posting is
   separate and needs Jagan's approval.

Target review time is 20–30 minutes on Saturday. Deeper review is for
big-story, security and privacy posts.

## Images and copyright

- Do not reuse publisher images, screenshots or article text.
- Link to sources instead of copying them.
- Use the auto-generated AVIDFLICK cover unless Jagan creates or owns a
  suitable image.
- Short attributed quotations are fine when the exact wording matters,
  such as a company admitting a mistake.

## Manual fallback

If no AI help is available, the same process still works:

1. Open the Tier 1 sources and skim the week's announcements.
2. Check Hacker News, The Register and Ars Technica for anything
   missed.
3. Pick 5–7 items using the selection rules above.
4. Write the Markdown post with `type: roundup` or `type: news`.
5. Run the local preview and checks from `RUNBOOK.md`.
6. Open a pull request, review it, and merge.
