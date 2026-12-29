#!/usr/bin/env python3
"""Rewrite the generated parts of README.md: the study repo numbers and the repo cards.

    python3 -I scripts/update_readme.py

A repository gets a card when it is public, not a fork, not archived and has a description.
Standard library only. Any failed request stops the script before README.md is written.
"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USER = "alstonliow"
STUDY = "study-repo"
MAX_CARDS = 6
README = Path(__file__).resolve().parent.parent / "README.md"
CARD = "https://github-stats-extended.vercel.app/api/pin/"


def get(url: str) -> str:
    headers = {"User-Agent": "profile-readme"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def study_numbers() -> str:
    """Notes (rounded down to a hundred) and courses, from the study repo's own README."""
    text = get(f"https://raw.githubusercontent.com/{USER}/{STUDY}/main/README.md")
    total = re.search(r"^\| \*\*Total\*\* \| \| \*\*\d+\*\* \| \*\*(\d+)\*\*", text, re.M)
    courses = re.search(r"^(\d+) courses are mapped", text, re.M)
    if not total or not courses:
        sys.exit(f"{STUDY}/README.md: totals not found")
    return f"({int(total[1]) // 100 * 100:,}+ notes, {courses[1]} courses)"


def card(name: str) -> str:
    src = f"{CARD}?username={USER}&repo={name}"
    return (f'<a href="https://github.com/{USER}/{name}">\n<picture>\n'
            f'  <source media="(prefers-color-scheme: dark)" '
            f'srcset="{src}&theme=dark&hide_border=true&cache_seconds=14400">\n'
            f'  <img src="{src}&cache_seconds=14400" alt="{name}" />\n</picture></a>')


def repo_cards() -> str:
    repos = json.loads(get(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100"))
    shown = [r for r in repos if r["description"] and r["name"] != USER
             and not (r["fork"] or r["archived"] or r["private"])]
    # The study repo first, then the newest: an order that a push does not change.
    shown.sort(key=lambda r: r["created_at"], reverse=True)
    shown.sort(key=lambda r: r["name"] != STUDY)
    if not shown:
        sys.exit("no repository to show")
    return "\n" + "\n".join(card(r["name"]) for r in shown[:MAX_CARDS]) + "\n"


def replace(text: str, name: str, body: str) -> str:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    new, n = re.subn(re.escape(start) + r".*?" + re.escape(end),
                     lambda _: start + body + end, text, flags=re.S)
    if n != 1:
        sys.exit(f"README.md: expected one {name} block, found {n}")
    return new


def main() -> None:
    old = README.read_text(encoding="utf-8")
    new = replace(old, "study", study_numbers())
    new = replace(new, "repos", repo_cards())
    if new != old:
        README.write_text(new, encoding="utf-8")
    print("README.md: " + ("updated" if new != old else "already up to date"))


main()
