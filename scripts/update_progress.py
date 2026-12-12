#!/usr/bin/env python3
"""Rebuild the README progress section and tick finished tasks in every epic.

Run by .github/workflows/progress.yml on every issue change. Needs GH_TOKEN and GITHUB_REPOSITORY
(set automatically in Actions). Locally: GITHUB_REPOSITORY=owner/name python3 scripts/update_progress.py
"""
import json
import os
import re
import subprocess
from collections import defaultdict
from pathlib import Path

REPO = os.environ["GITHUB_REPOSITORY"]
README = Path(os.environ.get("README_PATH", "README.md"))
START, END = "<!-- PROGRESS:START -->", "<!-- PROGRESS:END -->"
TASKS = re.compile(r"(<!-- TASKS:START -->)(.*?)(<!-- TASKS:END -->)", re.S)
OWNERS = {"sashreek": "Sashreek", "logan": "Logan", "prithwijit": "Prithwijit", "rudra": "Rudra"}


def gh_json(args, body=None):
    out = subprocess.run(["gh", *args], input=json.dumps(body) if body else None,
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out) if out.strip() else None


def bar(done, total, width=20):
    pct = round(100 * done / total) if total else 0
    fill = round(width * done / total) if total else 0
    return pct, "█" * fill + "░" * (width - fill)


def badge(pct):
    color = "red" if pct < 34 else "orange" if pct < 67 else "yellowgreen" if pct < 100 else "brightgreen"
    return f"![progress](https://img.shields.io/badge/progress-{pct}%25-{color})"


def main():
    pages = gh_json(["api", "--paginate", "--slurp", f"repos/{REPO}/issues?state=all&per_page=100"])
    issues = [i for p in pages for i in p if "pull_request" not in i]
    state = {i["number"]: i["state"] for i in issues}
    names = lambda i: {l["name"] for l in i["labels"]}
    tasks = [i for i in issues if "epic" not in names(i)]
    epics = [i for i in issues if "epic" in names(i)]

    # Tick tasks inside each epic
    for e in epics:
        body = e["body"] or ""
        m = TASKS.search(body)
        if not m:
            continue
        block = re.sub(r"- \[[ x]\] #(\d+)",
                       lambda t: f"- [{'x' if state.get(int(t.group(1))) == 'closed' else ' '}] #{t.group(1)}",
                       m.group(2))
        new = body[:m.start(2)] + block + body[m.end(2):]
        if new != body:
            gh_json(["api", "-X", "PATCH", f"repos/{REPO}/issues/{e['number']}", "--input", "-"], {"body": new})

    done = sum(i["state"] == "closed" for i in tasks)
    pct, b = bar(done, len(tasks))
    lines = [f"{badge(pct)}", "", f"**Overall:** `{b}` **{pct}%** — {done} of {len(tasks)} tasks done", ""]

    by_ms = defaultdict(lambda: [0, 0, None])
    for i in tasks:
        ms = i.get("milestone")
        key = ms["title"] if ms else "No milestone"
        by_ms[key][1] += 1
        by_ms[key][0] += i["state"] == "closed"
        if ms:
            by_ms[key][2] = ms["number"]
    lines += ["| Milestone | Progress | Done |", "|---|---|---|"]
    for title in sorted(by_ms):
        d, t, num = by_ms[title]
        p, b = bar(d, t, 12)
        link = f"[{title}](https://github.com/{REPO}/milestone/{num})" if num else title
        lines.append(f"| {link} | `{b}` {p}% | {d}/{t} |")

    lines += ["", "| Owner | Progress | Done | Open tasks |", "|---|---|---|---|"]
    for key, label in OWNERS.items():
        mine = [i for i in tasks if f"owner:{key}" in names(i) or "owner:all" in names(i)]
        d = sum(i["state"] == "closed" for i in mine)
        p, b = bar(d, len(mine), 12)
        url = f"https://github.com/{REPO}/issues?q=is%3Aopen+label%3Aowner%3A{key}"
        lines.append(f"| {label} | `{b}` {p}% | {d}/{len(mine)} | [view]({url}) |")

    lines += ["", "| Epic | Status |", "|---|---|"]
    for e in sorted(epics, key=lambda x: x["number"]):
        m = TASKS.search(e["body"] or "")
        kids = [int(n) for n in re.findall(r"#(\d+)", m.group(2))] if m else []
        d = sum(state.get(n) == "closed" for n in kids)
        tick = "✅" if kids and d == len(kids) else "🔄" if d else "⬜"
        lines.append(f"| {tick} [#{e['number']} {e['title']}]({e['html_url']}) | {d}/{len(kids)} |")

    text = README.read_text()
    section = START + "\n" + "\n".join(lines) + "\n" + END
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: section, text, flags=re.S)
    if new != text:
        README.write_text(new)
        print("README updated")


if __name__ == "__main__":
    main()
