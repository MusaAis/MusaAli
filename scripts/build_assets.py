"""Generate the favicon, Apple touch icon and social preview image (needs Pillow).

    pip install -r requirements-dev.txt
    python scripts/build_assets.py

Outputs (committed, so the site build needs no Pillow):
    static/assets/favicon.png            256x256 monogram
    static/assets/apple-touch-icon.png   180x180 monogram
    static/assets/og.png                 1200x630 link-preview card
"""
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parent.parent
A = R / 'static/assets'
F400, F600 = R / 'scripts/fonts/Inter-400.ttf', R / 'scripts/fonts/Inter-600.ttf'
BG, PANEL, TEXT, MUTED, ACCENT = '#0E0E10', '#151518', '#F2F0EA', '#9A968B', '#F0A030'

def font(path, size):
    return ImageFont.truetype(str(path), size)

def monogram(size):
    s = 4  # draw large, then downsample for smooth edges
    im = Image.new('RGB', (size * s, size * s), BG)
    d = ImageDraw.Draw(im)
    f = font(F600, int(size * s * 0.66))
    d.text((size * s / 2, size * s / 2), 'M', font=f, fill=ACCENT, anchor='mm')
    return im.resize((size, size), Image.LANCZOS)

def circle_portrait(diameter):
    src = Image.open(A / 'portrait.jpg').convert('RGB')          # 1200x1600, head and shoulders in the upper part
    box = (210, 120, 1110, 1020)                                # 900x900 square around the face
    sq = src.crop(box).resize((diameter, diameter), Image.LANCZOS)
    mask = Image.new('L', (diameter * 4, diameter * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter * 4 - 1, diameter * 4 - 1), fill=255)
    out = Image.new('RGBA', (diameter, diameter))
    out.paste(sq, (0, 0), mask.resize((diameter, diameter), Image.LANCZOS))
    return out

def og():
    W, H = 1200, 630
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 12, H), fill=ACCENT)
    # portrait with an accent ring on the right
    dia = 400
    px, py = W - dia - 90, (H - dia) // 2
    ring = Image.new('RGBA', (dia + 24, dia + 24), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, dia + 23, dia + 23), outline=ACCENT, width=6)
    im.paste(ring, (px - 12, py - 12), ring)
    p = circle_portrait(dia)
    im.paste(p, (px, py), p)
    # text block
    x = 80
    d.text((x, 118), 'FULL-STACK  ·  AI AGENTS  ·  WEB3', font=font(F600, 24), fill=ACCENT)
    d.text((x, 160), 'Musa Ali', font=font(F600, 104), fill=TEXT)
    tag = 'I build autonomous AI agents that handle money safely.'
    y = 300
    for line in textwrap.wrap(tag, 30):
        d.text((x, y), line, font=font(F400, 40), fill=MUTED)
        y += 54
    d.text((x, H - 96), 'musaali.vercel.app', font=font(F600, 30), fill=TEXT)
    return im

if __name__ == '__main__':
    monogram(256).save(A / 'favicon.png', optimize=True)
    monogram(180).save(A / 'apple-touch-icon.png', optimize=True)
    og().save(A / 'og.png', optimize=True)
    for n in ('favicon.png', 'apple-touch-icon.png', 'og.png'):
        im = Image.open(A / n)
        print(n, im.size, (A / n).stat().st_size, 'bytes')
