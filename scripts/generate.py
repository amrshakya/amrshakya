#!/usr/bin/env python3
"""Build assets/terminal.svg: the terminal-style profile card.

Runs in GitHub Actions (daily) with GITHUB_TOKEN to pull live numbers:
yearly contribution total. Without a token it falls back to the defaults below.
The contact button text comes from the CONTACT_EMAIL environment variable
(set it as a repository variable in GitHub; see the README notes).
"""
import json, os, pathlib, urllib.request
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

# ---- jewel palette ---------------------------------------------------------
BG, BAR, LINE, PANEL = "#0a0e17", "#111827", "#263045", "#070a12"
TEXT, MUTED, BRIGHT = "#d6deeb", "#8b93a7", "#f8fafc"
EMERALD, TEAL, SAPPHIRE, AMETHYST, ROSE, TOPAZ = (
    "#34d399", "#2dd4bf", "#60a5fa", "#a78bfa", "#f472b6", "#fbbf24")
GEMS = [EMERALD, TEAL, SAPPHIRE, AMETHYST, ROSE, TOPAZ, EMERALD]
FONT = "'JetBrains Mono','SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("Authorization", f"bearer {TOKEN}")
    req.add_header("User-Agent", "profile-terminal")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def live_data():
    data = {"repos": 9, "contrib": 2646}
    if not TOKEN:
        return data
    try:
        q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
              totalContributions}}}}"""
        cal = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})
        cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        data["contrib"] = cal["totalContributions"]
    except Exception as e:  # keep the default look rather than failing the build
        print("live data failed, using defaults:", e)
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


def build(d):
    W, P = 880, 32
    out = []
    y = 36 + 40
    # neofetch
    out.append(prompt(P, y, "neofetch", full=True))
    y += 22
    ix = P
    iy = y + 18
    out.append(text(ix, iy, NAME, BRIGHT, 22, 700))
    out.append(f'<rect x="{ix}" y="{iy + 14}" width="{W - ix - P}" height="1" fill="{LINE}"/>')
    iy += 44
    for i, (k, v) in enumerate(INFO):
        v = v.format(repos=d["repos"], contrib=f'{d["contrib"]:,}')
        out.append(text(ix, iy, k, GEMS[i]))
        out.append(text(ix + 150, iy, v))
        iy += 25
    for i, c in enumerate([EMERALD, TEAL, SAPPHIRE, AMETHYST, ROSE, TOPAZ]):
        out.append(f'<rect x="{ix + i * 32}" y="{iy - 4}" width="26" height="14" fill="{c}"/>')
    y = iy + 10 + 40

    # about
    out.append(prompt(P, y, "cat about.txt"))
    y += 30
    out.append(text(P, y, ABOUT, "#c3cbe0", 16, font=SANS))
    w_about = len(ABOUT) * 8.3
    out.append(f'<circle cx="{P + w_about + 14:.0f}" cy="{y - 5}" r="5" fill="{EMERALD}">'
               f'<animate attributeName="opacity" values="1;0.35;1" dur="2s" repeatCount="indefinite"/></circle>')
    out.append(text(f"{P + w_about + 26:.0f}", y, "online", EMERALD, 14))
    y += 44

    # hand-off to the game image that sits right under this card
    out.append(prompt(P, y, "git log --graph --all"))
    y += 28
    out.append(text(P, y, "launching contribution invaders ↓", MUTED, 14))
    y += 36
    out.append(prompt(P, y, ""))
    out.append(f'<rect x="{P + 40}" y="{y - 14}" width="9" height="18" fill="{EMERALD}">'
               f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" '
               f'repeatCount="indefinite"/></rect>')
    H = y + 32

    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{escape(NAME)}: terminal profile">',
        f'<defs><radialGradient id="glow" cx="85%" cy="0%" r="70%"><stop offset="0" stop-color="{AMETHYST}" '
        f'stop-opacity="0.16"/><stop offset="1" stop-color="{AMETHYST}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="glow2" cx="0%" cy="100%" r="60%"><stop offset="0" stop-color="{EMERALD}" '
        f'stop-opacity="0.10"/><stop offset="1" stop-color="{EMERALD}" stop-opacity="0"/></radialGradient></defs>',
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
