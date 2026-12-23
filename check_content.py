#!/usr/bin/env python3
"""Content quality checks for publish-ready posts in posts/ (public repo)."""
import sys
import build

problems = build.content_problems(build.load_posts(include_drafts=False))
for problem in problems:
    print("ERROR:", problem)
if problems:
    sys.exit(1)
print("OK: content checks passed.")
