#!/usr/bin/env python3
"""Local preview: builds WITH drafts, serves http://localhost:8000,
and rebuilds automatically when posts/, templates/ or site.json change.
Usage: python3 dev.py
"""
import http.server, threading, time
from pathlib import Path
import build as builder

ROOT = Path(__file__).resolve().parent
WATCH = [ROOT/"posts", ROOT/"drafts", ROOT/"templates", ROOT/"site.json", ROOT/"assets"]

def snapshot():
    state = {}
    for p in WATCH:
        files = p.rglob("*") if p.is_dir() else [p]
        for f in files:
            if f.is_file():
                state[str(f)] = f.stat().st_mtime
    return state

def watcher():
    last = snapshot()
    while True:
        time.sleep(1)
        now = snapshot()
        if now != last:
            last = now
            print("Change detected — rebuilding…")
            try:
                builder.build(include_drafts=True)
            except Exception as e:  # keep preview alive on a typo
                print("Build error:", e)

if __name__ == "__main__":
    builder.build(include_drafts=True)
    threading.Thread(target=watcher, daemon=True).start()
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(
        *a, directory=str(ROOT/"public"), **k)
    print("Preview (drafts included): http://localhost:8000  — Ctrl+C to stop")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()
