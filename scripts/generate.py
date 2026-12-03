#!/usr/bin/env python3
"""Build assets/terminal.svg: one terminal window with a space-shooter game,
played on your real contribution graph, running inside it.

Runs in GitHub Actions (daily) with GITHUB_TOKEN to pull the contribution
calendar. Without a token it falls back to a sample graph.
The contact button text comes from the CONTACT_EMAIL environment variable
(set it as a repository variable in GitHub).
"""
import json, os, pathlib, random, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "amrshakya")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
CONTACT = os.environ.get("CONTACT_EMAIL", "say hello")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "terminal.svg"

# ---- profile text (edit freely) ------------------------------------------
NAME = "Amar Ratna Shakya"
ABOUT = "Software engineer at BitFoundry Tech, drummer after hours."
INFO = [  # label, value ("{contrib}" is filled live)
    ("user", USER),
    ("role", "Software engineer"),
    ("company", "BitFoundry Tech Pvt Ltd"),
    ("location", "Kathmandu, Nepal (UTC+5:45)"),
    ("commits/yr", "{contrib} contributions"),
    ("side quest", "drums"),
]

# ---- game tuning -----------------------------------------------------------
SHOT_EVERY = 0.07   # seconds between shots
HOLD = 4.0          # seconds your name stays on screen before the game restarts
BANNER = "AMAR SHAKYA"  # spelled out by the squares the ship leaves behind

# 7-row pixel font for the banner ("#" = lit square)
GLYPHS = {
    "A": [".##.", "#..#", "#..#", "####", "#..#", "#..#", "#..#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "R": ["###.", "#..#", "#..#", "###.", "#.#.", "#..#", "#..#"],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###."],
    "H": ["#..#", "#..#", "#..#", "####", "#..#", "#..#", "#..#"],
    "K": ["#..#", "#.#.", "##..", "#...", "##..", "#.#.", "#..#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    " ": ["."] * 7,
}


def banner_mask(cols):
    """Set of (week, day) squares that spell BANNER, centred in the grid."""
    pieces = [GLYPHS[ch] for ch in BANNER.upper()]
    width = sum(len(g[0]) for g in pieces) + len(pieces) - 1
    start = max(0, (cols - width) // 2)
    mask, x = set(), start
    for g in pieces:
        for r, row in enumerate(g):
            for c, ch in enumerate(row):
                if ch == "#":
                    mask.add((x + c, r))
        x += len(g[0]) + 1
    return mask

# ---- jewel palette ---------------------------------------------------------
BG, BAR, LINE, PANEL = "#0a0e17", "#111827", "#263045", "#070a12"
TEXT, MUTED, BRIGHT = "#d6deeb", "#8b93a7", "#f8fafc"
EMERALD, TEAL, SAPPHIRE, AMETHYST, ROSE, TOPAZ = (
    "#34d399", "#2dd4bf", "#60a5fa", "#a78bfa", "#f472b6", "#fbbf24")
GEMS = [EMERALD, TEAL, SAPPHIRE, AMETHYST, ROSE, TOPAZ]
HEAT = ["#141a2b", "#1e3a5f", "#2563eb", "#7c3aed", "#34d399"]
FONT = "'JetBrains Mono','SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("Authorization", f"bearer {TOKEN}")
    req.add_header("User-Agent", "profile-terminal")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def live_data():
    data = {"contrib": 2646, "weeks": None}
    if TOKEN:
        try:
            q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
                  totalContributions weeks{contributionDays{contributionCount}}}}}}"""
            cal = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})
            cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            data["contrib"] = cal["totalContributions"]
            data["weeks"] = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
        except Exception as e:  # keep the default look rather than failing the build
            print("live data failed, using sample graph:", e)
    if not data["weeks"]:
        rnd = random.Random(7)
        data["weeks"] = [[rnd.choice([0, 0, 0, 1, 2, 3, 5, 8, 13]) for _ in range(7)] for _ in range(53)]
    return data


def text(x, y, s, fill=TEXT, size=15, weight=400, font=FONT, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'font-family="{font}" text-anchor="{anchor}">{escape(str(s))}</text>')


def prompt(x, y, cmd, full=False):
    who = f"{USER}@github" if full else "~"
    tail = " ~ $ " if full else " $ "
    return (f'<text x="{x}" y="{y}" font-size="15" font-family="{FONT}" xml:space="preserve">'
            f'<tspan fill="{EMERALD}">{escape(who)}</tspan>'
            f'<tspan fill="{MUTED}">{tail}</tspan>'
            f'<tspan fill="{TEXT}">{escape(cmd)}</tspan></text>')


def num(x):
    return f"{x:.4f}".rstrip("0").rstrip(".")


def game(x0, y0, w, weeks):
    """Space shooter on the contribution grid. Every animation shares one
    duration T and repeats forever, so the whole game loops in sync."""
    weeks = weeks[-53:]
    mx = max([c for wk in weeks for c in wk] + [1])
    cell, gap = 11, 3
    pitch = cell + gap
    gw = len(weeks) * pitch - gap
    gx = x0 + (w - gw) / 2
    gy = y0 + 22
    ship_y = gy + 7 * pitch + 46
    out = []

    # starfield
    rnd = random.Random(42)
    for _ in range(70):
        sx, sy = x0 + rnd.random() * w, y0 + 6 + rnd.random() * (ship_y - y0 + 10)
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{rnd.choice([0.6, 0.8, 1.1])}" '
                   f'fill="#ffffff" fill-opacity="{rnd.uniform(0.2, 0.7):.2f}"/>')

    # targets: every contribution square that is NOT part of the name,
    # swept column by column, bottom row first
    mask = banner_mask(len(weeks))
    targets = []
    for wi, wk in enumerate(weeks):
        for di in reversed(range(len(wk))):
            if wk[di] > 0 and (wi, di) not in mask:
                targets.append((wi, di))
    kill_at = {tg: 0.6 + i * SHOT_EVERY for i, tg in enumerate(targets)}
    reveal = 0.6 + len(targets) * SHOT_EVERY + 0.4      # name starts lighting up
    wipe = 0.02                                          # per-column delay of the reveal
    T = reveal + len(weeks) * wipe + HOLD + 0.8
    D = f'dur="{num(T)}s" repeatCount="indefinite"'

    def kt(t):
        return num(min(max(t / T, 0), 1))

    # cells (+ a small burst where each one is hit)
    for wi, wk in enumerate(weeks):
        for di, cnt in enumerate(wk):
            cx, cy = gx + wi * pitch, gy + di * pitch
            if cnt == 0 or (wi, di) in mask:
                # empty or name squares are never shot; empty ones dim during the reveal
                fill = HEAT[0] if cnt == 0 else HEAT[min(4, 1 + int(3 * cnt / mx))]
                out.append(
                    f'<rect x="{cx:.1f}" y="{cy}" width="{cell}" height="{cell}" rx="2" fill="{fill}">'
                    f'<animate attributeName="opacity" {D} values="1;1;0.35;0.35;1" '
                    f'keyTimes="0;{kt(reveal)};{kt(reveal + 0.5)};{kt(T - 0.4)};1"/></rect>')
                continue
            lvl = min(4, 1 + int(3 * cnt / mx))
            t = kill_at[(wi, di)]
            out.append(
                f'<rect x="{cx:.1f}" y="{cy}" width="{cell}" height="{cell}" rx="2" fill="{HEAT[lvl]}">'
                f'<animate attributeName="opacity" {D} values="1;1;0;0;1" '
                f'keyTimes="0;{kt(t)};{kt(t + 0.04)};{kt(T - 0.4)};1"/></rect>')
            out.append(
                f'<circle cx="{cx + cell / 2:.1f}" cy="{cy + cell / 2}" r="0" fill="none" stroke="{TOPAZ}" '
                f'stroke-width="1.5" opacity="0">'
                f'<animate attributeName="r" {D} values="0;0;9;9" keyTimes="0;{kt(t)};{kt(t + 0.25)};1"/>'
                f'<animate attributeName="opacity" {D} values="0;1;0;0" '
                f'keyTimes="0;{kt(t)};{kt(t + 0.25)};1"/></circle>')

    # the name lights up, wiping left to right, then holds
    for (wi, di) in sorted(mask):
        cx, cy = gx + wi * pitch, gy + di * pitch
        t0 = reveal + wi * wipe
        out.append(
            f'<rect x="{cx - 1:.1f}" y="{cy - 1}" width="{cell + 2}" height="{cell + 2}" rx="3" fill="{EMERALD}" '
            f'opacity="0" filter="url(#namegl)">'
            f'<animate attributeName="opacity" {D} values="0;0;1;1;0;0" '
            f'keyTimes="0;{kt(t0)};{kt(t0 + 0.25)};{kt(T - 0.8)};{kt(T - 0.4)};1"/></rect>')

    # one bullet per shot
    for (wi, di) in targets:
        t = kill_at[(wi, di)]
        bx = gx + wi * pitch + cell / 2
        ty = gy + di * pitch + cell
        out.append(
            f'<rect x="{bx - 1:.1f}" y="{ship_y - 14}" width="2" height="7" rx="1" fill="{EMERALD}" opacity="0">'
            f'<animate attributeName="y" {D} values="{ship_y - 14};{ship_y - 14};{ty};{ty}" '
            f'keyTimes="0;{kt(t - 0.12)};{kt(t)};1"/>'
            f'<animate attributeName="opacity" {D} values="0;1;0" '
            f'keyTimes="0;{kt(t - 0.12)};{kt(t)}" calcMode="discrete"/></rect>')

    # ship follows the sweep
    xs, ks = [gx + cell / 2], ["0"]
    for (wi, di) in targets:
        x = gx + wi * pitch + cell / 2
        if x != xs[-1]:
            xs.append(x)
            ks.append(kt(kill_at[(wi, di)] - 0.1))
    xs += [xs[-1], gx + cell / 2]
    ks += [kt(T - 0.6), "1"]
    out.append(
        f'<g><animateTransform attributeName="transform" type="translate" {D} '
        f'values="{";".join(f"{x:.1f} 0" for x in xs)}" keyTimes="{";".join(ks)}"/>'
        f'<path d="M0 {ship_y - 9} L7 {ship_y + 6} L0 {ship_y + 2} L-7 {ship_y + 6} Z" fill="{SAPPHIRE}"/>'
        f'<rect x="-1.5" y="{ship_y + 6}" width="3" height="4" fill="{TOPAZ}">'
        f'<animate attributeName="height" values="2;6;2" dur="0.3s" repeatCount="indefinite"/></rect></g>')
    return out, ship_y + 22


def build(d):
    W, P = 880, 32
    out = []
    y = 36 + 40
    # neofetch
    out.append(prompt(P, y, "neofetch", full=True))
    iy = y + 40
    out.append(text(P, iy, NAME, BRIGHT, 22, 700))
    out.append(f'<rect x="{P}" y="{iy + 14}" width="{W - 2 * P}" height="1" fill="{LINE}"/>')
    iy += 44
    for i, (k, v) in enumerate(INFO):
        out.append(text(P, iy, k, GEMS[i % len(GEMS)]))
        out.append(text(P + 150, iy, v.format(contrib=f'{d["contrib"]:,}')))
        iy += 25
    for i, c in enumerate(GEMS):
        out.append(f'<rect x="{P + i * 32}" y="{iy - 4}" width="26" height="14" fill="{c}"/>')
    y = iy + 50

    # about
    out.append(prompt(P, y, "cat about.txt"))
    y += 30
    out.append(text(P, y, ABOUT, "#c3cbe0", 16, font=SANS))
    w_about = len(ABOUT) * 8.3
    out.append(f'<circle cx="{P + w_about + 14:.0f}" cy="{y - 5}" r="5" fill="{EMERALD}">'
               f'<animate attributeName="opacity" values="1;0.35;1" dur="2s" repeatCount="indefinite"/></circle>')
    out.append(text(f"{P + w_about + 26:.0f}", y, "online", EMERALD, 14))
    y += 44

    # game, inside the window, right under the command
    out.append(prompt(P, y, "git log --graph --all"))
    y += 16
    top = y
    g, y_end = game(P, top, W - 2 * P, d["weeks"])
    out.append(f'<clipPath id="arena"><rect x="{P}" y="{top}" width="{W - 2 * P}" height="{y_end - top}" rx="8"/></clipPath>')
    out.append(f'<rect x="{P}" y="{top}" width="{W - 2 * P}" height="{y_end - top}" rx="8" fill="{PANEL}" stroke="{LINE}"/>')
    out.append('<g clip-path="url(#arena)">\n' + "\n".join(g) + "\n</g>")
    y = y_end + 40

    # cursor
    out.append(prompt(P, y, ""))
    out.append(f'<rect x="{P + 40}" y="{y - 14}" width="9" height="18" fill="{EMERALD}">'
               f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" '
               f'repeatCount="indefinite"/></rect>')
    H = y + 30

    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{escape(NAME)}: terminal profile with a space-shooter game played on my contribution graph">',
        f'<defs><radialGradient id="glow" cx="85%" cy="0%" r="70%"><stop offset="0" stop-color="{AMETHYST}" '
        f'stop-opacity="0.16"/><stop offset="1" stop-color="{AMETHYST}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="glow2" cx="0%" cy="100%" r="60%"><stop offset="0" stop-color="{EMERALD}" '
        f'stop-opacity="0.10"/><stop offset="1" stop-color="{EMERALD}" stop-opacity="0"/></radialGradient>'
        f'<filter id="namegl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur in="SourceGraphic" '
        f'stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>'
        f'</filter></defs>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{BG}" stroke="{LINE}"/>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="url(#glow)"/>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="url(#glow2)"/>',
        f'<path d="M0.5 36 V12.5 a12 12 0 0 1 12 -12 H{W - 12.5} a12 12 0 0 1 12 12 V36 Z" fill="{BAR}"/>',
        f'<rect x="0" y="36" width="{W}" height="1" fill="{LINE}"/>',
        f'<circle cx="22" cy="18" r="6" fill="#f87171"/><circle cx="42" cy="18" r="6" fill="#fbbf24"/>'
        f'<circle cx="62" cy="18" r="6" fill="{EMERALD}"/>',
        text(W / 2, 22, f"{USER}@github: ~", MUTED, 12, anchor="middle"),
    ]
    return "\n".join(head + out + ["</svg>"])


def button(label, color, path):
    w = len(label) * 8.4 + 34
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="40" viewBox="0 0 {w:.0f} 40">'
           f'<rect x="0.5" y="0.5" width="{w - 1:.0f}" height="39" rx="8" fill="{BG}" stroke="{color}"/>'
           f'{text(w / 2, 25, label, color, 14, anchor="middle")}</svg>')
    (ROOT / "assets" / path).write_text(svg)


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(live_data()))
    button("✉ " + CONTACT, EMERALD, "btn-email.svg")
    button("github.com/" + USER, "#c3cbe0", "btn-github.svg")
    print("wrote", OUT)
