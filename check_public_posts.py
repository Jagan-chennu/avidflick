#!/usr/bin/env python3
"""Fail if posts/ (public repo) contains a draft or future-dated post.
Drafts belong in drafts/ — local only, gitignored, never pushed."""
import sys
import build

problems = build.public_post_problems(build.load_posts(include_drafts=False))
for problem in problems:
    print("ERROR:", problem)
if problems:
    sys.exit(1)
print("OK: posts/ contains publish-ready posts only.")
