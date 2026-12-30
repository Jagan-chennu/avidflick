#!/usr/bin/env python3
"""Fail a PR that does not update CHANGELOG.md.

Used by .github/workflows/pr-checks.yml. Compares the PR base and head
commits (passed as arguments, or BASE_SHA / HEAD_SHA env vars) and
requires CHANGELOG.md to be among the changed files. A PR that only
touches CHANGELOG.md passes. Outside a PR (no SHAs), it is a no-op so
local runs never block.

Usage: python3 check_changelog.py [base_sha head_sha]
"""
import os
import subprocess
import sys


def changed_files(base, head):
    out = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        capture_output=True, text=True, check=True,
    )
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


def changelog_updated(files):
    return "CHANGELOG.md" in files


def main(argv):
    base = argv[1] if len(argv) > 2 else os.environ.get("BASE_SHA", "")
    head = argv[2] if len(argv) > 2 else os.environ.get("HEAD_SHA", "")
    if not base or not head:
        print("check_changelog: no PR base/head SHAs, skipping.")
        return 0
    files = changed_files(base, head)
    if changelog_updated(files):
        print("check_changelog: CHANGELOG.md updated. OK")
        return 0
    print("check_changelog: FAIL — this PR does not update CHANGELOG.md.")
    print('Add one line under "Unreleased" in CHANGELOG.md describing')
    print("what changed and why, then push again.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
