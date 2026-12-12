"""Crop and grade the README pictures.

Run: python tools/tint.py   (then: python tools/restyle.py)
Reads art/source/orig-*.jpg (kept local, see .gitignore) and writes:
  banner.jpg   - red/black brush samurai for the banner, colours kept (art: shugyosha)
  portrait.jpg - Sekiro for the profile card: gritty black and white, warm parts blood red
"""
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

src = Path(__file__).resolve().parent.parent / "art" / "source"


def noise(size, sigma, seed):
    rnd = random.Random(seed)
    n = Image.new("L", size)
    n.putdata([max(0, min(255, int(rnd.gauss(128, sigma)))) for _ in range(size[0] * size[1])])
    return n


def xerox(im, gamma, contrast, seed, sigma=46):
    """Harsh photocopy look: crushed mids, sharpened edges, heavy grain."""
    g = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    g = g.point(lambda v: int(255 * ((v / 255) ** gamma)))
    g = ImageEnhance.Contrast(g).enhance(contrast)
    g = g.filter(ImageFilter.UnsharpMask(3, 220, 2))
    return ImageChops.overlay(g, noise(g.size, sigma, seed))


def crop(file, box, size):
    return Image.open(src / file).convert("RGB").crop(box).resize(size, Image.LANCZOS)


# banner: keep the brush art's own red and black, add a touch of grain
banner = crop("orig-left.jpg", (0, 0, 735, 618), (600, 504))
banner = ImageChops.overlay(banner, Image.merge("RGB", [noise(banner.size, 22, 1)] * 3))
banner = ImageChops.multiply(banner, Image.new("RGB", banner.size, "#f3ebdd"))  # paper white -> bone
banner.save(src / "banner.jpg", quality=86, optimize=True)

# portrait: Sekiro, photocopied, with the warm (sword glow, armour trim) parts pushed to blood red
im = crop("orig-sekiro.jpg", (60, 0, 736, 676), (704, 704))
bw = ImageOps.colorize(xerox(im, 0.8, 1.35, 3), black="#050404", white="#f3ebdd")  # brighter, washi paper
r, g, b = im.split()
warm = ImageChops.subtract(r, b).point(lambda v: 0 if v < 85 else min(255, (v - 85) * 4))
warm = warm.filter(ImageFilter.GaussianBlur(1.2))
red = Image.new("RGB", im.size, "#e8442f")  # the cards' red
portrait = Image.composite(ImageChops.multiply(bw, red).point(lambda v: min(255, int(v * 1.25))), bw, warm)
portrait.save(src / "portrait.jpg", quality=84, optimize=True)

for n in ("banner", "portrait"):
    print(n, (src / f"{n}.jpg").stat().st_size // 1024, "KB")
