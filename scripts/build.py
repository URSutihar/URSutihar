#!/usr/bin/env python3
"""Draw the SVG pictures used by the profile README.

Standard library only. Run locally with `python3 scripts/build.py`, or daily by
.github/workflows/refresh.yml. Every picture is written twice, once per colourway
(graphite for dark mode, paper for light mode), into assets/.

If one picture fails (an API is down), the previous file is kept and the others
are still drawn.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import subprocess
import sys
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
USER = "URSutihar"
SGT = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(SGT).date()

# Equity calls, from the two reports (resume-db: ASML 2026-02, FormFactor 2026-10).
CALLS = [
    {
        "symbol": "ASML", "name": "ASML Holding", "call": "Buy", "since": dt.date(2026, 2, 2),
        "line": 1775.00, "line_label": "target", "ref": 1199.80, "ref_label": "price in report",
    },
    {
        "symbol": "FORM", "name": "FormFactor", "call": "Sell", "since": dt.date(2026, 10, 1),
        "line": 70.55, "line_label": "DCF value", "ref": 81.24, "ref_label": "price in report",
    },
]

STAMP = (
    "/* Hallmark v2.0.0 | theme: console (dealt 3/3, seed github-profile-readme-physics-0dc6) "
    "| console: graphite and paper | modes: light+dark | shape: readme | job: hire | "
    "signature: today's gambler's ruin walks | data: live (GitHub API, Yahoo Finance) */"
)
CRITIQUE = (
    "/* critique: amber is only ever the person (the calls, the one action); cool is only what "
    "was measured (walks, prices, contributions); no number is drawn that a script did not compute or a report did not state */"
)


# ---------------------------------------------------------------- colour

def oklch(L: float, C: float, h: float) -> str:
    """OKLCH (L in %) to an sRGB hex string."""
    L /= 100
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )

    def gamma(x: float) -> int:
        x = min(max(x, 0.0), 1.0)
        x = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
        return round(x * 255)

    return "#" + "".join(f"{gamma(c):02x}" for c in rgb)


def mix(c1: str, c2: str, t: float) -> str:
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


# Console theme. Graphite is the theme's own colourway; paper is its light colourway.
MODES = {
    "dark": {
        "paper": oklch(17, 0.008, 250), "paper-2": oklch(21, 0.009, 250), "paper-3": oklch(13.5, 0.007, 250),
        "ink": oklch(95, 0.005, 250), "ink-2": oklch(83, 0.008, 250), "muted": oklch(71, 0.01, 250),
        "rule": oklch(31, 0.01, 250), "rule-2": oklch(42, 0.012, 250),
        "accent": oklch(82, 0.15, 80), "accent-ink": oklch(18, 0.04, 75), "accent-soft": oklch(29, 0.05, 80),
        "cool": oklch(77, 0.12, 245), "cool-soft": oklch(29, 0.05, 245),
    },
    "light": {
        "paper": oklch(98, 0.006, 85), "paper-2": oklch(96, 0.007, 85), "paper-3": oklch(93.5, 0.008, 85),
        "ink": oklch(19, 0.010, 60), "ink-2": oklch(32, 0.010, 60), "muted": oklch(46, 0.012, 60),
        "rule": oklch(88, 0.008, 85), "rule-2": oklch(78, 0.010, 85),
        "accent": oklch(54, 0.14, 70), "accent-ink": oklch(99, 0.004, 85), "accent-soft": oklch(92, 0.05, 80),
        "cool": oklch(52, 0.14, 250), "cool-soft": oklch(93, 0.03, 250),
    },
}
for _t in MODES.values():  # contribution ramp: four cool steps over the panel
    for i, w in enumerate((0.28, 0.5, 0.74, 1.0), start=1):
        _t[f"heat-{i}"] = mix(_t["paper-2"], _t["cool"], w)
    _t["heat-0"] = _t["paper-3"]

FONT_DISPLAY = '"Host Grotesk", -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif'
FONT_MONO = '"Atkinson Hyperlegible Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace'


def style(mode: str, extra: str = "") -> str:
    t = MODES[mode]
    tokens = "".join(f"--{k}:{v};" for k, v in t.items())
    fills = "".join(f".f-{k}{{fill:var(--{k})}}.s-{k}{{stroke:var(--{k})}}" for k in t)
    return (
        f"<style>\n{STAMP}\n{CRITIQUE}\n"
        f":root{{{tokens}--font-display:{FONT_DISPLAY};--font-outlier:{FONT_MONO};"
        "--ease-out:cubic-bezier(.2,.7,.2,1);--dur-draw:2.4s}\n"
        "text{font-family:var(--font-display);font-weight:400}"
        ".h{font-weight:500;letter-spacing:-0.03em}.b{font-weight:500}"
        ".m{font-family:var(--font-outlier);font-variant-numeric:tabular-nums slashed-zero}"
        ".hair{stroke-width:1;fill:none}"
        f"{fills}{extra}\n</style>"
    )


def svg(mode: str, w: int, h: int, title: str, body: str, extra_css: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(title)}">\n<title>{escape(title)}</title>\n'
        f"{style(mode, extra_css)}\n{body}\n</svg>\n"
    )


def text(x, y, s, size, cls, anchor="start") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>'


def surface(x, y, w, h, cls="f-paper-2 s-rule") -> str:
    return f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="10" class="{cls}" stroke-width="1"/>'


def write(name: str, mode: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}-{mode}.svg").write_text(content, encoding="utf-8")


def date_label(d: dt.date) -> str:
    return f"{d.day} {d:%b %Y}"


# ---------------------------------------------------------------- data

def http_json(url: str, data: dict | None = None, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-build", **(headers or {})})
    if data is not None:
        req.data = json.dumps(data).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def github_token() -> str:
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def contributions() -> dict:
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    res = http_json("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}},
                    {"Authorization": f"bearer {github_token()}"})
    return res["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def closes(symbol: str, since: dt.date) -> list[tuple[dt.date, float]]:
    p1 = int(dt.datetime.combine(since, dt.time(), dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
           f"?period1={p1}&period2={p2}&interval=1d")
    res = http_json(url, headers={"User-Agent": "Mozilla/5.0"})["chart"]["result"][0]
    tz = dt.timezone(dt.timedelta(seconds=res["meta"].get("gmtoffset", 0)))
    out = []
    for ts, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        if c is not None:
            out.append((dt.datetime.fromtimestamp(ts, tz).date(), float(c)))
    if len(out) < 2:
        raise RuntimeError(f"too few closes for {symbol}")
    return out


# ---------------------------------------------------------------- pictures

def hero() -> None:
    """Name, one sentence, and today's gambler's ruin walks (the signature)."""
    rng = random.Random(TODAY.isoformat())
    n_walks, start, top, steps = 24, 10, 20, 240
    walks, ruined, won = [], 0, 0
    for _ in range(n_walks):
        x, path = start, [start]
        for _ in range(steps):
            x += 1 if rng.random() < 0.5 else -1
            path.append(x)
            if x in (0, top):
                break
        ruined += x == 0
        won += x == top
        walks.append(path)
    walking = n_walks - ruined - won

    W, H = 1000, 380
    px, py, pw, ph = 520, 36, 444, 308          # panel
    cx0, cx1, cy0, cy1 = px + 24, px + pw - 24, py + 92, py + 214  # chart box
    span = max(len(p) for p in walks) - 1  # fit the longest walk to the panel
    X = lambda i: cx0 + (cx1 - cx0) * i / span
    Y = lambda v: cy1 - (cy1 - cy0) * v / top

    paths = []
    for k, p in enumerate(walks):
        d = "M" + " L".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(p))
        cls = "s-cool" if p[-1] == top else ("s-rule-2" if p[-1] == 0 else "s-muted")
        paths.append(f'<path d="{d}" pathLength="1" class="walk {cls}" style="animation-delay:{k * 45}ms"/>')

    outcome = f"{ruined} ruined, {won} reached {top}" + (f", {walking} still walking" if walking else "")
    body = [
        surface(0, 0, W, H, "f-paper s-rule"),
        text(40, 118, "Utkarsh Raj", 56, "h f-ink"),
        text(40, 178, "Sutihar", 56, "h f-ink"),
        text(40, 232, "I model randomness in quantum systems,", 20, "f-ink-2"),
        text(40, 260, "neural networks and markets.", 20, "f-ink-2"),
        text(40, 318, "Engineering Systems and Design, SUTD, class of 2027", 15, "f-muted"),
        surface(px, py, pw, ph),
        text(px + 24, py + 36, "Gambler's ruin, drawn today", 16, "b f-ink"),
        text(px + pw - 24, py + 36, TODAY.isoformat(), 15, "m f-cool", "end"),
        f'<line x1="{px}" x2="{px + pw}" y1="{py + 56}" y2="{py + 56}" class="hair s-rule"/>',
        f'<line x1="{cx0}" x2="{cx1}" y1="{Y(top)}" y2="{Y(top)}" class="hair s-rule-2"/>',
        f'<line x1="{cx0}" x2="{cx1}" y1="{Y(0)}" y2="{Y(0)}" class="hair s-rule-2"/>',
        text(cx0, Y(top) - 9, f"target {top}", 15, "f-muted"),
        text(cx0, Y(0) + 19, "ruin 0", 15, "f-muted"),
        *paths,
        f'<line x1="{px}" x2="{px + pw}" y1="{py + 242}" y2="{py + 242}" class="hair s-rule"/>',
        text(px + 24, py + 268, outcome, 15, "m f-ink-2"),
        text(px + 24, py + 292, f"theory: P(ruin) = 1 − {start}/{top} = 0.50", 15, "m f-muted"),
    ]
    css = (".walk{fill:none;stroke-width:1.5;stroke-linejoin:round;stroke-linecap:round;"
           "stroke-dasharray:1;animation:draw var(--dur-draw) var(--ease-out) both}"
           "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
           "@media (prefers-reduced-motion: reduce){.walk{animation:none}}")
    title = (f"Utkarsh Raj Sutihar. I model randomness in quantum systems, neural networks and markets. "
             f"Today's {n_walks} gambler's ruin walks: {outcome}.")
    for mode in MODES:
        write("hero", mode, svg(mode, W, H, title, "\n".join(body), css))


def readings() -> None:
    """One figure per field, each from a public repository."""
    cols = [
        ("Physics and maths", "4.5M+", "human and machine judgements, ranked", "hodgerank"),
        ("AI", "638K", "records behind a grounded LLM analyst", "pokedex-chat"),
        ("Finance", "2,977", "stocks forecast, then optimised", "portfolio-optimisation"),
    ]
    W, H = 1000, 196
    cw = W / 3
    body = [surface(0, 0, W, H)]
    for i in (1, 2):
        body.append(f'<line x1="{cw * i:.1f}" x2="{cw * i:.1f}" y1="0" y2="{H}" class="hair s-rule"/>')
    for i, (label, fig, cap, repo) in enumerate(cols):
        x = cw * i + 28
        body += [
            text(x, 44, label, 15, "b f-muted"),
            text(x, 108, fig, 54, "m f-ink"),
            text(x, 144, cap, 15, "f-ink-2"),
            text(x, 170, repo, 15, "m f-cool"),
        ]
    title = "; ".join(f"{l}: {f} {c} ({r})" for l, f, c, r in cols)
    for mode in MODES:
        write("readings", mode, svg(mode, W, H, title, "\n".join(body)))


def calls() -> None:
    """Each equity call against the market's daily close since the report."""
    W, H = 1000, 336
    cw = W / 2
    body = [surface(0, 0, W, H),
            f'<line x1="{cw}" x2="{cw}" y1="0" y2="{H}" class="hair s-rule"/>']
    alts = []
    for i, c in enumerate(CALLS):
        series = closes(c["symbol"], c["since"])
        last_d, last = series[-1]
        x0 = cw * i + 28
        x1 = cw * (i + 1) - 28
        gap = (c["line"] - last) / last
        side = "above" if gap >= 0 else "below"
        sentence = f"{c['line_label'][0].upper() + c['line_label'][1:]} ${c['line']:,.2f} is {abs(gap):.1%} {side} today's close"
        chip = f"{c['call']}, {c['line_label']} ${c['line']:,.2f}"
        chip_w = 20 + len(chip) * 8.3

        # chart box
        gx0, gx1, gy0, gy1 = x0, x1, 166, 280
        vals = [v for _, v in series] + [c["line"], c["ref"]]
        lo, hi = min(vals), max(vals)
        pad = (hi - lo) * 0.08 or 1
        lo, hi = lo - pad, hi + pad
        t0, t1 = series[0][0].toordinal(), series[-1][0].toordinal()
        X = lambda d: gx0 + (gx1 - gx0) * (d.toordinal() - t0) / max(t1 - t0, 1)
        Y = lambda v: gy1 - (gy1 - gy0) * (v - lo) / (hi - lo)
        d = "M" + " L".join(f"{X(dd):.1f},{Y(v):.1f}" for dd, v in series)

        def end_for(v: float) -> tuple[float, str]:
            """Label a line at the end where the price is further from it."""
            k = max(len(series) // 4, 1)  # the label spans about a quarter of the chart
            gap_left = min(abs(p - v) for _, p in series[:k])
            gap_right = min(abs(p - v) for _, p in series[-k:])
            return (gx0, "start") if gap_left > gap_right else (gx1, "end")

        (tx, ta), (rx, ra) = end_for(c["line"]), end_for(c["ref"])

        body += [
            text(x0, 44, c["name"], 17, "b f-ink"),
            f'<rect x="{x1 - chip_w:.1f}" y="24" width="{chip_w:.1f}" height="28" rx="4" class="f-accent-soft s-accent" stroke-width="1"/>',
            text(x1 - chip_w / 2, 43, chip, 15, "b f-ink", "middle"),
            text(x0, 106, f"${last:,.2f}", 42, "m f-ink"),
            text(x1, 106, f"close, {date_label(last_d)}", 15, "f-muted", "end"),
            text(x0, 136, sentence, 15, "f-ink-2"),
            f'<line x1="{gx0}" x2="{gx1}" y1="{Y(c["line"]):.1f}" y2="{Y(c["line"]):.1f}" class="hair s-accent" stroke-width="1.5"/>',
            f'<line x1="{gx0}" x2="{gx1}" y1="{Y(c["ref"]):.1f}" y2="{Y(c["ref"]):.1f}" class="hair s-rule-2"/>',
            f'<path d="{d}" class="s-cool" fill="none" stroke-width="2" stroke-linejoin="round"/>',
            # the higher line is labelled above itself, the lower one below
            text(tx, Y(c["line"]) + (-7 if c["line"] >= c["ref"] else 18),
                 f"{c['line_label']} {c['line']:,.2f}", 15, "f-muted", ta),
            text(rx, Y(c["ref"]) + (-7 if c["ref"] > c["line"] else 18),
                 f"{c['ref_label']} {c['ref']:,.2f}", 15, "f-muted", ra),
            text(gx0, 312, date_label(series[0][0]), 15, "m f-muted"),
            text(gx1, 312, date_label(last_d), 15, "m f-muted", "end"),
        ]
        alts.append(f"{c['name']} ({c['call']}): close ${last:,.2f} on {date_label(last_d)}; {sentence}")
    title = ". ".join(alts) + "."
    for mode in MODES:
        write("calls", mode, svg(mode, W, H, title, "\n".join(body)))


def activity() -> None:
    """Public contributions over the last year, as a calendar."""
    cal = contributions()
    weeks = cal["weeks"]
    total = cal["totalContributions"]
    # start at the first week with public activity; nothing before it is dropped
    first_active = next((i for i, w in enumerate(weeks)
                         if any(d["contributionCount"] for d in w["contributionDays"])), 0)
    weeks = weeks[first_active:]
    since = dt.date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
    days = [d for w in weeks for d in w["contributionDays"]]
    active = sum(1 for d in days if d["contributionCount"] > 0)
    level = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

    W, H = 1000, 196
    step = min(18.0, (W - 330 - 28) / len(weeks))
    cell = step - 3
    gx, gy = W - 28 - step * len(weeks) + (step - cell), 28
    body = [surface(0, 0, W, H),
            text(28, 44, f"Contributions since {since:%b %Y}", 15, "b f-muted"),
            text(28, 108, f"{total:,}", 54, "m f-ink"),
            text(28, 144, f"on {active} active days", 15, "f-ink-2"),
            text(28, 170, f"public, as of {date_label(TODAY)}", 15, "m f-cool")]
    seen_month = None
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            dd = dt.date.fromisoformat(d["date"])
            x = gx + wi * step
            y = gy + ((dd.weekday() + 1) % 7) * step
            body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2" '
                        f'class="f-heat-{level.get(d["contributionLevel"], 0)}"/>')
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != seen_month and first.day <= 7 and wi < len(weeks) - 2:
            body.append(text(gx + wi * step, gy + 7 * step + 20, f"{first:%b}", 15, "f-muted"))
            seen_month = first.month
    title = f"{total} public contributions since {since:%B %Y}, on {active} active days."
    for mode in MODES:
        write("activity", mode, svg(mode, W, H, title, "\n".join(body)))


RESEARCH = [  # resume-db: research entries; photonics kept general (NDA)
    ("Neural-network quantum states for the transverse-field Ising model", "Assoc Prof Dario Poletti", "Oct 2026"),
    ("Photonics: AI for 3D-printed micro-optics", "Dr Bradley Camburn", "Oct 2026"),
    ("HodgeRank on human and machine perceptual judgements", "Assoc Prof Daniel Leykam", "Jun 2026"),
]


def research() -> None:
    """The research record as a trail: project in ink, supervisor in amber, date in cool."""
    row, top = 84, 20
    W, H = 1000, top * 2 + row * len(RESEARCH)
    spine = 40
    body = [surface(0, 0, W, H),
            f'<line x1="{spine}" x2="{spine}" y1="{top + 22}" y2="{H - top - 30}" class="hair s-rule-2"/>']
    for i, (project, person, since) in enumerate(RESEARCH):
        y = top + i * row
        body += [
            f'<line x1="{spine}" x2="{spine + 12}" y1="{y + 34}" y2="{y + 34}" class="hair s-rule-2"/>',
            text(spine + 28, y + 40, project, 19, "b f-ink"),
            f'<text x="{spine + 28}" y="{y + 68}" font-size="15"><tspan class="f-accent b">{escape(person)}</tspan>'
            f'<tspan class="f-muted">, undergraduate research at SUTD</tspan></text>',
            text(W - 28, y + 40, f"since {since}", 15, "m f-cool", "end"),
        ]
        if i < len(RESEARCH) - 1:
            body.append(f'<line x1="{spine + 28}" x2="{W - 28}" y1="{y + row}" y2="{y + row}" class="hair s-rule"/>')
    title = "Research: " + "; ".join(f"{p}, with {s}, since {d}" for p, s, d in RESEARCH) + "."
    for mode in MODES:
        write("research", mode, svg(mode, W, H, title, "\n".join(body)))


def buttons() -> None:
    specs = [
        ("btn-linkedin", "Contact me on LinkedIn", "f-accent s-accent", "f-accent-ink"),
        ("btn-demos", "Open the live demos", "f-paper-2 s-rule-2", "f-ink"),
    ]
    for name, label, box, ink in specs:
        w = int(36 + len(label) * 8.6)
        body = (f'<rect x=".5" y=".5" width="{w - 1}" height="43" rx="6" class="{box}" stroke-width="1"/>'
                + text(w / 2, 28, label, 16, f"b {ink}", "middle"))
        for mode in MODES:
            write(name, mode, svg(mode, w, 44, label, body))


def main() -> int:
    failed = []
    jobs = (hero, readings, research, buttons, calls, activity)
    for job in jobs:
        try:
            job()
            print(f"drew {job.__name__}")
        except Exception as e:  # keep yesterday's picture
            failed.append(job.__name__)
            print(f"kept old {job.__name__}: {e}", file=sys.stderr)
    return 1 if len(failed) == len(jobs) else 0


if __name__ == "__main__":
    sys.exit(main())
