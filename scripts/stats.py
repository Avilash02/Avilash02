"""Draws the stats card for the profile README from live GitHub numbers. Runs daily in GitHub Actions, needs no packages."""
import json
import os
import sys
import urllib.request
from datetime import date
from html import escape

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Avilash02")
QUERY = """query($u:String!){user(login:$u){
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{
    languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"u": USER}}).encode()
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER}
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/graphql", body, headers), timeout=30) as reply:
        data = json.load(reply)
    if data.get("errors"):
        sys.exit(f"GitHub said: {data['errors']}")
    return data["data"]["user"]


def streaks(days):
    """Longest run of active days, and the run still going. A quiet today does not end it."""
    longest = run = 0
    for n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    if days and not days[-1]:
        run = 0
        for n in reversed(days[:-1]):
            if not n:
                break
            run += 1
    return run, longest


def draw(user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in calendar["weeks"]]
    now, best = streaks([n for w in weeks for n in w])
    numbers = [(calendar["totalContributions"], "contributions this year"), (now, "day streak now"),
               (best, "longest streak"), (user["repositories"]["totalCount"], "public projects")]
    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = (sizes.get(name, (0,))[0] + edge["size"], edge["node"]["color"] or "#8b9791")
    top = sorted(sizes.items(), key=lambda i: -i[1][0])[:6]
    total = sum(v[0] for _, v in top) or 1

    out = []
    for i, (n, label) in enumerate(numbers):
        x = 44 + i * 285
        out.append(f'<g class="in" style="animation-delay:{i * .15:.2f}s"><text x="{x}" y="84" class="n">{n:,}</text>'
                   f'<text x="{x}" y="116" class="l">{label}</text></g>')
    peak = max((sum(w) for w in weeks), default=0) or 1
    step = 1112 / max(len(weeks), 1)
    for i, week in enumerate(weeks):  # one bar for each week of the year
        h = 5 + 125 * (sum(week) / peak) ** 0.6
        out.append(f'<rect class="b" style="animation-delay:{.3 + i * .025:.2f}s" x="{44 + i * step:.1f}" y="{290 - h:.1f}" '
                   f'width="{step - 5:.1f}" height="{h:.1f}" rx="4" fill="url(#g)" opacity="{1 if sum(week) else .25}"/>')
    x, lx = 44.0, 44.0
    for name, (size, color) in top:
        w = 1112 * size / total
        out.append(f'<rect x="{x:.1f}" y="330" width="{w:.1f}" height="14" fill="{escape(color)}"/>')
        text = f"{name} {100 * size / total:.0f}%"
        out.append(f'<circle cx="{lx + 7:.0f}" cy="374" r="7" fill="{escape(color)}"/><text x="{lx + 22:.0f}" y="381" class="s">{escape(text)}</text>')
        x, lx = x + w, lx + 52 + sum(13.5 if c.isupper() or c in '%mw' else 5.5 if c in ' ijltfr' else 10.6 for c in text)
    label = ", ".join(f"{n} {t}" for n, t in numbers)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="410" viewBox="0 0 1200 410" role="img" aria-label="{label}">
<title>{label}</title><style>text{{font-family:'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif}}.n{{font-size:56px;font-weight:800;fill:#fff}}.l{{font-size:21px;fill:#b9c4bf}}.s{{font-size:19px;fill:#e6ebe8}}
.in{{animation:in .7s ease-out both}}@keyframes in{{from{{opacity:0;transform:translateY(12px)}}}}
.b{{transform-box:fill-box;transform-origin:50% 100%;animation:b 1s cubic-bezier(.2,.8,.2,1) both,w 5s ease-in-out 3s infinite}}@keyframes b{{from{{transform:scaleY(0)}}}}@keyframes w{{50%{{transform:scaleY(.9)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><linearGradient id="g" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#1ed760"/><stop offset="1" stop-color="#12867a"/></linearGradient></defs>
<rect width="1200" height="410" rx="22" fill="#111413"/>{''.join(out)}</svg>"""


if __name__ == "__main__":
    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w", encoding="utf-8") as f:
        f.write(draw(fetch()))
    print("stats.svg updated", date.today())
