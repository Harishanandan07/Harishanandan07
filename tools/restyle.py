"""Swap the README pictures, resize the cards and apply the samurai polish.

Run: python tools/tint.py && python tools/restyle.py
Reads the original cards from commit 0c668e8 (so it can be re-run safely) and writes art/:
  banner     1280x320 -> 1200x400, red samurai where the faded 匠 kanji was
  portrait    420x600 ->  340x440, Sekiro, samurai wording (tools/glyphs.json)
  project-1/4/5  1280x304 -> 1000x244, red-outlined tilted kanji, brush mark under the title
  colophon   red brush stroke instead of the soft white glow
The extra room comes from widening the canvas (background colour filled in), so no
existing text or artwork is cut off. Palette: sumi ink, washi paper, shu vermilion, kintsugi gold, ash; animated grain.

Output files carry a -vN suffix: GitHub serves README images from a cache that ignores
?v= query strings, so a changed image needs a new file name to show up. Bump V (and the
names in README.md) when you change them again.
"""
import base64
import json
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
art = root / "art"
BASE = "0c668e8"  # last commit with the original, unmodified cards
V = "v9"
RED = "#e0262f"
BONE = "#f2f0ec"
GLYPHS = json.loads((root / "tools" / "glyphs.json").read_text(encoding="utf-8"))


def original(name):
    return subprocess.run(["git", "show", f"{BASE}:art/{name}"], cwd=root, capture_output=True, check=True).stdout.decode("utf-8")


def jpg(name):
    return "data:image/jpeg;base64," + base64.b64encode((art / "source" / f"{name}.jpg").read_bytes()).decode()


def sub1(pattern, repl, s, count=1):
    out, n = re.subn(pattern, repl, s, count=count)
    if n == 0:
        raise SystemExit(f"pattern not found: {pattern}")
    return out


def rep1(s, a, b):
    if a not in s:
        raise SystemExit(f"text not found: {a[:80]}")
    return s.replace(a, b, 1)


def big_paths(s):
    """Long path data (set text and artwork) after the stylesheet, in document order."""
    body = s.index("</style>")
    return [m for m in re.finditer(r'<path d="([^"]{60,})"', s) if m.start() > body]


def bbox(d):
    nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", d)]
    xs, ys = nums[0::2], nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)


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


# The red brush stroke behind HARISH in the banner, reused on the cards and footer.
_banner = original("banner.svg")
BRUSH_FILTER = re.search(r'(?s)<filter id="brush".*?</filter>', _banner).group(0)
BRUSH_D = next(m.group(1) for m in big_paths(_banner) if 'filter="url(#brush)"' in _banner[m.start():m.start() + len(m.group(0)) + 80])
BX1, BY1, BX2, BY2 = bbox(BRUSH_D)


def brush(x1, y1, x2, y2, opacity=0.9):
    sx, sy = (x2 - x1) / (BX2 - BX1), (y2 - y1) / (BY2 - BY1)
    tx, ty = x1 - BX1 * sx, y1 - BY1 * sy
    return (f'<path d="{BRUSH_D}" fill="{RED}" opacity="{opacity}" filter="url(#brush)" '
            f'transform="translate({tx:.2f} {ty:.2f}) scale({sx:.4f} {sy:.4f})"/>')


def add_brush_filter(s):
    return s if 'id="brush"' in s else rep1(s, "<defs>", "<defs>" + BRUSH_FILTER)


# --- palette: sumi ink, washi paper, shu vermilion, kintsugi gold, ash ---------------
INK, PAPER, SHU, GOLD, ASH = "#0a0908", "#f3ebdd", "#e8442f", "#d4af37", "#a0958a"
PALETTE = {
    "#060409": INK, "#070707": INK, "#0b0b0b": INK,
    "#0a0303": "#0c0a09", "#0f0606": "#121010", "#161212": "#151312",
    "#2a2626": "#2a2522", "#3b1a1b": "#352823",
    "#e0262f": SHU, "#3b6dff": GOLD, "#a68c87": GOLD,
    "#8a8484": ASH, "#d6d2cc": "#e0d6c4",
    "#f2f0ec": PAPER, "#f1ecf8": PAPER, "#f3edff": PAPER,
}
_PAT = re.compile("|".join(re.escape(k) for k in PALETTE), re.I)


def recolour(s):
    """Swap every old colour for the new palette (masks keep their pure white)."""
    return _PAT.sub(lambda m: PALETTE[m.group(0).lower()], s)


def animate_grain(s):
    """Film grain that flickers: step the noise seed a few times a second."""
    return sub1(
        r'(<filter id="grain"[^>]*>\s*<feTurbulence[^>]*?)\s*/>',
        r'\1><animate attributeName="seed" values="11;23;37;52;68" dur="0.6s" calcMode="discrete" repeatCount="indefinite"/></feTurbulence>',
        s,
    )


def finish(s):
    return animate_grain(recolour(s))


# --- banner ----------------------------------------------------------------------------
s = _banner
s = sub1(r'(?s)<g class="breathe">.*?</g>', "", s)  # the faded 匠 kanji
x, y, w, h = 915, 56, 300, 242
s = rep1(
    s,
    '<rect x="36" y="24" width="1208" height="272" fill="none" stroke="#2a2626" stroke-width="1"/>',
    f'''<clipPath id="pic"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>
<g clip-path="url(#pic)"><image href="{jpg("banner")}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>
<rect x="{x + 5}" y="{y + 5}" width="{w - 10}" height="{h - 10}" fill="none" stroke="#070707" stroke-width="1.5" opacity="0.7"/></g>
<rect x="{x - 2}" y="{y - 2}" width="{w + 4}" height="{h + 4}" fill="none" stroke="{BONE}" stroke-width="3" filter="url(#rough)"/>
<rect x="36" y="24" width="1208" height="272" fill="none" stroke="#2a2626" stroke-width="1"/>''',
)
# grow the frame into the 1200x400 height; top row up, GitHub link down under the picture,
# the stack line stays right under FULL-STACK DEVELOPER
s = s.replace('x="36" y="24" width="1208" height="272"', 'x="36" y="-14" width="1208" height="350"')
for a, b in (("M36 38V24H50", "M36 0V-14H50"), ("M1244 38V24H1230", "M1244 0V-14H1230"),
             ("M36 282V296H50", "M36 322V336H50"), ("M1244 282V296H1230", "M1244 322V336H1230")):
    s = rep1(s, a, b)
s = re.sub(r'(<text x="\d+") y="66"', r'\1 y="26"', s)
s = sub1(r'(<text x="1215") y="274"', r'\1 y="316"', s)
# a slow ember glow behind HARISH
EMBER = (
    '<defs><radialGradient id="ember" cx="50%" cy="50%" r="50%">'
    '<stop offset="0" stop-color="#e0262f" stop-opacity="0.55"/><stop offset="1" stop-color="#e0262f" stop-opacity="0"/>'
    '</radialGradient></defs>'
    '<ellipse cx="350" cy="150" rx="360" ry="95" fill="url(#ember)" opacity="0.35">'
    '<animate attributeName="opacity" values="0.2;0.45;0.28;0.4;0.2" dur="7s" repeatCount="indefinite"/></ellipse>'
)
s = rep1(s, f'<path d="{BRUSH_D}"', EMBER + f'<path d="{BRUSH_D}"')
s = resize(s, 1280, 320, 1200, 400, "#070707")
(art / f"banner-{V}.svg").write_text(finish(s), encoding="utf-8")

# --- portrait --------------------------------------------------------------------------
s = original("portrait.svg")
s = sub1(r'<image [^>]*x="34" y="74" width="352" height="352"[^>]*/>',
         f'<image href="{jpg("portrait")}" x="34" y="74" width="352" height="352" preserveAspectRatio="xMidYMid slice"/>', s)
p = big_paths(s)
# 0 SORCERER FILE, 2+3 特級 seal, 7 GRADE · SPECIAL  ->  SAMURAI FILE, 侍, CLASS · RONIN
s = s.replace(p[7].group(1), GLYPHS["rank"]).replace(p[3].group(1), "").replace(p[2].group(1), GLYPHS["seal"]).replace(p[0].group(1), GLYPHS["file"])
s = s.replace('<path d="" fill="#ff2a3d"/>', "")
# one red, bone instead of pink
for a in ("#ff2a3d", "#b0101c"):
    s = s.replace(a, RED)
s = s.replace("#f2a29a", BONE)
s = resize(s, 420, 600, 340, 440, "#060409")
(art / f"portrait-{V}.svg").write_text(finish(s), encoding="utf-8")

# --- project cards ---------------------------------------------------------------------
for n in (1, 4, 5):
    s = add_brush_filter(original(f"project-{n}.svg"))
    # big kanji: tilt it and give the outline copy a red stroke
    s = re.sub(r'<g transform="translate\((\d+),152\) scale\(\.86\)', r'<g transform="rotate(-6 \1 152) translate(\1,152) scale(.86)', s)
    s = rep1(s, 'stroke="#f2f0ec" stroke-width="1" opacity="0.22"', f'stroke="#d4af37" stroke-width="1.4" opacity="0.5"')  # kintsugi gold
    # brush mark behind the lower half of the title
    t = re.search(r'<g transform="translate\(0,-35\)">\s*<path d="([^"]+)" fill="#f2f0ec" filter="url\(#rough\)"', s)
    if t:
        x1, y1, x2, y2 = bbox(t.group(1))
    else:  # title set as live text: estimate its box from the font size
        t = re.search(r'<g transform="translate\(0,-35\)">\s*<text x="([\d.]+)" y="([\d.]+)"[^>]*font-size="([\d.]+)"[^>]*>([^<]+)<', s)
        tx_, ty_, fs, txt = float(t.group(1)), float(t.group(2)), float(t.group(3)), t.group(4)
        x1, y1, x2, y2 = tx_, ty_ - 0.72 * fs, tx_ + 0.7 * fs * len(txt), ty_
    mark = f'<g transform="translate(0,-35)">{brush(x1 - 10, y1 + (y2 - y1) * 0.55, x2 + 22, y2 + 9, 0.85)}</g>'
    s = s[: t.start()] + mark + s[t.start():]
    s = resize(s, 1280, 304, 1000, 244, "#070707")
    (art / f"project-{n}-{V}.svg").write_text(finish(s), encoding="utf-8")

# --- colophon --------------------------------------------------------------------------
s = add_brush_filter(original("colophon.svg"))
s = rep1(s, '<circle cx="640" cy="136" r="90" fill="url(#core)" filter="url(#glow)" opacity="0.35" class="flicker"/>', "")
t = next(m for m in big_paths(s) if s[m.end():m.end() + 60].lstrip('"').startswith(' fill="#f2f0ec" filter="url(#rough)"'))
x1, y1, x2, y2 = bbox(t.group(1))
s = s[: t.start()] + brush(x1 - 14, y1 - 4, x2 + 16, y2 + 10, 0.8) + s[t.start():]
(art / f"colophon-{V}.svg").write_text(finish(s), encoding="utf-8")

print(f"wrote banner, portrait, project 1/4/5 and colophon as -{V}")
