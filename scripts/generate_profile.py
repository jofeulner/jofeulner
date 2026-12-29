#!/usr/bin/env python3
"""Generates the profile images in assets/, each in a dark and a light version.

    python3 scripts/generate_profile.py

Edit PROFILE below to change the content. Repo count, contributions and the
language shares come from GitHub on every run. If GitHub cannot be reached the script
stops before writing, so the last good images stay in place.
Standard library only, Python 3.8+. GITHUB_TOKEN is optional (rate limits).
"""

import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

# ── Edit me ──────────────────────────────────────────────────────────────────
PROFILE = {
    "username": "jofeulner",
    "name": "Johannes Feulner",
    "role": "Embedded software engineer & AI tinkerer",
    "place": "Regensburg, Germany",
    "question": "What do you work on?",
    "answer": ["Embedded development by day, AI workflows by night.",
               "I like making hardware and tools talk to each other."],
    "languages": ["C, C++, Python, Swift, TypeScript, SQL, Bash, MATLAB"],
    "tools": ["Linux, macOS, Windows, Docker, Node.js, GitHub, GitLab",
              "Claude Code, Codex, Gemini, Antigravity, Cursor, n8n",
              "VS Code, Visual Studio, Xcode, Simulink, Notion, Obsidian"],
    "prompt": "What are your repos written in?",
}
# ─────────────────────────────────────────────────────────────────────────────

ASSETS = Path(__file__).resolve().parent.parent / "assets"
W = 760
# Languages without a colour in "langs" are counted as "Other". The colours are checked
# for colour-blind safety in this order, so re-check them when you change one.
THEMES = {
    "dark": dict(bg="#1f1e1d", text="#f0eee6", muted="#a19d93", line="#45423d",
                 accent="#d97757", ok="#7fb77e", band="#2d2b29",
                 langs={"C": "#d97757", "Swift": "#4a8fe0", "C++": "#b8901f", "Python": "#a56bd0"}),
    "light": dict(bg="#faf9f5", text="#1f1e1d", muted="#68645b", line="#d5d1c5",
                  accent="#b5502d", ok="#3f7d46", band="#efede4",
                  langs={"C": "#c25a35", "Swift": "#2f6fc4", "C++": "#a87f12", "Python": "#8a4fb8"}),
}

# "#" body, "o" face (background colour), "|" pins. An IC with a >_ prompt on it.
CHIP = [
    "...|.|.|.|...",
    "..#########..",
    ".|#########|.",
    "..##o######..",
    ".|###o#####|.",
    "..####o####..",
    ".|###o#####|.",
    "..##o##ooo#..",
    ".|#########|.",
    "..#########..",
    "...|.|.|.|...",
]


def fetch(url, accept="application/vnd.github+json"):
    headers = {"Accept": accept, "User-Agent": "profile-readme-generator"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return r.read().decode("utf-8")


def get_stats(user):
    u = json.loads(fetch(f"https://api.github.com/users/{user}"))
    page = fetch(f"https://github.com/users/{user}/contributions", accept="text/html")
    m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
    lines = [f"{u['public_repos']} public repositories, on GitHub since {u['created_at'][:4]}"]
    if m:
        lines.insert(0, f"{m.group(1)} contributions in the last year")
    else:
        print("warning: contribution count not found")
    return lines


def get_language_shares(user):
    """Whole percentages (sum 100) over the user's own repos, largest first, "Other" last."""
    sizes, page = {}, 1
    while True:
        repos = json.loads(fetch(f"https://api.github.com/users/{user}/repos?per_page=100&page={page}"))
        for r in repos:
            if r["fork"] or r["name"].lower() == user.lower():
                continue
            for lang, n in json.loads(fetch(r["languages_url"])).items():
                key = lang if lang in THEMES["dark"]["langs"] else "Other"
                sizes[key] = sizes.get(key, 0) + n
        if len(repos) < 100:
            break
        page += 1
    total = sum(sizes.values())
    if not total:
        raise SystemExit("no language data found")
    exact = {k: 100 * n / total for k, n in sizes.items()}
    shares = {k: int(v) for k, v in exact.items()}
    # Hand the squares lost by rounding down to the largest remainders.
    for k in sorted(exact, key=lambda k: shares[k] - exact[k])[:100 - sum(shares.values())]:
        shares[k] += 1
    return sorted(((k, v) for k, v in shares.items() if v), key=lambda kv: (kv[0] == "Other", -kv[1]))


def svg(t, h, label, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{escape(label, {'"': '&quot;'})}">
<style>
text {{ font: 15px ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace; fill: {t['text']}; }}
.name {{ font-size: 28px; font-weight: 700; }}
.b {{ font-weight: 700; }}
.muted {{ fill: {t['muted']}; }}
.accent {{ fill: {t['accent']}; }}
.ok {{ fill: {t['ok']}; }}
.step {{ animation: show .01s linear backwards; }}
.cursor {{ animation: blink 1.1s steps(1) infinite; }}
@keyframes show {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .step, .cursor {{ animation: none; }} }}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="10" fill="{t['bg']}" stroke="{t['line']}"/>
{body}
</svg>
"""


def text(x, y, s, cls="", anchor=""):
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x}" y="{y}" class="{cls}"{a}>{escape(s)}</text>'


def chip(t, x, y, px):
    colors = {"#": t["accent"], "o": t["bg"], "|": t["muted"]}
    return '<g shape-rendering="crispEdges">' + "".join(
        f'<rect x="{x + c * px}" y="{y + r * px}" width="{px}" height="{px}" fill="{colors[k]}"/>'
        for r, row in enumerate(CHIP) for c, k in enumerate(row) if k in colors) + "</g>"


def build_session(p, stats, t):
    out = [
        f'<rect x="24" y="28" width="{W - 48}" height="146" rx="8" fill="none" stroke="{t["accent"]}"/>',
        f'<rect x="44" y="18" width="{len(p["username"]) * 9.4 + 16:.0f}" height="20" fill="{t["bg"]}"/>',
        text(52, 33, p["username"], "accent"),
        chip(t, 50, 57, 8),
        text(184, 91, p["name"], "name"),
        text(184, 119, p["role"]),
        text(184, 143, p["place"], "muted"),
    ]
    y, delay = 200, 0.4

    def step(parts, pause):
        nonlocal delay
        out.append(f'<g class="step" style="animation-delay:{delay:.2f}s">{"".join(parts)}</g>')
        delay += pause

    step([f'<rect x="24" y="{y}" width="{W - 48}" height="32" rx="4" fill="{t["band"]}"/>',
          text(36, y + 21, ">", "muted"), text(58, y + 21, p["question"])], 0.5)
    y += 62
    step([f'<circle cx="41" cy="{y - 5}" r="4.5" fill="{t["text"]}"/>']
         + [text(58, y + i * 23, s) for i, s in enumerate(p["answer"])], 0.4)
    y += len(p["answer"]) * 23 + 14

    for name, arg, lines in (("Read", "languages", p["languages"]), ("Read", "tools", p["tools"]),
                             ("Fetch", f"github.com/{p['username']}", stats)):
        call = (f'<text x="58" y="{y}"><tspan class="b">{name}</tspan>'
                f'<tspan class="muted">({escape(arg)})</tspan></text>')
        elbow = f'<path d="M62 {y + 10}v9h10" fill="none" stroke="{t["muted"]}" stroke-width="1.5"/>'
        step([f'<circle cx="41" cy="{y - 5}" r="4.5" fill="{t["ok"]}"/>', call, elbow]
             + [text(84, y + 24 + i * 23, s) for i, s in enumerate(lines)], 0.4)
        y += len(lines) * 23 + 38

    out.append(f'<path d="M24 {y - 8}H{W - 24}M24 {y + 36}H{W - 24}" stroke="{t["line"]}"/>')
    # The cursor is a tspan so it follows the text whatever monospace font is used.
    out.append(text(36, y + 19, ">", "accent"))
    out.append(f'<text x="58" y="{y + 19}">{escape(p["prompt"])}<tspan class="cursor accent">█</tspan></text>')
    label = f"{p['name']}, {p['role']}, {p['place']}"
    return svg(t, y + 58, label, "\n".join(out))


def build_languages(shares, t):
    """A 20 x 5 grid, one square per percent, filled column by column."""
    color = lambda lang: t["langs"].get(lang, t["muted"])
    out = [text(24, 38, "Code in my own repositories", "b")]
    squares = [lang for lang, share in shares for _ in range(share)]
    for i, lang in enumerate(squares):
        out.append(f'<rect x="{24 + i // 5 * 23}" y="{62 + i % 5 * 23}" width="19" height="19" rx="3" fill="{color(lang)}"/>')
    for i, (lang, share) in enumerate(shares):
        y = 77 + i * 23
        out += [f'<rect x="524" y="{y - 11}" width="12" height="12" rx="2" fill="{color(lang)}"/>',
                text(548, y, lang), text(W - 24, y, f"{share}%", "", "end")]
    out.append(text(24, 206, "Each square is 1% of the code. Forks are not counted.", "muted"))
    label = "Code in my own repositories: " + ", ".join(f"{k} {v}%" for k, v in shares)
    return svg(t, 230, label, "\n".join(out))


if __name__ == "__main__":
    p = PROFILE
    stats = get_stats(p["username"])
    shares = get_language_shares(p["username"])
    print(stats, shares)
    ASSETS.mkdir(exist_ok=True)
    for mode, t in THEMES.items():
        (ASSETS / f"session-{mode}.svg").write_text(build_session(p, stats, t), encoding="utf-8")
        (ASSETS / f"languages-{mode}.svg").write_text(build_languages(shares, t), encoding="utf-8")
