# Changelog

All notable changes to AVIDFLICK are recorded here, newest first.
Every PR adds one line under **Unreleased** — the PR checks fail if
`CHANGELOG.md` was not updated (see `check_changelog.py`).
Format follows [Keep a Changelog](https://keepachangelog.com).

## Unreleased

### Fixed
- Added missing Addy Osmani X apology source link to the Anthropic Tech News post.

### Added
- Original cover illustration and Addy Osmani X apology quote card for the Anthropic Tech News post; reusable `[!XPOST]` quote-card syntax and cover alt/caption support.
- Tech News section: `type: news|roundup` frontmatter, `/tech-news/`
  page and menu item, NEWS/ROUNDUP badges, topic Latest updates, and
  the first Tech News post on Anthropic's hidden Claude device check.
- Article SEO metadata: optional `seo_title`/`seo_description`,
  Open Graph `article` type and per-post social cover image.
- `docs/tech-news-sources.md` with tiered sources, selection rules and
  the weekly human-edited workflow.
- `docs/frontmatter-guide.md` reference and README link (PR #3).
- This changelog, a PR template with a changelog checklist, and a
  `check_changelog.py` step in PR checks that fails when a PR does
  not update `CHANGELOG.md`.
- Break/Fix challenge and Quick Quiz practice sections for every
  post (5 + 5, Markdown syntax, click-to-reveal hint/solution/answer,
  no frontmatter flags) with `docs/practice-sections.md`.

## 2026-12-23 — Phase 2: site live at avidflick.com

### Added
- Public repo `Jagan-chennu/avidflick` on GitHub Pages; first commit
  pushed by Jagan over SSH (drafts and generated `public/` excluded).
- Hostinger DNS for avidflick.com (4 GitHub A records + `www` CNAME;
  email records kept); Enforce HTTPS active (HTTP 301-redirects).
- Branch protection on `main`: PR required, `checks` status required,
  no bypass. Merge click is the approval step.
- Giscus comments configured (Discussions enabled, Announcements
  category, app installed repo-only) — PR #1.
- Cloudflare Web Analytics configured (standalone beacon; DNS stays
  at Hostinger) — PR #2.
- Tag workflow: every push to `main` creates a `vYYYY.MM.DD-<sha>` tag.
- DevOps Roadmap page (`/roadmap/`) and homepage strip: unnumbered
  Understanding DevOps ("Before you start") + 11 numbered steps in
  5 stages; DevOps dropdown menu; single primary "Browse All Posts"
  hero button.
- Blog filter pills: dynamic (only topics with posts), in roadmap
  order with Tech News last.
- `RUNBOOK.md`: publish, rollback, hosting exit, backup and
  maintenance without any AI tool; clean-copy build verified.

### Changed
- Domain corrected to **avidflick.com** (the only domain owned, at
  Hostinger) before launch; all config switched from avidflick.in.
- Topic renamed Shell Scripting → **Bash Scripting** before URLs lock;
  Linux kept broad (Linux Commands as a series/tag inside).
- Category index renamed to "<Topic> Roadmap"; hidden until a topic
  has 2+ posts; Previous/Next follow the topic order.

## 2026-12-22 — Phase 1: website built and refined

### Added
- Complete AVIDFLICK website from the 60-question design brief:
  dark-by-default minimal technical design, full-width layout,
  Home/Blog/Categories/Topics/Tags/Projects/About/Contact/Privacy/404,
  search, RSS/sitemap/SEO, auto-generated branded post covers.
- Post page: "<Topic> Roadmap" rail, "On this page" TOC with
  scroll-highlighting and social icons, "More like this" rail,
  dark code blocks with copy button, callouts, author bio,
  Previous/Next, share links, reading progress, back-to-top.
- Optional `youtube_url:` click-to-play video embed after the intro;
  empty = no video section.
- `/llms.txt`, richer structured data, `check_content.py` and
  `check_public_posts.py` quality guardrails for PRs.
- Draft policy: drafts stay local/private in gitignored `drafts/`;
  only publish-ready posts enter the public repo.
- `COPYRIGHT.md`: all rights reserved, no licence.
- Python standard library only — zero installs to build, test or run.

### Changed
- Hero made text-only (photo stays on About/cards/author bio);
  four smaller cards per row; compact footer.
- Subscribe/newsletter removed completely until it can work end to
  end; nothing not-ready faces visitors.
- Homepage Start Here learning paths removed after review (topic-page
  Start Here hero kept).
