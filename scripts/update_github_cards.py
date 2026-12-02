"""Build profile SVGs from public GitHub data using only the standard library."""
import json
import os
from collections import Counter
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

OWNER = "avish006"
OUT = Path(__file__).resolve().parents[1] / "assets" / "profile"
COLORS = {"Python": "#76c8ee", "Jupyter Notebook": "#ffb77a",
          "JavaScript": "#f0db77", "PowerShell": "#9baceb", "Other": "#93aba8"}


def api(path):
    req = Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "User-Agent": OWNER + "-profile",
    })
    with urlopen(req, timeout=25) as response:
        return json.load(response)


def label(x, y, value, size, color="#e9f5f1", bold=False):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{700 if bold else 400}">{escape(str(value))}</text>')


def card(title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="500" height="166" '
            f'viewBox="0 0 500 166" font-family="Arial,Helvetica,sans-serif">'
            f'<title>{escape(title)}</title><rect x="1" y="1" width="498" height="164" '
            f'rx="14" fill="#132329" stroke="#304449"/>{body}</svg>\n')


def render(repos, merged):
    owned = [r for r in repos if not r["private"] and not r["fork"]]
    stats = [(len(owned), "Original repos"), (sum(r["stargazers_count"] for r in owned), "Stars earned"),
             (merged, "Merged PRs")]
    overview = label(22, 34, "GitHub overview", 23, bold=True)
    for i, (value, name) in enumerate(stats):
        x = 22 + i * 161
        overview += label(x, 95, value, 39, "#8ce4c6", True) + label(x, 122, name, 16)
    overview += label(22, 148, "Public activity · @" + OWNER, 13, "#abc0c1")

    counts = Counter(r["language"] for r in owned if r["language"])
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    if len(ranked) > 4:
        ranked = ranked[:3] + [("Other", sum(n for _, n in ranked[3:]))]
    languages = label(22, 34, "Primary languages", 23, bold=True)
    total = sum(counts.values())
    start = 22
    for i, (name, n) in enumerate(ranked):
        color = COLORS.get(name, ["#76c8ee", "#ffb77a", "#f0db77", "#9baceb"][i])
        width = 456 * n / total
        languages += f'<rect x="{start:.2f}" y="54" width="{width:.2f}" height="11" fill="{color}"/>'
        start += width
        x, y = 22 + 231 * (i % 2), 94 + 25 * (i // 2)
        languages += f'<circle cx="{x+4}" cy="{y-5}" r="4" fill="{color}"/>'
        languages += label(x+15, y, f"{name} · {n/total:.0%}", 16)
    languages += label(22, 148, f"By repository · {total} public originals with a detected language", 13, "#abc0c1")
    return {"github-overview.svg": card("GitHub overview", overview),
            "github-languages.svg": card("Primary languages by repository", languages)}


def main():
    repos, page = [], 1
    while True:
        batch = api(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    prs = api(f"/search/issues?q=is:pr+is:merged+is:public+author:{OWNER}&per_page=1")
    if prs["incomplete_results"]:
        raise RuntimeError("GitHub returned incomplete pull request totals")
    for name, content in render(repos, prs["total_count"]).items():
        (OUT / name).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
