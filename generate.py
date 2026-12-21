"""Builds the animated SVG panels and README.md for the GitHub profile (github.com/tommm1207).

Usage:  python generate.py [--accent cyan|green|amber|violet] [--out DIR] [--data data.json] [--static]

The statistics come from data.json (GitHub GraphQL: contribution calendar, repositories, languages).
Without data.json the script fetches it with the token in GH_TOKEN / GITHUB_TOKEN, or `gh auth token`.
GitHub shows SVG files as images, so everything here is plain SVG with CSS animation: no script, no web font.
"""
import argparse, datetime as dt, html, json, math, os, random, re, subprocess, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
W = 840
FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
ACCENTS = {  # accent, bright, dim
    "green": ("#3fb950", "#7ee787", "#1f6f33"),
    "cyan": ("#22d3ee", "#a5f3fc", "#0e7490"),
    "amber": ("#f59e0b", "#fcd34d", "#92400e"),
    "violet": ("#a78bfa", "#ddd6fe", "#5b21b6"),
}
BG, BORDER, FG, MUTED = "#0a0d12", "#1c2430", "#e6edf3", "#8b949e"

NAME = "KHOI NGUYEN"
ROLES = ["IC DESIGN", "FULL-STACK"]  # the LED line shows NAME, then a role, then NAME again, in a loop
TAGLINE = ["Semiconductor IC Design undergraduate", "Full-stack and AI automation developer"]
LOCATION = "Ho Chi Minh City, Vietnam"
LINKEDIN = "https://www.linkedin.com/in/khoinguyennguyen85/"
LOGIN = "tommm1207"

LOG = [  # date, type, message
    ("2026-11", "wip", "Tomi, an AI desk device: ESP32-S3 board designed in KiCad"),
    ("2026-09", "lead", "IT lead of a three-developer team"),
    ("2026-07", "test", "BPSK transceiver on FPGA: testbenches and BER simulations"),
    ("2026-04", "feat", "recruiting portal for a German recruitment company"),
    ("2026-01", "feat", "CDX, a warehouse and HR platform for a construction company"),
    ("2024-08", "init", "Semiconductor IC Design at FPT University"),
]
STACK = ["TYPESCRIPT", "JAVASCRIPT", "PYTHON", "C / C++", "VERILOG", "SQL",
         "NODE.JS", "REACT", "NEXT.JS", "FASTAPI", "POSTGRESQL", "SUPABASE",
         "VIRTUOSO", "QUARTUS", "MODELSIM", "KICAD", "SOLIDWORKS", "ESP32",
         "LINUX", "CLAUDE CODE", "CODEX", "GEMINI CLI", "ANTIGRAVITY", "MCP"]
PROJECTS = [  # file, title, description lines, tags, language, link
    ("p-cdx", "CDX", ["Warehouse, HR, production and finance web app", "in daily use at a construction company."],
     ["React", "Supabase", "Hono"], "TypeScript", "https://github.com/tommm1207/CDX-Team"),
    ("p-portal", "Recruiting portal", ["Four portals on one platform for candidates,", "German employers, language schools and admins."],
     ["Node.js", "Express", "Zoho"], "JavaScript", "https://github.com/tommm1207/recruiting-portal-showcase"),
    ("p-stepper", "FPGA stepper-motor controller", ["5 Verilog RTL modules around a 4-state Moore FSM.", "I wrote the self-checking testbench."],
     ["Verilog", "ModelSim", "FSM"], "Verilog", "https://github.com/tommm1207/fpga-stepper-pan-controller"),
    ("p-stockvn", "StockVN", ["Scanner for 1,800+ Vietnamese stock tickers", "with technical indicators and Telegram alerts."],
     ["FastAPI", "Gemini", "pytest"], "Python", "https://github.com/tommm1207/stockvn"),
    ("p-bot", "Translation bot", ["Telegram group translator for Vietnamese,", "German and English, with voice replies."],
     ["Gemini", "NVIDIA NIM", "Railway"], "Python", "https://github.com/tommm1207/translation-bot"),
    ("p-efy", "EFY Studios", ["Bilingual website for a Pilates studio", "in Berlin."],
     ["Next.js", "React", "Railway"], "TypeScript", "https://www.efystudios.de"),
]
# Repositories left out of the language chart: not project code.
LANG_EXCLUDE_PREFIX = ("locket", "20-10", LOGIN)

GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01110", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "-": "00000 00000 00000 11111 00000 00000 00000",
}


def esc(s):
    return html.escape(str(s), quote=True)


def fetch_data(path):
    """Numbers a visitor sees on the profile page, so a run on GitHub Actions and a run on a laptop agree."""
    if path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))["data"]
        return d.get("user") or d["viewer"]
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or subprocess.run(
        ["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
    query = """query($login: String!) { user(login: $login) { login
      contributionsCollection { totalCommitContributions totalPullRequestContributions restrictedContributionsCount
        contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } } }
      repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC) { totalCount nodes { name isPrivate stargazerCount
        languages(first:10, orderBy:{field:SIZE,direction:DESC}) { edges { size node { name } } } } } } }"""
    body = json.dumps({"query": query, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme"})
    raw = urllib.request.urlopen(req).read().decode()
    reply = json.loads(raw)
    if reply.get("errors") or not (reply.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub API did not return the profile data: {raw[:400]}")
    profile_calendar(reply["data"]["user"]["contributionsCollection"]["contributionCalendar"])
    path.write_text(json.dumps(reply), encoding="utf-8")
    return reply["data"]["user"]


def profile_calendar(cal):
    """The API hides private contributions from every token but the owner's own, so the Actions token
    counts fewer days than the profile page shows. The public calendar page has the same per-day counts
    as the profile; take them from there, and keep the API numbers if that page cannot be read."""
    try:
        req = urllib.request.Request(f"https://github.com/users/{LOGIN}/contributions",
                                     headers={"User-Agent": "profile-readme"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        cell = dict(re.findall(r'data-date="(\d{4}-\d\d-\d\d)"[^>]*\bid="([^"]+)"', page))
        tips = dict(re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(\d+|No) contributions? on', page))
        count = {day: 0 if tips[i] == "No" else int(tips[i]) for day, i in cell.items() if i in tips}
    except Exception as e:  # network error or a changed page layout
        print("profile calendar not read, keeping API counts:", e)
        return
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    if sum(d["date"] in count for d in days) < len(days) - 7 or sum(count.values()) < cal["totalContributions"]:
        print("profile calendar does not match the API calendar, keeping API counts")
        return
    for d in days:
        d["contributionCount"] = count.get(d["date"], d["contributionCount"])
    cal["totalContributions"] = sum(d["contributionCount"] for d in days)


class Theme:
    def __init__(self, name, static=False):
        self.accent, self.bright, self.dim = ACCENTS[name]
        self.static = static  # still picture for previews: every animation off, final state shown

    def css(self):
        return f"""
text{{font-family:{FONT};fill:{FG}}}
.bg{{fill:{BG};stroke:{BORDER}}}
.t{{font-size:15px;font-weight:700}}
.a{{fill:{self.accent}}} .b{{fill:{self.bright}}} .m{{fill:{MUTED}}}
.s{{font-size:11px}} .n{{font-size:13px}}
@keyframes pop{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
""" + ("*{animation:none!important}.sweep{display:none}" if self.static else "")


def svg(theme, w, h, label, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{esc(label)}"><title>{esc(label)}</title><style>{css}{theme.css()}</style>'
            f'<rect class="bg" x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10"/>{body}</svg>\n')


def title(cmd, x=24, y=34):
    return f'<text class="t" x="{x}" y="{y}"><tspan class="a">$</tspan> {esc(cmd)}<tspan class="a" style="animation:blink 1.2s infinite"> _</tspan></text>'


# ---------------------------------------------------------------- header
def header(theme):
    rnd = random.Random(7)
    h = 200
    out = []
    # pixel chip, 17 x 17 cells
    P, C, ox, oy = 8, 6, 34, 32
    cells = []
    for r in range(17):
        for c in range(17):
            kind = None
            if 3 <= r <= 13 and 3 <= c <= 13 and (r in (3, 13) or c in (3, 13)):
                kind = "body"
            elif 6 <= r <= 10 and 6 <= c <= 10:
                kind = "die"
            elif c in (5, 7, 9, 11) and r in (1, 2):
                kind = ("pin", (c - 5) // 2)
            elif r in (5, 7, 9, 11) and c in (14, 15):
                kind = ("pin", 4 + (r - 5) // 2)
            elif c in (5, 7, 9, 11) and r in (14, 15):
                kind = ("pin", 8 + (11 - c) // 2)
            elif r in (5, 7, 9, 11) and c in (1, 2):
                kind = ("pin", 12 + (11 - r) // 2)
            if kind:
                cells.append((r, c, kind))
    for r, c, kind in cells:
        x, y = ox + c * P, oy + r * P
        if kind == "body":
            out.append(f'<rect x="{x}" y="{y}" width="{C}" height="{C}" fill="{theme.accent}" opacity=".85"/>')
        elif kind == "die":
            out.append(f'<rect class="die" x="{x}" y="{y}" width="{C}" height="{C}" fill="{theme.bright}" '
                       f'style="animation-delay:-{rnd.uniform(0, 3):.2f}s"/>')
        else:
            out.append(f'<rect class="pin" x="{x}" y="{y}" width="{C}" height="{C}" fill="{theme.accent}" '
                       f'style="animation-delay:{kind[1] * 0.25:.2f}s"/>')
    # LED line: NAME, a role, NAME, the next role ... Every cell flickers when the text changes.
    P, C, ox, oy = 9, 7, 214, 38
    PHASE, T_IN, T_OUT = 6.0, 1.3, 0.8  # seconds a text stays, and the length of the flicker in and out

    def columns(text):
        cols = []
        for ch in text:
            if ch == " ":
                cols += [[0] * 7] * 3
                continue
            rows = GLYPHS[ch].split()
            for c in range(5):
                cols.append([int(rows[r][c]) for r in range(7)])
            cols.append([0] * 7)
        return cols[:-1]

    texts = []
    for role in ROLES:
        texts += [columns(NAME), columns(role)]
    ncols = max(len(t) for t in texts)
    width = ncols * P
    total = PHASE * len(texts)

    def keyframes(bits):
        """Opacity over one loop for a cell that is lit (1) or dark (0) in each text."""
        pts = []
        for i, cur in enumerate(bits):
            t0, t1, prev = i * PHASE, (i + 1) * PHASE, bits[i - 1]
            flicker = (.9, .15, .9, .2, 1) if cur else (.8, 0, .7, 0, 0)
            pts.append((t0, .1 if prev else 0))
            pts += [(t0 + T_IN * f, v) for f, v in zip((.2, .4, .6, .8, 1), flicker)]
            if cur:
                pts += [(t1 - T_OUT, 1), (t1 - T_OUT * .7, .2), (t1 - T_OUT * .4, .9), (t1, .1)]
            else:
                pts += [(t1 - T_OUT, 0), (t1 - T_OUT * .6, .8), (t1 - T_OUT * .25, 0), (t1, 0)]
        return "".join(f"{t / total * 100:.2f}%{{opacity:{v:g}}}" for t, v in pts[:-1]) + f"100%{{opacity:{pts[-1][1]:g}}}"

    out.append(f'<defs><pattern id="led" width="{P}" height="{P}" patternUnits="userSpaceOnUse">'
               f'<rect width="{C}" height="{C}" fill="{theme.accent}" opacity=".09"/></pattern></defs>'
               f'<rect x="{ox}" y="{oy}" width="{width}" height="{7 * P}" fill="url(#led)"/>')
    lit, patterns = [], {}
    for c in range(ncols):
        for r in range(7):
            bits = tuple(t[c][r] if c < len(t) else 0 for t in texts)
            cls = patterns.setdefault(bits, "k" + "".join(map(str, bits)))
            lit.append(f'<rect class="{cls}" x="{ox + c * P}" y="{oy + r * P}" width="{C}" height="{C}" '
                       f'style="animation-delay:{rnd.uniform(0, 0.9):.2f}s"/>')
    out.append(f'<g fill="{theme.accent}" style="filter:drop-shadow(0 0 3px {theme.accent})">{"".join(lit)}</g>')
    y = oy + 7 * P + 30
    for line in TAGLINE:
        out.append(f'<text x="{ox}" y="{y}" font-size="14">{esc(line)}</text>')
        y += 21
    out.append(f'<text class="m s" x="{ox}" y="{y + 2}"><tspan class="a">&#9679;</tspan> {esc(LOCATION)}</text>')
    css = """
@keyframes pin{0%,30%,100%{opacity:.3}10%{opacity:1}}
@keyframes die{0%,100%{opacity:.2}50%{opacity:.9}}
.pin{opacity:.3;animation:pin 4s infinite}
.die{opacity:.5;animation:die 3s infinite}
"""
    for bits, cls in patterns.items():  # without animation the cell shows NAME, the first text
        css += f"@keyframes {cls}{{{keyframes(bits)}}}\n.{cls}{{opacity:{bits[0]};animation:{cls} {total:g}s linear infinite}}\n"
    return svg(theme, W, h, f"Nguyen Khoi Nguyen (Tom). {TAGLINE[0]}. {TAGLINE[1]}. {LOCATION}.", "".join(out), css)


# ---------------------------------------------------------------- git log
def gitlog(theme):
    row, top = 30, 66
    h = top + len(LOG) * row + 4
    out = [title("git log --graph")]
    x = 36
    out.append(f'<rect x="{x + 3}" y="{top - 6}" width="2" height="{(len(LOG) - 1) * row}" fill="{theme.dim}"/>')
    for i, (date, kind, msg) in enumerate(LOG):
        y = top + i * row
        head = f'<tspan class="b"> (HEAD -&gt; main)</tspan>' if i == 0 else ""
        out.append(f'<g style="animation:pop .5s both;animation-delay:{0.25 * i:.2f}s">'
                   f'<rect class="node" x="{x}" y="{y - 10}" width="8" height="8" fill="{theme.accent}" style="animation-delay:{0.4 * i:.1f}s"/>'
                   f'<text class="n" x="{x + 24}" y="{y - 2}"><tspan class="a">{date}</tspan>{head} '
                   f'<tspan class="m">{kind}:</tspan> {esc(msg)}</text></g>')
    css = "@keyframes node{0%,100%{opacity:1}50%{opacity:.35}}.node{animation:node 2.4s infinite}"
    label = "Timeline. " + " ".join(f"{d}: {m}." for d, _, m in LOG)
    return svg(theme, W, h, label, "".join(out), css)


# ---------------------------------------------------------------- stack
def stack(theme):
    per, tw, th, top = 6, 132, 58, 56
    rows = math.ceil(len(STACK) / per)
    h = top + rows * th + 10
    out = [title("ls stack/")]
    for i, name in enumerate(STACK):
        x, y = 24 + (i % per) * tw, top + (i // per) * th
        bw, bh = 104, 34
        bx = x + (tw - bw) // 2
        g = [f'<rect x="{bx}" y="{y}" width="{bw}" height="{bh}" rx="3" fill="#111822" stroke="{theme.dim}"/>']
        for k in range(3):
            py = y + 6 + k * 9
            g.append(f'<rect x="{bx - 7}" y="{py}" width="7" height="4" fill="{theme.accent}" opacity=".55"/>'
                     f'<rect x="{bx + bw}" y="{py}" width="7" height="4" fill="{theme.accent}" opacity=".55"/>')
        g.append(f'<circle class="dot" cx="{bx + 8}" cy="{y + 8}" r="2.2" fill="{theme.bright}" style="animation-delay:{0.18 * i:.2f}s"/>')
        g.append(f'<text x="{bx + bw / 2}" y="{y + 22}" font-size="11" letter-spacing="1" text-anchor="middle">{esc(name)}</text>')
        out.append(f'<g style="animation:pop .4s both;animation-delay:{0.05 * i:.2f}s">{"".join(g)}</g>')
    css = "@keyframes dot{0%,80%,100%{opacity:.25}90%{opacity:1}}.dot{opacity:.25;animation:dot 3.6s infinite}"
    return svg(theme, W, h, "Stack: " + ", ".join(s.title() for s in STACK), "".join(out), css)


# ---------------------------------------------------------------- stats + languages
def stats(theme, data):
    cc = data["contributionsCollection"]
    repos = data["repositories"]["nodes"]
    public = [r for r in repos if not r["isPrivate"]]
    bars = [("commits", cc["totalCommitContributions"]), ("pull requests", cc["totalPullRequestContributions"]),
            ("repos", data["repositories"]["totalCount"]), ("stars", sum(r["stargazerCount"] for r in repos))]
    h = 250
    out = [title("git stats")]
    vmax = max(v for _, v in bars) or 1
    base, bw, bh, gap = 200, 54, 10, 3
    for i, (name, v) in enumerate(bars):
        x = 40 + i * 92
        n = 0 if v == 0 else max(1, round(9 * math.log1p(v) / math.log1p(vmax)))
        for k in range(n):
            y = base - (k + 1) * (bh + gap)
            out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="{theme.accent}" fill-opacity="{0.45 + 0.55 * (k + 1) / 9:.2f}" '
                       f'style="animation:pop .3s both;animation-delay:{0.15 * i + 0.06 * k:.2f}s"/>')
        out.append(f'<text class="b" x="{x + bw / 2}" y="{base - n * (bh + gap) - 8}" font-size="14" font-weight="700" text-anchor="middle">{v:,}</text>')
        out.append(f'<text class="m s" x="{x + bw / 2}" y="{base + 16}" text-anchor="middle">{name}</text>')
    out.append(f'<text class="m" x="40" y="{base + 38}" font-size="10">commits and pull requests: last 12 months. Bar height on a log scale.</text>')
    # languages: bytes of code in public, non-fork repositories
    sizes = {}
    for r in public:
        if r["name"].startswith(LANG_EXCLUDE_PREFIX):
            continue
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    ranked = sorted(sizes.items(), key=lambda kv: -kv[1])
    top = [(k, v / total * 100) for k, v in ranked[:4]]
    other = 100 - sum(p for _, p in top)
    legend = top + ([("Other", other)] if other > 0.5 else [])
    counts = [round(p) for _, p in legend]
    counts[0] += 100 - sum(counts)
    lx = 448
    out.append(title("cloc --languages", x=lx))
    shades = [1, .72, .5, .34]
    fills = []
    for i, n in enumerate(counts):
        fills += [i] * n
    cell, pitch, oy = 13, 16, 58
    for k, li in enumerate(fills):
        r, c = divmod(k, 10)
        if li < len(top):
            f, o = theme.accent, shades[li]
        else:
            f, o = MUTED, .35
        out.append(f'<rect x="{lx + c * pitch}" y="{oy + r * pitch}" width="{cell}" height="{cell}" fill="{f}" fill-opacity="{o}" '
                   f'style="animation:pop .3s both;animation-delay:{0.012 * k:.2f}s"/>')
    for i, (name, p) in enumerate(legend):
        y = oy + 12 + i * 26
        f, o = (theme.accent, shades[i]) if i < len(top) else (MUTED, .35)
        out.append(f'<rect x="{lx + 184}" y="{y - 10}" width="10" height="10" fill="{f}" opacity="{o}"/>'
                   f'<text class="n" x="{lx + 202}" y="{y}">{esc(name)}</text>'
                   f'<text class="m n" x="{W - 26}" y="{y}" text-anchor="end">{p:.0f}%</text>')
    out.append(f'<text class="m" x="{lx}" y="{base + 38}" font-size="10">share of code in public repositories.</text>')
    label = "Statistics. " + ", ".join(f"{v} {n}" for n, v in bars) + ". Languages: " + ", ".join(f"{n} {p:.0f}%" for n, p in legend)
    return svg(theme, W, h, label, "".join(out))


# ---------------------------------------------------------------- activity heat map
def activity(theme, data):
    cal = data["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    counts = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    q = [counts[int(len(counts) * f)] for f in (0.25, 0.5, 0.75)] if counts else [1, 2, 3]

    def level(n):
        return 0 if n == 0 else 1 + sum(n > t for t in q)

    # streaks
    best, best_end, run = 0, None, 0
    for i, d in enumerate(days):
        run = run + 1 if d["contributionCount"] else 0
        if run > best:
            best, best_end = run, i
    longest = set(range(best_end - best + 1, best_end + 1)) if best else set()
    cur, i = 0, len(days) - 1
    if days and days[i]["contributionCount"] == 0:
        i -= 1  # today may not have a contribution yet
    while i >= 0 and days[i]["contributionCount"]:
        cur, i = cur + 1, i - 1

    def fmt(s):
        return dt.date.fromisoformat(s).strftime("%b %d, %Y").replace(" 0", " ")

    h, ox, oy, pitch, cell = 196, 24, 78, 12, 10
    out = [title('git log --since="1 year ago"')]
    last_month, idx = None, 0
    for c, w in enumerate(weeks):
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last_month and c < len(weeks) - 1:
            out.append(f'<text class="m" x="{ox + c * pitch}" y="{oy - 8}" font-size="10">{first.strftime("%b")}</text>')
            last_month = first.month
        for d in w["contributionDays"]:
            lv = level(d["contributionCount"])
            x, y = ox + c * pitch, oy + d["weekday"] * pitch
            fill = f'fill="#ffffff" fill-opacity=".06"' if lv == 0 else f'fill="{theme.accent}" fill-opacity="{(.3, .5, .75, 1)[lv - 1]}"'
            stroke = f' stroke="{FG}" stroke-width="1"' if idx in longest else ""
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.5" {fill}{stroke} '
                       f'style="animation:pop .4s both;animation-delay:{0.02 * c:.2f}s"/>')
            idx += 1
    gw = len(weeks) * pitch
    out.append(f'<rect class="sweep" x="{ox}" y="{oy - 2}" width="10" height="{7 * pitch + 2}" fill="#ffffff" opacity=".14"/>')
    out.append(f'<text class="m" x="{ox}" y="{oy + 7 * pitch + 18}" font-size="10">outlined squares = longest streak</text>')
    sx = ox + gw + 22
    items = [("total contributions", f'{cal["totalContributions"]:,}', f'{fmt(days[0]["date"])} - {fmt(days[-1]["date"])}'),
             ("current streak", f"{cur} day{'s' if cur != 1 else ''}", ""),
             ("longest streak", f"{best} day{'s' if best != 1 else ''}",
              f'{fmt(days[best_end - best + 1]["date"])} - {fmt(days[best_end]["date"])}' if best else "")]
    y = 56
    for name, val, sub in items:
        out.append(f'<text class="m" x="{sx}" y="{y}" font-size="10">{name}</text>'
                   f'<text class="b" x="{sx}" y="{y + 20}" font-size="17" font-weight="700">{val}</text>'
                   f'<text class="m" x="{sx}" y="{y + 33}" font-size="8.5">{sub}</text>')
        y += 48
    css = (f"@keyframes sweep{{from{{transform:translateX(0)}}to{{transform:translateX({gw - 10}px)}}}}"
           ".sweep{animation:sweep 7s linear infinite}")
    label = f'Activity in the last year: {cal["totalContributions"]} contributions, longest streak {best} days.'
    return svg(theme, W, h, label, "".join(out), css)


# ---------------------------------------------------------------- project cards, buttons, footer
def card(theme, name, desc, tags, lang, link):
    w, h = 412, 132
    out = [f'<rect class="sq" x="20" y="19" width="9" height="9" fill="{theme.accent}"/>',
           f'<text x="38" y="28" font-size="14" font-weight="700">{esc(name)}</text>']
    note = "private repository" if not link else "private code · screenshots" if link.endswith("-showcase") else ""
    if note:
        out.append(f'<text class="m" x="{w - 20}" y="28" font-size="10" text-anchor="end">{note}</text>')
    for i, line in enumerate(desc):
        out.append(f'<text x="20" y="{54 + i * 17}" font-size="11.5" opacity=".78">{esc(line)}</text>')
    x = 20
    for t in tags:
        tw = len(t) * 6.3 + 14
        out.append(f'<rect x="{x}" y="92" width="{tw:.0f}" height="18" rx="4" fill="none" stroke="{theme.dim}"/>'
                   f'<text class="a" x="{x + tw / 2:.0f}" y="104.5" font-size="10" text-anchor="middle">{esc(t)}</text>')
        x += tw + 7
    out.append(f'<text class="m" x="{w - 20}" y="105" font-size="10.5" text-anchor="end">{esc(lang)}</text>')
    css = "@keyframes sq{0%,100%{opacity:1}50%{opacity:.3}}.sq{animation:sq 3s infinite}"
    return svg(theme, w, h, f"{name}. {' '.join(desc)}", "".join(out), css)


def button(theme, text):
    w, h = 200, 40
    body = (f'<rect x="18" y="15" width="10" height="10" fill="{theme.accent}"/>'
            f'<text x="{w / 2 + 8}" y="25" font-size="13" font-weight="700" text-anchor="middle">{esc(text)}</text>')
    return svg(theme, w, h, text, body)


def footer(theme):
    h, n = 96, 61
    out = [title("git push origin main")]
    for i in range(n):
        out.append(f'<rect class="f" x="{24 + i * 13}" y="50" width="10" height="14" fill="{theme.accent}" '
                   f'style="animation-delay:{0.045 * i:.2f}s"/>')
    out.append('<text class="m s" x="24" y="84">Everything up-to-date</text>')
    css = "@keyframes f{0%,100%{opacity:.14}6%,80%{opacity:1}}.f{animation:f 7s infinite both}"
    return svg(theme, W, h, "Everything up-to-date", "".join(out), css)


def readme():
    def plain(img):  # GitHub links a bare README image to its own file; inside <picture> it stays unlinked
        return f"<picture>{img}</picture>"

    lines = ['<div align="center">', "",
             plain('<img src="assets/header.svg" width="100%" alt="Nguyen Khoi Nguyen (Tom): Semiconductor IC Design undergraduate at FPT University, full-stack and AI automation developer, Ho Chi Minh City">'),
             plain('<img src="assets/log.svg" width="100%" alt="Timeline: IC Design at FPT University since 2024, CDX platform, recruiting portal, BPSK transceiver on FPGA, IT lead of a three-developer team, Tomi desk device">'),
             plain('<img src="assets/stack.svg" width="100%" alt="Stack: ' + ", ".join(s.title() for s in STACK) + '">'),
             plain('<img src="assets/stats.svg" width="100%" alt="GitHub statistics and languages">'),
             plain('<img src="assets/activity.svg" width="100%" alt="Contribution activity in the last year">'), ""]
    for i in range(0, len(PROJECTS), 2):
        row = []
        for f, name, desc, _, _, link in PROJECTS[i:i + 2]:
            img = f'<img src="assets/{f}.svg" width="49%" alt="{esc(name)}: {esc(" ".join(desc))}">'
            row.append(f'<a href="{link}">{img}</a>' if link else plain(img))
        lines.append(" ".join(row))
    lines += ["", f'<a href="{LINKEDIN}"><img src="assets/btn-linkedin.svg" height="40" alt="LinkedIn"></a> '
                  f'<a href="https://github.com/{LOGIN}?tab=repositories"><img src="assets/btn-repos.svg" height="40" alt="Repositories"></a>',
              "", plain('<img src="assets/footer.svg" width="100%" alt="">'), "", "</div>", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--accent", default="cyan", choices=ACCENTS)
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--data", default=str(HERE / "data.json"))
    ap.add_argument("--static", action="store_true", help="no animation, for preview screenshots")
    a = ap.parse_args()
    theme, out = Theme(a.accent, a.static), Path(a.out)
    (out / "assets").mkdir(parents=True, exist_ok=True)
    data = fetch_data(Path(a.data))
    files = {"header": header(theme), "log": gitlog(theme), "stack": stack(theme), "stats": stats(theme, data),
             "activity": activity(theme, data), "footer": footer(theme),
             "btn-linkedin": button(theme, "LinkedIn"), "btn-repos": button(theme, "Repositories")}
    for f, name, desc, tags, lang, link in PROJECTS:
        files[f] = card(theme, name, desc, tags, lang, link)
    for name, text in files.items():
        (out / "assets" / f"{name}.svg").write_text(text, encoding="utf-8")
    (out / "README.md").write_text(readme(), encoding="utf-8")
    cc = data["contributionsCollection"]
    print(f"{len(files)} SVG files + README.md -> {out}")
    print("commits", cc["totalCommitContributions"], "| pull requests", cc["totalPullRequestContributions"],
          "| private contributions", cc.get("restrictedContributionsCount"),
          "| calendar total", cc["contributionCalendar"]["totalContributions"],
          "| public repos", data["repositories"]["totalCount"])


if __name__ == "__main__":
    main()
