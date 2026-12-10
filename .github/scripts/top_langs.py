"""Builds a 'Most used languages' SVG card from the GitHub API.

Uses LANGS_TOKEN (a personal token, optional) to include private repos;
falls back to GITHUB_TOKEN, which only sees public repos.
"""
import json, os, sys, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "PirotKiller")
TOKEN = os.environ.get("LANGS_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "top-langs.svg"
TOP = 8
SKIP = {"Jupyter Notebook", "Batchfile", "Shell", "PowerShell", "Makefile", "Dockerfile"}

COLORS = {
    "Java": "#b07219", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572A5",
    "HTML": "#e34c26", "CSS": "#663399", "Kotlin": "#A97BFF", "C#": "#178600", "C++": "#f34b7d",
    "C": "#555555", "Go": "#00ADD8", "Rust": "#dea584", "PHP": "#4F5D95", "Lua": "#000080",
    "GLSL": "#5686a5", "SCSS": "#c6538c", "Vue": "#41b883", "Svelte": "#ff3e00",
    "mcfunction": "#E22837", "Groovy": "#4298b8", "EJS": "#a91e50", "Handlebars": "#f7931e",
}


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "top-langs"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def repos():
    out, page = [], 1
    private = bool(os.environ.get("LANGS_TOKEN"))
    while True:
        url = (f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}" if private
               else f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
        batch = get(url)
        if not batch:
            return out
        out += [r for r in batch if not r.get("fork") and r["owner"]["login"].lower() == USER.lower()]
        page += 1


def totals(repo_list):
    t = {}
    for r in repo_list:
        for lang, n in get(r["languages_url"]).items():
            if lang not in SKIP:
                t[lang] = t.get(lang, 0) + n
    return t


def render(t):
    W, H = 495, 195
    items = sorted(t.items(), key=lambda kv: -kv[1])[:TOP]
    total = sum(v for _, v in items) or 1
    bar, x = [], 25.0
    bw = W - 50
    for lang, n in items:
        w = bw * n / total
        bar.append(f'<rect x="{x:.2f}" y="58" width="{max(w,0):.2f}" height="10" fill="{COLORS.get(lang, "#8b949e")}"/>')
        x += w
    legend = []
    for i, (lang, n) in enumerate(items):
        col, row = i % 2, i // 2
        lx, ly = 25 + col * 230, 98 + row * 24
        legend.append(
            f'<g class="it" style="animation-delay:{0.15 + i*0.08:.2f}s"><circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{COLORS.get(lang, "#8b949e")}"/>'
            f'<text x="{lx+18}" y="{ly}" class="l">{escape(lang)}</text>'
            f'<text x="{lx+200}" y="{ly}" class="p" text-anchor="end">{100*n/total:.1f}%</text></g>')
    if not items:
        legend.append('<text x="25" y="110" class="l">No language data yet</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Most used languages">
<style>
.t{{font:600 18px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#17DD62}}
.l{{font:400 13.5px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#E6EDF3}}
.p{{font:400 13px 'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#9AA7B8}}
.it{{animation:in .5s ease-out both}}
@keyframes in{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
.bar{{animation:grow .9s ease-out both;transform-origin:25px 63px}}
@keyframes grow{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
</style>
<rect width="{W}" height="{H}" rx="4.5" fill="#0D1117"/>
<text x="25" y="38" class="t">Most Used Languages</text>
<clipPath id="c"><rect x="25" y="58" width="{bw}" height="10" rx="5"/></clipPath>
<g clip-path="url(#c)"><g class="bar">{"".join(bar)}</g></g>
{"".join(legend)}
</svg>'''


if __name__ == "__main__":
    if os.environ.get("DEMO"):
        data = json.loads(os.environ["DEMO"])
    else:
        data = totals(repos())
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w").write(render(data))
    print("wrote", OUT, sorted(data.items(), key=lambda kv: -kv[1])[:TOP])
