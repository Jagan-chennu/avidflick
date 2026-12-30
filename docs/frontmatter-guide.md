# Frontmatter Guide

Reference for the settings block at the top of every AVIDFLICK post.
Kept in this repo so it is versioned, backed up and findable where the
posts live. This folder is documentation only — nothing in `docs/`
appears on avidflick.com (the build reads only `posts/`, `templates/`
and `assets/`). Never put secrets, draft content or paid material here:
this repository is public.

## What frontmatter is

Frontmatter is the small settings block at the top of each Markdown
post, between two `---` lines. Think of it as the post's ID card: the
build reads it to know the title, date, category, and which features to
switch on. You never edit HTML — these flags are how you control each
post.

It is a real, widely used concept, not something invented for this
site. "Front matter" is an old publishing term: in a printed book, the
front matter is everything before chapter 1 (title page, copyright,
contents) — information *about* the book, not the book itself.
Jekyll (the static-site generator GitHub Pages was built on)
popularised YAML frontmatter, and Hugo, Astro, Eleventy, Obsidian and
GitHub itself all understand it. GitHub renders it as a neat table at
the top of the file view, then the article below.

Frontmatter only works at the very top of the file, before any heading
or text. At the bottom it would print as plain text inside the article.
Each post is its own file (e.g. `posts/why-how-what-is-devops.md`);
the repo `README.md` is a separate project landing page. The site's
"Read on GitHub" link points to the post's own `.md` file.

Why store metadata inside the post file? One file is the complete post:
no database, full Git history, and the post stays portable to other
tools (Hugo, Astro, ...) later. Frontmatter has no validation by
itself — a typo would be silently ignored — so `check_content.py` in
the PR pipeline catches missing titles, unknown categories, bad
excerpts and invalid YouTube URLs before merge.

## Example

```yaml
---
title: Why, How and What is DevOps? Explained Simply
subtitle: The problem DevOps solves, what it really is, and how teams practise it — in plain words.
date: 2026-12-27
updated:
categories: [Understanding DevOps]
type: tutorial
tags: [devops, beginners, culture, automation]
excerpt: DevOps explained simply: why it exists, what it is and is not, and how teams deliver software faster and safer together.
cover:
cover_alt:
cover_caption:
youtube_url:
draft: false
toc: auto
comments: true
lang: en
featured: true
order: 1
---
```

## Every flag explained

### Content identity

- `title:` — the post headline shown on the page, cards, search and
  Google.
- `subtitle:` — one supporting line under the title. Optional;
  blank = nothing shown.
- `excerpt:` — the 1–2 sentence summary on cards and, by default, in
  Google/social previews. The content check requires 30–220 characters.
- `seo_title:` — optional search-result title when the visible title is
  written mainly for humans and needs clearer search terms. Keep it
  natural and 75 characters or fewer. Blank = visible title plus
  “· AVIDFLICK”.
- `seo_description:` — optional Google/social description when it should
  differ from the card excerpt. Keep it 30–180 characters. Blank =
  `excerpt:` is used.
- `categories: [Understanding DevOps]` — the single primary topic this
  post belongs to. It answers “What is this about?” Use one category
  only. Learning topics must match a topic name in `site.json` exactly.
  `Tech News` is the one special category, used for general AI/tech
  stories and weekly roundups. For tutorials, the category also decides
  the roadmap rail and Previous/Next neighbours.
- `type: tutorial` — the kind of post. It answers “What kind of post is
  this?” Allowed values are `tutorial`, `news` and `roundup`.
  - `tutorial`: evergreen learning post. It belongs in a topic roadmap,
    can be featured, and ends with the practice sections.
  - `news`: one timely story. Its category can be a tool topic such as
    `AWS` or `Linux`, or `Tech News` for a general story. It appears on
    `/tech-news/`, gets a NEWS badge, and stays out of roadmap order.
  - `roundup`: the weekly multi-item post. It must use
    `categories: [Tech News]`, appears on `/tech-news/`, and gets a
    ROUNDUP badge.
  - News and roundup posts do not use `youtube_url:` or `featured: true`;
    social reuse is carousel slides only. The content check enforces
    these rules.
- `tags: [devops, beginners, culture, automation]` — smaller labels
  for discovery; each tag gets its own listing page. 2–5 is a good
  range.

### Dates

- `date:` — publish date. Blank while drafting; fill at publish time.
  A future date with `draft: false` = scheduled post.
- `updated:` — only fill later when you meaningfully revise a
  published post; shows "Updated on…" so readers trust freshness.

### Media (both optional)

- `cover:` — custom cover image path, e.g.
  `cover: /assets/devops-diagram.png` (image file placed in `assets/`).
  It is never `true`/`false` — either blank or a path.
  - `cover_alt:` is required when `cover:` is set; describe the image
    for screen readers and search. `cover_caption:` is optional and is
    shown under the article cover.
  - Blank: the build auto-generates a branded AVIDFLICK cover (black
    background, teal accent, category, title, avidflick.com, 1200×630)
    used on cards. No image block appears on the article page.
  - Path set: your image is used on cards **and** shown on the article
    page between the author/date line and the article text, full width
    of the reading column with rounded corners and a thin border.
  - Recommended custom size: 1200×630 (or same ratio), PNG/JPG, kept
    light for fast loading. Use a custom cover when the post has a
    meaningful visual (diagram, screenshot); leave blank for theory
    posts.
- `youtube_url:` — your video link. Blank = no video section at all.
  Filled = a click-to-play "Watch the video version" player appears
  after the intro paragraph.

### On/off switches

- `draft: true` — **most important.** True = local preview only, never
  published. Drafts live in the gitignored `drafts/` folder so they
  never reach the public repo. Flip to `false` only in the publish PR,
  moving the file to `posts/`.
- `toc: auto` — table of contents ("On this page" rail). `auto` shows
  it when the post has headings; `false` hides it on a short post.
- `comments: true` — Giscus comment section on/off for this post.
  True is the default; false for announcements without discussion.
- `featured: true` — pins the post into the homepage Featured row.
  Only a few posts should have this; others appear in Latest.
- `lang: en` — language of the post. English only for now; the flag
  exists so a second language later needs no system rebuild.
- `order: 1` — position inside its category roadmap (1, 2, 3, ...).
  Without it, posts order oldest to newest.

## Rule of thumb

If a flag is blank or `false`, that feature simply does not appear.
Nothing half-ready ever shows to visitors.


## Quoting an X post

Use a blockquote callout so the quote renders as a card without loading
X scripts or copying a screenshot:

```markdown
> [!XPOST] Name (@handle) · 29 Dec 2026
> “Short quoted excerpt.”
>
> “Second quoted excerpt if needed.”
```

Quote only the part needed, attribute it, and link the original post or a
reliable report of it in Sources. Do not reuse publisher photos or
screenshots unless their licence allows it.
