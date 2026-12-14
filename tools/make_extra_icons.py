#!/usr/bin/env python3
"""Icons the reference rulebooks do not supply as artwork, made for this book from files already in the repository.

  green die       assets/icons/ast-0136-green-dice.png: the cube of the blue die icon (AST-0053) recoloured to the
                  green of the dodge dice, its numeral replaced by the dodge mark of AST-0062. The printed cards show
                  dodge dice by the dodge icon alone, so no green cube exists as artwork.
  enemy icons     assets/icons/ast-0067-enemy-icon-pwa-*.png: the Painted World icons of the print-and-play deck
                  (pnp/encounters/icons/), given the thin ring the other enemy icons carry.
                  assets/icons/ast-0067-enemy-icon-core-*.png: the six 2017 core icons (ast-0067-enemy-icon-2017-*),
                  darkened and set on the same disc and ring.
  skull, leap     assets/icons/ast-0033-aggro-target-skull.png and ast-0033-leap.png: the two small marks cut out
                  of the movement icon diagram (AST-0033), where the reference rulebook prints them.
  ring            ring(path) adds that ring to any disc icon; the Darkroot icons, cut from cards that are not in the
                  repository, were finished with it (see 22_asset_extraction_log.md, AST-0067.7 to .13).

Run: python3 tools/make_extra_icons.py
"""
import pathlib, sys
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
ICONS = ROOT / 'assets/icons'
CREAM = (236, 227, 206)
GREEN = (58, 158, 92)
RING = (168, 142, 88)


def green_die():
    cube = Image.open(ICONS / 'ast-0053-blue-dice.png').convert('RGBA')
    w, h = cube.size
    px = cube.load()
    out = Image.new('RGBA', cube.size, (0, 0, 0, 0)); op = out.load()
    cx, cy = w / 2, h / 2
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            centre = abs(x - cx) < w * 0.31 and h * 0.14 < y < h * 0.77
            if centre:
                op[x, y] = GREEN + (255,)                  # the numeral is a hole in the cube: it is filled
            elif a:
                op[x, y] = GREEN + (a,)                    # the corner ticks, holes too, stay open
    # the dodge mark: the dark figure of the dodge icon without its number
    dodge = Image.open(ICONS / 'ast-0062-dodge.png').convert('RGBA')
    dw, dh = dodge.size
    fig = Image.new('L', dodge.size, 0); fp = fig.load(); dp = dodge.load()
    for y in range(dh):
        for x in range(dw):
            r, g, b, a = dp[x, y]
            in_number = x > dw * 0.60 and y < dh * 0.52
            if a > 128 and max(r, g, b) < 90 and not in_number and dw * 0.08 < x < dw * 0.84 and dh * 0.26 < y < dh * 0.88:
                fp[x, y] = 255
    fig = fig.crop(fig.getbbox())
    big = fig.resize((fig.width * 4, fig.height * 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5)).point(lambda v: 255 if v > 112 else 0).filter(ImageFilter.GaussianBlur(1.5))
    tw = int(w * 0.56); th = round(big.height * tw / big.width)
    mark = big.resize((tw, th), Image.LANCZOS)
    layer = Image.new('RGBA', cube.size, CREAM + (0,)); layer.putalpha(Image.new('L', cube.size, 0))
    m = Image.new('L', cube.size, 0); m.paste(mark, ((w - tw) // 2, (h - th) // 2 + int(h * 0.02)))
    out.alpha_composite(Image.merge('RGBA', (*Image.new('RGB', cube.size, CREAM).split(), m)))
    out.save(ICONS / 'ast-0136-green-dice.png')
    return out.size


def satellites():
    """The skull (target: the character with the aggro token) and the leap mark, cut from the movement diagram."""
    im = Image.open(ICONS / 'ast-0033-enemy-movement-composite-symbol.png').convert('RGBA')
    w, h = im.size
    out = {}
    for name, (l, t, r, b) in {'aggro-target-skull': (0.66, 0.0, 1.0, 0.36), 'leap': (0.0, 0.66, 0.36, 1.0)}.items():
        c = im.crop((int(w * l), int(h * t), int(w * r), int(h * b)))
        # only the mark itself: the largest dark blob in the corner, with whatever lies inside its bounds
        m = Image.merge('RGBA', c.split()).convert('RGBA')
        dark = Image.eval(Image.composite(c.convert('L'), Image.new('L', c.size, 255), c.getchannel('A')), lambda v: 255 if v < 110 else 0)
        best = None; work = dark.copy(); wp = work.load()
        for y in range(0, work.height, 2):
            for x in range(0, work.width, 2):
                if wp[x, y] == 255:
                    ImageDraw.floodfill(work, (x, y), 128)
                    box = work.point(lambda v: 255 if v == 128 else 0).getbbox()
                    area = sum(work.point(lambda v: 1 if v == 128 else 0).tobytes())
                    if best is None or area > best[0]:
                        best = (area, box)
                    ImageDraw.floodfill(work, (x, y), 1); wp = work.load()
        l2, t2, r2, b2 = best[1]
        pad = 2
        c = c.crop((max(0, l2 - pad), max(0, t2 - pad), min(c.width, r2 + pad), min(c.height, b2 + pad)))
        c.save(ICONS / f'ast-0033-{name}.png'); out[name] = c.size
    return out


def ring(im, width=0.02):
    """A thin ring just inside the edge of a round icon, as the printed enemy icons carry."""
    im = im.convert('RGBA'); w, h = im.size; s = 4
    lay = Image.new('L', (w * s, h * s), 0)
    t = max(2, round(min(w, h) * width * s))
    ImageDraw.Draw(lay).ellipse((t // 2, t // 2, w * s - 1 - t // 2, h * s - 1 - t // 2), outline=255, width=t)
    lay = lay.resize((w, h), Image.LANCZOS)
    out = im.copy(); out.alpha_composite(Image.merge('RGBA', (*Image.new('RGB', (w, h), RING).split(), lay)))
    return out


def core_2017():
    """The six core-set enemy icons, cut from a 39 px key in the 2017 rulebook, print grey and without a ground.
    Each is set on the cream disc the other enemy icons have, its glyph darkened, and given the ring."""
    n = 0
    for p in sorted(ICONS.glob('ast-0067-enemy-icon-2017-*.png')):
        im = Image.open(p).convert('RGBA'); w, h = im.size; d = max(w, h); s = 2
        flat = Image.new('RGBA', (d, d), (232, 226, 208, 255)); flat.alpha_composite(im, ((d - w) // 2, (d - h) // 2))
        g = flat.convert('L').resize((d * s, d * s), Image.LANCZOS)
        lo, hi = 70, 205                                    # glyph greys go to ink, the pale ground to cream
        t = g.point(lambda v: 0 if v <= lo else 255 if v >= hi else int((v - lo) * 255 / (hi - lo)))
        # what is left of the printed ring, a grey arc near the rim, is cleared; ink that runs to the rim stays
        tp = t.load(); c = d * s / 2
        for y in range(d * s):
            for x in range(d * s):
                if tp[x, y] > 40 and (x - c) ** 2 + (y - c) ** 2 > (0.74 * c) ** 2:
                    tp[x, y] = 255
        out = Image.composite(Image.new('RGB', t.size, (232, 226, 208)), Image.new('RGB', t.size, (22, 20, 19)), t).convert('RGBA')
        m = Image.new('L', (d * s * 2, d * s * 2), 0); r = d * s * 0.90   # inside the printed gold ring
        ImageDraw.Draw(m).ellipse((d * s - r, d * s - r, d * s + r, d * s + r), fill=255)
        out.putalpha(m.resize((d * s, d * s), Image.LANCZOS))
        out = out.crop(out.getchannel('A').getbbox())
        ring(out).save(ICONS / p.name.replace('-2017-', '-core-')); n += 1
    return n


def painted_world():
    n = 0
    for p in sorted((ROOT / 'pnp/encounters/icons').glob('pwa-*.png')):
        im = Image.open(p).convert('RGBA'); im = im.crop(im.getchannel('A').getbbox())
        ring(im).save(ICONS / f'ast-0067-enemy-icon-{p.stem}.png'); n += 1
    return n


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'ring':          # ring <in.png> <out.png>
        ring(Image.open(sys.argv[2])).save(sys.argv[3])
    else:
        print('green die', green_die()); print('Painted World icons', painted_world()); print('marks', satellites()); print('core icons', core_2017())
