#!/usr/bin/env python3
"""AVIDFLICK static site builder. Python stdlib only — no installs needed.

Usage:
  python3 build.py            # production build -> public/ (drafts/future excluded)
  python3 build.py --drafts   # local preview build -> public/ (includes drafts)
"""
import argparse, hashlib, html, json, re, shutil, sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent
POSTS_DIR, DRAFTS_DIR = ROOT/"posts", ROOT/"drafts"  # drafts/ is local-only, gitignored
TEMPLATES, ASSETS, PUBLIC = ROOT/"templates", ROOT/"assets", ROOT/"public"
SITE = json.loads((ROOT/"site.json").read_text(encoding="utf-8"))
BASE = SITE["base_url"].rstrip("/")
TOPICS = SITE["topics"]
TECH_NEWS_CATEGORY = "Tech News"
POST_TYPES = {"tutorial", "news", "roundup"}
NEWS_TYPES = {"news", "roundup"}
HAS_TECH_NEWS = False
PER_PAGE = 10

# ---------- helpers (unit-tested) ----------
def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return s or "post"

def post_type(post):
    """Normalised post type. Older posts without `type:` are tutorials."""
    return str(post.get("type") or "tutorial").strip().lower()

def is_news(post):
    return post_type(post) in NEWS_TYPES

def category_url(category):
    if category == TECH_NEWS_CATEGORY:
        return "/tech-news/"
    return f"/categories/{slugify(category)}/"

def parse_frontmatter(text):
    """Parse the small YAML subset used in posts/: scalars, [lists], booleans."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta, body = {}, text[end+4:].lstrip("\n")
    for line in text[3:end].strip().splitlines():
        if ":" not in line or line.strip().startswith("#"):
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if val.startswith("[") and val.endswith("]"):
            meta[key] = [v.strip().strip('"').strip("'") for v in val[1:-1].split(",") if v.strip()]
        elif val.lower() in ("true", "false"):
            meta[key] = val.lower() == "true"
        elif val == "":
            meta[key] = ""
        else:
            meta[key] = val
    return meta, body

def youtube_video_id(value):
    """Extract a YouTube video ID from a watch/shorts/live/youtu.be/embed URL or bare ID.
    Empty or unrecognised value -> '' (no video is rendered)."""
    v = str(value or "").strip()
    if not v:
        return ""
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", v):
        return v
    m = re.search(r"(?:youtube\.com/(?:watch\?[^#]*\bv=|shorts/|live/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})", v)
    return m.group(1) if m else ""

def youtube_embed(post):
    """Click-to-play facade. Rendered only when youtube_url is set in frontmatter."""
    vid = youtube_video_id(post.get("youtube_url") or post.get("youtube") or "")
    if not vid:
        return ""
    title = html.escape(post.get("title", "video"))
    return (f'<section class="video-embed" aria-label="Watch the video version">'
            f'<h2 class="video-heading">Watch the video version</h2>'
            f'<button class="video-facade" type="button" data-youtube-id="{vid}" '
            f'aria-label="Play video: {title}">'
            f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" decoding="async">'
            f'<span class="video-play" aria-hidden="true">\u25b6</span></button>'
            f'<p class="video-link"><a href="https://www.youtube.com/watch?v={vid}" '
            f'target="_blank" rel="noopener noreferrer">Watch on YouTube</a></p></section>')

def insert_after_intro(body_html, embed_html):
    """Place the video after the first paragraph (the intro); no embed -> body unchanged."""
    if not embed_html:
        return body_html
    m = re.search(r"</p>", body_html)
    if not m:
        return embed_html + body_html
    return body_html[:m.end()] + embed_html + body_html[m.end():]

def reading_time(body):
    words = len(re.findall(r"\S+", re.sub(r"```.*?```", " ", body, flags=re.S)))
    return max(1, round(words / 200))

def is_visible(post, include_drafts, today=None):
    today = today or date.today()
    if post.get("draft") and not include_drafts:
        return False
    d = post.get("date_obj")
    if d and d > today and not include_drafts:
        return False
    return True

def auto_cover_svg(title, category):
    """Branded cover when a post has no cover image: title + category on black."""
    words, lines, cur = str(title).split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > 26 and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    tspans = "".join(f'<tspan x="60" dy="{0 if i==0 else 58}">{html.escape(l)}</tspan>'
                     for i, l in enumerate(lines[:4]))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">'
            f'<rect width="1200" height="630" fill="#05080a"/>'
            f'<rect x="60" y="70" width="64" height="6" fill="#2dd4bf"/>'
            f'<text x="60" y="140" font-family="sans-serif" font-size="30" font-weight="bold" '
            f'letter-spacing="4" fill="#2dd4bf">{html.escape(str(category).upper())}</text>'
            f'<text y="250" font-family="sans-serif" font-size="52" font-weight="bold" fill="#ffffff">{tspans}</text>'
            f'<text x="60" y="560" font-family="sans-serif" font-size="34" font-weight="bold" '
            f'letter-spacing="3" fill="#ffffff">AVIDFLICK</text>'
            f'<text x="60" y="600" font-family="sans-serif" font-size="24" fill="#9fb3ba">avidflick.com</text></svg>')

def search_index(posts):
    return [{"title": p["title"], "excerpt": p.get("excerpt",""),
             "categories": p.get("categories",[]), "tags": p.get("tags",[]),
             "type": post_type(p),
             "url": p["url"], "date": str(p.get("date",""))} for p in posts]

# ---------- markdown (small, predictable subset) ----------
def inline(t):
    t = html.escape(t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)",
               r'<img src="\2" alt="\1" loading="lazy" decoding="async">', t)
    def link(m):
        url = m.group(2)
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else ""
        return f'<a href="{url}"{ext}>{m.group(1)}</a>'
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)
    return t

KEYWORDS = r"\b(sudo|apt|dnf|yum|systemctl|journalctl|chmod|chown|grep|awk|sed|kubectl|terraform|ansible|docker|git|echo|export|if|then|fi|for|do|done|while|function|return|true|false|null)\b"
def highlight(code):
    e = html.escape(code)
    e = re.sub(r"(#[^\n]*)", r'<span class="tok-com">\1</span>', e)
    e = re.sub(KEYWORDS, r'<span class="tok-kw">\1</span>', e)
    return e

def practice_html(q):
    """Render Break/Fix challenge and Quiz cards from blockquote lines.

    Syntax (see docs/frontmatter-guide.md):
      > [!CHALLENGE] Title (Easy|Medium|Hard)
      > Scenario / task lines...
      > [!HINT] optional hint
      > [!SOLUTION] solution lines...
      > [!QUIZ] Question?
      > - A) option
      > [!ANSWER] B — explanation
    Hint/solution/answer render as click-to-reveal <details> (no JS).
    """
    segments, cur = [], None
    for line in q:
        m = re.match(r"\[!(CHALLENGE|HINT|SOLUTION|QUIZ|ANSWER)\]\s*(.*)", line)
        if m:
            cur = {"kind": m.group(1), "title": m.group(2).strip(), "lines": []}
            segments.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    def paras(lines):
        opts = [re.sub(r"^[-*]\s+", "", x) for x in lines if re.match(r"^[-*]\s+", x)]
        text = [x for x in lines if not re.match(r"^[-*]\s+", x) and x.strip()]
        html_out = "".join(f"<p>{inline(' '.join([t]))}</p>" for t in text)
        if opts:
            html_out += '<ul class="quiz-options">' + "".join(
                f"<li>{inline(o)}</li>" for o in opts) + "</ul>"
        return html_out
    def reveal(label, seg):
        body = paras(([seg["title"]] if seg["title"] else []) + seg["lines"])
        return (f'<details class="practice-reveal"><summary>{label}</summary>'
                f'<div class="practice-reveal-body">{body}</div></details>')
    out, i = [], 0
    while i < len(segments):
        seg = segments[i]
        if seg["kind"] in ("CHALLENGE", "QUIZ"):
            label = "Break / Fix Challenge" if seg["kind"] == "CHALLENGE" else "Quiz"
            parts = [f'<section class="practice practice-{seg["kind"].lower()}">'
                     f'<p class="practice-label">{label}</p>'
                     f'<h3 class="practice-title">{inline(seg["title"])}</h3>'
                     f'{paras(seg["lines"])}']
            i += 1
            while i < len(segments) and segments[i]["kind"] in ("HINT", "SOLUTION", "ANSWER"):
                parts.append(reveal(segments[i]["kind"].title(), segments[i]))
                i += 1
            parts.append("</section>")
            out.append("".join(parts))
        else:
            i += 1
    return "\n".join(out)

def markdown_to_html(body):
    """Returns (html, headings=[(level, id, text)]). Supports headings, paragraphs,
    lists, fenced code (```lang filename), tables, blockquotes, callouts
    (> [!NOTE] / [!TIP] / [!WARNING]), hr, inline formatting."""
    lines, out, headings, i = body.splitlines(), [], [], 0
    def flush_para(buf):
        if buf: out.append(f"<p>{inline(' '.join(buf))}</p>"); buf.clear()
    para = []
    while i < len(lines):
        line = lines[i]
        fence = re.match(r"^```(\S*)(?:\s+(.+))?$", line)
        if fence:
            flush_para(para); lang, fname = fence.group(1), fence.group(2) or ""
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            i += 1
            label = fname or lang
            bar = (f'<div class="code-bar"><span>{html.escape(label)}</span>'
                   f'<button class="copy-btn" type="button" aria-label="Copy code">Copy</button></div>') if True else ""
            out.append(f'<div class="code-block">{bar}<pre><code class="language-{html.escape(lang)}">'
                       f'{highlight(chr(10).join(code))}</code></pre></div>')
            continue
        h = re.match(r"^(#{2,4})\s+(.+)$", line)
        if h:
            flush_para(para)
            level, text = len(h.group(1)), h.group(2).strip()
            hid = slugify(re.sub(r"[*`]", "", text))
            headings.append((level, hid, re.sub(r"[*`]", "", text)))
            out.append(f'<h{level} id="{hid}">{inline(text)}</h{level}>'); i += 1; continue
        if re.match(r"^\s*---+\s*$", line):
            flush_para(para); out.append("<hr>"); i += 1; continue
        if line.startswith(">"):
            flush_para(para); q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(re.sub(r"^>\s?", "", lines[i])); i += 1
            m = re.match(r"\[!(NOTE|TIP|WARNING)\]\s*(.*)", q[0]) if q else None
            xpost = re.match(r"\[!XPOST\]\s*(.*)", q[0]) if q else None
            if xpost:
                paras, cur = [], []
                for line in q[1:]:
                    if line.strip(): cur.append(line.strip())
                    elif cur: paras.append(" ".join(cur)); cur = []
                if cur: paras.append(" ".join(cur))
                body = "".join(f"<blockquote>{inline(x)}</blockquote>" for x in paras)
                out.append(f'<article class="x-post-card"><p class="x-post-head">'
                           f'<span class="x-post-logo" aria-hidden="true">X</span>'
                           f'<span>{inline(xpost.group(1))}</span></p>{body}</article>')
            elif q and re.match(r"\[!(CHALLENGE|QUIZ)\]", q[0]):
                out.append(practice_html(q))
            elif m:
                kind = m.group(1).lower()
                rest = ([m.group(2)] if m.group(2) else []) + q[1:]
                out.append(f'<aside class="callout callout-{kind}"><p class="callout-title">'
                           f'{m.group(1).title()}</p><p>{inline(" ".join(rest))}</p></aside>')
            else:
                out.append(f"<blockquote><p>{inline(' '.join(q))}</p></blockquote>")
            continue
        if "|" in line and i+1 < len(lines) and re.match(r"^\|?[\s:|-]+\|?$", lines[i+1]):
            flush_para(para)
            cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            head, rows = cells(line), []
            i += 2
            while i < len(lines) and "|" in lines[i]:
                rows.append(cells(lines[i])); i += 1
            thead = "".join(f"<th>{inline(c)}</th>" for c in head)
            tbody = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead>'
                       f'<tbody>{tbody}</tbody></table></div>')
            continue
        if re.match(r"^\s*[-*]\s+", line) or re.match(r"^\s*\d+\.\s+", line):
            flush_para(para)
            ordered = bool(re.match(r"^\s*\d+\.\s+", line)); items = []
            pat = r"^\s*\d+\.\s+(.+)$" if ordered else r"^\s*[-*]\s+(.+)$"
            while i < len(lines) and re.match(pat, lines[i]):
                items.append(re.match(pat, lines[i]).group(1)); i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if line.strip() == "":
            flush_para(para); i += 1; continue
        para.append(line.strip()); i += 1
    flush_para(para)
    return "\n".join(out), headings

# ---------- loading posts ----------
def public_post_problems(posts, today=None):
    """Guardrail: public repo holds publish-ready posts only.
    Returns problems for draft/future-dated posts found in posts/."""
    today = today or date.today(); problems = []
    for p in posts:
        if p.get("draft"):
            problems.append(f"{p['filename']}: draft:true in posts/ — keep drafts in drafts/ (local only)")
        if p.get("date_obj") and p["date_obj"] > today:
            problems.append(f"{p['filename']}: future date {p['date_obj']} in posts/ — publish on/near that date")
    return problems

def llms_txt(posts):
    lines = [f"# {SITE['title']}", "", f"> {SITE['description']}", "",
             f"Author: {SITE['author']}. Tagline: {SITE['tagline']}", "",
             "## Posts"]
    for p in posts:
        lines.append(f"- [{p['title']}]({BASE}{p['url']}): {p.get('excerpt','')}")
    lines += ["", "## Topics", ", ".join(TOPICS), "",
              f"DevOps Roadmap: {BASE}/roadmap/", f"Tech News: {BASE}/tech-news/",
              f"RSS: {BASE}/feed.xml", f"Sitemap: {BASE}/sitemap.xml", ""]
    return "\n".join(lines)

def content_problems(posts, known_categories=None):
    """Frontmatter/content quality errors for publish-ready posts."""
    known = set(known_categories or (TOPICS + [TECH_NEWS_CATEGORY]))
    slugs = {p["slug"] for p in posts}
    problems = []
    for p in posts:
        f = p["filename"]
        if not p.get("title"): problems.append(f"{f}: missing title")
        elif len(p["title"]) > 100: problems.append(f"{f}: title over 100 characters")
        if not p.get("date_obj"): problems.append(f"{f}: missing or invalid date")
        if not p.get("categories"): problems.append(f"{f}: missing categories")
        for c in p.get("categories", []):
            if c not in known: problems.append(f"{f}: unknown category '{c}' (add it to site.json topics first)")
        if len(p.get("categories", [])) > 1:
            problems.append(f"{f}: use one primary category only")
        ptype = post_type(p)
        if ptype not in POST_TYPES:
            problems.append(f"{f}: unknown type '{ptype}' (use tutorial, news or roundup)")
        if TECH_NEWS_CATEGORY in p.get("categories", []) and ptype not in NEWS_TYPES:
            problems.append(f"{f}: Tech News category posts must use type news or roundup")
        if ptype == "roundup" and TECH_NEWS_CATEGORY not in p.get("categories", []):
            problems.append(f"{f}: roundup posts must use the Tech News category")
        if p.get("cover"):
            if not str(p["cover"]).startswith("/assets/"):
                problems.append(f"{f}: cover must be a local /assets/ path")
            elif not (ROOT / str(p["cover"]).lstrip("/")).exists():
                problems.append(f"{f}: cover file not found: {p['cover']}")
            if not p.get("cover_alt"):
                problems.append(f"{f}: cover_alt is required when cover is set")
        if ptype in NEWS_TYPES and p.get("youtube_url"):
            problems.append(f"{f}: Tech News posts do not use youtube_url (carousel only)")
        if ptype in NEWS_TYPES and p.get("featured"):
            problems.append(f"{f}: Tech News posts cannot be featured (Featured is tutorials)")
        excerpt = p.get("excerpt", "")
        if not excerpt: problems.append(f"{f}: missing excerpt")
        elif not 30 <= len(excerpt) <= 220:
            problems.append(f"{f}: excerpt should be 30-220 characters (is {len(excerpt)})")
        if p.get("seo_title") and len(p["seo_title"]) > 75:
            problems.append(f"{f}: seo_title should be 75 characters or fewer (is {len(p['seo_title'])})")
        if p.get("seo_description") and not 30 <= len(p["seo_description"]) <= 180:
            problems.append(f"{f}: seo_description should be 30-180 characters (is {len(p['seo_description'])})")
        if p.get("youtube_url") and not youtube_video_id(p["youtube_url"]):
            problems.append(f"{f}: youtube_url is not a valid YouTube URL")
        for alt, src in re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", p.get("body", "")):
            if not alt.strip(): problems.append(f"{f}: image {src} has empty alt text")
        for target in re.findall(r"\]\((/blog/([a-z0-9-]+)/?)\)", p.get("body", "")):
            if target[1] not in slugs:
                problems.append(f"{f}: internal link {target[0]} points to a missing post")
    return problems

def category_index(post, posts):
    """Ordered posts in the post's primary category: explicit `order:` first,
    then oldest-to-newest, so readers see what the first post is and where
    the current post sits in the sequence."""
    cat = post["categories"][0] if post.get("categories") else "Blog"
    def key(q):
        try: order = int(q.get("order"))
        except (TypeError, ValueError): order = 9999
        return (order, q.get("date_obj") or date.max, q.get("title", ""))
    return cat, sorted(
        [q for q in posts if cat in q.get("categories", []) and not is_news(q)], key=key)

def load_posts(include_drafts=False):
    posts = []
    files = sorted(POSTS_DIR.glob("*.md"))
    if include_drafts and DRAFTS_DIR.exists():
        files += sorted(DRAFTS_DIR.glob("*.md"))
    for f in files:
        meta, body = parse_frontmatter(f.read_text(encoding="utf-8"))
        meta.setdefault("categories", []); meta.setdefault("tags", [])
        if isinstance(meta["categories"], str): meta["categories"] = [meta["categories"]]
        if isinstance(meta["tags"], str): meta["tags"] = [meta["tags"]]
        try: meta["date_obj"] = date.fromisoformat(str(meta.get("date","")))
        except ValueError: meta["date_obj"] = None
        meta.update(slug=f.stem, body=body, filename=f.name,
                    url=f"/blog/{f.stem}/", minutes=reading_time(body),
                    author=meta.get("author") or SITE["author"])
        posts.append(meta)
    posts.sort(key=lambda p: p["date_obj"] or date.min, reverse=True)
    return posts

def fmt_date(d):
    return d.strftime("%b %-d, %Y") if d else ""

# ---------- shared fragments ----------
def social_links(cls="socials"):
    names = {"youtube":"YouTube","instagram":"Instagram","facebook":"Facebook",
             "threads":"Threads","github":"GitHub"}
    items = "".join(f'<li><a href="{u}" target="_blank" rel="noopener noreferrer">{names[k]}</a></li>'
                    for k, u in SITE["socials"].items())
    return f'<ul class="{cls}">{items}<li><a href="mailto:{SITE["email"]}">Email</a></li></ul>'


def card(p, featured=False):
    cat = p["categories"][0] if p["categories"] else "Blog"
    cover = p.get("cover") or f"/assets/covers/{p['slug']}.svg"
    draft = ' <span class="badge badge-draft">SAMPLE DRAFT</span>' if p.get("draft") else ""
    type_badge = (f' <a class="badge badge-news" href="/tech-news/">'
                  f'{post_type(p).upper()}</a>') if is_news(p) else ""
    return (f'<article class="card{" card-featured" if featured else ""}" '
            f'data-category="{html.escape(cat)}" data-date="{p.get("date","")}">'
            f'<a class="card-cover" href="{p["url"]}"><img src="{html.escape(cover)}" '
            f'alt="" loading="lazy" decoding="async"></a>'
            f'<div class="card-body"><p class="card-meta"><a class="badge" '
            f'href="{category_url(cat)}">{html.escape(cat)}</a>{type_badge}{draft}</p>'
            f'<h3><a href="{p["url"]}">{html.escape(p["title"])}</a></h3>'
            f'<p class="excerpt">{html.escape(p.get("excerpt",""))}</p>'
            f'<p class="byline"><img class="avatar" src="/assets/photo.jpg" alt="">'
            f'<span>{html.escape(p["author"])}</span><span aria-hidden="true">·</span>'
            f'<time datetime="{p.get("date","")}">{fmt_date(p["date_obj"])}</time>'
            f'<span aria-hidden="true">·</span><span>{p["minutes"]} min read</span></p>'
            f'</div></article>')

def pagination(base_path, page, total):
    if total <= 1: return ""
    def url(n): return base_path if n == 1 else f"{base_path}page/{n}/"
    links = []
    if page > 1: links.append(f'<a href="{url(page-1)}" rel="prev">← Previous</a>')
    for n in range(1, total+1):
        links.append(f'<span aria-current="page">{n}</span>' if n == page else f'<a href="{url(n)}">{n}</a>')
    if page < total: links.append(f'<a href="{url(page+1)}" rel="next">Next →</a>')
    return f'<nav class="pagination" aria-label="Pagination">{"".join(links)}</nav>'

BASE_TPL = None
def render(title, description, path, main, extra_head="", body_class="",
           og_type="website", og_image="/assets/og-default.png"):
    global BASE_TPL
    if BASE_TPL is None:
        BASE_TPL = (TEMPLATES/"base.html").read_text(encoding="utf-8")
    token = SITE.get("cloudflare_analytics_token","")
    analytics = (f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
                 f'data-cf-beacon=\'{{"token":"{token}"}}\'></script>') if token else ""
    asset_version = hashlib.md5(
        (TEMPLATES/"style.css").read_bytes() + (TEMPLATES/"app.js").read_bytes()
    ).hexdigest()[:10]
    topics_menu = '<li><a href="/roadmap/">DevOps Roadmap</a></li>' + "".join(f'<li><a href="/categories/{slugify(t)}/">{html.escape(t)}</a></li>' for t in TOPICS)
    out = BASE_TPL
    for k, v in {"{{title}}": html.escape(title), "{{description}}": html.escape(description),
                 "{{canonical}}": BASE + path,
                 "{{og_type}}": html.escape(og_type),
                 "{{og_image}}": BASE + og_image if og_image.startswith("/") else html.escape(og_image),
                 "{{extra_head}}": extra_head, "{{analytics}}": analytics,
                 "{{announcement}}": html.escape(SITE.get("announcement","")),
                 "{{topics_menu}}": topics_menu,
                 "{{tech_news_menu}}": ('<li><a href="/tech-news/">Tech News</a></li>'
                                        if HAS_TECH_NEWS else ""),
                 "{{socials}}": social_links(),
                 "{{body_class}}": body_class, "{{asset_version}}": asset_version, "{{main}}": main}.items():
        out = out.replace(k, v)
    return out

def write(path, content):
    f = PUBLIC / path.lstrip("/")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")

def list_pages(base_path, title, desc, posts, intro="", extra_after=""):
    total = max(1, (len(posts) + PER_PAGE - 1) // PER_PAGE)
    for n in range(1, total+1):
        chunk = posts[(n-1)*PER_PAGE:n*PER_PAGE]
        cards = "".join(card(p) for p in chunk) or '<p class="empty">No posts here yet — new posts every weekend.</p>'
        after = extra_after if n == 1 else ""
        main = (f'<div class="container"><h1>{html.escape(title)}</h1>{intro}'
                f'<div class="card-grid">{cards}</div>{pagination(base_path, n, total)}{after}</div>')
        path = base_path if n == 1 else f"{base_path}page/{n}/"
        write(path + "index.html", render(f"{title} · AVIDFLICK", desc, path, main))

# ---------- pages ----------
def build(include_drafts=False):
    if PUBLIC.exists(): shutil.rmtree(PUBLIC)
    (PUBLIC/"assets"/"covers").mkdir(parents=True)
    for f in ASSETS.iterdir():
        if f.is_file(): shutil.copy(f, PUBLIC/"assets"/f.name)
    shutil.copy(TEMPLATES/"style.css", PUBLIC/"assets"/"style.css")
    shutil.copy(TEMPLATES/"app.js", PUBLIC/"assets"/"app.js")
    write("/CNAME", "avidflick.com\n")

    global HAS_TECH_NEWS
    all_posts = load_posts(include_drafts)
    posts = [p for p in all_posts if is_visible(p, include_drafts)]
    HAS_TECH_NEWS = any(is_news(p) for p in posts)
    for p in posts:
        if not p.get("cover"):
            cat = p["categories"][0] if p["categories"] else "Blog"
            write(f"/assets/covers/{p['slug']}.svg", auto_cover_svg(p["title"], cat))

    # Home
    tutorials = [p for p in posts if not is_news(p)]
    featured_posts = [p for p in tutorials if p.get("featured")]
    featured_posts += [p for p in tutorials if p not in featured_posts]
    featured_posts = featured_posts[:3]
    latest = [p for p in posts if p not in featured_posts][:8]
    cat_cards = "".join(
        f'<a class="topic-card" href="/categories/{slugify(t)}/"><h3>{t}</h3>'
        f'<p>{sum(1 for p in tutorials if t in p["categories"])} post(s)</p></a>' for t in TOPICS)

    roadmap_steps = ('<li><a href="/categories/understanding-devops/">Understanding DevOps</a></li>'
                     + "".join(
        f'<li><a href="/categories/{slugify(t)}/"><span class="step-num">{n}</span>{html.escape(t)}</a></li>'
        for n, t in enumerate([x["name"] for st in SITE.get("roadmap", []) for x in st["topics"]], 1)))
    roadmap_strip = (f'<section class="roadmap-strip" aria-labelledby="roadmap-strip-h">'
                     f'<h2 id="roadmap-strip-h">DevOps Roadmap</h2>'
                     f'<ol class="roadmap-steps">{roadmap_steps}</ol>'
                     f'<p><a href="/roadmap/">View the full DevOps Roadmap →</a></p></section>')
    home = f'''<div class="container">
<section class="hero"><div class="hero-text">
<h1>Linux, DevOps, and tech—explained simply.</h1>
<p>Hi, I'm <strong>Venkata Jagan Chennu</strong>. Every weekend I publish practical DevOps guides
(starting with Linux), real-world notes, and the latest tech news.</p>
<p class="hero-cta"><a class="btn btn-primary" href="/blog/">Browse All Posts</a></p></div>
</section>
{roadmap_strip}
<section aria-labelledby="feat-h"><h2 id="feat-h">Featured</h2>
<div class="featured-grid">{''.join(card(p, True) for p in featured_posts) if featured_posts else '<p class="empty">First post coming soon.</p>'}</div></section>
<section aria-labelledby="latest-h"><h2 id="latest-h">Latest posts</h2>
<div class="card-grid">{''.join(card(p) for p in latest)}</div>
<p><a href="/blog/">View all posts →</a></p></section>
<section aria-labelledby="topics-h"><h2 id="topics-h">Browse by topic</h2>
<div class="topic-grid">{cat_cards}</div></section>
<section class="about-preview" aria-labelledby="about-h"><h2 id="about-h">About me</h2>
<p>I'm Venkata Jagan Chennu, a DevOps &amp; AWS engineer with 8–9+ years of hands-on experience.
AVIDFLICK is where I explain Linux, DevOps and tech simply, one weekend post at a time.</p>
<p><a href="/about/">More about me →</a></p></section>
</div>'''
    write("/index.html", render("AVIDFLICK — Linux, DevOps, and tech—explained simply.",
                                 SITE["description"], "/", home))

    # Blog list with filter pills + sort toggle
    present = {c for p in posts for c in p["categories"]}
    cats = [t for t in TOPICS if t in present]
    cats += sorted(present - set(TOPICS) - {TECH_NEWS_CATEGORY})
    if TECH_NEWS_CATEGORY in present:
        cats.append(TECH_NEWS_CATEGORY)
    pills = '<button class="pill is-active" data-filter="All">All</button>' + "".join(
        f'<button class="pill" data-filter="{html.escape(c)}">{html.escape(c)}</button>' for c in cats)
    intro = (f'<div class="blog-tools"><div class="pills" role="group" aria-label="Filter by category">{pills}</div>'
             f'<label>Sort <select id="sort-toggle"><option value="newest">Newest first</option>'
             f'<option value="oldest">Oldest first</option></select></label></div>')
    list_pages("/blog/", "Blog", "All AVIDFLICK posts.", posts, intro)

    # Tech News collects News/Roundup posts across categories. Each post
    # keeps one URL; tool news also appears as Latest updates on its topic.
    news_posts = [p for p in posts if is_news(p)]
    if news_posts:
        list_pages("/tech-news/", "Tech News",
                   "Linux, DevOps, AI and tech news explained simply, with what changed and why it matters.",
                   news_posts,
                   '<p>Weekly DevOps and tech updates, explained simply — what changed, '
                   'why it matters, and what I honestly think about it.</p>')

    # Categories / topics / tags
    all_cats = list(dict.fromkeys(TOPICS + [c for c in cats if c != TECH_NEWS_CATEGORY]))
    write("/categories/index.html", render("Categories · AVIDFLICK", "Browse AVIDFLICK by category.",
        "/categories/", f'<div class="container"><h1>Categories</h1><div class="topic-grid">{cat_cards}</div></div>'))
    write("/topics/index.html", render("Topics · AVIDFLICK", "AVIDFLICK learning path: Linux to DevOps.",
        "/topics/", f'''<div class="container"><h1>Topics</h1>
<p>Start with <strong>Understanding DevOps</strong> — what DevOps is, its place in the SDLC,
and the roles and responsibilities of a DevOps engineer — then follow the
<a href="/roadmap/">DevOps Roadmap</a> in order: Linux, Bash Scripting, Git &amp; GitHub,
AWS, Ansible, Terraform, Terragrunt, Docker, Kubernetes, Helm and CI/CD &amp; Monitoring.</p><div class="topic-grid">{cat_cards}</div></div>'''))

    # DevOps Roadmap page (stages/topics from site.json; counts + Start
    # links generated from posts, so it fills itself in as posts publish)
    ud_posts = [q for q in tutorials if "Understanding DevOps" in q["categories"]]
    if ud_posts:
        ud_first = category_index(ud_posts[0], posts)[1][0]
        ud_action = (f'<p class="roadmap-meta">{len(ud_posts)} post(s) · '
                     f'<a href="/categories/understanding-devops/">All Understanding DevOps posts</a></p>'
                     f'<p><a class="btn btn-primary" href="{ud_first["url"]}">Start with Understanding DevOps</a></p>')
    else:
        ud_action = '<p class="roadmap-meta">Coming soon in this roadmap.</p>'
    stage_html = ('<section class="roadmap-stage"><h2>Before you start</h2>'
                  '<article class="roadmap-topic"><h3>Understanding DevOps</h3>'
                  '<p>What DevOps is, why it matters in the SDLC, and what a DevOps engineer '
                  'actually does — the concepts behind every tool in this roadmap.</p>'
                  '<p class="roadmap-why"><strong>Why first:</strong> concept before tools — '
                  'know the destination before starting with Linux.</p>' + ud_action + '</article></section>')
    step = 0
    for stage in SITE.get("roadmap", []):
        stage_html += f'<section class="roadmap-stage"><h2>{html.escape(stage["stage"])}</h2>'
        for topic in stage["topics"]:
            step += 1
            t = topic["name"]
            t_posts = [q for q in tutorials if t in q["categories"]]
            if t_posts:
                first = category_index(t_posts[0], posts)[1][0]
                action = (f'<p class="roadmap-meta">{len(t_posts)} post(s) · '
                          f'<a href="/categories/{slugify(t)}/">All {html.escape(t)} posts</a></p>'
                          f'<p><a class="btn btn-primary" href="{first["url"]}">Start {html.escape(t)}</a></p>')
            else:
                action = '<p class="roadmap-meta">Coming soon in this roadmap.</p>'
            stage_html += (f'<article class="roadmap-topic"><h3><span class="step-num">{step}</span>'
                           f'{html.escape(t)}</h3><p>{html.escape(topic["learn"])}</p>'
                           f'<p class="roadmap-why"><strong>Why here:</strong> {html.escape(topic["why"])}</p>'
                           f'{action}</article>')
        stage_html += "</section>"
    write("/roadmap/index.html", render("DevOps Roadmap · AVIDFLICK",
        "The AVIDFLICK DevOps roadmap for beginners: Linux, Bash Scripting, Git & GitHub, AWS, Ansible, Terraform, Terragrunt, Docker, Kubernetes, Helm and CI/CD & Monitoring — in order, start to finish.",
        "/roadmap/", f'''<div class="container"><h1>DevOps Roadmap</h1>
<p>New to DevOps? Follow this roadmap in order — start with <strong>Linux</strong> and
work through each stage to completion. Every topic links to its first post and its
own roadmap, so you always know what to learn next. New to DevOps itself?
<a href="/categories/understanding-devops/">Understanding DevOps</a> — what it is, its place in
the SDLC, and what a DevOps engineer actually does. Prefer random reading?
<a href="/blog/">Browse all posts</a> instead.</p>{stage_html}</div>'''))
    for c in all_cats:
        cat_posts = [p for p in tutorials if c in p["categories"]]
        cat_news = [p for p in news_posts if c in p["categories"]][:3]
        hero = ""
        if cat_posts:
            first = category_index(cat_posts[0], posts)[1][0]
            hero = (f'<section class="category-hero"><h2>Don\'t know where to start reading {html.escape(c)}?</h2>'
                    f'<p>Start here for structured learning — begin with the first {html.escape(c)} post and '
                    f'follow the {html.escape(c)} roadmap on each post. Or pick any article below and read in any order.</p>'
                    f'<p><a class="btn btn-primary" href="{first["url"]}">Start Here</a></p></section>')
        updates = ""
        if cat_news:
            updates = (f'<section aria-labelledby="updates-{slugify(c)}">'
                       f'<h2 id="updates-{slugify(c)}">Latest updates</h2>'
                       f'<div class="card-grid">{"".join(card(p) for p in cat_news)}</div>'
                       f'<p><a href="/tech-news/">View all Tech News →</a></p></section>')
        list_pages(f"/categories/{slugify(c)}/", c, f"{c} posts on AVIDFLICK.",
                   cat_posts, hero, updates)
    tags = sorted({t for p in posts for t in p["tags"]})
    tag_links = "".join(f'<li><a href="/tags/{slugify(t)}/">{html.escape(t)}</a></li>' for t in tags)
    write("/tags/index.html", render("Tags · AVIDFLICK", "Browse AVIDFLICK by tag.", "/tags/",
        f'<div class="container"><h1>Tags</h1><ul class="tag-list">{tag_links}</ul></div>'))
    for t in tags:
        list_pages(f"/tags/{slugify(t)}/", f"Tag: {t}", f"Posts tagged {t}.",
                   [p for p in posts if t in p["tags"]])


    # Static pages
    write("/projects/index.html", render("Projects · AVIDFLICK", "Hands-on DevOps and AWS projects.",
        "/projects/", '''<div class="container"><h1>Projects</h1>
<p>Hands-on DevOps, AWS and Linux projects will be showcased here. This page is a Phase 1
placeholder — real project write-ups come with the first posts.</p></div>'''))
    write("/about/index.html", render("About · AVIDFLICK", "About Venkata Jagan Chennu and AVIDFLICK.",
        "/about/", f'''<div class="container narrow"><h1>About</h1>
<img class="about-photo" src="/assets/photo.jpg" alt="Venkata Jagan Chennu" width="300" height="375">
<h2>Venkata Jagan Chennu</h2>
<p>Hi, I'm Jagan — a DevOps &amp; AWS engineer with <strong>8–9+ years</strong> of hands-on experience
in cloud infrastructure, Linux administration and automation. I started <strong>AVIDFLICK</strong> to
explain Linux, DevOps and tech simply: practical, step-by-step guides every weekend, starting with
Linux fundamentals and expanding across the DevOps toolchain.</p>
<h2>Skills</h2><p>Cloud infrastructure, container orchestration, CI/CD, Infrastructure as Code,
Linux administration, and scripting.</p>
<h2>Tools &amp; technologies</h2>
<ul>
<li><strong>Cloud:</strong> AWS (EKS, EC2, VPC, S3, IAM, CloudFront, WAF, Secrets Manager, Systems Manager)</li>
<li><strong>Containers &amp; orchestration:</strong> Docker, Kubernetes, Helm, Karpenter, NGINX Ingress</li>
<li><strong>IaC &amp; config:</strong> Terraform, Terragrunt, Ansible</li>
<li><strong>CI/CD &amp; scripting:</strong> GitLab CI/CD, GitHub Actions, Jenkins, Linux, Bash, Git</li>
</ul>
<h2>Connect</h2>{social_links()}</div>'''))
    write("/contact/index.html", render("Contact · AVIDFLICK", "Contact Venkata Jagan Chennu.",
        "/contact/", f'''<div class="container narrow"><h1>Contact</h1>
<p>For questions, freelance consulting, or sponsorships, email me at
<a href="mailto:{SITE['email']}">{SITE['email']}</a>.</p>
<h2>Social</h2>{social_links()}
</div>'''))
    write("/privacy/index.html", render("Privacy · AVIDFLICK", "AVIDFLICK privacy policy.",
        "/privacy/", f'''<div class="container narrow"><h1>Privacy</h1>
<p>AVIDFLICK collects as little data as possible.</p>
<ul>
<li><strong>Analytics:</strong> Cloudflare Web Analytics (privacy-friendly, no cookies) may be used
to count page views. It does not track you personally.</li>
<li><strong>Comments:</strong> comments use Giscus / GitHub Discussions; GitHub's privacy policy
applies when you sign in there.</li>
<li><strong>Contact:</strong> emailing <a href="mailto:{SITE['email']}">{SITE['email']}</a> is
voluntary; your message is used only to reply.</li>
</ul></div>'''))
    write("/404.html", render("Page not found · AVIDFLICK", "Page not found.", "/404.html",
        '''<div class="container narrow"><h1>404 — Page not found</h1>
<p>That page doesn't exist. Try the <a href="/blog/">blog</a> or search using the
search icon in the header.</p></div>'''))

    # Posts
    for idx, p in enumerate(posts):
        body_html, headings = markdown_to_html(p["body"])
        cat = p["categories"][0] if p["categories"] else "Blog"
        toc_items = "".join(
            f'<li class="toc-l{lv}"><a href="#{hid}">{html.escape(t)}</a></li>'
            for lv, hid, t in headings if lv <= 3)
        show_toc = p.get("toc", "auto") != "none" and len([h for h in headings if h[0] == 2]) >= 1
        if is_news(p):
            cat_name, cat_posts = TECH_NEWS_CATEGORY, news_posts
        else:
            cat_name, cat_posts = category_index(p, posts)
        index_items = "".join(
            f'<li class="{"is-current" if q["slug"] == p["slug"] else ""}">'
            f'<a href="{q["url"]}"{" aria-current=\"page\"" if q["slug"] == p["slug"] else ""}>'
            f'<span class="index-num">{n}</span><span class="index-title" title="{html.escape(q["title"], quote=True)}">{html.escape(q["title"])}</span></a></li>'
            for n, q in enumerate(cat_posts, 1))
        cat_index = (f'<nav class="cat-index" aria-label="{html.escape(cat_name)} Roadmap">'
                     f'<h2>{html.escape(cat_name)} Roadmap</h2>'
                     f'<ol class="cat-index-list">{index_items}</ol></nav>') if len(cat_posts) > 1 and not is_news(p) else ""
        cat_index_mobile = (f'<details class="toc-mobile cat-index-mobile">'
                            f'<summary>{html.escape(cat_name)} Roadmap</summary>'
                            f'<ol class="cat-index-list">{index_items}</ol></details>') if len(cat_posts) > 1 and not is_news(p) else ""
        toc_inner = (f'<nav class="toc" aria-label="On this page"><h2>On this page</h2>'
                     f'<ul>{toc_items}</ul>{social_links("toc-socials")}</nav>') if show_toc else ""
        toc = ((f'<aside class="post-rail cat-rail">{cat_index}</aside>' if cat_index else '')
               + (f'<aside class="post-rail toc-rail">{toc_inner}</aside>' if toc_inner else '')
               or '<div></div>')
        layout_class = "post-layout has-index" if cat_index else "post-layout"
        toc_mobile = (f'<details class="toc-mobile"><summary>On this page</summary>'
                      f'<ul>{toc_items}</ul></details>') if show_toc else ""
        related = [q for q in posts if q is not p and
                   (set(q["categories"]) & set(p["categories"]) or set(q["tags"]) & set(p["tags"]))][:3]
        more = ('<aside class="more-like" aria-labelledby="more-h"><h2 id="more-h">More like this</h2><ul>'
                + "".join(f'<li><a href="{q["url"]}">{html.escape(q["title"])}</a>'
                          f'<span>{q["minutes"]} min read</span></li>' for q in related)
                + "</ul></aside>") if related else '<div></div>'
        # Previous/Next follow the topic index order, not global chronology:
        # reading any post in a topic, Previous/Next are its neighbours in
        # that topic's ordered index (same order as the left index rail).
        pos = next((i for i, q in enumerate(cat_posts) if q["slug"] == p["slug"]), None)
        if is_news(p):
            # News is chronological, newest first: older is next in the list.
            older_p = cat_posts[pos+1] if pos is not None and pos+1 < len(cat_posts) else None
            newer_p = cat_posts[pos-1] if pos is not None and pos > 0 else None
            prevnext = '<nav class="prev-next" aria-label="More Tech News posts">'
            prevnext += (f'<a href="{older_p["url"]}">← Older Tech News<br><strong>{html.escape(older_p["title"])}</strong></a>'
                         if older_p else '<span class="prev-next-empty">← Older Tech News<br><strong>This is the first Tech News post</strong></span>')
            prevnext += (f'<a class="next" href="{newer_p["url"]}">Newer Tech News →<br><strong>{html.escape(newer_p["title"])}</strong></a>'
                         if newer_p else '<span class="prev-next-empty next">Newer Tech News →<br><strong>This is the latest Tech News post</strong></span>')
            prevnext += "</nav>"
        else:
            prev_p = cat_posts[pos-1] if pos is not None and pos > 0 else None
            next_p = cat_posts[pos+1] if pos is not None and pos+1 < len(cat_posts) else None
            prevnext = f'<nav class="prev-next" aria-label="More {html.escape(cat_name)} posts">'
            prevnext += (f'<a href="{prev_p["url"]}">← Previous in {html.escape(cat_name)}<br><strong>{html.escape(prev_p["title"])}</strong></a>'
                         if prev_p else f'<span class="prev-next-empty">← Previous in {html.escape(cat_name)}<br><strong>You are reading the first {html.escape(cat_name)} post</strong></span>')
            prevnext += (f'<a class="next" href="{next_p["url"]}">Next in {html.escape(cat_name)} →<br><strong>{html.escape(next_p["title"])}</strong></a>'
                         if next_p else f'<span class="prev-next-empty next">Next in {html.escape(cat_name)} →<br><strong>You are reading the last {html.escape(cat_name)} post</strong></span>')
            prevnext += "</nav>"
        tag_links = "".join(f'<a class="tag" href="/tags/{slugify(t)}/">{html.escape(t)}</a>' for t in p["tags"])
        url = BASE + p["url"]
        from urllib.parse import quote
        share = (f'<div class="share"><span>Share:</span>'
                 f'<a href="https://www.facebook.com/sharer/sharer.php?u={quote(url)}" target="_blank" rel="noopener noreferrer">Facebook</a>'
                 f'<a href="https://www.threads.net/intent/post?url={quote(url)}" target="_blank" rel="noopener noreferrer">Threads</a>'
                 f'<button class="copy-link" type="button" data-url="{url}">Copy link</button></div>')
        gh = f"https://github.com/{SITE['github_repo']}"
        github_links = (f'<p class="github-links"><a href="{gh}/blob/main/posts/{p["filename"]}" '
                        f'target="_blank" rel="noopener noreferrer">Read on GitHub</a> · '
                        f'<a href="{gh}/edit/main/posts/{p["filename"]}" target="_blank" '
                        f'rel="noopener noreferrer">Suggest a correction (raise a PR)</a></p>')
        g = SITE.get("giscus", {})
        if p.get("comments", True) is False:
            comments = ""
        elif g.get("repo_id") and g.get("category_id"):
            comments = (f'<section class="comments"><h2>Comments</h2>'
                        f'<script src="https://giscus.app/client.js" data-repo="{g["repo"]}" '
                        f'data-repo-id="{g["repo_id"]}" data-category="{g["category"]}" '
                        f'data-category-id="{g["category_id"]}" data-mapping="pathname" '
                        f'data-reactions-enabled="1" data-emit-metadata="0" data-input-position="bottom" '
                        f'data-theme="preferred_color_scheme" data-lang="en" data-loading="lazy" '
                        f'crossorigin="anonymous" async></script></section>')
        else:
            comments = ""  # Giscus not configured yet: show nothing rather than a not-ready note
        cover_img = (f'<figure class="post-cover-wrap"><img class="post-cover" '
                     f'src="{html.escape(p["cover"])}" alt="{html.escape(p.get("cover_alt") or "")}" '
                     f'loading="eager" decoding="async">'
                     + (f'<figcaption>{html.escape(p["cover_caption"])}</figcaption>'
                        if p.get("cover_caption") else "")
                     + '</figure>') if p.get("cover") else ""
        subtitle = f'<p class="subtitle">{html.escape(p["subtitle"])}</p>' if p.get("subtitle") else ""
        updated = (f' · Updated {html.escape(str(p["updated"]))}') if p.get("updated") else ""
        draft_banner = ('<p class="draft-banner">SAMPLE DRAFT — local preview only, not published.</p>'
                        if p.get("draft") else "")
        vid = youtube_video_id(p.get("youtube_url") or "")
        graph = [{"@type": "BlogPosting", "headline": p["title"],
            "description": p.get("excerpt",""),
            "author": {"@type": "Person", "name": p["author"],
                       "url": BASE + "/about/",
                       "sameAs": list(SITE["socials"].values())},
            "publisher": {"@type": "Organization", "name": SITE["title"], "url": BASE + "/"},
            "datePublished": str(p.get("date","")),
            "dateModified": str(p.get("updated") or p.get("date","")),
            "url": url, "mainEntityOfPage": url,
            "keywords": ", ".join(p["tags"]),
            "image": BASE + (p.get("cover") or f"/assets/covers/{p['slug']}.svg")},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": cat,
                 "item": BASE + category_url(cat)},
                {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}]
        if vid:
            graph.append({"@type": "VideoObject", "name": p["title"],
                "description": p.get("excerpt",""),
                "thumbnailUrl": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                "uploadDate": str(p.get("date","")),
                "contentUrl": f"https://www.youtube.com/watch?v={vid}",
                "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}"})
        jsonld = json.dumps({"@context": "https://schema.org", "@graph": graph})
        extra = f'<script type="application/ld+json">{jsonld}</script>'
        type_badge = (f' <a class="badge badge-news" href="/tech-news/">'
                      f'{post_type(p).upper()}</a>') if is_news(p) else ""
        main = f'''<div class="{layout_class}">{toc}
<article class="post">
{draft_banner}
<p><a class="badge" href="{category_url(cat)}">{html.escape(cat)}</a>{type_badge}</p>
<h1>{html.escape(p["title"])}</h1>{subtitle}
<p class="byline"><img class="avatar" src="/assets/photo.jpg" alt="">
<a href="/about/">{html.escape(p["author"])}</a><span aria-hidden="true">·</span>
<time datetime="{p.get('date','')}">{fmt_date(p["date_obj"])}</time>{updated}
<span aria-hidden="true">·</span><span>{p["minutes"]} min read</span></p>
{cover_img}{cat_index_mobile}{toc_mobile}
<div class="post-body">{insert_after_intro(body_html, youtube_embed(p))}</div>
<p class="tags">{tag_links}</p>{share}{github_links}
<section class="author-box"><img class="avatar avatar-lg" src="/assets/photo.jpg" alt="">
<div><strong>{html.escape(p["author"])}</strong><p>{html.escape(SITE["author_bio"])}</p>
<p><a href="/about/">About</a> · <a href="{SITE['socials']['youtube']}" target="_blank" rel="noopener noreferrer">YouTube</a></p></div></section>
{prevnext}{comments}
</article>{more}</div>'''
        write(p["url"] + "index.html",
              render(p.get("seo_title") or f"{p['title']} · AVIDFLICK",
                     p.get("seo_description") or p.get("excerpt",""), p["url"], main, extra, "is-post",
                     og_type="article",
                     og_image=p.get("cover") or f"/assets/covers/{p['slug']}.svg"))

    # Search index, RSS, sitemap, robots
    write("/search-index.json", json.dumps(search_index(posts), indent=1))
    items = "".join(f"""<item><title>{xml_escape(p['title'])}</title><link>{BASE}{p['url']}</link>
<guid>{BASE}{p['url']}</guid><pubDate>{p['date_obj'].strftime('%a, %d %b %Y 00:00:00 GMT') if p['date_obj'] else ''}</pubDate>
<description>{xml_escape(p.get('excerpt',''))}</description></item>""" for p in posts)
    rss = (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
           f'<title>AVIDFLICK</title><link>{BASE}/</link>'
           f'<description>{xml_escape(SITE["description"])}</description>{items}</channel></rss>')
    write("/feed.xml", rss); write("/rss.xml", rss)
    urls = ["/", "/blog/", "/roadmap/", "/categories/", "/topics/", "/tags/", "/projects/",
            "/about/", "/contact/", "/privacy/"]
    if news_posts:
        urls.insert(2, "/tech-news/")
    urls += [f"/categories/{slugify(c)}/" for c in all_cats]
    urls += [f"/tags/{slugify(t)}/" for t in tags]
    urls += [p["url"] for p in posts]
    write("/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{BASE}{u}</loc></url>" for u in urls) + "</urlset>")
    write("/llms.txt", llms_txt(posts))
    write("/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    print(f"Built {len(posts)} post(s) ({'with drafts' if include_drafts else 'production'}) -> {PUBLIC}")
    return posts

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafts", action="store_true", help="include draft/future posts (local preview)")
    build(ap.parse_args().drafts)
