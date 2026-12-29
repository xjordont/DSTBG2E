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
  mended icons    mended(): the pale or untidy icons cut from the 2022 rulebook, made to stand on the parchment.
                  AST-0048 block, AST-0050 resist, AST-0021 trapped encounter and AST-0059 threat are drawn anew
                  on the measures of the originals (threat keeps its own numeral); AST-0030, 0063
                  and 0064 lose their stray specks; 0063, 0064 and 0066 lose their empty margin; 0066 is darkened.
                  The originals stand in the repository's history. A mended file carries a mark and is not mended twice.
  ring            ring(path) adds that ring to any disc icon; the Darkroot icons, cut from cards that are not in the
                  repository, were finished with it (see 22_asset_extraction_log.md, AST-0067.7 to .13).

Run: python3 tools/make_extra_icons.py
"""
import math, pathlib, sys
from PIL import Image, ImageDraw, ImageFilter
from PIL.PngImagePlugin import PngInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
ICONS = ROOT / 'assets/icons'
CREAM = (236, 227, 206)
GREEN = (58, 158, 92)
RING = (168, 142, 88)
GOLD, BROWN, DARK, IVORY = (122, 98, 43), (90, 68, 22), (58, 50, 43), (251, 246, 232)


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


def bezier(path, n=24):
    """[(x, y), (c1, c2, p), ...] made into points."""
    out = [path[0]]
    for c1, c2, p in path[1:]:
        a = out[-1]
        out += [tuple((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * c1[i] + 3 * (1 - t) * t * t * c2[i] + t ** 3 * p[i] for i in (0, 1)) for t in (k / n for k in range(1, n + 1))]
    return out


def drawn(size, layers, s=8):
    """Flat colours in shapes: layers of (colour, draw(ImageDraw, scale)), made s times too large and brought down."""
    out = Image.new('RGBA', size, layers[0][0] + (0,))
    for colour, paint in layers:
        m = Image.new('L', (size[0] * s, size[1] * s), 0); paint(ImageDraw.Draw(m), s)
        out.alpha_composite(Image.merge('RGBA', (*Image.new('RGB', size, colour).split(), m.resize(size, Image.LANCZOS))))
    return out


def block_icon():
    """The shield of the block dice: outline 0.08 of its height, ivory within, on the proportions of the original."""
    w, h = 144, 144; t = .08 * 138
    half = [(72, 3.5), ((86, 14), (92, 17), (103, 17.6)), ((116, 18.4), (128, 17.4), (140.5, 14.5)), ((141.5, 78), (126, 118), (72, 140.5))]
    right = bezier(half); outer = right + [(w - x, y) for x, y in reversed(right)]

    def inner(d, s):                                  # what is left within a line drawn along the edge
        P = [(x * s, y * s) for x, y in outer]; d.polygon(P, fill=255); r = t * s
        for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
            k = max(1, round(math.hypot(bx - ax, by - ay) / 3))
            for i in range(k): x, y = ax + (bx - ax) * i / k, ay + (by - ay) * i / k; d.ellipse((x - r, y - r, x + r, y + r), fill=0)
    return drawn((w, h), [(GOLD, lambda d, s: d.polygon([(x * s, y * s) for x, y in outer], fill=255)), (IVORY, inner)])


def resist_icon():
    """The ring of the resist dice: ivory within, the line 0.08 of the height and, as printed, fuller at the upper right."""
    box = (6, 5, 145, 144); t = .08 * 139; e = 2.4
    disc = lambda b: (lambda d, s: d.ellipse([v * s for v in b], fill=255))
    return drawn((151, 149), [(GOLD, disc(box)), (IVORY, disc((box[0] + t - e, box[1] + t + e, box[2] - t - e, box[3] - t + e)))])


def trap_icon():
    """Three spears, points up, on the measures of the original, in brown."""
    def spears(d, s):
        for c in (33.5, 104.5, 174.5):
            half = [(c, 12), ((c + 3, 20), (c + 6, 40), (c + 7.4, 52)), ((c + 8.6, 66), (c + 10.4, 84), (c + 11, 97)), ((c + 9, 101), (c + 6, 105), (c + 4, 107)), ((c + 4, 112), (c + 4, 200), (c + 3.6, 252))]
            P = bezier(half); P += [(2 * c - x, y) for x, y in reversed(P)]; d.polygon([(x * s, y * s) for x, y in P], fill=255)
            d.rounded_rectangle([v * s for v in (c - 22, 118, c + 22, 126)], 3 * s, fill=255)
    return drawn((210, 270), [(BROWN, spears)])


def threat_icon(im):
    """The threat dial of the dashboards: a ring, fuller at the upper right, pierced by a pin with a guard and a knob.
    Drawn on the measures of the original, in brown, ivory within; the numeral is the original's own."""
    w, h = im.size; px = im.load(); num = Image.new('L', (w, h), 0); np_ = num.load()
    for y in range(80, 156):
        for x in range(98, 148):
            r, g, b, a = px[x, y]
            if max(r, g, b) < 110 and max(r, g, b) - min(r, g, b) < 14: np_[x, y] = a

    def pin(d, s):
        def stroke(P, t):
            P = [(x * s, y * s) for x, y in P]; r = t * s / 2; d.line(P, fill=255, width=round(t * s), joint='curve')
            for x, y in (P[0], P[-1]): d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        stroke([(31, 217), (92, 157)], 8); stroke([(174, 79), (218, 31)], 8)
        stroke(bezier([(57, 148), ((60, 172), (76, 188), (104, 191))]), 7)
        d.ellipse([v * s for v in (78, 145, 104, 170)], fill=255); d.ellipse([v * s for v in (163, 70, 183, 90)], fill=255)
    disc = lambda b: (lambda d, s: d.ellipse([v * s for v in b], fill=255))
    out = drawn((w, h), [(BROWN, disc((36, 37, 211, 212))), (IVORY, disc((43, 52, 193, 204))), (BROWN, pin)])
    out.alpha_composite(Image.merge('RGBA', (*Image.new('RGB', (w, h), (35, 31, 32)).split(), num))); return out


def tidy(im, box=None, clear=()):
    """The icon within box, a clear margin of three pixels round it, without what lies in the rectangles of clear."""
    im = im.convert('RGBA')
    for r in clear: im.paste((0, 0, 0, 0), r)
    return im.crop(box) if box else im


def darker(im):
    """The stagger mark, its stone kept, brought from grey to the dark brown of the walls."""
    px = im.load()
    for y in range(im.height):                        # the pale haze round the shield would turn to soot: it goes first
        for x in range(im.width):
            r, g, b, a = px[x, y]; px[x, y] = (r, g, b, round(a * max(0, min(1, (212 - (r + g + b) / 3) / 36))))
    vals = [sum(px[x, y][:3]) / 3 for y in range(im.height) for x in range(im.width) if px[x, y][3] > 200]; mean = sum(vals) / len(vals)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]; k = max(.6, min(1.5, 1 + ((r + g + b) / 3 - mean) / mean * .8)); px[x, y] = tuple(min(255, round(c * k)) for c in DARK) + (a,)
    return im


MENDED = {
    'ast-0021-trapped-encounter': lambda im: trap_icon(),
    'ast-0030-heat-up-point': lambda im: tidy(im, clear=[(190, 0, 208, 186)]),
    'ast-0048-block': lambda im: block_icon(),
    'ast-0050-resist': lambda im: resist_icon(),
    'ast-0059-taunt': threat_icon,
    'ast-0063-bleed': lambda im: tidy(im, (125, 1, 368, 282)),
    'ast-0064-frostbite': lambda im: tidy(im, (82, 0, 392, 326), clear=[(0, 0, 82, 402)]),
    'ast-0066-stagger': lambda im: darker(tidy(im, (87, 127, 388, 376))),
}


def mended():
    n = 0
    for slug, f in MENDED.items():
        p = ICONS / f'{slug}.png'; im = Image.open(p)
        if im.info.get('Mended'): continue
        note = PngInfo(); note.add_text('Mended', 'tools/make_extra_icons.py'); f(im.convert('RGBA')).save(p, pnginfo=note); n += 1
    return n


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'ring':          # ring <in.png> <out.png>
        ring(Image.open(sys.argv[2])).save(sys.argv[3])
    else:
        print('green die', green_die()); print('Painted World icons', painted_world()); print('marks', satellites()); print('core icons', core_2017()); print('icons mended', mended())
