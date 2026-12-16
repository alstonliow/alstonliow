#!/usr/bin/env python3
"""Rewrite the block between the RECENT-NOTES markers in README with the
most recently added public notes of study-repo.

usage: recent_notes.py STUDY_REPO_DIR README
"""
import re, subprocess, sys, pathlib

SITE = "https://alstonliow.github.io/study-repo/notes/"
COUNT, PER_COMMIT = 5, 2
START, END = "<!-- RECENT-NOTES:START -->", "<!-- RECENT-NOTES:END -->"

def added_notes(repo):
    out = subprocess.run(
        ["git", "-C", repo, "log", "--diff-filter=A", "--name-only",
         "--format=@%cs", "-n", "300", "--", "notes/*/note.md"],
        capture_output=True, text=True, check=True).stdout
    commits, cur = [], None
    for line in out.splitlines():
        if line.startswith("@"):
            cur = []; commits.append((line[1:], cur))
        elif line.strip() and cur is not None:
            cur.append(line.strip())
    return commits

def title_of(path):
    m = re.search(r'^title:\s*(.+)$', path.read_text(encoding="utf-8"), re.M)
    if not m:
        return None
    return m.group(1).strip().strip('"').strip("'")

AREAS = {"cs": "CS", "math": "Math", "ai": "AI"}

def area_of(note_id):
    parts = note_id.split("/")
    top = AREAS.get(parts[0], parts[0].title())
    sub = parts[-2].replace("-", " ").capitalize() if len(parts) > 2 else ""
    return f"{top} · {sub}" if sub else top

def short_date(day):
    y, m, d = map(int, day.split("-"))
    return f"{MONTHS[m-1]} {d}"

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

def pick(repo):
    seen, picked = set(), []
    for day, files in added_notes(repo):
        n = 0
        for f in files:
            p = pathlib.Path(repo) / f
            if f in seen or not p.exists():
                continue
            t = title_of(p)
            if not t:
                continue
            seen.add(f)
            note_id = f[len("notes/"):-len("/note.md")]
            picked.append((t, SITE + note_id + ".html", area_of(note_id), day))
            n += 1
            if n == PER_COMMIT or len(picked) == COUNT:
                break
        if len(picked) == COUNT:
            break
    return picked

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def main():
    repo, readme = sys.argv[1], pathlib.Path(sys.argv[2])
    items = pick(repo)
    rows = "\n".join(
        f"| [{t.replace('|', '&#124;')}]({u}) | {a} | {short_date(d)} |"
        for t, u, a, d in items)
    block = (START + "\n| Note | Topic | Added |\n| :-- | :-- | --: |\n" + rows
             + "\n\n[Browse all notes →](https://alstonliow.github.io/study-repo/)\n" + END)
    s = readme.read_text(encoding="utf-8")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: block, s, flags=re.S)
    if new == s and START not in s:
        sys.exit("markers not found")
    readme.write_text(new, encoding="utf-8")
    print("\n".join(f"{t} | {a} | {d}" for t, u, a, d in items))

main()
