# AVIDFLICK Runbook — operate without AI

Goal: Jagan can build, publish, deploy, roll back and move this site using
only Git, Python 3 and a browser. No AI tool, no Muse, and no paid service
is required for the core website.

## Ownership (keep under your control)

- Domain: `avidflick.com` — registrar account in your name, auto-renew ON,
  2FA ON. Record the registrar and renewal date in your password manager.
- GitHub: `Jagan-chennu/avidflick` (public) — your account, 2FA ON.
- Email/social: `avidflick@gmail.com`, `@avidflick_tech` accounts.
- Never store passwords/tokens in this repo. Secrets live in GitHub Secrets
  or your password manager only.

## Technology contract (why this is future-proof)

- Posts are plain **Markdown** files in `posts/` — readable forever, movable
  to any static-site generator (Hugo, Jekyll, Astro) if ever needed.
- Build is **Python 3 standard library only** (`build.py`). No pip installs,
  no npm, no node_modules, nothing that can rot or be abandoned upstream.
- Output is plain **HTML/CSS/JS** in `public/` — hostable anywhere static:
  GitHub Pages (current), Cloudflare Pages, Netlify, S3+CloudFront, any VPS.
- Config is one readable file: `site.json`.
- Drafts live in gitignored `drafts/` (local/private only). Only
  publish-ready posts enter the public repo.

## Day-to-day: publish a post (no AI needed)

1. Write `drafts/my-post.md` (copy frontmatter from README). Preview:
   `python3 dev.py` → http://localhost:8000 (drafts visible locally).
2. When ready: move file to `posts/`, set `draft: false`, correct date.
3. `git checkout -b post/my-post && git add posts/my-post.md && git commit`
4. Push, open a Pull Request. PR checks run automatically (build, tests,
   draft guardrail, content checks, security scans).
5. Review the checks, merge to `main`. Deployment to GitHub Pages and
   release tagging happen automatically.
6. Verify https://avidflick.com and the new post URL.

## Local commands cheat sheet

```bash
python3 dev.py                              # local preview + auto-rebuild
python3 build.py                            # production build -> public/
python3 build.py --drafts                   # build including drafts
python3 -m unittest discover -s tests -v    # tests
python3 check_public_posts.py               # no drafts/future posts in posts/
python3 check_content.py                    # content quality checks
```

Requirements: Python 3.10+ and Git. Nothing else to install.

## Rollback

- Every merge to `main` is tagged. To roll back production: revert the bad
  commit on `main` (`git revert <sha>` via PR) — redeploy is automatic.
- Or check out a previous tag locally, build, and compare.

## If GitHub Pages disappears (hosting exit plan)

1. `python3 build.py` → upload `public/` to any static host.
2. Point `avidflick.com` DNS at the new host (keep a screenshot/export of
   current DNS records in your password manager).
3. Content, URLs and SEO are unchanged because output is plain files.

## Backups

- The Git repo itself is the backup of code + published content; clone it
  on your laptop and keep one offline copy (external drive) updated monthly.
- `drafts/` is NOT in Git — back it up separately (private drive/cloud).
- Export DNS records and registrar/GitHub recovery codes to your password
  manager. Test once a year: clone repo on a clean machine, run
  `python3 dev.py`, confirm the site builds with zero installs.

## Maintenance rhythm

- Monthly: check GitHub Actions are green, Dependabot alerts, domain expiry.
- Yearly: clean-machine restore test (above), review accounts/2FA,
  update this runbook with anything that changed.
- Optional services (Giscus comments, Cloudflare Analytics, later AdSense /
  AWS newsletter / paywall) are add-ons: the site must keep working if any
  of them is removed. Never let core publishing depend on them.

## Troubleshooting

- Build fails locally → read the error; run tests + both check scripts.
- PR check fails → open the failed check log; fix the Markdown, push again.
- Site not updating → GitHub repo → Actions tab → latest deploy run;
  hard-refresh the browser (Ctrl/Cmd+Shift+R).
- Wrong post live → revert commit via PR (see Rollback).
