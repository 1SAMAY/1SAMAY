#!/usr/bin/env python3
"""Builds the live parts of the profile README from your REAL GitHub data.

Generates:
  assets/projects/card-N.svg   one animated card per real repo
  assets/terminal.svg          typing terminal with live numbers + repo names
  assets/stack-marquee.svg     scrolling strip of languages/topics you really use
and rewrites the block between <!--PROJECTS:START--> and <!--PROJECTS:END--> in README.md.
Standard library only.
"""
import os, re, json, glob, html, datetime, urllib.request, urllib.error

USER = os.environ.get("GH_USER", "1SAMAY")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
MAX_CARDS = int(os.environ.get("MAX_CARDS", "8"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
MONO = "ui-monospace,SFMono-Regular,Consolas,'Courier New',monospace"
SANS = "'Segoe UI',system-ui,-apple-system,Arial,sans-serif"
PALETTE = ["#22d3ee", "#a78bfa", "#34d399", "#fbbf24", "#f472b6", "#38bdf8", "#fb923c", "#a3e635"]
LANG = {"Python": "#4b8bbe", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26",
        "CSS": "#8b5cf6", "PHP": "#8892bf", "Java": "#b07219", "C": "#94a3b8", "C++": "#f34b7d",
        "C#": "#178600", "Go": "#00ADD8", "Rust": "#dea584", "Shell": "#89e051", "Kotlin": "#A97BFF",
        "Dart": "#00B4AB", "Jupyter Notebook": "#DA5B0B", "PowerShell": "#5391fe", "Vue": "#41b883",
        "SCSS": "#c6538c", "Batchfile": "#C1F12E", "Lua": "#6c7bff"}

def call(url, data=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-bot"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 403:
            print("GitHub API 403: rate limit hit. In Actions GITHUB_TOKEN is set automatically; locally export GITHUB_TOKEN first.")
        raise

def get_data():
    user = call(f"https://api.github.com/users/{USER}")
    repos = call(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed&type=owner")
    pinned = []
    if TOKEN:
        try:
            q = {"query": 'query($l:String!){user(login:$l){pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name}}}}}',
                 "variables": {"l": USER}}
            res = call("https://api.github.com/graphql", json.dumps(q).encode())
            pinned = [n["name"] for n in res["data"]["user"]["pinnedItems"]["nodes"] if n]
        except Exception as e:
            print("pinned lookup skipped:", e)
    return user, repos, pinned

def pick(repos, pinned):
    by = {r["name"]: r for r in repos}
    chosen = [by[n] for n in pinned if n in by]
    for r in repos:  # already sorted by last push
        if len(chosen) >= MAX_CARDS: break
        if r["fork"] or r["archived"] or r["name"].lower() == USER.lower() or r in chosen: continue
        chosen.append(r)
    return chosen[:MAX_CARDS]

def ago(iso):
    d = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = int(d.total_seconds())
    for n, u in ((31536000, "y"), (2592000, "mo"), (86400, "d"), (3600, "h"), (60, "m")):
        if s >= n: return f"{s // n}{u} ago"
    return "just now"

def wrap(text, width=50, lines=2):
    words, out, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= width: cur = (cur + " " + w).strip()
        else:
            out.append(cur); cur = w
        if len(out) == lines: break
    if len(out) < lines and cur: out.append(cur)
    out = out[:lines]
    if len(" ".join(words)) > len(" ".join(out)):
        out[-1] = out[-1][:width - 1].rstrip(" .,;") + "…"
    return out

def card(r, i):
    col = LANG.get(r.get("language") or "", PALETTE[i % len(PALETTE)])
    name = r["name"]
    parts = [p for p in re.split(r"[-_. ]+", name) if p]
    code = (parts[0][0] + (parts[1][0] if len(parts) > 1 else (parts[0][1] if len(parts[0]) > 1 else ""))).upper()
    desc = wrap(r.get("description") or "No description added yet.")
    tags = [t[:14] for t in (r.get("topics") or [])[:3]] or ([r["language"]] if r.get("language") else [])
    stars = r["stargazers_count"]; forks = r["forks_count"]
    badge = f"★ {stars}" + (f"  ·  {forks} forks" if forks else "")
    bw = len(badge) * 7.2 + 20
    chips, x = "", 28
    for t in tags:
        wd = len(t) * 7.4 + 18
        chips += (f'<rect x="{x:.0f}" y="138" width="{wd:.0f}" height="24" rx="12" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".5"/>'
                  f'<text x="{x + wd / 2:.0f}" y="154" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{col}">{html.escape(t)}</text>')
        x += wd + 8
    d2 = f'<text x="28" y="118" font-family="{SANS}" font-size="14.5" fill="#cbd5e1">{html.escape(desc[1])}</text>' if len(desc) > 1 else ""
    title = name if len(name) <= 24 else name[:23] + "…"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="180" viewBox="0 0 480 180" role="img" aria-label="{html.escape(name)}">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{col}"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>
<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f1630"/><stop offset="1" stop-color="#0a1020"/></linearGradient>
<radialGradient id="r"><stop offset="0" stop-color="{col}" stop-opacity=".25"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>
</defs>
<rect x="1.5" y="1.5" width="477" height="177" rx="18" fill="url(#f)" stroke="#1e293b" stroke-width="1.5"/>
<circle cx="440" cy="30" r="110" fill="url(#r)"/>
<rect x="1.5" y="1.5" width="477" height="177" rx="18" fill="none" stroke="url(#g)" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="140 1000" pathLength="1000"><animate attributeName="stroke-dashoffset" from="0" to="-1140" dur="7s" repeatCount="indefinite"/></rect>
<rect x="28" y="24" width="44" height="44" rx="12" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".6"/>
<text x="50" y="52" text-anchor="middle" font-family="{MONO}" font-size="17" font-weight="800" fill="{col}">{html.escape(code)}</text>
<text x="86" y="44" font-family="{SANS}" font-size="21" font-weight="700" fill="#f1f5f9">{html.escape(title)}</text>
<text x="86" y="64" font-family="{MONO}" font-size="12.5" fill="{col}">{html.escape(r.get("language") or "Repository")}</text>
<rect x="{452 - bw:.0f}" y="20" width="{bw:.0f}" height="22" rx="11" fill="#0b1020" stroke="{col}" stroke-opacity=".5"/>
<text x="{452 - bw / 2:.0f}" y="35" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{col}">{html.escape(badge)}</text>
<text x="28" y="98" font-family="{SANS}" font-size="14.5" fill="#cbd5e1">{html.escape(desc[0])}</text>
{d2}
{chips}
<text x="452" y="154" text-anchor="end" font-family="{MONO}" font-size="11.5" fill="#64748b">updated {ago(r["pushed_at"])}</text>
</svg>'''

def terminal(user, repos, chosen):
    own = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in own)
    langs = {}
    for r in own:
        if r.get("language"): langs[r["language"]] = langs.get(r["language"], 0) + 1
    top = [l for l, _ in sorted(langs.items(), key=lambda x: -x[1])[:3]]
    names = "  ".join(r["name"].lower() + "/" for r in chosen)
    names = names if len(names) <= 92 else names[:91].rsplit("  ", 1)[0] + "  …"
    stat = json.dumps({"repos": len(own), "stars": stars, "followers": user["followers"], "top_langs": top})
    lines = [("p", "samay@dev:~$ whoami"), ("o", f'{user.get("name") or USER}  //  @{USER}'),
             ("p", "samay@dev:~$ cat stats.json"), ("o", stat),
             ("p", "samay@dev:~$ ls ~/projects"), ("o", names or "(no public repos yet)"),
             ("p", "samay@dev:~$ echo $MISSION"), ("o", "Build useful things beautifully.")]
    CW, y0, lh, t = 9.0, 96, 34, 0.4
    H = y0 + 8 * lh + 10
    clips, body = "", ""
    for i, (k, s) in enumerate(lines):
        y = y0 + i * lh; n = len(s); dur = max(0.5, n * 0.028)
        vals = ";".join(f"{(j + 1) * CW + 4:.1f}" for j in range(n))
        kt = ";".join(f"{j / n:.4f}" for j in range(n))
        clips += (f'<clipPath id="c{i}"><rect x="40" y="{y - 20}" width="0" height="28"><animate attributeName="width" begin="{t:.2f}s" dur="{dur:.2f}s" fill="freeze" calcMode="discrete" keyTimes="{kt}" values="{vals}"/></rect></clipPath>\n')
        col = "#34d399" if k == "p" else ("url(#tg)" if i == 7 else "#e2e8f0")
        body += f'<text x="40" y="{y}" clip-path="url(#c{i})" font-family="{MONO}" font-size="15" font-weight="{"700" if k == "p" else "400"}" fill="{col}" xml:space="preserve">{html.escape(s)}</text>\n'
        t += dur + 0.35
    cx = 40 + len(lines[7][1]) * CW + 6
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{H}" viewBox="0 0 1000 {H}" role="img" aria-label="Terminal intro">
<defs><linearGradient id="tg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>
{clips}</defs>
<rect x="1" y="1" width="998" height="{H - 2}" rx="16" fill="#0a0f1f" stroke="#22d3ee" stroke-opacity=".3"/>
<path d="M1 17a16 16 0 0 1 16-16h966a16 16 0 0 1 16 16v34H1z" fill="#111a33"/>
<circle cx="28" cy="26" r="7" fill="#ff5f57"/><circle cx="52" cy="26" r="7" fill="#febc2e"/><circle cx="76" cy="26" r="7" fill="#28c840"/>
<text x="500" y="31" text-anchor="middle" font-family="{MONO}" font-size="13" fill="#64748b">samay@dev: ~ — live from GitHub</text>
{body}<rect x="{cx:.0f}" y="{y0 + 7 * lh - 16}" width="9" height="19" fill="#22d3ee"><set attributeName="opacity" to="0" begin="0s" end="{t:.2f}s"/><animate attributeName="opacity" values="1;0;1" dur="1s" begin="{t:.2f}s" repeatCount="indefinite"/></rect>
</svg>'''

def marquee(repos):
    cnt = {}
    for r in repos:
        if r["fork"]: continue
        if r.get("language"): cnt[r["language"]] = cnt.get(r["language"], 0) + 3
        for tp in r.get("topics") or []: cnt[tp] = cnt.get(tp, 0) + 1
    items = [k for k, _ in sorted(cnt.items(), key=lambda x: -x[1])][:14]
    if len(items) < 4: return None
    def row():
        s, x = "", 0
        for i, n in enumerate(items):
            c = LANG.get(n, PALETTE[i % len(PALETTE)]); wd = len(n) * 9.2 + 40
            s += (f'<g transform="translate({x:.0f} 0)"><rect width="{wd:.0f}" height="40" rx="20" fill="{c}" fill-opacity=".10" stroke="{c}" stroke-opacity=".55"/>'
                  f'<circle cx="20" cy="20" r="4.5" fill="{c}"/><text x="32" y="25.5" font-family="{MONO}" font-size="15" font-weight="600" fill="#e2e8f0">{html.escape(n)}</text></g>')
            x += wd + 14
        return s, x
    r1, total = row()
    reps = 1 + int(1200 // total) + 1
    strip = "".join(f'<g transform="translate({k * total:.0f} 0)">{r1}</g>' for k in range(reps + 1))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="70" viewBox="0 0 1200 70" role="img" aria-label="Languages and topics from my repositories">
<defs><linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>
<mask id="m"><rect width="1200" height="70" fill="url(#fade)"/></mask></defs>
<g mask="url(#m)"><g transform="translate(0 15)"><g><animateTransform attributeName="transform" type="translate" from="0 0" to="-{total:.0f} 0" dur="{max(20, total / 40):.0f}s" repeatCount="indefinite"/>{strip}</g></g></g>
</svg>'''

def main():
    user, repos, pinned = get_data()
    chosen = pick(repos, pinned)
    pdir = os.path.join(ASSETS, "projects"); os.makedirs(pdir, exist_ok=True)
    for f in glob.glob(os.path.join(pdir, "card-*.svg")): os.remove(f)
    cells = []
    for i, r in enumerate(chosen):
        open(os.path.join(pdir, f"card-{i}.svg"), "w", encoding="utf-8").write(card(r, i))
        cells.append(f'<td><a href="{r["html_url"]}"><img src="assets/projects/card-{i}.svg" width="480" alt="{html.escape(r["name"])}" /></a></td>')
    rows = ["  <tr>\n    " + "\n    ".join(cells[i:i + 2]) + "\n  </tr>" for i in range(0, len(cells), 2)]
    block = "<!--PROJECTS:START-->\n<table align=\"center\">\n" + "\n".join(rows) + "\n</table>\n<!--PROJECTS:END-->"
    open(os.path.join(ASSETS, "terminal.svg"), "w", encoding="utf-8").write(terminal(user, repos, chosen))
    m = marquee(repos)
    if m: open(os.path.join(ASSETS, "stack-marquee.svg"), "w", encoding="utf-8").write(m)
    rd = os.path.join(ROOT, "README.md")
    txt = open(rd, encoding="utf-8").read()
    new = re.sub(r"<!--PROJECTS:START-->.*?<!--PROJECTS:END-->", lambda _: block, txt, flags=re.S)
    open(rd, "w", encoding="utf-8").write(new)
    print(f"{len(chosen)} cards:", [r["name"] for r in chosen])

if __name__ == "__main__":
    main()
