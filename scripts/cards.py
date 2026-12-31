"""Draw the profile README cards (stats + top languages) as SVG files.

Uses STATS_TOKEN when that secret exists, so private repositories are counted.
Only totals and language names are written, never repository names.
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from html import escape

LOGIN = "piyush-mishra-01"
QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount } }
      }
    }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { primaryLanguage { name color } }
    }
  }
}
"""


def fetch(token):
    repos, after = [], None
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": LOGIN, "after": after}})
        request = urllib.request.Request(
            "https://api.github.com/graphql",
            data=body.encode(),
            headers={"Authorization": f"Bearer {token}", "User-Agent": LOGIN},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
        if result.get("errors"):
            sys.exit("GitHub API returned an error: " + result["errors"][0].get("type", "unknown"))
        user = result["data"]["user"]
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return user["contributionsCollection"]["contributionCalendar"], page["totalCount"], repos
        after = page["pageInfo"]["endCursor"]


def card(title, body):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="340" height="200" viewBox="0 0 340 200" '
        f'role="img" aria-label="{escape(title)}" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif">'
        '<rect width="340" height="200" rx="5" fill="#1a1b27"/>'
        f'<text x="24" y="38" font-size="19" font-weight="600" fill="#70a5fd">{escape(title)}</text>'
        f"{body}</svg>\n"
    )


def stats_card(calendar, repo_count):
    days = [d["contributionCount"] for w in calendar["weeks"] for d in w["contributionDays"]]
    rows = [
        ("Contributions (last year)", calendar["totalContributions"]),
        ("Active days", sum(1 for d in days if d)),
        ("Most in one day", max(days, default=0)),
        ("Repositories", repo_count),
    ]
    body = ""
    for i, (label, value) in enumerate(rows):
        y = 76 + i * 32
        body += (
            f'<circle cx="29" cy="{y - 5}" r="4" fill="#bf91f3"/>'
            f'<text x="44" y="{y}" font-size="14" fill="#38bdae">{label}</text>'
            f'<text x="316" y="{y}" font-size="15" font-weight="700" fill="#70a5fd" text-anchor="end">{value:,}</text>'
        )
    return card("GitHub Stats", body)


def languages_card(repos):
    langs = [r["primaryLanguage"] for r in repos if r["primaryLanguage"]]
    colors = {l["name"]: l["color"] or "#8b949e" for l in langs}
    top = Counter(l["name"] for l in langs).most_common(6)
    total = sum(n for _, n in top) or 1
    body = '<clipPath id="bar"><rect x="24" y="58" width="292" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">'
    x = 24.0
    for name, count in top:
        width = 292 * count / total
        body += f'<rect x="{x:.2f}" y="58" width="{width:.2f}" height="10" fill="{escape(colors[name])}"/>'
        x += width
    body += "</g>"
    for i, (name, count) in enumerate(top):
        cx, y = 30 + (i % 2) * 150, 102 + (i // 2) * 32
        body += (
            f'<circle cx="{cx}" cy="{y - 5}" r="5" fill="{escape(colors[name])}"/>'
            f'<text x="{cx + 12}" y="{y}" font-size="13" fill="#38bdae">{escape(name)} {100 * count / total:.0f}%</text>'
        )
    return card("Top Languages by Repo", body)


def main():
    calendar, repo_count, repos = fetch(os.environ.get("STATS_TOKEN") or os.environ["GITHUB_TOKEN"])
    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w", encoding="utf-8") as f:
        f.write(stats_card(calendar, repo_count))
    with open("dist/languages.svg", "w", encoding="utf-8") as f:
        f.write(languages_card(repos))


if __name__ == "__main__":
    main()
