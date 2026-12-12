"""Swap the README pictures and resize the cards, starting from the committed design.

Output files carry a -vN suffix: GitHub serves README images from a cache that ignores
?v= query strings, so a changed image needs a new file name to show up. Bump the suffix
(here and in README.md) when you change them again.

Run: python tools/tint.py && python tools/restyle.py
Reads the original cards from commit 0c668e8 (so it can be re-run safely) and writes art/:
  banner.svg     1280x320 -> 1200x400, red samurai added where the faded 匠 kanji was
  portrait.svg    420x600 ->  340x440, picture swapped for Sekiro
  project-1/4/5  1280x304 -> 1000x244
The extra room comes from widening the canvas (background colour filled in), so no
existing text or artwork is cut off.
"""
import base64
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
art = root / "art"
BASE = "0c668e8"  # last commit with the original, unmodified cards


def original(name):
    return subprocess.run(["git", "show", f"{BASE}:art/{name}"], cwd=root, capture_output=True, check=True).stdout.decode("utf-8")


def jpg(name):
    return "data:image/jpeg;base64," + base64.b64encode((art / "source" / f"{name}.jpg").read_bytes()).decode()


def sub1(pattern, repl, s, count=1):
    out, n = re.subn(pattern, repl, s, count=count)
    if n == 0:
        raise SystemExit(f"pattern not found: {pattern}")
    return out


def resize(s, w0, h0, w1, h1, bg):
    """Fit the w0 x h0 design into a w1 x h1 card by growing the canvas on one axis."""
    if w1 / h1 > w0 / h0:  # target is wider: grow width
        vw, vh = h0 * w1 / h1, h0
    else:  # target is taller: grow height
        vw, vh = w0, w0 * h1 / w1
    vx, vy = -(vw - w0) / 2, -(vh - h0) / 2
    box = f"{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}"
    s = sub1(rf'width="{w0}" height="{h0}" viewBox="0 0 {w0} {h0}"', f'width="{w1}" height="{h1}" viewBox="{box}"', s)
    # full-bleed rects (background, glow, grain) follow the new canvas
    s = s.replace(f'<rect width="{w0}" height="{h0}"', f'<rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}"')
    # paint the new margin with the background colour first
    s = sub1(r"(</style>)", rf'\1<rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" fill="{bg}"/>', s)
    return s


# --- banner ----------------------------------------------------------------------------
s = original("banner.svg")
# drop the faded 匠 kanji
s = sub1(r'(?s)<g class="breathe">.*?</g>', "", s, count=1) if '<g class="breathe">' in s else s
# the red samurai, in a rough frame, where the kanji was
x, y, w, h = 915, 44, 300, 252
s = sub1(
    r'(<rect x="36" y="24" width="1208" height="272" fill="none" stroke="#2a2626" stroke-width="1"/>)',
    rf'''<clipPath id="pic"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>
<g clip-path="url(#pic)"><image href="{jpg("banner")}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/></g>
<rect x="{x - 2}" y="{y - 2}" width="{w + 4}" height="{h + 4}" fill="none" stroke="#f2f0ec" stroke-width="3" filter="url(#rough)"/>
<rect x="{x + w - 30}" y="{y + h - 30}" width="22" height="22" fill="#e0262f" filter="url(#rough)"/>
\1''',
    s,
)
# use the extra height of the 1200x400 card: grow the frame, push the top and bottom
# text rows outwards, which leaves room for a bigger picture
s = s.replace('x="36" y="24" width="1208" height="272"', 'x="36" y="-14" width="1208" height="350"')
for a, b in (("M36 38V24H50", "M36 0V-14H50"), ("M1244 38V24H1230", "M1244 0V-14H1230"),
             ("M36 282V296H50", "M36 322V336H50"), ("M1244 282V296H1230", "M1244 322V336H1230")):
    s = sub1(re.escape(a), b, s)
s = re.sub(r'(<text x="\d+") y="66"', r'\1 y="26"', s)
s = re.sub(r'(<text x="\d+") y="274"', r'\1 y="314"', s)
s = resize(s, 1280, 320, 1200, 400, "#070707")
(art / "banner-v8.svg").write_text(s, encoding="utf-8")

# --- portrait --------------------------------------------------------------------------
s = original("portrait.svg")
s = sub1(r'<image [^>]*x="34" y="74" width="352" height="352"[^>]*/>',
         f'<image href="{jpg("portrait")}" x="34" y="74" width="352" height="352" preserveAspectRatio="xMidYMid slice"/>', s)
s = resize(s, 420, 600, 340, 440, "#060409")
(art / "portrait-v7.svg").write_text(s, encoding="utf-8")

# --- project cards ---------------------------------------------------------------------
for n in (1, 4, 5):
    s = original(f"project-{n}.svg")
    s = resize(s, 1280, 304, 1000, 244, "#070707")
    (art / f"project-{n}-v7.svg").write_text(s, encoding="utf-8")

print("banner, portrait and project 1/4/5 rewritten")
