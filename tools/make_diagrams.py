#!/usr/bin/env python3
"""The drawn figures of the book: assets/diagrams/ast-0164 to ast-0195, SVG.

One style for all: an engraved plan, flat tint and thin line, on the parchment. The rules for the parts, the colours
and the arrows are in work/phase13/ART_DIRECTION.md, section 5. Node addresses are (column, row), counted from 0 at
the top left; a node stands where column and row are both even or both odd.

What a figure claims about nodes, range, pushes and arcs is worked out here from the rules (section RULES below) and
not typed in; where a figure shows one case of a rule, need() stops the run if the case breaks the rule.

Lettering is live text in the book's own faces (Cinzel, Libre Caslon Text), which layout/book.css declares. No clip
paths, patterns or markers are used: hatching and dots are plain lines and circles, cut to shape by calculation.
Photographs and card icons are embedded at no more than 300 ppi. The same input gives the same files, byte for byte.

Run:  python3 tools/make_diagrams.py            write every figure
      python3 tools/make_diagrams.py --list     print the table of figures (file, place, width, caption, alt) as JSON
"""
import base64, functools, io, json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets/diagrams'
ICONS = ROOT / 'assets/icons'
PHOTO = ROOT / 'assets/photography'
FONTS = ROOT / 'assets/fonts/static'

INK, GOLD, RING, WALL = '#231f20', '#7a622b', '#8a6a1c', '#3a322b'
TILE, INNER, PAPER, IVORY = '#dccda6', '#c6b485', '#f3ead2', '#fbf6e8'
BLUE, GREEN, RED, RED_EDGE, RUBRIC = '#1d5f78', '#1f7a55', '#b5371f', '#6d1c0e', '#7a2616'
NAME = 7                                             # size of every name and arc label, pt
FIXES = json.loads((ROOT / 'layout/tuning.json').read_text(encoding='utf-8')).get('icon_fixes', {})
S1, S2 = 158, 122                                      # side of a tile standing alone, and of one of a pair

# ---------------------------------------------------------------------------------------------------------- RULES
NODES = [(c, r) for r in range(5) for c in range(5) if c % 2 == r % 2]
EIGHT = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))


def adjacent(n):
    """5.2: the nearest node in each of the eight directions."""
    out = []
    for dx, dy in EIGHT:
        for k in range(1, 5):
            m = (n[0] + dx * k, n[1] + dy * k)
            if m in NODES:
                out.append(m); break
    return out


def ranges(a):
    """5.4: the range of every node from a, counted in steps between adjacent nodes."""
    d, queue = {a: 0}, [a]
    while queue:
        x = queue.pop(0)
        for y in adjacent(x):
            if y not in d:
                d[y] = d[x] + 1; queue.append(y)
    return d


def bearing(a, b):
    """The direction from a to b in degrees, 0 = up the page, clockwise."""
    return math.degrees(math.atan2(b[0] - a[0], a[1] - b[1])) % 360


def arcs(boss, facing, n):
    """15.6: the arcs a node lies in; on the line between two arcs it lies in both."""
    d = (bearing(boss, n) - bearing(boss, facing)) % 360
    return {name for name, mid in (('front', 0), ('right', 90), ('back', 180), ('left', 270))
            if min(abs(d - mid), 360 - abs(d - mid)) <= 45 + 1e-6}


def opposite(attacker, n):
    """8.4: the adjacent nodes most directly opposite the attacker, further from it than n."""
    d = ranges(attacker); away = bearing(attacker, n)
    far = [m for m in adjacent(n) if d[m] > d[n]]
    off = {m: abs((bearing(n, m) - away + 180) % 360 - 180) for m in far}
    return [m for m in far if off[m] == min(off.values())]


def need(ok, what):
    if not ok:
        raise SystemExit(f'figure contradicts the rules: {what}')


# --------------------------------------------------------------------------------------------------------- LETTERS
@functools.lru_cache(None)
def face(fam, weight):
    f = {('Cinzel', 600): 'Cinzel-SemiBold', ('Cinzel', 700): 'Cinzel-Bold',
         ('Libre Caslon Text', 400): 'LibreCaslonText-Regular', ('Libre Caslon Text', 700): 'LibreCaslonText-Bold'}
    return ImageFont.truetype(str(FONTS / f'{f[fam, weight]}.ttf'), 1000)


def text_width(t, size, weight, fam, ls):
    return face(fam, weight).getlength(t) * size / 1000 + ls * (len(t) - 1)


# --------------------------------------------------------------------------------------------------------- PICTURES
def cut(im):
    """The picture without its empty margin (and without a haze too faint to see)."""
    im = im.convert('RGBA')
    return im.crop(im.getchannel('A').point(lambda a: 255 if a > 12 else 0).getbbox())


@functools.lru_cache(None)
def icon(slug):
    """An icon; one that lies in its source as a coarse bitmap is drawn out smoothly, as in the text (make_layout_assets)."""
    import make_layout_assets
    im = Image.open(ICONS / f'{slug}.png').convert('RGBA'); c = FIXES.get(slug, {}).get('cell'); return cut(make_layout_assets.smooth(im, c) if c else im)


def mark_of(slug, reach=.43):
    """The black mark of a disc icon alone, without its disc and ring."""
    a = np.asarray(icon(slug)).astype(float); lum = a[..., :3].mean(axis=2) * a[..., 3] / 255 + 255 - a[..., 3]; h, w = lum.shape
    yy, xx = np.mgrid[:h, :w]; al = np.clip((175 - lum) / 95, 0, 1) * (np.hypot((xx - w / 2) / w, (yy - h / 2) / h) < reach); al[al < .25] = 0
    return cut(Image.fromarray(np.dstack([np.full((h, w), v) for v in (35, 31, 32)] + [al * 255]).round().astype('uint8'), 'RGBA'))


def outline(im, tol=0.35):
    """The dark shapes of a picture as closed polygons in pixels (marching squares, then Douglas-Peucker), to be
    filled even-odd. So a black sign of the cards is drawn as line art, sharp at any size."""
    im = im.convert('RGBA'); a = np.asarray(im).astype(float)
    f = np.pad(a[..., 3] / 255 * (255 - a[..., :3].mean(axis=2)) / 255, 1); lv = 0.5
    h, w = f.shape; nxt = {}

    def edge(y0, x0, y1, x1):
        t = (lv - f[y0, x0]) / (f[y1, x1] - f[y0, x0])
        return (round(x0 + (x1 - x0) * t - .5, 4), round(y0 + (y1 - y0) * t - .5, 4))
    ink = f > lv
    for y, x in np.argwhere(~((ink[:-1, :-1] == ink[1:, :-1]) & (ink[:-1, :-1] == ink[:-1, 1:]) & (ink[:-1, :-1] == ink[1:, 1:]))):
        tl, tr, br, bl = ink[y, x], ink[y, x + 1], ink[y + 1, x + 1], ink[y + 1, x]
        side = {}
        if tl != tr: side['t'] = edge(y, x, y, x + 1)
        if tr != br: side['r'] = edge(y, x + 1, y + 1, x + 1)
        if bl != br: side['b'] = edge(y + 1, x, y + 1, x + 1)
        if tl != bl: side['l'] = edge(y, x, y + 1, x)
        if len(side) == 2:
            pairs = [tuple(side)]
        else:                                          # a saddle: two corners, each cut off by itself
            pairs = [('t', 'l'), ('r', 'b')] if tl else [('t', 'r'), ('b', 'l')]
        for p, q in pairs:
            nxt.setdefault(side[p], []).append(side[q]); nxt.setdefault(side[q], []).append(side[p])
    loops, seen = [], set()
    for start in nxt:
        if start in seen: continue
        loop, prev, cur = [start], None, start; seen.add(start)
        while True:
            step = next((q for q in nxt[cur] if q != prev and q not in seen), None)
            if step is None: break
            loop.append(step); seen.add(step); prev, cur = cur, step
        if len(loop) > 3: loops.append(loop)

    def thin(p):
        if len(p) < 3: return p
        (x0, y0), (x1, y1) = p[0], p[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1e-9
        d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L > 1e-6 else math.hypot(x - x0, y - y0) for x, y in p]
        i = max(range(len(p)), key=d.__getitem__)
        return thin(p[:i + 1])[:-1] + thin(p[i:]) if d[i] > tol else [p[0], p[-1]]
    out = []
    for p in loops:
        i = max(range(len(p)), key=lambda k: math.hypot(p[k][0] - p[0][0], p[k][1] - p[0][1]))
        q = thin(p[:i + 1])[:-1] + thin(p[i:] + p[:1])[:-1]
        if len(q) > 2: out.append(q)
    return out


# ---------------------------------------------------------------------------------------------------------- FIGURE
def n2(v):
    s = f'{v:.2f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def pts(P):
    return ' '.join(f'{n2(x)},{n2(y)}' for x, y in P)


class Fig:
    def __init__(s, w, h):
        s.w, s.h, s.o, s.words = w, h, [], []

    def add(s, x): s.o.append(x)

    def small(s, x, x0, y0, x1, y1):
        """A ray or a dot: left out in the end if a word stands on it, so that no patch need be laid under the word."""
        s.o.append((x, x0, y0, x1, y1))

    def clear(s, e):
        x, x0, y0, x1, y1 = e
        return all(not any(a - 1 < x0 + (x1 - x0) * k / 6 < c + 1 and b - 1 < y0 + (y1 - y0) * k / 6 < d + 1 for k in range(7)) for a, b, c, d in s.words)

    def svg(s, title):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{n2(s.w)}pt" height="{n2(s.h)}pt" '
                f'viewBox="0 0 {n2(s.w)} {n2(s.h)}"><title>{title}</title>\n' + '\n'.join(e if isinstance(e, str) else e[0] for e in s.o if isinstance(e, str) or s.clear(e)) + '\n</svg>\n')

    # plain parts
    def rect(s, x, y, w, h, fill='none', stroke=None, sw=0, rx=0, more=''):
        s.add(f'<rect x="{n2(x)}" y="{n2(y)}" width="{n2(w)}" height="{n2(h)}" fill="{fill}"' + (f' rx="{n2(rx)}"' if rx else '')
              + (f' stroke="{stroke}" stroke-width="{n2(sw)}"' if stroke else '') + more + '/>')

    def circle(s, x, y, r, fill='none', stroke=None, sw=0, more=''):
        s.add(f'<circle cx="{n2(x)}" cy="{n2(y)}" r="{n2(r)}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{n2(sw)}"' if stroke else '') + more + '/>')

    def line(s, x0, y0, x1, y1, stroke, sw, dash=None, cap=None):
        s.add(f'<line x1="{n2(x0)}" y1="{n2(y0)}" x2="{n2(x1)}" y2="{n2(y1)}" stroke="{stroke}" stroke-width="{n2(sw)}"'
              + (f' stroke-dasharray="{dash}"' if dash else '') + (f' stroke-linecap="{cap}"' if cap else '') + '/>')

    def poly(s, P, fill, stroke=None, sw=0, more=''):
        s.add(f'<polygon points="{pts(P)}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{n2(sw)}" stroke-linejoin="round"' if stroke else '') + more + '/>')

    def image(s, im, x, y, w, h, ppi=300):
        """A picture, made no larger than it is and no finer than ppi."""
        im = im.convert('RGBA'); k = min(1, w / 72 * ppi / im.width)
        if k < 1: im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        if im.getchannel('A').getextrema()[0] == 255: im = im.convert('RGB')
        b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
        s.add(f'<image x="{n2(x)}" y="{n2(y)}" width="{n2(w)}" height="{n2(h)}" xlink:href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>')

    def shape(s, loops, x, y, k, fill=INK):
        """Traced line art: loops in pixels, k points to the pixel, its top left corner at x, y."""
        d = ''.join('M' + ' '.join(f'{n2(x + p * k)},{n2(y + q * k)}' for p, q in L) + 'Z' for L in loops)
        s.add(f'<path d="{d}" fill="{fill}" fill-rule="evenodd"/>')

    def sign(s, slug, cx, cy, h, fill=INK):
        """A black sign of the cards, h high, centred on cx, cy."""
        loops = outline(icon(slug)); xs, ys = zip(*(p for L in loops for p in L)); k = h / (max(ys) - min(ys))
        s.shape(loops, cx - (min(xs) + max(xs)) / 2 * k, cy - (min(ys) + max(ys)) / 2 * k, k, fill)

    # letters
    def text(s, x, y, t, size=NAME, fill=INK, weight=600, anchor='middle', fam='Cinzel', ls=0.2, patch=None):
        """A name on its base line. patch: the colour of a small ground that keeps rays and dots off the letters."""
        w = text_width(t, size, weight, fam, ls)
        x0 = x - w / 2 if anchor == 'middle' else x if anchor == 'start' else x - w
        s.words.append((x0, y - size * .7, x0 + w, y))
        if patch: s.rect(x0 - 1.5, y - size * .7 - 1.2, w + 3, size * .7 + 2.4, patch, rx=1.2)
        s.add(f'<text x="{n2(x0)}" y="{n2(y)}" font-family="{fam}" font-weight="{weight}" font-size="{n2(size)}"' + (f' letter-spacing="{n2(ls)}"' if ls else '')
              + f' fill="{fill}">{t}</text>')

    def glyph(s, cx, cy, t, h, fill=INK, weight=700, fam='Cinzel'):
        """One letter or figure whose ink is h high and stands exactly on the centre cx, cy."""
        l, tp, r, b = face(fam, weight).getbbox(t, anchor='ls'); size = h * 1000 / (b - tp)
        s.add(f'<text x="{n2(cx - (l + r) / 2 * size / 1000)}" y="{n2(cy - (tp + b) / 2 * size / 1000)}" font-family="{fam}" font-weight="{weight}" '
              f'font-size="{n2(size)}" fill="{fill}">{t}</text>')

    # arrows: solid = moves, dashed = is pushed, open = attacks
    def arrow(s, a, b, g0=0, g1=0, dash=None, w=1.6, head=6, case=TILE):
        (x0, y0), (x1, y1) = a, b; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        x0 += ux * g0; y0 += uy * g0; x1 -= ux * g1; y1 -= uy * g1
        bx, by, px, py, hw = x1 - ux * head, y1 - uy * head, -uy, ux, head * .46
        P = [(x1, y1), (bx + px * hw, by + py * hw), (bx + ux * head * .22, by + uy * head * .22), (bx - px * hw, by - py * hw)]
        e = (bx + ux * head * .3, by + uy * head * .3)
        if case:
            s.line(x0, y0, *e, case, w + 1.8); s.poly(P, case, case, 1.8)
        if dash:                                       # whole dashes only: from the head back to the start
            on, off = dash; run = math.hypot(e[0] - x0, e[1] - y0); k = max(1, round((run + off) / (on + off))); c = run / (k * on + (k - 1) * off)
            for i in range(k):
                p, q = i * (on + off) * c, (i * (on + off) + on) * c
                s.line(x0 + ux * p, y0 + uy * p, x0 + ux * q, y0 + uy * q, INK, w)
        else:
            s.line(x0, y0, *e, INK, w)
        s.poly(P, INK)

    def push(s, a, b, g0=0, g1=0): s.arrow(a, b, g0, g1, dash=(3, 1.5))

    def turn(s, x, y, R, a0, a1, w=1.4, head=5.2, case=TILE):
        """A turn: an arc about x, y from a0 to a1 (0 = up, clockwise) with its head on the end."""
        k = 1 if a1 > a0 else -1; h = math.degrees(head / R)
        q = lambda a, r=R: (x + r * math.sin(math.radians(a)), y - r * math.cos(math.radians(a)))
        p0, p1 = q(a0), q(a1 - k * h * .75); P = [q(a1), q(a1 - k * h, R + head * .46), q(a1 - k * h * .8), q(a1 - k * h, R - head * .46)]
        d = f'M{n2(p0[0])},{n2(p0[1])} A{R},{R} 0 0 {1 if k > 0 else 0} {n2(p1[0])},{n2(p1[1])}'
        if case:
            s.add(f'<path d="{d}" fill="none" stroke="{case}" stroke-width="{n2(w + 1.8)}"/>'); s.poly(P, case, case, 1.8)
        s.add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{n2(w)}"/>'); s.poly(P, INK)

    def attack(s, a, b, g0=0, g1=0, w=3.4, head=7.5):
        (x0, y0), (x1, y1) = a, b; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        x0 += ux * g0; y0 += uy * g0; x1 -= ux * g1; y1 -= uy * g1; bx, by, px, py, h, hw = x1 - ux * head, y1 - uy * head, -uy, ux, w / 2, head * .6
        P = [(x0 + px * h, y0 + py * h), (bx + px * h, by + py * h), (bx + px * hw, by + py * hw), (x1, y1), (bx - px * hw, by - py * hw), (bx - px * h, by - py * h), (x0 - px * h, y0 - py * h)]
        s.poly(P, TILE, TILE, 2.6); s.poly(P, IVORY, INK, .9)

    # tokens
    def badge(s, x, y, n, r=5, case=TILE):
        if case: s.circle(x, y, r + 1.1, case)
        s.circle(x, y, r, RUBRIC, IVORY, .6); s.glyph(x, y, str(n), r * .98, IVORY, 700, 'Libre Caslon Text')

    def character(s, x, y, r, letter, name=None, at='below', patch=None):
        s.circle(x, y, r, IVORY, INK, 1); s.circle(x, y, r - 1.6, 'none', GOLD, .4); s.glyph(x, y, letter, r * .74)
        s.named(x, y, r, name, at, patch)

    def named(s, x, y, r, name, at, patch):
        if name: s.text(x, y + r + 7.4 if at == 'below' else y - r - 3, name, patch=patch)

    def enemy(s, x, y, r=7.4, name=None, at='below', patch=None):
        s.circle(x, y, r, INK, IVORY, .7); k = r / 10
        s.add(f'<g transform="translate({n2(x)},{n2(y + r * .06)}) scale({k:.3f})"><path d="M-5,-1 C-5,-7.4 5,-7.4 5,-1 L5,4 L2,7 L1,2 L-1,2 L-2,7 L-5,4 Z" fill="{IVORY}"/>'
              f'<path d="M-3.6,-1 L-0.8,0.2 L-0.8,1.2 L-3.6,0.6 Z M3.6,-1 L0.8,0.2 L0.8,1.2 L3.6,0.6 Z" fill="{INK}"/></g>')
        s.named(x, y, r, name, at, patch)

    def boss(s, x, y, r, facing=None, crown=False):
        """facing in degrees, 0 = up; None where the way it faces is not the matter. The signs of the cards: a plain
        skull for a mini-boss (which fights on one tile), a crowned one for a main-boss (15.4)."""
        if facing is not None:
            a = math.radians(facing); f = (math.sin(a), -math.cos(a)); p = (-f[1], f[0])
            s.poly([(x + f[0] * (r + 6), y + f[1] * (r + 6)), (x + f[0] * (r - 1) + p[0] * 5, y + f[1] * (r - 1) + p[1] * 5), (x + f[0] * (r - 1) - p[0] * 5, y + f[1] * (r - 1) - p[1] * 5)], INK, IVORY, .8)
        s.circle(x, y, r, INK, IVORY, .8); s.circle(x, y, r - 2, 'none', RING, .5)
        head = ('M-6,-4 L-6.6,-9.4 L-3.2,-6.4 L0,-10 L3.2,-6.4 L6.6,-9.4 L6,-4 Z M-6,-2.6 L6,-2.6 L5.6,2.4 L3,4.4 L2.6,7.4 L-2.6,7.4 L-3,4.4 L-5.6,2.4 Z' if crown else
                'M-6.6,-1.6 C-6.6,-10.6 6.6,-10.6 6.6,-1.6 C6.6,.6 6,2.4 5.4,3 L3.2,4 L2.8,7.4 L1.1,7.4 L1,5.8 L.6,5.8 L.6,7.4 L-.6,7.4 L-.6,5.8 L-1,5.8 L-1.1,7.4 L-2.8,7.4 L-3.2,4 L-5.4,3 C-6,2.4 -6.6,.6 -6.6,-1.6 Z')
        eye = 1.6 if crown else 1.75; k = 0.1 if crown else .06
        s.add(f'<g transform="translate({n2(x)},{n2(y + r * k)}) scale({r / 13.4:.3f})"><path d="{head}" fill="{IVORY}"/><circle cx="-2.8" cy="{'1' if crown else '-.4'}" r="{eye}" fill="{INK}"/>'
              f'<circle cx="2.8" cy="{'1' if crown else '-.4'}" r="{eye}" fill="{INK}"/><path d="M0,{'2.4 L0.9,4.4 L-0.9,4.4' if crown else '1.2 L1,3.3 L-1,3.3'} Z" fill="{INK}"/></g>')

    def aggro(s, x, y, h=10, patch=None):
        if patch: s.circle(x, y, h * .62, patch)
        s.sign('ast-0033-aggro-target-skull', x, y, h)


class Tile:
    """A tile of side S with its corner at x, y. held: {node: radius} of the nodes that will carry a disc, so that
    their rays start clear of it (None: no rays); nodes: those that are drawn; under: what lies beneath
    the line work (tinted arcs)."""
    def __init__(s, f, x, y, S, doors='', held=None, nodes=NODES, rays=True, under=None, r=.2):
        s.f, s.x, s.y, s.S, s.u, s.r = f, x, y, S, S / 6, S / 6 * r
        f.rect(x, y, S, S, TILE)
        if under: under(s)
        f.rect(x + 3, y + 3, S - 6, S - 6, 'none', INNER, .5); f.rect(x, y, S, S, 'none', WALL, 1.4)
        for d in doors: s.door(d)
        held = held or {}
        for n in nodes:
            if rays and held.get(n, s.r): s.rays(n, held.get(n, s.r))
            if n not in held: s.node(n)

    def at(s, n): return s.x + s.u * (n[0] + 1), s.y + s.u * (n[1] + 1)

    def door(s, d):
        f, x, y, S = s.f, s.x, s.y, s.S; w = max(s.u * 1.15, 12); cx, cy = x + S / 2, y + S / 2
        if d in 'TB':
            yy = y if d == 'T' else y + S; f.rect(cx - w / 2, yy - 1 if d == 'T' else yy - 3.4, w, 4.4, TILE)
            for k in (-1, 1): f.rect(cx + k * w / 2 - 1.4, yy - 2.6, 2.8, 5.2, WALL)
        else:
            xx = x if d == 'L' else x + S; f.rect(xx - 1 if d == 'L' else xx - 3.4, cy - w / 2, 4.4, w, TILE)
            for k in (-1, 1): f.rect(xx - 2.6, cy + k * w / 2 - 1.4, 5.2, 2.8, WALL)

    def rays(s, n, r):
        x, y = s.at(n)
        for m in adjacent(n):
            X, Y = s.at(m); L = math.hypot(X - x, Y - y); ux, uy = (X - x) / L, (Y - y) / L; a = r + 1.6; b = a + s.u * .2
            P = (x + ux * a, y + uy * a, x + ux * b, y + uy * b)
            s.f.small(f'<line x1="{n2(P[0])}" y1="{n2(P[1])}" x2="{n2(P[2])}" y2="{n2(P[3])}" stroke="{RING}" stroke-width="0.55"/>', *P)

    def node(s, n): s.f.circle(*s.at(n), s.r, PAPER, RING, 1.1)

    def mark(s, n, t=None):
        x, y = s.at(n); s.f.circle(x, y, s.u * .3, BLUE, IVORY, .8)
        if t: s.f.glyph(x, y, t, s.u * .28, IVORY, 700, 'Libre Caslon Text')

    def struck(s, n, r=5): s.f.circle(*s.at(n), r, PAPER, GREEN, 2)

    def dividers(s, facing):
        """The lines between the arcs of a boss on the middle node, drawn to the walls."""
        x, y = s.at((2, 2)); h = s.S / 2 - .7
        for a in (45, 135, 225, 315):
            a = math.radians(a + facing); dx, dy = math.sin(a), -math.cos(a); k = h / max(abs(dx), abs(dy))
            s.f.line(x, y, x + dx * k, y + dy * k, INK, .7, '1.6 2')


def wedge(t, side):
    """An arc of a boss on the middle node facing along a column, as a triangle."""
    x, y = t.at((2, 2)); a, b, c, d = (t.x, t.y), (t.x + t.S, t.y), (t.x + t.S, t.y + t.S), (t.x, t.y + t.S)
    return {'front': [(x, y), a, b], 'right': [(x, y), b, c], 'back': [(x, y), c, d], 'left': [(x, y), d, a]}[side]


def hatch(f, P, col=GREEN, gap=3.2, w=.5, tint=.16):
    f.poly(P, col, more=f' fill-opacity="{tint}"'); ks = [x + y for x, y in P]; k = math.ceil(min(ks) / gap + .01) * gap
    while k < max(ks):
        xs = []
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            a, b = x0 + y0 - k, x1 + y1 - k
            if (a < 0) != (b < 0): xs.append((x0 + (x1 - x0) * a / (a - b), y0 + (y1 - y0) * a / (a - b)))
        xs.sort()
        for p, q in zip(xs[::2], xs[1::2]): f.line(*p, *q, col, w)
        k += gap


def dots(f, P, col=RED, gap=4.2, r=.75, tint=.12):
    f.poly(P, col, more=f' fill-opacity="{tint}"')

    def clear(x, y):                                   # inside, and a full dot away from every side
        s = 0
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            d = ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / math.hypot(x1 - x0, y1 - y0)
            if abs(d) < r + .5 or (s and (d > 0) != (s > 0)): return False
            s = d
        return True
    x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); i = 0; y = y0 + gap / 2
    while y < y1:
        x = x0 + gap / 2 + (gap / 2 if i % 2 else 0)
        while x < x1:
            if clear(x, y): f.small(f'<circle cx="{n2(x)}" cy="{n2(y)}" r="{n2(r)}" fill="{col}"/>', x, y, x, y)
            x += gap
        y += gap * .87; i += 1


# --------------------------------------------------------------------------------------------------------- FIGURES
def single(held=None, doors='', S=S1, **k):
    f = Fig(S + 2, S + (4 if 'B' in doors else 2)); return f, Tile(f, 1, 1, S, doors, held, **k)


def adjacent_nodes():
    k = (2, 2); near = adjacent(k); need(len(near) == 8, 'F1')
    f, t = single({**{n: S1 / 20 for n in near}, k: 9}, 'B')
    for n in near: t.mark(n)
    f.character(*t.at(k), 9, 'K', 'Knight'); return f


def range_():
    a = (0, 2); d = ranges(a); f, t = single({**{n: S1 / 20 for n in NODES}, a: 9}, 'B')
    for n in NODES:
        if d[n]: t.mark(n, str(d[n]))
    f.character(*t.at(a), 9, 'A', 'Assassin'); return f


def cube(f, x, y, s, kind):
    fill, edge, ink = {'S': ('#2a2627', '#000000', IVORY), 'D': (RED, RED_EDGE, IVORY), 'H': (IVORY, INK, INK)}[kind]
    f.rect(x - s / 2, y - s / 2, s, s, fill, edge, .8, 1); f.glyph(x, y, kind, s * .43, ink)


def endurance_bar():
    f = Fig(252, 85); W, H, x = 24, 18, 6
    for y, cells, spans in ((4, 'SSSS-DDDDD', ((0, 4, 'Stamina'), (4, 5, 'Free'), (5, 10, 'Damage'))), (48.5, '--------HH', ((0, 8, 'Eight spaces'), (8, 10, 'Hollow')))):
        need(len(cells) == 10, 'the bar has ten spaces')
        f.rect(x - 3, y - 3, 10 * W + 6, H + 6, '#4a2a2a', INK, .8, .8)
        for i, c in enumerate(cells):
            f.rect(x + i * W + .8, y, W - 1.6, H, PAPER)
            if c != '-': cube(f, x + (i + .5) * W, y + H / 2, 12, c)
        for a, b, t in spans:
            l, r, yy = x + a * W + 1.4, x + b * W - 1.4, y + H + 7.6
            f.add(f'<path d="M{n2(l)},{n2(yy - 2.6)} V{n2(yy)} H{n2(r)} V{n2(yy - 2.6)}" fill="none" stroke="{GOLD}" stroke-width="0.6"/>'); f.text((l + r) / 2, yy + 7.6, t)
    return f


def far_node(door):
    """The middle node of the row farthest from a doorway: there the printed mini-boss tile (AST-0098) has its spawn node."""
    return {'L': (4, 2), 'R': (0, 2), 'T': (2, 4), 'B': (2, 0)}[door]


def road():
    """6.5: an S through three rows of two, from the bonfire tile to the mini-boss tile in the opposite corner."""
    S, gap, top = 60, 8, 11; f = Fig(2 * S + gap + 4, 3 * S + 2 * gap + 2 * top + 1)
    cell = {'bonfire': (0, 0), 1: (1, 0), 2: (1, 1), 3: (0, 1), 4: (0, 2), 'mini-boss': (1, 2)}; way = ['bonfire', 1, 2, 3, 4, 'mini-boss']
    pos = {k: (2 + c * (S + gap), top + r * (S + gap)) for k, (c, r) in cell.items()}; mid = {k: (x + S / 2, y + S / 2) for k, (x, y) in pos.items()}
    doors = {k: '' for k in way}
    for a, b in zip(way, way[1:]):                     # each tile opens onto the one before it and the one after it
        step = (cell[b][0] - cell[a][0], cell[b][1] - cell[a][1]); need(abs(step[0]) + abs(step[1]) == 1, 'the road goes from tile to tile')
        out, into = {(1, 0): 'RL', (-1, 0): 'LR', (0, 1): 'BT'}[step]; doors[a] += out; doors[b] += into
    hidden = {k: {(2, 2)} | {{'L': (0, 2), 'R': (4, 2), 'T': (2, 0), 'B': (2, 4)}[d] for d in doors[k]} for k in way}     # nodes under the road
    for k in way: Tile(f, *pos[k], S, doors[k], nodes=[n for n in NODES if k != 'bonfire' and n not in hidden[k]], rays=False, r=.17)
    for a, b in zip(way, way[1:]):                     # the floor runs through the doorways
        (x0, y0), (x1, y1) = mid[a], mid[b]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; v = x0 == x1; f.rect(cx - (4.6 if v else gap / 2 + 1), cy - (gap / 2 + 1 if v else 4.6), 9.2 if v else gap + 2, gap + 2 if v else 9.2, TILE)
    im = cut(Image.open(PHOTO / 'ast-0132-token-terrain-bonfire-render.png')); h = 38; w = h * im.width / im.height; bx = pos['bonfire'][0] + 20
    need('L' in doors['mini-boss'] and far_node('L') == (4, 2), '15.3: the spawn node of the mini-boss tile lies by the wall opposite the doorway')
    P = [(bx + w / 2 + 3, mid['bonfire'][1])] + [mid[k] for k in way[1:-1]]; e = (pos['mini-boss'][0] + S / 6 * 5, mid['mini-boss'][1])
    d = 'M' + ' L'.join(f'{n2(x)},{n2(y)}' for x, y in P)
    f.add(f'<path d="{d}" fill="none" stroke="{TILE}" stroke-width="4.4"/>'); f.arrow(P[-1], e, 0, 10.6, w=1.7)
    f.add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.7" stroke-linejoin="round"/>')
    f.image(im, bx - w / 2, mid['bonfire'][1] - h / 2, w, h)
    for k in way[1:-1]: f.badge(*mid[k], k, 8)
    f.boss(*e, 8.4); f.text(mid['bonfire'][0], 7, 'Bonfire'); f.text(mid['mini-boss'][0], pos['mini-boss'][1] + S + 9, 'Mini-boss'); return f


def road_on():
    """6.6: a chain of the four encounter tiles, doorway to doorway, to the main-boss tile, which is the two boss tiles joined.
    It is entered as the printed tile is (AST-0098): at the short end of the lower tile, away from the spawn node."""
    S, gap, top = 42, 8, 4; f = Fig(5 * S + 4 * gap + 4, 2 * S + gap + top + 12)
    cell = {'bonfire': (0, 1), 1: (0, 0), 2: (1, 0), 3: (2, 0), 4: (2, 1), 'main-boss': (3, 1)}; way = ['bonfire', 1, 2, 3, 4, 'main-boss']
    pos = {k: (2 + c * (S + gap), top + r * (S + gap)) for k, (c, r) in cell.items()}; mid = {k: (x + S / 2, y + S / 2) for k, (x, y) in pos.items()}
    doors = {k: '' for k in way}
    for a, b in zip(way, way[1:]):
        step = (cell[b][0] - cell[a][0], cell[b][1] - cell[a][1]); need(abs(step[0]) + abs(step[1]) == 1, 'the road goes from tile to tile')
        out, into = {(1, 0): 'RL', (0, 1): 'BT', (0, -1): 'TB'}[step]; doors[a] += out; doors[b] += into
    need(doors['main-boss'] == 'L', 'AST-0098: the main-boss tile, laid along the road, is entered at its short end')
    hidden = {k: {(2, 2)} | {{'L': (0, 2), 'R': (4, 2), 'T': (2, 0), 'B': (2, 4)}[d] for d in doors[k]} for k in way}
    for k in way[:-1]: Tile(f, *pos[k], S, doors[k], nodes=[n for n in NODES if k != 'bonfire' and n not in hidden[k]], rays=False, r=.17)
    bx, by = pos['main-boss']; bx1 = bx + S                  # two tiles, one floor: no wall between them, the seam a fine line
    Tile(f, bx1, by, S, '', nodes=[n for n in NODES if n not in ((1, 1), (3, 1), (2, 2), (1, 3), (3, 3), (0, 2))], rays=False, r=.17); Tile(f, bx, by, S, 'L', nodes=[n for n in NODES if n not in ((0, 2), (2, 2), (4, 2))], rays=False, r=.17)
    f.rect(bx1 - 3.4, by + .7, 6.8, S - 1.4, TILE); f.line(bx1 - 3.6, by + 3, bx1 + 3.6, by + 3, INNER, .5); f.line(bx1 - 3.6, by + S - 3, bx1 + 3.6, by + S - 3, INNER, .5); f.line(bx1, by + 5, bx1, by + S - 5, INNER, .5)
    for a, b in zip(way, way[1:]):
        (x0, y0), (x1, y1) = mid[a], mid[b]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; v = x0 == x1; w = 7; f.rect(cx - (w / 2 if v else gap / 2 + 1), cy - (gap / 2 + 1 if v else w / 2), w if v else gap + 2, gap + 2 if v else w, TILE)
    im = cut(Image.open(PHOTO / 'ast-0132-token-terrain-bonfire-render.png')); h = 27; w = h * im.width / im.height; fx, fy = mid['bonfire'][0], pos['bonfire'][1] + S - 3 - h / 2
    P = [(fx, fy - h / 2 - 1.5)] + [mid[k] for k in way[1:-1]]; e = (bx1 + S / 2 - 11.5, mid['main-boss'][1])
    d = 'M' + ' L'.join(f'{n2(x)},{n2(y)}' for x, y in P)
    f.add(f'<path d="{d}" fill="none" stroke="{TILE}" stroke-width="4.2"/>'); f.arrow(P[-1], e, 0, 0, w=1.6)
    f.add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round"/>')
    f.image(im, fx - w / 2, fy - h / 2, w, h)
    for k in way[1:-1]: f.badge(*mid[k], k, 7)
    f.image(icon('ast-0069-boss-icon-main-boss-advanced-crowned-skull'), bx1 + S / 2 - 10.5, by + S / 2 - 10.5, 21, 21); f.text(mid['bonfire'][0], by + S + 9.6, 'Bonfire'); f.text(bx1, by + S + 9.6, 'Main-boss'); return f


def glow(im):
    """A node sign without the scrap of printed floor behind it: colour stays, and what lies within the ring."""
    a = np.asarray(im).astype(float); h, w = a.shape[:2]; yy, xx = np.mgrid[:h, :w]
    sat = (a[..., :3].max(axis=2) - a[..., :3].min(axis=2)) / 255; within = np.hypot((xx - w / 2) / w, (yy - h / 2) / h) < .3
    a[..., 3] *= np.where(within, 1, np.clip((sat - .14) / .3, 0, 1)); return Image.fromarray(a.round().astype('uint8'), 'RGBA')


def encounter_set_up():
    """The card at the left, its four rows numbered; the same numbers stand by their nodes on the tile."""
    f = Fig(252, 164); card = rounded(Image.open(ROOT / 'assets/frames/ast-0087-encounter-card-the-forgotten-2017.png')); w = 76; h = w * card.height / card.width; X, Y = 7, 82 - h / 2; f.image(card, X, Y, w, h)
    signs = {(0, 0): 'ast-0006-primary-spawn-node', (3, 3): 'ast-0010-secondary-spawn-node', (1, 3): 'ast-0014-primary-terrain-node', (3, 1): 'ast-0018-secondary-terrain-node'}
    doors = 'BR'; entry = [n for n in NODES if n[1] == 4]
    traps = [n for n in NODES if n not in signs and n[1] != 4 and n[0] != 4]; need(sorted(traps) == [(0, 2), (1, 1), (2, 0), (2, 2)], 'F5, 5.5 Traps')
    parties = {(0, 4): 'AH', (2, 4): 'KW'}; need(all(n in entry and len(p) <= 3 for n, p in parties.items()), 'F5, entry nodes')
    t = Tile(f, 91, 1.5, 159, doors, {**{n: 10.5 for n in signs}, **{n: 9 for n in traps}, **{n: None for n in parties}})
    for n, slug in signs.items():
        x, y = t.at(n); im = glow(icon(slug)); s = 21 / max(im.size); f.image(im, x - im.width * s / 2, y - im.height * s / 2, im.width * s, im.height * s)
    for n in traps:
        x, y = t.at(n); f.poly([(x, y - 8.6), (x + 8.6, y), (x, y + 8.6), (x - 8.6, y)], '#5c5548', INK, .8); f.glyph(x, y, '?', 6.2, IVORY)

    def token(n, dx, dy, slug, h, r=8.2, rim=1.6, reach=.43):
        x, y = t.at(n); f.circle(x + dx, y + dy, r + rim, INK); f.circle(x + dx, y + dy, r, IVORY); m = mark_of(slug, reach); w = h * m.width / m.height; f.image(m, x + dx - w / 2, y + dy - h / 2, w, h, 600)
    token((0, 0), 26.4, 0, 'ast-0067-enemy-icon-core-hollow-soldier', 10.6); token((0, 0), 13.4, 0, 'ast-0067-enemy-icon-core-hollow-soldier', 10.6)
    token((3, 3), 14.2, 0, 'ast-0067-enemy-icon-core-silver-knight-greatbowman', 12.4); token((1, 3), -14.6, 0, 'ast-0013-barrel', 10.4, 8.6, .9, .37)
    for n, (a, b) in parties.items():
        x, y = t.at(n)
        for dx, dy, c in ((-8.4, 0, a), (8.4, 0, b)): f.character(x + dx, y + dy, 7.6, c)
    # the rows of the card, from the top, and the nodes they name
    for i, (n, row, (dx, dy)) in enumerate(((( 0, 0), .25, (-13.2, -9)), ((3, 3), .42, (0, -15.2)), ((1, 3), .588, (0, 15)), ((3, 1), .753, (0, -15.2)))):
        i = 'abcd'[i]; f.badge(X - 1.6, Y + h * row, i, 5.2, case=None); x, y = t.at(n); f.badge(x + dx, y + dy, i, 5.2)
    return f


def push_attack():
    f = Fig(252, 124)
    for ox, e, k in ((1, (0, 2), (2, 2)), (129, (1, 1), (3, 1))):
        out = opposite(e, k); need(k in adjacent(e), 'F6, 8.4'); t = Tile(f, ox, 1, S2, held={e: 7.2, k: 7.2}); E, K = t.at(e), t.at(k)
        f.attack(E, K, 9, 9)
        for o in out: f.push(K, t.at(o), 9.2, 5.6)
        if ox == 1:
            need(out == [(4, 2)], 'F6, left'); O = t.at(out[0]); f.text((E[0] + K[0]) / 2, K[1] - 9, 'Attack', patch=TILE); f.text((K[0] + O[0]) / 2 + 1, K[1] - 9, 'Push', patch=TILE); f.enemy(*E, 7.2); f.text(E[0] - 3, E[1] + 14.6, 'Enemy', patch=TILE); f.character(*K, 7.2, 'K', 'Knight', patch=TILE)
        else:
            need(sorted(out) == [(4, 0), (4, 2)], 'F6, right'); f.enemy(*E, 7.2); f.character(*K, 7.2, 'K'); f.text(t.at((4, 2))[0] - 1, t.at((4, 2))[1] + 14, 'Either', patch=TILE)
    return f


def push_move():
    e, k, a = (0, 2), (2, 2), (0, 4); o, = opposite(e, k); need(a in adjacent(e) and k in adjacent(e) and o == (4, 2), 'F7, 8.4')
    f, t = single({k: 8.4, e: None}); E, K, O, A = t.at(e), t.at(k), t.at(o), t.at(a); up, dn = 2.8, 11.6
    f.push((E[0], E[1] + dn), A, 10.4, 7); f.arrow(E, K, 10.4, 10.6); f.push(K, O, 10.6, 7)
    f.enemy(E[0], E[1] - up, 8.4, 'Enemy', 'above', patch=TILE); f.circle(E[0], E[1] + dn, 9.4, TILE); f.character(E[0], E[1] + dn, 8.4, 'A')
    f.character(*K, 8.4, 'K', 'Knight', patch=TILE); f.aggro(K[0], K[1] - 16, 11.5, TILE)
    f.badge(E[0] + 10, E[1] + 34, 1, 5.6); f.badge((E[0] + K[0]) / 2, K[1] - 10, 2, 5.6); f.badge((K[0] + O[0]) / 2, K[1] - 10, 3, 5.6); return f


def attack_icon():
    """The attack icon of the cards (AST-0037), traced; the nearest-character ring takes the place of the skull."""
    f = Fig(130, 104); im = Image.open(ICONS / 'ast-0037-enemy-attack-composite-symbol.png').convert('RGBA'); d = ImageDraw.Draw(im); w, h = im.size
    for box in ((.66, 0, 1, .32), (.66, .72, 1, 1)): d.rectangle([v * (w, h)[i % 2] for i, v in enumerate(box)], fill=(0, 0, 0, 0))
    d.rectangle((w * .42, h * .4, w * .58, h * .63), fill=(18, 16, 15, 255))                     # the printed value
    k = 98 / h; x0, y0 = 17, 3; f.shape(outline(im), x0, y0, k); W = w * k
    X = lambda a: x0 + W * a; Y = lambda b: y0 + 98 * b
    f.glyph(X(.5), Y(.525), '4', 18.5, IVORY, 400, 'Libre Caslon Text'); f.sign('ast-0032-target-nearest-character', X(.825), Y(.155), 25)
    f.badge(X(.825) + 20, Y(.155), 1, case=None); f.badge(X(.70), Y(.345), 2, case=None); f.badge(X(.04) - 7.5, Y(.79), 3, case=None); f.badge(X(.075) - 7.5, Y(.155), 4, case=None); return f


@functools.lru_cache(None)
def swords():
    """The crossed swords of a physical attack (AST-0037), traced, without the smaller icons in its corners and its printed value."""
    im = Image.open(ICONS / 'ast-0037-enemy-attack-composite-symbol.png').convert('RGBA'); d = ImageDraw.Draw(im); w, h = im.size
    for x0, y0, x1, y1 in ((0, 0, .335, .33), (.66, 0, 1, .33), (0, .66, .345, 1), (.66, .66, 1, 1)): d.rectangle((x0 * w, y0 * h, x1 * w, y1 * h), fill=(0, 0, 0, 0))
    d.rectangle((w * .42, h * .4, w * .58, h * .63), fill=(18, 16, 15, 255)); return outline(im), w, h


def attack_value(f, cx, cy, h, value):
    """An attack value as the cards show it: on crossed swords, for a physical attack."""
    loops, w, H = swords(); k = h / H; f.shape(loops, cx - w * k / 2, cy - h / 2, k); f.glyph(cx, cy + h * .025, str(value), h * .19, IVORY, 400, 'Libre Caslon Text')


WEAK = '#dcbf9a'          # the tile under the red of a weak arc, as a plate for letters


def boss_arcs():
    b, face_ = (2, 2), (2, 0); who = {'H': (2, 0), 'K': (2, 4), 'A': (1, 1)}
    need(arcs(b, face_, who['H']) == {'front'} and arcs(b, face_, who['K']) == {'back'} and arcs(b, face_, who['A']) == {'front', 'left'}, 'F10, 15.6')
    f = Fig(S1 + 2, S1 + 2); t = Tile(f, 1, 1, S1, held={b: 16, **{n: 8.4 for n in who.values()}}, under=lambda t: [dots(f, wedge(t, side)) for side in ('left', 'back')]); x, y = t.at(b); t.dividers(0)
    f.boss(x, y, 16, 0); H, K, A = (t.at(who[c]) for c in 'HKA')
    for c, q in zip('HKA', (H, K, A)): f.character(*q, 8.4, c)
    f.text(H[0] + 12, H[1] + 2.4, 'Herald', anchor='start'); f.text(K[0] + 12, K[1] + 2.4, 'Knight', anchor='start', patch=WEAK); f.text(A[0] - 11, A[1] + 2.4, 'Assassin', anchor='end', patch=WEAK)
    l, r = t.at((0, 2)), t.at((4, 2))
    for X, Y, w in ((x, t.y + 11, 'Front'), (x, t.y + S1 - 7, 'Back: weak'), (l[0] + 1, l[1] + 14.6, 'Left:'), (l[0] + 1, l[1] + 23, 'weak'), (r[0], r[1] + 14.6, 'Right')): f.text(X, Y, w, weight=700, patch=WEAK if w in ('Back: weak', 'Left:', 'weak') else None)
    return f


def boss_arcs_turned():
    b, face_ = (2, 2), (3, 1); f, t = single({b: 16}); x, y = t.at(b); t.dividers(45); f.boss(x, y, 16, bearing(b, face_)); q = S1 / 4
    for name, (sx, sy) in {'Front': (1, -1), 'Right': (1, 1), 'Back': (-1, 1), 'Left': (-1, -1)}.items():
        need(arcs(b, face_, (2 + sx, 2 + sy)) == {name.lower()}, 'F29, 15.6'); f.text(x + sx * q, y + sy * (S1 / 2 - 8.4) + 2.4, name, weight=700)
    return f


def round_the_boss():
    b, a, z = (2, 2), (2, 4), (0, 2); need(arcs(b, (2, 0), a) == {'back'} and arcs(b, (2, 0), z) == {'left'} and a in adjacent(b) and z in adjacent(b), 'F11, 15.6')
    f, t = single({b: 16, a: 8.4}); x, y = t.at(b); t.dividers(0); f.boss(x, y, 16, 0); A, Z = t.at(a), t.at(z)
    f.arrow(A, (x, y), 10.6, 18.4); f.turn(x, y, 24.6, 203, 257); f.arrow((x, y), Z, 18.4, 7.4)
    f.character(*A, 8.4, 'K', 'Knight'); f.badge(x + 10, y + 30, 1, 5.6); f.badge(x - 38, y + 16, 2, 5.6); f.badge(x - 29, y - 10.6, 3, 5.6)
    for name, X, Y in (('Front', x, t.y + 10.4), ('Left', t.at(z)[0], y - 9), ('Right', t.at((4, 2))[0], y - 9), ('Back', A[0] + 26, A[1] + 2.4)): f.text(X, Y, name, weight=700)
    return f


def round_():
    f = Fig(252, 87); who = 'KAWH'
    f.text(1, 6.2, 'Encounter', fill=GOLD, weight=700, anchor='start'); y, h = 9, 30
    for x, w in ((.5, 109), (129.5, 122)): f.rect(x, y, w, h, TILE, GOLD, .5)
    for i in range(3): f.enemy(55 + (i - 1) * 23, y + 11, 8)
    for i, c in enumerate(who): f.character(190.5 + (i - 1.5) * 23, y + 11, 8, c)
    f.text(55, y + 26.4, 'Every enemy, by threat'); f.text(190.5, y + 26.4, 'Every character, any order'); f.arrow((112.4, y + h / 2), (126.6, y + h / 2), case=None, head=5.4)
    f.text(1, 49, 'Boss encounter', fill=GOLD, weight=700, anchor='start'); y, h, w, gap = 52, 23, 52.5, 13.6
    for i, c in enumerate(who):
        x = .6 + i * (w + gap); f.rect(x, y, w, h, TILE, GOLD, .5); m = y + h / 2; f.boss(x + 12.6, m, 9); f.character(x + w - 11.6, m, 7.8, c); f.arrow((x + 23.6, m), (x + 31, m), head=4.2, w=1.2)
        if i < 3: f.arrow((x + w + 2, m), (x + w + gap - 2, m), case=None, head=4.6, w=1.4)
    f.text(126, 84.6, 'The boss, then a character, in any order of the characters'); return f


def block():
    f = Fig(252, 59); value, dice = 5, (2, 1, 0); top = sorted(dice)[-2:]; loss = value - sum(top); need(loss == 2, 'F13, 9.4'); m, y = 23, 55
    attack_value(f, 30, m, 45, value); f.text(30, y, 'Attack value'); f.rect(66, m - .7, 9, 1.4, INK)
    for yy in (-2.1, 2.1): f.rect(176, m + yy - .7, 9, 1.4, INK)
    for x, n in zip((94, 122, 152), dice):
        on = n in top; hex_die(f, x, m, 27, INK if on else '#9b9180'); f.glyph(x, m - 1, str(n), 10.4, IVORY, 400, 'Libre Caslon Text')
        if not on: f.line(x - 14, m + 14, x + 14, m - 14, PAPER, 3); f.line(x - 14, m + 14, x + 14, m - 14, RED, 1.4)
    f.text(108.5, y, 'Two highest dice')
    for i in range(loss): cube(f, 209 + i * 19.6, m, 15.6, 'D')
    f.text(218.8, y, 'Two damage'); return f


def dodge():
    """The example of 9.5: one stamina, two dodge dice, a result of 1 against a dodge difficulty of 1, and the step that follows."""
    f = Fig(252, 47); m, hard, dice = 16.5, 1, (1, 0); need(sum(dice) >= hard, 'F27, 9.5'); sign = redrawn('ast-0062-dodge')
    cube(f, 27, m, 14, 'S'); f.text(27, 42.5, 'One stamina')
    for x, n in zip((81, 108), dice):
        hex_die(f, x, m, 25, GREEN)
        if n: k = 13.5 / sign.width; f.image(tint(sign, IVORY), x - 6.75, m - 1 - sign.height * k / 2, 13.5, sign.height * k, 600)
    f.text(94.5, 42.5, 'Two dodge dice')
    f.add(f'<path d="M127.5,{m - 5.4} L136.5,{m - 1.6} L127.5,{m + 2.2} M127.5,{m + 5.4} H136.5" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    f.circle(159, m, 11, IVORY, INK, 1); f.glyph(159, m, str(hard), 11, INK, 400, 'Libre Caslon Text'); f.text(159, 42.5, 'Difficulty')
    f.circle(238, m, 5.6, PAPER, GOLD, 1.5); f.character(204, m, 7.6, 'A'); f.arrow((204, m), (238, m), 10, 8.5); f.text(220, 42.5, 'No hit: move'); return f


def parry():
    """9.6: the twin of the dodge. One stamina, the dodge die of the Warrior's armour, the attacker staggered, the riposte."""
    f = Fig(252, 47); m = 16.5; sign = redrawn('ast-0062-dodge'); cube(f, 27, m, 14, 'S'); f.text(27, 42.5, 'One stamina'); hex_die(f, 88, m, 25, GREEN); k = 13.5 / sign.width; f.image(tint(sign, IVORY), 88 - 6.75, m - 1 - sign.height * k / 2, 13.5, sign.height * k, 600)
    f.text(88, 42.5, 'Dodge die'); f.add(f'<path d="M107.5,{m - 5.4} L116.5,{m - 1.6} L107.5,{m + 2.2} M107.5,{m + 5.4} H116.5" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    f.circle(137, m, 11, IVORY, INK, 1); f.glyph(137, m, '1', 11, INK, 400, 'Libre Caslon Text'); f.text(137, 42.5, 'Difficulty'); f.arrow((152, m), (171, m), case=None, head=5, w=1.4)
    f.enemy(184, m, 9); condition(f, 'Stagger', 199, m + 6, 13); f.text(190, 42.5, 'Stagger'); loops, w, H = swords(); k = 27 / H; f.shape(loops, 233 - w * k / 2, m - 13.5, k); f.text(233, 42.5, 'Riposte'); return f


def hex_die(f, x, y, h, fill):
    """A die as the die signs of the text show it: a cube seen on its corner, three edges marked. h: its height."""
    f.poly([(x + a * h, y + b * h) for a, b in ((0, -.5), (.48, -.335), (.48, .235), (0, .5), (-.48, .235), (-.48, -.335))], fill)
    for (a, b), (c, d) in (((-.44, -.315), (-.33, -.255)), ((.44, -.315), (.33, -.255)), ((0, .47), (0, .34))): f.line(x + a * h, y + b * h, x + c * h, y + d * h, IVORY, .45)


def lines(t, width, size, weight=400, fam='Libre Caslon Text', ls=0):
    """The words of t in as few lines as width allows, the lines as even as they can be."""
    def wrap(w):
        out = ['']
        for word in t.split():
            if out[-1] and text_width(out[-1] + ' ' + word, size, weight, fam, ls) > w: out.append(word)
            else: out[-1] = (out[-1] + ' ' + word).strip()
        return out
    n = len(wrap(width)); w = width
    while w > 20 and len(wrap(w - 1)) == n and all(text_width(l, size, weight, fam, ls) <= width for l in wrap(w - 1)): w -= 1
    return wrap(w)


class Panels:
    """Four pictures of one tile, two and two, each a part of the figure drawn k times as large, its words at its right in the
    size of the text. The parts are drawn as if in one row, W and a gap apart; `at(i)` opens the group that puts part i in its
    place, and `end()` closes it."""
    def __init__(s, f, W, gap, S, top, deep, k=1.3, col=266):
        s.f, s.W, s.gap, s.S, s.top, s.k, s.col, s.H = f, W, gap, S, top, k, col, 27 + k * deep

    def at(s, i):
        x, y = i % 2 * s.col + .9, i // 2 * s.H + 18
        s.f.add(f'<g transform="translate({n2(x - s.k * (i * (s.W + s.gap) + (s.W - s.S) / 2))},{n2(y - s.k * s.top)}) scale({s.k})">')

    def end(s): s.f.add('</g>')

    def words(s, i, head, t):
        keep = list(s.f.words); x, y = i % 2 * s.col + .9, i // 2 * s.H
        s.f.badge(x + 5, y + 7.4, i + 1, 5.6, None)
        s.f.text(x + 15, y + 10.6, head, 9.1, RUBRIC, 700, 'start'); a = x + s.k * s.S + 10
        for j, l in enumerate(lines(t, s.col - 12 - s.k * s.S - 12, 8.8)): s.f.text(a, y + 26 + j * 11.8, l, 8.8, INK, 400, 'start', 'Libre Caslon Text', 0)
        s.f.words = keep


def round_played_out():
    """One whole round of a party of two, from the examples of 9.3, 9.5 and 10.3: the enemy's turn, then the Warrior's."""
    soldier, assassin, warrior, way, aside = (1, 1), (1, 3), (4, 2), (3, 3), (2, 4)
    d = ranges(soldier); party, card_health, card_attack, card_move, block_, hard = 2, 1, 4, 1, 1, 1; extra = {1: 0, 2: 1}[party]        # 8.3: two characters, +1 health and +1 damage
    health, value = card_health + extra, card_attack + extra; dodges, roll = (1, 0), (2, 2); wounds = sum(roll) - block_
    need(d[assassin] == 1 and d[warrior] == 2, 'F28: the Soldier stands one node from the Assassin and two from the Warrior')
    need(d[assassin] <= card_move, 'F28: the Soldier reaches the Assassin'); need(aside in adjacent(assassin) and sum(dodges) >= hard, 'F28, 9.5')
    need(way in adjacent(warrior) and assassin in adjacent(way) and ranges(warrior)[assassin] == 2 and way != aside, 'F28, 10.1: one node walked, one run')
    need(wounds == 3 and wounds >= health, 'F28, 10.3'); need((health, value) == (2, 5), 'F28, 8.3')
    W, gap, S, r, top = 122.5, 10, 112, 7.4, 14; f = Fig(520, 404); P4 = Panels(f, W, gap, S, top, 147); f.h = 2 * P4.H - 4; num = 'Libre Caslon Text'
    heads = ('The start', 'The enemy\u2019s turn', 'The Warrior moves', 'The Warrior attacks')
    words = (f'A Hollow Soldier stands one node from the Assassin, two from the Warrior. It has {health} health.',
             f'It moves one node and attacks for {value}. The Assassin pays a stamina, dodges and steps away.',
             'The Warrior walks one node and runs one more for a stamina.',
             f'The Battle Axe, in two hands, rolls {sum(roll)} after a reroll. The Soldier dies: the encounter is cleared.')
    held = ({soldier: r, assassin: r, warrior: r}, {soldier: 0, assassin: 0, warrior: r, aside: r}, {assassin: 0, warrior: 0, way: 0, aside: r}, {assassin: 0, aside: r}); T = []
    for i in range(4):
        x = i * (W + gap); P4.at(i); T.append(Tile(f, x + (W - S) / 2, top, S, held=held[i])); P4.end(); P4.words(i, heads[i], words[i])
    m = top + S + 14

    def die(x, fill, n=None, s=18.4):
        hex_die(f, x, m, s, fill)
        if n is not None: f.glyph(x, m - .7, str(n), 7.2, IVORY, 400, num)
    # 1: who stands where
    P4.at(0); t = T[0]; f.enemy(*t.at(soldier), r)
    for x, n, c, name in ((12.5, assassin, 'A', 'Assassin'), (76, warrior, 'W', 'Warrior')): f.character(*t.at(n), r, c); f.character(x + 1, m, 6.4, c); f.text(x + 10, m + 2.5, name, anchor='start')
    # 2: the move, the attack, the dodge
    P4.end(); P4.at(1); t = T[1]; X, Y = t.at(assassin); t.node(soldier); f.character(*t.at(warrior), r, 'W'); g, e = (X - 6.6, Y + 4), (X + 6.4, Y - 4.4)
    f.arrow(t.at(soldier), e, 5, 9); f.circle(*g, r, 'none', INK, .7, ' stroke-dasharray="1.8 1.5"'); f.enemy(*e, r); f.arrow(g, t.at(aside), r + 1.2, r + 1.6, w=1.4, head=5); f.character(*t.at(aside), r, 'A')
    x = W + gap; attack_value(f, x + 13, m, 23, value); cube(f, x + 39, m, 12, 'S'); sign = redrawn('ast-0062-dodge')
    for dx, n in zip((60, 78.6), dodges):
        die(x + dx, GREEN)
        if n: k = 10.4 / sign.width; f.image(tint(sign, IVORY), x + dx - 5.2, m - .7 - sign.height * k / 2, 10.4, sign.height * k, 600)
    f.add(f'<path d="M{n2(x + 90)},{n2(m - 4.6)} l6.4,2.8 l-6.4,2.8 M{n2(x + 90)},{n2(m + 4)} h6.4" fill="none" stroke="{INK}" stroke-width="1.2"/>'); f.circle(x + 107, m, 7.6, IVORY, INK, .9); f.glyph(x + 107, m, str(hard), 7.2, INK, 400, num)
    for dx, t_ in ((13, 'Attack'), (39, 'Cost'), (69.3, 'Dodge'), (107, 'Difficulty')): f.text(x + dx, m + 19.4, t_, 5.6)
    # 3: a walk and a run
    P4.end(); P4.at(2); t = T[2]; X, Y = t.at(assassin); w, v = t.at(warrior), t.at(way); f.character(*t.at(aside), r, 'A'); f.enemy(X - 7.6, Y, r); f.character(X + 8, Y, r, 'W')
    t.node(warrior); t.node(way); f.arrow(w, v, 5, 5); f.arrow(v, (X + 8, Y), 5, r + 1.6); f.text(v[0] + 7, v[1] + 4.6, 'Walk', anchor='start'); f.text((X + 8 + r + v[0] - 3) / 2, Y - 5.6, 'Run')
    x = 2 * (W + gap); cube(f, x + W / 2 - 30, m, 12, 'S'); f.text(x + W / 2 - 20, m + 2.5, 'One stamina', anchor='start')
    # 4: the blow
    P4.end(); P4.at(3); t = T[3]; X, Y = t.at(assassin); f.character(*t.at(aside), r, 'A'); f.character(X + 8, Y, r, 'W'); f.enemy(X - 7.6, Y, r)
    for c, sw in ((TILE, 3.4), (RED, 1.7)):
        for k in (-1, 1): f.line(X - 7.6 - 8 * k, Y - 8, X - 7.6 + 8 * k, Y + 8, c, sw)
    x = 3 * (W + gap) + 5.4; die(x + 8.6, INK, roll[0], 17); die(x + 25.6, INK, roll[1], 17); f.text(x + 17.1, m + 19.4, 'Roll', 5.6)
    f.rect(x + 37, m - .6, 4.6, 1.2, INK); f.glyph(x + 46.4, m, str(block_), 7.2, INK, 400, num); f.text(x + 50.4, m + 2.5, 'Block', anchor='start')
    for yy in (-1.7, 1.7): f.rect(x + 77, m + yy - .6, 4.6, 1.2, INK)
    f.glyph(x + 87, m, str(wounds), 7.2, RED, 700, num); f.text(x + 91.6, m + 2.5, 'Wounds', fill=RED, anchor='start'); P4.end()
    return f


def trap_tokens():
    """5.5: the two sides of a trap token, and how one that is sprung is read (the tokens as the publisher prints them)."""
    f = Fig(252, 70); r = 22; num = 'Libre Caslon Text'
    for x, n, name in ((24, 'face-down', 'Face down'), (76, 'blank', 'Blank'), (171, 'sprung', 'Sprung')):
        im = Image.open(PHOTO / f'ast-0216-trap-token-{n}.png').convert('RGBA'); k = 4; m = Image.new('L', (im.width * k, im.height * k)); ImageDraw.Draw(m).ellipse((3 * k, 3 * k, m.width - 3 * k, m.height - 3 * k), fill=255); im.putalpha(m.resize(im.size, Image.LANCZOS))
        f.image(im, x - r, 4, 2 * r, 2 * r); f.circle(x, 4 + r, r - .7, 'none', INK, .8); f.text(x, 4 + 2 * r + 12, name, 7)
    y = 4 + 2 * r * .655
    for px, tx, a, w in ((171 - r * .33, 146, 'end', ['Damage']), (171 + r * .33, 198, 'start', ['Dodge', 'difficulty'])):
        f.line(px + (-5 if a == 'end' else 5.5), y, tx + (1 if a == 'end' else -1), y, IVORY, 2.2, cap='round'); f.line(px + (-5 if a == 'end' else 5.5), y, tx + (1 if a == 'end' else -1), y, RUBRIC, .9, cap='round')
        for j, t in enumerate(w): f.text(tx + (-2 if a == 'end' else 2), y + 2.6 + (j - (len(w) - 1) / 2) * 8.6, t, 7, RUBRIC, 600, a)
    return f


def named_card(f, im, x0, y0, w, parts, name):
    """A card with its parts named at its sides: point (as fractions of the card), side, height of the name, lines of the name."""
    h = w * im.height / im.width; f.image(rounded(im), x0, y0, w, h)
    for (px, py), side, at, words in parts:
        X, Y = x0 + px * w, y0 + py * h; e = 1 if side == 'R' else -1; x, y = (x0 + w + 5 if e > 0 else x0 - 5), y0 + at * h
        f.line(x, y, X, Y, IVORY, 2.2, cap='round'); f.line(x, y, X, Y, RUBRIC, .9, cap='round'); f.circle(X, Y, 1.5, RUBRIC, IVORY, .5)
        for j, t in enumerate(words): f.text(x + 2.5 * e, y + 2.5 + (j - (len(words) - 1) / 2) * 8.4, t, 7, RUBRIC, 600, 'start' if e > 0 else 'end')
    f.text(x0 + w / 2, y0 + h + 12, name, 8, INK, 700); return y0 + h + 12


def event_cards():
    """7.8: the face of an event card and of a trap card of the Events Expansion II (print-and-play file), their parts named."""
    w = 150; f = Fig(252, 2 * w * 1.4 + 46); x = 51; get = lambda n: Image.open(PHOTO / f'ast-0217-{n}.png').convert('RGB')
    y = named_card(f, get('event-card-emboldened-regiment'), x, 1, w, [((.065, .10), 'L', .10, ['Level']), ((.94, .10), 'R', .10, ['Set', 'symbol']), ((.94, .235), 'R', .235, ['Discard', 'icon']), ((.90, .87), 'R', .87, ['Effect'])], 'An event card')
    named_card(f, get('trap-card-howling-tempest'), x, y + 16, w, [((.055, .10), 'L', .10, ['Trap', 'icon']), ((.94, .10), 'R', .10, ['Set', 'symbol']), ((.19, .28), 'L', .28, ['Marked', 'node']), ((.815, .28), 'R', .28, ['Node not', 'marked']),
        ((.115, .822), 'L', .805, ['Level']), ((.15, .876), 'L', .885, ['Damage']), ((.89, .822), 'R', .80, ['Dodge', 'difficulty']), ((.87, .945), 'R', .935, ['Condition'])], 'A trap card')
    return f


def class_emblem():
    """6.1: the emblem of a class, on its dashboard and on a card of its starting equipment (Tomb of Giants set)."""
    f = Fig(252, 104); d = Image.open(PHOTO / 'ast-0135-character-dashboard-whole-cleric-large.png').convert('RGB').crop((100, 0, 700, 238)); m = Image.open(PHOTO / 'ast-0218-starting-equipment-card-mace.png').convert('RGB')
    w, h = 164, 164 * 238 / 600; y = 15; f.image(rounded(d), 1, y, w, h); W = 63; H = W * m.height / m.width; X = 241 - W; f.image(rounded(m), X, 1.5, W, H)      # the line comes in from the right: it crosses nothing printed
    a, b = (1 + w * 44 / 600, y + h * 191 / 238), (X + W * .845, 1.5 + H * .102); r, q = 11.6, 7.6; Y = 1.5 + H + 5.5
    for c, k in ((IVORY, 2.6), (RUBRIC, 1.2)):
        f.circle(*a, r, 'none', c, k); f.circle(*b, q, 'none', c, k)
    P = [(a[0], a[1] + r), (a[0], Y), (X + W + 7, Y), (X + W + 7, b[1]), (b[0] + q, b[1])]
    for c, k in ((IVORY, 2.6), (RUBRIC, 1.1)):
        for u, v in zip(P, P[1:]): f.line(*u, *v, c, k, cap='round')
    return f


def special_boards(S=122):
    """15.7: the boss sides of the four boards whose nodes chapter 17 names, node for node as they are printed
    (ast-0117, ast-0158, ast-0161, ast-0163): seven staggered rows, the doorway at the foot."""
    W, gap = 122.5, 10; f = Fig(4 * W + 3 * gap, S + 27); num = 'Libre Caslon Text'; u = S / 8
    full = [(c, r) for r in range(7) for c in range(7) if c % 2 == r % 2]; corners = [(0, 0), (6, 0), (0, 6), (6, 6)]; need(len(full) == 25, 'F37')
    king = [n for n in full if n not in ((2, 0), (4, 0), (0, 2), (6, 2), (0, 4), (6, 4))]
    boards = (('Asylum Demon', full, [(1, 1), (5, 1), (1, 5), (5, 5)], 'The four pillar nodes.'), ('Guardian Dragon', full, corners, 'The four cage nodes.'),
              ('Old Iron King', king, [(3, 1), (1, 3), (5, 3)], 'The three Iron King nodes.'), ('Executioner\u2019s Chariot', [n for n in full if n != (3, 3)], [], 'The centre is a wall.'))
    for i, (name, nodes, special, note) in enumerate(boards):
        x0 = i * (W + gap); x, y = x0 + (W - S) / 2, 1; at = lambda n: (x + u * (n[0] + 1), y + u * (n[1] + 1))
        f.rect(x, y, S, S, TILE); f.rect(x + 3, y + 3, S - 6, S - 6, 'none', INNER, .5); f.rect(x, y, S, S, 'none', WALL, 1.4)
        cx, yy, w = x + S / 2, y + S, u * 1.8; f.rect(cx - w / 2, yy - 3.4, w, 4.4, TILE)
        for k in (-1, 1): f.rect(cx + k * w / 2 - 1.4, yy - 2.6, 2.8, 5.2, WALL)
        if not special:
            X, Y = at((3, 3)); a, b = u * 1.3, u * .58; f.poly([(X - b, Y - a), (X + b, Y - a), (X + b, Y - b), (X + a, Y - b), (X + a, Y + b), (X + b, Y + b), (X + b, Y + a), (X - b, Y + a), (X - b, Y + b), (X - a, Y + b), (X - a, Y - b), (X - b, Y - b)], WALL)
        for n in nodes:
            X, Y = at(n)
            if n in special: f.circle(X, Y, 4.4, BLUE, IVORY, .9)
            else: f.circle(X, Y, 2.4, PAPER, RING, .9)
        f.text(x0 + W / 2, y + S + 11.5, name, 7.4, RUBRIC, 700, ls=0); f.text(x0 + W / 2, y + S + 21, note, 7.4, INK, 400, 'middle', num, 0)
    return f


def boss_round_played_out():
    """16.3: one boss turn, that of Artorias's Overhead Cleave, and the character's turn after it, in a party of two."""
    start, mid, knight, assassin = (2, 4), (2, 2), (2, 0), (0, 2); d = ranges(start)
    need(d[knight] == d[assassin] == 2, 'F9: both are two nodes away'); need(min(adjacent(start), key=lambda n: ranges(knight)[n]) == mid, 'F9, 16.2 Towards a target')
    need(arcs(mid, knight, knight) == {'front'} and arcs(mid, knight, assassin) == {'left'} and assassin in adjacent(mid) and knight in adjacent(mid), 'F9, 15.6')
    struck = [n for n in NODES if ranges(mid)[n] == 1 and 'front' in arcs(mid, knight, n)]; need(sorted(struck) == [(1, 1), (2, 0), (3, 1)], 'F9, 16.3 Area attack')
    health, heat, block_, value, roll, mod = 16, 15, 3, 6, (2, 2, 1), -1; total = sum(roll) + mod; wounds = total - block_; need((total, wounds, health - wounds) == (4, 1, heat), 'F9, 10.3, 15.5')       # cards.json Artorias; gear.json Estoc, bb-1, and the black die of a weak arc
    W, gap, S, r, top, R = 122.5, 10, 112, 7.4, 14, 13; f = Fig(520, 420); P4 = Panels(f, W, gap, S, top, 145); f.h = 2 * P4.H - 1; num = 'Libre Caslon Text'; face_ = bearing(mid, knight)
    heads = ('The start', 'The boss moves', 'The boss attacks', 'The Assassin\u2019s turn')
    words = ('The Knight and the Assassin are both two nodes away. The Knight holds the aggro token and so is the target.', 'Artorias turns to face the adjacent node nearest the Knight and moves into it.',
             'The front arc is struck, to a range of 1. The Knight defends against 6; if hit, the Knight is staggered. The Assassin stands in the left arc and is not attacked.',
             'The Assassin walks onto the boss\u2019s node in its weak left arc, adds a black die and attacks with the Estoc, whose modifier is less 1. Artorias is at its heat-up point.')
    held = ({start: R, knight: r, assassin: r}, {start: 0, mid: R, knight: r, assassin: r}, {mid: R, knight: 9.4, assassin: r, **{n: 5 for n in struck if n != knight}}, {mid: R, knight: r, assassin: 0}); T = []

    def under(t): hatch(f, wedge(t, 'front')); dots(f, wedge(t, 'left'))
    for i in range(4):
        x = i * (W + gap); P4.at(i); T.append(Tile(f, x + (W - S) / 2, top, S, held=held[i], **({'under': under} if i > 1 else {}))); P4.end(); P4.words(i, heads[i], words[i])
    m = top + S + 14

    def two(t, aggro='K'):
        for n, c in ((knight, 'K'), (assassin, 'A')):
            if c == 'A' and aggro == 'A': continue
            f.character(*t.at(n), r, c)
        if aggro == 'K': K = t.at(knight); f.aggro(K[0] - 16, K[1], 10, TILE)
    P4.at(0); t = T[0]; f.boss(*t.at(start), R, 270, crown=True); two(t)
    for x, c, name in ((14, 'K', 'Knight'), (70, 'A', 'Assassin')): f.character(x, m, 6.4, c); f.text(x + 10, m + 2.5, name, anchor='start')
    f.aggro(134, m, 10, TILE); f.text(144, m + 2.5, 'Aggro token', anchor='start')
    P4.end(); P4.at(1); t = T[1]; B, Q = t.at(start), t.at(mid); f.circle(*B, R, 'none', INK, .7, ' stroke-dasharray="1.8 1.5"'); f.arrow(B, Q, R + .6, R + 9, w=1.4, head=5); f.boss(*Q, R, face_, crown=True); two(t); f.turn(*B, R + 4.6, -82, -14, w=1.2, head=4.4)
    f.text(W + gap + W / 2, m + 2.5, 'Card: Overhead Cleave')
    P4.end(); P4.at(2); t = T[2]; t.dividers(0)
    for n in struck:
        if n != knight: t.struck(n)
    f.boss(*t.at(mid), R, face_, crown=True); K = t.at(knight); f.circle(*K, 9.4, IVORY, GREEN, 2); two(t); x = 2 * (W + gap); attack_value(f, x + 44, m, 23, value); condition(f, 'Stagger', x + 78, m, 18); f.text(x + 44, m + 19.4, 'Attack', 5.6); f.text(x + 78, m + 19.4, 'Stagger', 5.6)
    P4.end(); P4.at(3); t = T[3]; t.dividers(0); X, Y = t.at(mid); f.boss(X, Y, R, face_, crown=True); f.character(*t.at(knight), r, 'K'); f.circle(X - R - 1, Y, r + .8, IVORY); f.character(X - R - 1, Y, r, 'A')
    t.node(assassin); f.arrow(t.at(assassin), (X - R - 1, Y), 4.6, r + 1, w=1.4, head=4.4); f.aggro(X - R - 1, Y - 12.4, 9, TILE); x = 3 * (W + gap) + 4

    def die(x, n, s=16): hex_die(f, x, m, s, INK); f.glyph(x, m - .7, str(n), 7, IVORY, 400, num)
    m -= 3.4; k = m + 11.4                                  # two lines: the roll and what it loses, and what is left
    for dx, n in zip((9, 24, 39), roll): die(x + dx, n, 14.6)
    f.text(x + 24, m + 15.4, 'Roll', 5.6)
    minus = lambda x_, y_: f.rect(x_, y_ - .6, 4.6, 1.2, INK); equal = lambda x_, y_: [f.rect(x_, y_ + d - .6, 4.6, 1.2, INK) for d in (-1.7, 1.7)]
    minus(x + 50.4, m); f.glyph(x + 59.6, m, '1', 7.2, INK, 400, num); f.text(x + 64.4, m + 2.5, 'Estoc', anchor='start'); minus(x + 91, m); f.glyph(x + 100.2, m, str(block_), 7.2, INK, 400, num); f.text(x + 105, m + 2.5, 'Block', anchor='start')
    equal(x + 50.4, k); f.glyph(x + 59.6, k, str(wounds), 7.2, RED, 700, num); f.text(x + 64.4, k + 2.5, 'Wound', fill=RED, anchor='start'); need(sum(roll) - 1 - block_ == wounds, '16.6: the sum'); P4.end()
    return f


def redrawn(slug):
    """An icon redrawn as the inline icon is: without the sample number, the disc and the ring of the card it was cut from."""
    import make_layout_assets as M
    return cut(M.redraw(M.smooth(Image.open(ICONS / f'{slug}.png').convert('RGBA'), FIXES[slug]['cell']), FIXES[slug]))


def tint(im, colour):
    """A one-colour icon in another colour."""
    out = Image.new('RGBA', im.size, colour); out.putalpha(im.getchannel('A')); return out


def coin(A, cx, cy, r):
    """A round token cut from the photograph along a true circle, so that the pink haze about it is left out."""
    s = 4; d = math.ceil(2 * r); m = Image.new('L', (d * s, d * s)); ImageDraw.Draw(m).ellipse((0, 0, d * s - 1, d * s - 1), fill=255)
    c = A.crop((round(cx - d / 2), round(cy - d / 2), round(cx - d / 2) + d, round(cy - d / 2) + d)).convert('RGBA'); c.putalpha(m.resize((d, d), Image.LANCZOS)); return c


def character_tokens():
    A = Image.open(PHOTO / 'ast-0132-token-array-souls-wounds-conditions-terrain.png').convert('RGBA'); f = Fig(252, 48); D = 27.3; R = 109.5; k = D / (2 * R)
    for i, (name, x0) in enumerate((('Heroic action', 487), ('Luck', 0), ('Estus flask', 971), ('Ember', None))):
        cx = 33 + i * 62
        if x0 is None: f.image(coin(A, 1579, 676, 123), cx - D / 2, 4, D, D)
        else:
            dx, dy = 112 * k, 27 * k; x, y = cx - (D + dx) / 2, 2
            f.image(coin(A, x0 + 112 + 112, 552 + 109 + 27, R), x + dx, y + dy, D, D); f.circle(x + D / 2, y + D / 2, D / 2 + .7, IVORY); f.image(coin(A, x0 + 112, 552 + 109, R), x, y, D, D)
        f.text(cx, 45, name)
    return f


def condition(f, name, x, y, w=28):
    """A black six-sided token with the sign of the condition, as the photograph AST-0132.6 shows them. There they lie
    one over another and only bleed is whole, so they are drawn, with the signs of the icons AST-0063 to AST-0066."""
    slug, k = {'Bleed': ('ast-0063-bleed', .60), 'Poison': ('ast-0065-poison', .66), 'Frostbite': ('ast-0064-frostbite', .70), 'Stagger': ('ast-0066-stagger', .42)}[name]; h = w * 2 / math.sqrt(3)
    hexa = lambda s: [(x + s * dx * w / 2, y + s * dy * h / 2) for dx, dy in ((0, -1), (1, -.5), (1, .5), (0, 1), (-1, .5), (-1, -.5))]
    f.poly(hexa(1), '#14110f', INK, .6); f.poly(hexa(.93), 'none', '#4a4038', .4); im = icon(slug)
    if name == 'Stagger':                          # grey on the token, dark on the page: the grey of the token
        a = np.asarray(im).astype(float); g = a[..., :3].mean(axis=2); on = a[..., 3] > 200; g = np.clip(128 + (g - g[on].mean()) * .8, 70, 190)
        im = Image.fromarray(np.dstack([g * .98, g, g * .99, a[..., 3]]).round().astype('uint8'), 'RGBA')
    ih = h * k; iw = ih * im.width / im.height; f.image(im, x - iw / 2, y - ih / 2, iw, ih)


def condition_tokens():
    f = Fig(252, 47)
    for i, name in enumerate(('Bleed', 'Poison', 'Frostbite', 'Stagger')): condition(f, name, 33 + i * 62, 28 / math.sqrt(3) + .6); f.text(33 + i * 62, 45, name)
    return f


def rounded(im, share=.045):
    """A card with its corners rounded, as it is cut."""
    im = im.convert('RGBA'); k = 4; m = Image.new('L', (im.width * k, im.height * k)); ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), im.width * share * k, fill=255)
    im.putalpha(m.resize(im.size, Image.LANCZOS)); return im


def numbered_card(name, w, parts, r=5.9, ppi=300):
    """A printed card with its parts numbered outside it: each number stands level with its part, or a little above
    it, and a thin red line runs from it to the part. parts: number, side (T, L, R), height of the number,
    point (all as fractions of the card)."""
    im = rounded(Image.open(ROOT / 'assets/frames' / name)); h = w * im.height / im.width; m = r * 2.44; f = Fig(w + 2 * m, h + m + 1); f.image(im, m, m, w, h, ppi)
    for n, side, at, (px, py) in parts:
        X, Y = m + px * w, m + py * h; x, y = {'T': (X, r + .6), 'L': (r + .6, m + at * h), 'R': (w + 2 * m - r - .6, m + at * h)}[side]
        L = math.hypot(X - x, Y - y); x0, y0 = x + (X - x) * r / L, y + (Y - y) * r / L
        f.line(x0, y0, X, Y, IVORY, 1.9, cap='round'); f.line(x0, y0, X, Y, RUBRIC, .8, cap='round'); f.badge(x, y, n, r, case=None)
    return f


def enemy_card():
    return numbered_card('ast-0088-enemy-card-skeleton-soldier.png', 92, [(1, 'T', 0, (.5, .035)), (2, 'L', .09, (.045, .09)), (3, 'R', .09, (.955, .09)), (4, 'R', .31, (.955, .31)), (5, 'L', .537, (.045, .537)),
        (6, 'L', .425, (.405, .485)), (7, 'R', .425, (.595, .485)), (8, 'R', .537, (.955, .537)), (9, 'L', .745, (.11, .745)), (10, 'R', .908, (.955, .908))])


def boss_card():
    """15.4: the eleven parts of its list."""
    return numbered_card('ast-0201-boss-card-the-pursuer.png', 102, [(1, 'T', 0, (.5, .04)), (2, 'L', .085, (.045, .085)), (3, 'R', .085, (.955, .085)), (4, 'L', .295, (.045, .295)), (5, 'L', .505, (.045, .505)),
        (6, 'L', .4, (.4, .465)), (7, 'R', .4, (.6, .465)), (8, 'R', .505, (.955, .505)), (9, 'L', .66, (.075, .66)), (10, 'R', .908, (.955, .908)), (11, 'L', .908, (.045, .908))], r=2.7, ppi=620)        # drawn twice as large in the book, where a badge is then as large as on the other cards


def behaviour_card():
    return numbered_card('ast-0088-behaviour-card-blade-dance-2017.png', 100, [(1, 'T', 0, (.5, .065)), (2, 'L', .505, (.045, .505)), (3, 'R', .505, (.955, .505)), (4, 'R', .295, (.955, .295)), (5, 'L', .39, (.445, .462)),
        (6, 'L', .71, (.05, .71)), (7, 'R', .885, (.885, .885))])


def enemy_card_read():
    """9.3: the card of the example, its behaviour icons first, as they are resolved."""
    return numbered_card('ast-0088-enemy-card-hollow-soldier-2017.png', 104, [(1, 'L', .745, (.105, .745)), (2, 'R', .745, (.925, .745)), (3, 'L', .537, (.045, .537)), (4, 'R', .537, (.955, .537))])


def boss_card_read():
    """16.3: a behaviour card with a push-move, an area attack and a condition, in the order in which they are resolved."""
    return numbered_card('ast-0088-behaviour-card-overhead-cleave.png', 94, [(1, 'L', .715, (.06, .715)), (2, 'R', .64, (.555, .70)), (3, 'R', .90, (.57, .88)), (4, 'R', .74, (.915, .74)), (5, 'L', .505, (.045, .505)), (6, 'R', .505, (.955, .505))])


@functools.lru_cache(None)
def card_mark(name, cx, cy, r):
    """The black sign in the upper right disc of a treasure card, traced: centre and radius as fractions of the width of the card."""
    im = Image.open(ROOT / 'assets/frames' / name).convert('L'); W = im.width; q = lambda v: v * W
    im = im.crop((round(q(cx - r)), round(q(cy - r)), round(q(cx + r)), round(q(cy + r)))); im = im.resize((240, 240), Image.LANCZOS); a = np.asarray(im).astype(float)
    yy, xx = np.mgrid[:240, :240]; al = np.clip((150 - a) / 80, 0, 1) * (np.hypot(xx - 119.5, yy - 119.5) < 105)
    loops = outline(Image.fromarray(np.dstack([np.zeros((240, 240, 3)), al * 255]).round().astype('uint8'), 'RGBA'), .9)
    size = lambda L: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(L, L[1:] + L[:1]))) / 2
    return [L for L in loops if size(L) > 30]              # without the specks of the print


MARKS = ('starting', 'class', 'transposed', 'common', 'legendary', 'boss')


def treasure_mark(name):
    """6.2: the mark at the upper right of a treasure card, a disc set in the table beside its type. The printed cards at hand are
    too small to be shown at this size, so the discs are drawn after them, the key and the wolf traced."""
    r = 13.2; f = Fig(34, 34); x = y = 17; what = dict(zip(MARKS, ('k', 'ce', 'ceb', 'c', 'co', 'wo')))[name]; key = card_mark('ast-0086-equipment-card-shortbow.png', .834, .160, .092); wolf = card_mark('ast-0086-equipment-card-greatsword-of-artorias.png', .838, .160, .092)
    chest_ = 'M-9.4,-5.6 L9.4,-5.6 L10.6,-1.2 H1.9 V-2.6 H-1.9 V-1.2 H-10.6 Z M-10.6,-.5 H-1.9 V2 H1.9 V-.5 H10.6 L10.2,6 H-10.2 Z'; f.circle(x, y, r, IVORY, GOLD, 1.2)
    if 'k' in what: f.shape(key, x - r, y - r, 2 * r / 240)
    if 'w' in what: f.shape(wolf, x - r, y - r, 2 * r / 240)
    if 'c' in what: f.add(f'<path transform="translate({n2(x)},{n2(y)})" d="{chest_}" fill="{INK}"/>')
    if 'e' in what:                                # the small white class emblem at the lower left
        k = .062; d = ''.join('M' + ' '.join(f'{n2(x - 15.2 + p * k)},{n2(y - .6 + q * k)}' for p, q in L) + 'Z' for L in key)
        f.add(f'<path d="{d}" fill="{INK}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/><path d="{d}" fill="{IVORY}" stroke="{IVORY}" stroke-width=".3"/>')
    for on, dy, cols in (('b', -r + .8, ('#2f86c4', '#5fb8ee', '#d9f1ff')), ('o', r - 2.4, ('#d9501c', '#f07a2a', '#ffd9a0'))):
        if on in what:
            for R, o, c in ((5.4, .28, cols[0]), (4, .6, cols[0]), (2.7, 1, cols[1]), (1.2, 1, cols[2])): f.circle(x, y + dy, R, c, more=f' fill-opacity="{o}"')
    return f


def draw_marks():
    """The marks as pictures for the table (assets/icons/ast-0195-mark-*.png), drawn at 600 dpi."""
    import subprocess, tempfile
    from weasyprint import HTML
    for name in MARKS:
        with tempfile.TemporaryDirectory() as tmp:
            svg = pathlib.Path(tmp) / 'm.svg'; svg.write_text(treasure_mark(name).svg(name), encoding='utf-8')
            HTML(string=f'<style>@page{{size:34pt 34pt;margin:0}}body{{margin:0}}img{{display:block}}</style><img src="{svg.as_uri()}" style="width:34pt">').write_pdf(f'{tmp}/m.pdf')
            subprocess.run(['pdftocairo', '-png', '-transp', '-singlefile', '-r', '600', f'{tmp}/m.pdf', str(ROOT / f'assets/icons/ast-0195-mark-{name}')], check=True)


def tile_nodes():
    """5.1: the three kinds of node, and the basic nodes that are entry nodes for a party that comes by the doorway."""
    signs = {(0, 0): ('ast-0006-primary-spawn-node', 'Spawn'), (3, 3): ('ast-0010-secondary-spawn-node', 'Spawn'), (1, 3): ('ast-0014-primary-terrain-node', 'Terrain'), (3, 1): ('ast-0018-secondary-terrain-node', 'Terrain')}
    entry = [n for n in NODES if n[1] == 4]; need(len(entry) == 3 and not set(entry) & set(signs), 'F16, 5.1'); f, t = single({**{n: 10.5 for n in signs}, **{n: S1 / 20 for n in entry}}, 'B'); f.h += 11
    for n, (slug, name) in signs.items():
        x, y = t.at(n); im = glow(icon(slug)); s = 21 / max(im.size); f.image(im, x - im.width * s / 2, y - im.height * s / 2, im.width * s, im.height * s); f.text(x, y + 18.4, name)
    for n in entry: t.mark(n)
    x, y = t.at((2, 4)); f.text(t.at((2, 2))[0], t.at((2, 2))[1] + 14.6, 'Basic'); f.text(t.at((0, 4))[0], y + 17, 'Entry'); f.text(t.at((4, 4))[0], y + 17, 'Entry'); f.arrow((x, t.y + t.S + 13), (x, y), 0, 10.4); return f


def small_card(f, x, y, w, sign=None, face_up=False, tone=INK, r=1.4):
    """A card with its top left corner at x, y; sign: an icon, or a drawing given the centre and the size of the card."""
    h = w * 1.45
    if face_up: f.rect(x, y, w, h, IVORY, INK, .6, r); f.rect(x + 1.6, y + 1.6, w - 3.2, h - 3.2, 'none', '#9c8141', .4, .6)
    else: f.rect(x, y, w, h, tone, IVORY, .6, r); f.rect(x + 1.6, y + 1.6, w - 3.2, h - 3.2, 'none', '#9c8141', .4, .6)
    if callable(sign): sign(x + w / 2, y + h / 2, w)
    elif sign: im = icon(sign); k = w * .62 / im.width; f.image(im, x + w / 2 - im.width * k / 2, y + h / 2 - im.height * k / 2, im.width * k, im.height * k, 600)


def chest(f, fill):
    """The sign of the treasure cards, drawn."""
    def sign(x, y, w):
        k = w / 17; f.add(f'<path transform="translate({n2(x)},{n2(y)}) scale({k:.3f})" d="M-5,-3.4 H5 V-.6 H1.4 V1 H-1.4 V-.6 H-5 Z M-5,.1 H-2.1 V1.7 H2.1 V.1 H5 V4 H-5 Z" fill="{fill}"/>')
    return sign


def token_dot(f, x, y, r, col, edge):
    """A token of a character in small: a colour and a mark of its own, so that the key serves in black and white."""
    f.circle(x, y, r, col, edge, .5)
    if col == BLUE: f.circle(x, y, r * .45, IVORY)                                            # luck: a pale centre
    elif col == GREEN: f.line(x, y - r * .62, x, y + r * .62, IVORY, r * .42)                 # estus flask: an upright bar
    elif col == '#d9702a': f.line(x - r * .62, y, x + r * .62, y, IVORY, r * .42); f.line(x, y - r * .62, x, y + r * .62, IVORY, r * .42)      # ember: a cross


def dashboard(f, x, y, w, letter, back_up=False):
    """A character's dashboard as a plan, laid out as the printed one: the cards in their slots, the stat track with its cubes
    on the base tier, the endurance bar, the three tokens on their spaces, and the ember token beside the board."""
    h = w * .754; f.rect(x, y, w, h, '#4b3a2c', WALL, .8, 1.6); X = lambda a: x + w * a; Y = lambda b: y + h * b
    f.rect(X(.02), Y(.03), w * .153, h * .22, '#cdbd96')                                        # the heroic action
    for a, b, card in ((.02, .27, 1), (.185, .03, back_up), (.35, .27, 1), (.185, .51, 1)):
        f.rect(X(a), Y(b), w * .153, h * .46, '#6a5641', '#9c8141', .4, .6)
        if card: f.rect(X(a) + 1.2, Y(b) + 1.2, w * .153 - 2.4, h * .36, IVORY, INK, .5, .8)
    f.character(X(.75), Y(.27), w * .1, letter)
    for r in range(4):
        for c in range(4): f.rect(X(.585 + c * .1), Y(.6 + r * .075), w * .07, h * .055, '#6a5641' if c else IVORY, None if c else INK, 0 if c else .4)
    for i in range(10): f.rect(X(.48 + i * .05), Y(.925), w * .042, h * .05, PAPER)
    for a, b, col in ((.425, .14, '#c79a3a'), (.945, .52, BLUE), (.425, .86, GREEN)): token_dot(f, X(a), Y(b), w * .04, col, IVORY)
    f.circle(X(.0965), Y(.86), w * .04, 'none', '#9c8141', .5); token_dot(f, x + w + 7.5, y + h - 7, 5, '#d9702a', INK)
    return h


def table_set_up():
    """Chapter 6 as one picture, of the game's own pieces: everything on the table at the end of the first setup, numbered
    by the steps of its first list. The road is that of road(): three rows of two, the bonfire tile and the mini-boss tile
    in opposite corners. The one bare encounter tile (AST-0209) is turned so that its two doorways lie on the road."""
    W, H = 520, 416; f = Fig(W, H); S, gap = 76, 7; X0, Y0 = 183, 12; FR = ROOT / 'assets/frames'
    pic = lambda p: Image.open(p).convert('RGB'); back = lambda n: rounded(Image.open(FR / f'ast-0089-card-back-{n}.png'))
    cell = {'bonfire': (0, 0), 1: (1, 0), 2: (1, 1), 3: (0, 1), 4: (0, 2), 'mini-boss': (1, 2)}; way = ['bonfire', 1, 2, 3, 4, 'mini-boss']; levels = {1: 1, 2: 1, 3: 2, 4: 2}
    boss = json.loads((ROOT / 'tools/sim/cards.json').read_text(encoding='utf-8'))['bosses']['Black Knight']; need(boss['levels'] == [levels[i] for i in range(1, 5)], '6.5: the levels of the Black Knight')
    pos = {k: (X0 + c * (S + gap), Y0 + r * (S + gap)) for k, (c, r) in cell.items()}; mid = {k: (x + S / 2, y + S / 2) for k, (x, y) in pos.items()}
    def lay(im, x, y, w, edge=True):
        h = w * im.height / im.width; f.image(im, x, y, w, h); return h
    shield = lambda x, y, k, col='#cdbd96': f.add(f'<path transform="translate({n2(x)},{n2(y)}) scale({k})" d="M0,-9.5 C2.6,-7.6 5.4,-6.9 8,-7 V0 C8,5 4.2,8 0,10 C-4.2,8 -8,5 -8,0 V-7 C-5.4,-6.9 -2.6,-7.6 0,-9.5 Z" fill="{col}"/>')
    def fan(im, x, y, w, n, d=3.6):
        for i in range(n - 1, -1, -1): h = lay(im, x + i * d, y - i * .9, w)
        return h
    # the road: each tile turned so that the doorway of one meets the doorway of the next
    bare = pic(PHOTO / 'ast-0209-game-tile-2017-encounter-bare.png'); doors = {}; turned = {0: 'RB', 90: 'TR', 180: 'LT', 270: 'BL'}      # doorways right and below; turned to the left by so many degrees
    for a, b in zip(way, way[1:]):
        step = (cell[b][0] - cell[a][0], cell[b][1] - cell[a][1]); out, into = {(1, 0): 'RL', (-1, 0): 'LR', (0, 1): 'BT'}[step]; doors[a] = doors.get(a, '') + out; doors[b] = doors.get(b, '') + into
    for k in way[1:-1]:
        t = [a for a, d in turned.items() if set(d) == set(doors[k])]; need(len(t) == 1, f'the doorways of tile {k}'); f.image(bare.rotate(t[0], expand=True), *pos[k], S, S)
    f.image(pic(PHOTO / 'ast-0133-game-tile-bonfire-2017.png').rotate(180), *pos['bonfire'], S, S)
    im = pic(OUT / 'ast-0098-boss-behaviour-card-anatomy-2022.png'); w, h = im.size; im = im.crop((round(w * .091), round(h * .139), round(w * .910), round(h * .891))); im = im.crop((im.width // 2, 0, im.width, im.height)).rotate(180); need(set(doors['mini-boss']) == {'L'}, 'the mini-boss tile is entered from the left'); f.image(im.resize((800, 800), Image.LANCZOS), *pos['mini-boss'], S, S)
    for k in way: f.rect(*pos[k], S, S, 'none', INK, 1)
    for a, b in zip(way, way[1:-1] if False else way[1:]):
        (x0, y0), (x1, y1) = mid[a], mid[b]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; ux, uy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        if b != 'mini-boss': f.circle(cx, cy, 7.4, IVORY, INK, .6); f.arrow((cx - ux * 5.2, cy - uy * 5.2), (cx + ux * 5.6, cy + uy * 5.6), 0, 0, w=1.5, head=5)
    # the party on the bonfire tile
    bx, by = mid['bonfire']
    for name, dx, h in (('herald', -17, 36), ('warrior', 10, 34)):
        m = cut(Image.open(PHOTO / f'ast-0213-core-miniature-character-{name}.png')); w = h * m.width / m.height; f.image(m, bx + dx - w / 2, by + 27 - h, w, h)
    # an encounter card face down by each encounter tile, two treasure cards on it
    enc, tre = back('encounter-level-1'), back('treasure'); cw = 37; ch = cw * enc.height / enc.width; sign = {1: 'ast-0007-encounter-level-1', 2: 'ast-0011-encounter-level-2'}
    for k in way[1:-1]:
        x, y = pos[k]; left = cell[k][0] == 0; cx = x - cw - 7 if left else x + S + 7; cy = y + (S - ch) / 2; f.image(enc, cx, cy, cw, ch)
        im = icon(sign[levels[k]]); d = 14.5; f.circle(cx + cw / 2, cy + ch / 2, d / 2 + 1.2, INK); f.image(im, cx + (cw - d) / 2, cy + ch / 2 - d / 2, d, d * im.height / im.width, 600); f.text(cx + cw / 2, cy + 12.5, f'Level {levels[k]}', 7, '#f4e6bf', 700, ls=0)
        for i in (1, 0): lay(tre, cx + 5 + i * 11, cy + ch - 21 + i * 2.4, 16.5)
    # the mini-boss, its data card and the fog gate
    fx, fy = pos['mini-boss']; card = rounded(Image.open(FR / 'ast-0088-boss-card-black-knight.png')); lay(card, fx + 9, fy + 17, 25); m = cut(Image.open(PHOTO / 'ast-0131-miniature-black-knight.png')); h = 46; w = h * m.width / m.height; f.image(m, fx + S - 21 - w / 2, fy + 58 - h, w, h)
    fog = pic(PHOTO / 'ast-0208-token-fog-gate-2017.png').rotate(90, expand=True); f.image(fog, fx - gap / 2 - 5, mid['mini-boss'][1] - 14.5, 10, 29); f.rect(fx - gap / 2 - 5, mid['mini-boss'][1] - 14.5, 10, 29, 'none', INK, .6)
    f.line(fx - gap / 2, mid['mini-boss'][1] + 14.5, fx - gap / 2, fy + S + 11, RUBRIC, .9, cap='round')
    # the bonfire's side: the shop, the two treasure decks, the spark dial
    stock = (('Weapons', 3, 'ast-0207-equipment-card-shortsword-2017-scan.png'), ('Armour', 3, 'ast-0207-equipment-card-sunless-armour-2017-scan.png'), ('Shields', 2, None), ('Upgrades', 2, 'ast-0207-equipment-card-titanite-shard-2017-scan.png'), ('Spells', 2, 'ast-0207-spell-card-soul-arrow-scan.png'), ('Ember cards', 2, 'ast-0086-equipment-card-ember.png'))
    need(sum(n for _, n, _ in stock[:-1]) == 12, '6.3: the stock of a tier'); gear = {g['name']: g for g in json.loads((ROOT / 'tools/sim/gear.json').read_text(encoding='utf-8'))['items'].values()} if isinstance(json.loads((ROOT / 'tools/sim/gear.json').read_text(encoding='utf-8'))['items'], dict) else {}
    need(all(max(gear[g]['req']) < 25 for g in ('Shortsword', 'Sunless Armour', 'Titanite Shard', 'Soul Arrow') if g in gear), '6.2: the cards of tier one'); w = 28; f.text(2, 9, 'The tier one shop', 7.8, weight=700, anchor='start')
    for i, (name, n, file) in enumerate(stock):
        x, y = 3 + i % 3 * 45, 18 + i // 3 * 59
        if file: h = fan(rounded(Image.open(FR / file)), x, y, w, n)
        else:
            for j in range(n - 1, -1, -1): small_card(f, x + j * 3.6, y - j * .9, w, None, tone='#10161c', r=1.6)
            shield(x + w / 2, y + 21, 1.15)
        f.text(x + (w + (n - 1) * 3.6) / 2, y + 50, f'{name}', 7, ls=0)
    y = 150; f.text(2, y, 'The treasure decks', 7.8, weight=700, anchor='start')
    for x, t in ((3, 'Tier one'), (47, 'Tier two')):
        for i in range(4, -1, -1): h = lay(tre, x + i * 1.5, y + 13 - i * 1.5, 30)
        f.text(x + 18, y + 13 + h + 10, t, 7)
    dial = Image.open(PHOTO / 'ast-0205-token-spark-dial-assembled.png'); f.image(dial, 140, Y0 + 14, 36, 36 * dial.height / dial.width); need(5 - 2 == 3, '7.4: the sparks of a party of two'); f.rect(154.2, Y0 + 39, 6.6, 8.6, '#17120f', None, 0, 1); f.glyph(157.4, Y0 + 43.3, '3', 6.4, IVORY, 700, 'Libre Caslon Text'); f.text(158, Y0 + 14 + 36 * dial.height / dial.width + 9, 'Spark dial', 7)
    # set aside: the main-boss (step 1) and the legendary treasure cards (step 3); beside the last tile, the mini-boss's cards
    ax = pos[1][0] + S + 53; f.rect(ax, 12, W - ax - 1, 97, 'none', GOLD, .6, 2, ' stroke-dasharray="3 2"'); f.text((ax + W) / 2, 9, 'Set aside', 7.8, weight=700)
    m = cut(Image.open(PHOTO / 'ast-0202-boss-model-dancer-of-the-boreal-valley.png')); h = 45; w = h * m.width / m.height; q = (W - ax - 1) / 3; c1, c2, c3 = (ax + 3 * q * k for k in (.165, .49, .80)); f.image(m, c1 - w / 2 + 3, 82 - h, w, h); f.text(c1, 94, 'Main-', 7); f.text(c1, 102.4, 'boss', 7)
    bt = back('boss-treasure')
    for cx, im, word in ((c2, bt, 'Boss'), (c3, tre, 'Legendary')):
        for i in range(2, -1, -1): lay(im, cx - 14 + i * 1.4, 40 - i * 1.4, 27)
        f.text(cx, 94, word, 7, ls=0); f.text(cx, 102.4, 'treasure', 7, ls=0)
    by_ = pos['mini-boss'][1] - 4; f.rect(ax - 44, by_ + 2, W - ax + 43, 83, 'none', GOLD, .6, 2, ' stroke-dasharray="3 2"'); f.text((ax - 44 + W) / 2, by_ - 1.4, 'For the mini-boss', 7.8, weight=700); q = (W - ax + 43) / 3; bk = back('mini-boss-black-knight')
    for i, (n, a, b) in enumerate(((5, 'Behaviour', 'deck'), (3, 'Heat-up', 'cards'))):
        cx = ax - 44 + q * (i + .5)
        for j in range(n - 1, -1, -1): lay(bk, cx - 16 + j * 1.3, by_ + 15 - j * 1.3, 30)
        f.text(cx, by_ + 69, a, 7); f.text(cx, by_ + 77.4, b, 7)
    cx, cy = ax - 44 + q * 2.5, by_ + 36; f.circle(cx, cy, 18, INK, '#9c8141', .8); f.circle(cx, cy, 15.4, 'none', '#9c8141', .5); f.add(f'<path transform="translate({n2(cx)},{n2(cy + 1)}) scale(1.02)" d="M0,8.4 C-9,1.6 -9.4,-2.4 -8.2,-5 C-6.6,-8.4 -1.8,-8 0,-4.4 C1.8,-8 6.6,-8.4 8.2,-5 C9.4,-2.4 9,1.6 0,8.4 Z" fill="{IVORY}"/>'); f.text(cx, by_ + 69, 'Health', 7); f.text(cx, by_ + 77.4, 'dial', 7)
    # the two dashboards: cards in their slots, tokens on their spaces, white cubes on the base tier, the ember token beside
    A = Image.open(PHOTO / 'ast-0132-token-array-souls-wounds-conditions-terrain.png').convert('RGBA'); tok = {n: coin(A, cx, 661 if n != 'Ember' else 676, 109.5 if n != 'Ember' else 123) for cx, n in ((599, 'Heroic action'), (112, 'Luck'), (1083, 'Estus flask'), (1580, 'Ember'))}
    start = json.loads((ROOT / 'tools/sim/gear.json').read_text(encoding='utf-8'))['classes']; dy = 280; dw = 174
    for x, name, file in ((1, 'Herald', 'ast-0135-character-board-2017-herald.png'), (W - dw - 1, 'Warrior', 'ast-0135-character-board-2017-warrior.png')):
        b = pic(PHOTO / file); dh = dw * b.height / b.width; f.image(b, x, dy, dw, dh); f.rect(x, dy, dw, dh, 'none', INK, .8, 1.4); n = len(start[name]['start']) + (name == 'Herald'); need(n == (4 if name == 'Herald' else 3), '6.1')
        for a, c, mark in ((.017, .265, None), (.347, .265, 'ast-0043-one-handed-weapon'), (.182, .508, 'ast-0047-armour')) + (((.182, .024, 'ast-0043-one-handed-weapon'),) if n == 4 else ()):
            w = dw * .155; X, Y = x + dw * a, dy + dh * c; f.rect(X, Y, w, dh * .305, '#10161c', '#c9a24a', .9, 1.4); f.circle(X + w / 2, Y + dh * .152, 9.6, IVORY, '#9c8141', .6)
            if mark is None: shield(X + w / 2, Y + dh * .152, .72, INK); continue
            m = icon(mark); k = 15 / max(m.size); f.image(m, X + w / 2 - m.width * k / 2, Y + dh * .152 - m.height * k / 2, m.width * k, m.height * k, 600)
        for t, a, c in (('Heroic action', .422, .128), ('Luck', .937, .521), ('Estus flask', .422, .855)): r = 8.6; f.image(tok[t], x + dw * a - r, dy + dh * c - r, 2 * r, 2 * r)
        for r in range(4): f.rect(x + dw * .7 - 2.9, dy + dh * (.688 + r * .0617) - 2.9, 5.8, 5.8, '#fbf9f2', INK, .5, .6)
        ex = x + dw + 12 if name == 'Herald' else x - 12; f.image(tok['Ember'], ex - 9.4, dy + dh - 19.4, 18.8, 18.8)
    y = dy + 18; x = 199; f.text(W / 2, y - 4, 'On each dashboard', 7.8, weight=700)
    for i, (t, word) in enumerate((('Heroic action', 'Heroic action token'), ('Luck', 'Luck token'), ('Estus flask', 'Estus flask token'), ('Ember', 'Ember token, beside it'))):
        yy = y + 13 + i * 21; f.image(tok[t], x + 1, yy - 8.6, 17.2, 17.2); f.text(x + 25, yy + 2.6, word, 7, anchor='start', ls=0)
    yy = y + 13 + 84 - 3; f.rect(x + 6.2, yy - 3.4, 6.8, 6.8, '#fbf9f2', INK, .6, .6); f.text(x + 25, yy + 2.6, 'Stat cubes, base tier', 7, anchor='start', ls=0)
    # names, and the steps of the list
    f.text(mid['bonfire'][0], Y0 - 3.4, 'Bonfire tile', 7.4); f.text(mid[1][0], Y0 - 3.4, 'Encounter tile', 7.4); yb = pos['mini-boss'][1] + S + 9.4; f.text(mid['mini-boss'][0], yb, 'Mini-boss tile', 7.4); f.text(fx - gap / 2, yb + 9.4, 'Fog gate', 7.4)
    for x, y, n in ((ax, 13, 1), (1 + dw - 10, dy, 2), (W - 11, dy, 2), (93, 8, 3), (99, 147.4, 3), (W - 9, 13, 3), (pos['bonfire'][0], Y0 + 9, 4), (143, Y0 + 16, 4), (pos[1][0] + S, Y0 + 9, 5), (ax - 43, by_ + 3, 5)): f.badge(x, y, n, 7.4, None)
    return f


def boss_steps():
    """16.2: six movements of a boss, each on a tile of its own with its rule in short beside it."""
    S, r, W, gap, H = 92, 8.8, 252, 16, 100; f = Fig(2 * W + gap, 3 * H - 5.5); num = 'Libre Caslon Text'; T = []
    heads = ('Away', 'Towards', 'Onto a node', 'Turn', 'Rotate', 'Leap')
    words = ('Its back arc turns to an adjacent node furthest from the Knight, any one ringed. It steps back into it.',
             'It turns to face the adjacent node closest to the Knight, then moves forwards into it.',
             'The Knight stood in its left arc before it turned, and so is placed on the left of its base.',
             'It turns 90 degrees; its front arc is shaded. The Knight on its base stays still and is now in the left arc.',
             'It turns 180 degrees. The Knight, in its front arc before, is now in its back arc.',
             'It lands on the Knight\u2019s node, facing as it did. The Knight is pushed to an adjacent node.')
    b1, k1 = (2, 2), (0, 2); d = ranges(k1); near = adjacent(b1); far = [n for n in near if d[n] == max(d[m] for m in near)]
    need(sorted(far) == [(2, 0), (2, 4), (3, 1), (3, 3), (4, 2)] and arcs(b1, k1, (4, 2)) == {'back'}, 'F33, 16.2 Away')
    b2, k2, m2 = (4, 2), (0, 2), (2, 2); d = ranges(k2); near = adjacent(b2); best = [n for n in near if d[n] == min(d[m] for m in near)]
    m2 = best[0]; need(len(best) == 1 and d[b2] > d[m2] > 0, f'F33, 16.2 Towards {best}')
    b3, k3 = (2, 4), (2, 2); need(k3 in adjacent(b3) and arcs(b3, (4, 4), k3) == {'left'}, 'F33, 16.2 Onto a node')
    c = (2, 2); need(arcs(c, (2, 0), (2, 0)) == {'front'} and arcs(c, (4, 2), (2, 0)) == {'left'} and arcs(c, (2, 4), (2, 0)) == {'back'}, 'F33, 16.2 Turn and Rotate')
    b6, k6, p6 = (1, 3), (3, 1), (3, 3); need(p6 in adjacent(k6), 'F33, 16.2 Leap')
    held = ({b1: r, k1: 6.2, **{n: 3.8 for n in far}}, {b2: 0, m2: r, k2: 6.2}, {b3: 0, k3: None}, {c: None}, {c: None, (2, 0): 6.2}, {b6: 0, k6: None, p6: 6.2})
    ghost = lambda q: f.circle(*q, r, 'none', INK, .7, ' stroke-dasharray="1.8 1.5"')
    order = (1, 0, 2, 4, 5, 3)      # the place of each picture: the order of the rules of 16.2
    for i in range(6):
        x, y = (order[i] // 3) * (W + gap), (order[i] % 3) * H; T.append(Tile(f, x + 1, y + 1, S, held=held[i], under=(lambda t: hatch(f, wedge(t, 'right'), GOLD)) if i == 3 else (lambda t: hatch(f, wedge(t, 'back'), GOLD)) if i == 4 else None))
        a = x + S + 12; f.badge(a + 5.6, y + 8.4, order[i] + 1, 5.6, None); f.text(a + 15, y + 11.6, heads[i], 9.1, RUBRIC, 700, 'start')
        for k, l in enumerate(lines(words[i], W - S - 14, 8.8)): f.text(a, y + 27 + k * 11.8, l, 8.8, INK, 400, 'start', num, 0)
    t = T[0]; B, K, Z = t.at(b1), t.at(k1), t.at((4, 2))
    for n in far: t.struck(n, 3.6)
    f.arrow(B, Z, r + 1, 5, w=1.4, head=5); f.boss(*B, r, bearing(b1, k1)); f.character(*K, 6.2, 'K')
    t = T[1]; B, M, K = t.at(b2), t.at(m2), t.at(k2); ghost(B); f.arrow(B, M, r + .6, r + 8, w=1.4, head=5); f.boss(*M, r, bearing(b2, m2)); f.character(*K, 6.2, 'K')
    t = T[2]; B, K = t.at(b3), t.at(k3); ghost(B); f.arrow(B, K, r + .6, r + 1, w=1.4, head=5); f.boss(*K, r, 0); f.turn(*B, r + 3.6, 78, 18, w=1.2, head=4.4); q = K[0] - r - .5; f.circle(q, K[1], 7.1, IVORY); f.character(q, K[1], 6.2, 'K')
    t = T[3]; B = t.at(c); f.turn(*B, r + 13, 14, 76, w=1.3, head=4.8); f.boss(*B, r, 90); q = B[1] - r - .5; f.circle(B[0], q, 7.1, IVORY); f.character(B[0], q, 6.2, 'K')
    t = T[4]; B = t.at(c); f.turn(*B, r + 6.5, 20, 150, w=1.3, head=4.8); f.boss(*B, r, 180); f.character(*t.at((2, 0)), 6.2, 'K')
    t = T[5]; B, K, Q = t.at(b6), t.at(k6), t.at(p6); ghost(B); f.arrow(B, K, r + .6, r + 1, w=1.4, head=5); f.push(K, Q, r + .6, 7); f.boss(*K, r, 0); f.character(*Q, 6.2, 'K')
    return f


def token_plate():
    """2.8: the pieces of the core set by which play is marked, over the full measure: tokens and cubes, then dial and tiles.
    The round tokens are cut from the photograph of AST-0132.6, three more from the component page of the 2017 rulebook
    (AST-0208); the dial, the tiles and the mega-boss board are AST-0205, 0133, 0209, 0098 and 0157."""
    A = Image.open(PHOTO / 'ast-0132-token-array-souls-wounds-conditions-terrain.png').convert('RGBA'); f = Fig(520, 330)
    pic = lambda n: Image.open(PHOTO / f'ast-0208-token-{n}-2017.png').convert('RGB')

    def disc(im):
        im = im.convert('RGBA'); k = 4; m = Image.new('L', (im.width * k, im.height * k)); c = im.width * k / 2; r = 29 * im.width / 60; ImageDraw.Draw(m).ellipse((c - r * k, c - r * k, c + r * k, c + r * k), fill=255); im.putalpha(m.resize(im.size, Image.LANCZOS)); return im

    def tok(x, y, cx, cy, r, D): f.image(coin(A, cx, cy, r), x - D / 2, y - D / 2, D, D)
    y = 14; low = 38
    for x, cx, r, D in ((9, 244, 74, 15), (29, 696, 99, 20), (54, 1198, 124, 25), (90, 1676, 74, 15), (110, 2130, 99, 20), (135, 2632, 124, 25), (163, 3160, 124, 25)): tok(x, y, cx, 124, r, D)
    f.text(32, low, 'Wounds: 1, 3, 5'); f.text(128, low, 'Souls: 1, 3, 5, 8')
    tok(204, y, 1980, 676, 106, 27); f.text(204, low, 'Aggro')
    for x, cx, n in ((259, 599, 'Heroic action'), (310, 112, 'Luck'), (356, 1083, 'Estus flask'), (402, 1580, 'Ember')): tok(x, y, cx, 661 if n != 'Ember' else 676, 109.5 if n != 'Ember' else 123, 27); f.text(x, low, n)
    for x, k in ((451, 'S'), (469, 'D')): cube(f, x, y, 13, k)
    f.rect(487 - 6.5, y - 6.5, 13, 13, IVORY, INK, .8, 1); f.text(469, low, 'Stamina, damage, stat'); y = 65; low = 89
    im = pic('chest'); w = 36; h = w * im.height / im.width; f.image(im, 0, y - h / 2, w, h); f.rect(0, y - h / 2, w, h, 'none', INK, .6); f.text(18, low, 'Chest')
    for x, cx, n in ((68, 673, 'Gravestone'), (116, 1104, 'Barrel'), (158, 2827, 'Trap')): tok(x, y, cx, 1223, 122, 26); f.text(x, low, n)
    im = pic('fog-gate'); w = 58; h = w * im.height / im.width; f.image(im, 219 - w / 2, y - h / 2, w, h); f.rect(219 - w / 2, y - h / 2, w, h, 'none', INK, .6); f.text(219, low, 'Fog gate')
    for x, n in ((286, 'Bleed'), (330, 'Poison'), (377, 'Frostbite'), (425, 'Stagger')): condition(f, n, x, y, 25); f.text(x, low, n)
    f.image(disc(pic('first-activation')), 486 - 13.5, y - 13.5, 27, 27); f.text(486, low, 'First activation')
    top, H = 104, 88; low = 203; x = 0
    im = Image.open(PHOTO / 'ast-0205-token-spark-dial-assembled.png').convert('RGBA'); D = 80; f.image(im, x, top + (H - D) / 2, D, D * im.height / im.width); f.text(x + D / 2, low, 'Spark dial')
    boss = Image.open(OUT / 'ast-0098-boss-behaviour-card-anatomy-2022.png').convert('RGB'); W, h = boss.size; boss = boss.crop((round(W * .091), round(h * .139), round(W * .910), round(h * .891)))
    boss = boss.crop((boss.width // 2, 0, boss.width, boss.height)).rotate(-90, expand=True)
    things = [(Image.open(PHOTO / 'ast-0133-game-tile-bonfire-2017.png').convert('RGB'), 'Bonfire tile'), (Image.open(PHOTO / 'ast-0209-game-tile-2017-encounter-bare.png').convert('RGB'), 'Encounter tile'), (boss, 'Mini-boss tile'),
              (Image.open(PHOTO / 'ast-0117-mega-boss-board-kalameet-forest.png').convert('RGB'), 'Mega-boss board')]
    gap = (520 - 80 - 4 * H) / 4; x = 80 + gap
    for im, n in things: w = H * im.width / im.height; f.image(im, x, top, w, H); f.rect(x, top, w, H, 'none', WALL, .8); f.text(x + w / 2, low, n); x += H + gap
    # the kinds of card
    top, H, low = 218, 100, 329; F = ROOT / 'assets/frames'
    cards = [(rounded(Image.open(F / n).convert('RGBA')), t) for n, t in (('ast-0207-encounter-card-demon-ruins-2017-scan.png', 'Encounter card'), ('ast-0207-equipment-card-shortsword-2017-scan.png', 'Treasure card'), ('ast-0088-enemy-card-skeleton-soldier.png', 'Enemy data card'),
             ('ast-0201-boss-card-dancer-of-the-boreal-valley.png', 'Boss data card'), ('ast-0088-behaviour-card-blade-dance-2017.png', 'Behaviour card'))]
    ws = [H * im.width / im.height for im, _ in cards]; gap = (520 - sum(ws)) / 5; x = gap / 2
    for (im, n), w in zip(cards, ws): f.image(im, x, top, w, H); f.text(x + w / 2, low, n); x += w + gap
    return f


def dashboard_parts():
    """3.1: the printed dashboard with its parts named round it, and the four slots of 3.2 named where they are."""
    im = Image.open(PHOTO / 'ast-0206-dashboard-2017-herald.png').convert('RGB'); w = 256; h = w * im.height / im.width; L, T = 82, 22; f = Fig(w + 2 * L, h + 2 * T); f.image(im, L, T, w, h); f.rect(L, T, w, h, 'none', WALL, .8); r = 5.7
    X = lambda a: L + w * a; Y = lambda b: T + h * b
    parts = [(3, 'L', .13, (.0115, .13), 'Heroic action'), (4, 'L', .40, (.035, .40), 'Equipment slots'), (11, 'L', .855, (.055, .855), 'Ember token'), (8, 'T', .423, (.423, .075), 'Heroic action token'), (7, 'T', .538, (.538, .437), 'Threat'),
             (2, 'R', .16, (.80, .24), 'Illustration'), (1, 'R', .34, (.80, .455), 'Name'), (9, 'R', .49, (.975, .474), 'Luck token'), (6, 'R', .73, (.985, .73), 'Stat track'), (5, 'R', .945, (.985, .945), 'Endurance bar'), (10, 'B', .423, (.423, .905), 'Estus flask token')]
    for n, side, at, (px, py), name in parts:
        x, y = {'L': (L - 13, Y(at)), 'R': (L + w + 13, Y(at)), 'T': (X(at), T - 10), 'B': (X(at), T + h + 10)}[side]; q = math.hypot(X(px) - x, Y(py) - y); x0, y0 = x + (X(px) - x) * r / q, y + (Y(py) - y) * r / q
        f.line(x0, y0, X(px), Y(py), IVORY, 2.2, cap='round'); f.line(x0, y0, X(px), Y(py), RUBRIC, .9, cap='round'); f.circle(X(px), Y(py), 1.5, RUBRIC, IVORY, .4); left = side == 'L' or n == 8
        f.text(x + r - 2 if side == 'L' else x if side in 'TB' else x - r + 2, y + 2.5 if side in 'LR' else y - 1 if side == 'T' else y + 7, name, 7.2, anchor=('end' if left else 'start') if side != 'B' else 'middle')
    for a, b, t in ((.0965, .335, 'Weapon'), (.2615, .095, 'Back-up'), (.4245, .335, 'Weapon'), (.2615, .575, 'Armour')): f.text(X(a), Y(b), t, 5.6, weight=700, ls=.1)
    return f


def flame(f, x, y, h, fill):
    """The heat-up sign of the cards."""
    f.add(f'<path transform="translate({n2(x)},{n2(y)}) scale({h / 16:.3f})" d="M.6,-8 C1.6,-4.6 5.6,-2.4 5.6,2.4 C5.6,5.8 3.2,8 0,8 C-3.2,8 -5.6,5.8 -5.6,2.6 C-5.6,.6 -4.6,-1 -3.6,-2.2 C-3.4,-.8 -3,0 -2.2,.6 C-2.6,-3 -1.4,-6 .6,-8 Z" fill="{fill}"/>')


def pile(f, x, y, n=3, w=21, heat=False):
    """A pile of n cards face down, centred on x, y; heat: heat-up cards."""
    h = w * 1.4
    for i in range(n - 1, -1, -1):
        X, Y = x - w / 2 + i * 1.7, y - h / 2 - i * 1.7; f.rect(X, Y, w, h, INK, IVORY, .6, 1.6)
        if i == 0:
            f.rect(X + 2, Y + 2, w - 4, h - 4, 'none', '#9c8141', .5, .8)
            if heat: flame(f, x, y, h * .42, '#e08a3c')
            else: q = w * .2; f.poly([(x, y - q * 1.3), (x + q, y), (x, y + q * 1.3), (x - q, y)], 'none', '#9c8141', .7)


def boss_set_up():
    spawn, near = (2, 0), (2, 2); goal = [n for n in NODES if n[1] == 4]; d = {n: min(ranges(n)[e] for e in goal) for n in adjacent(spawn)}
    need(d[near] == min(d.values()) and [n for n in d if d[n] == d[near]] == [near], 'F17, 15.2 step 2')
    f = Fig(252, 163); t = Tile(f, 1, 1, S1, 'B', {spawn: 13, (0, 4): None, (2, 4): None}); f.boss(*t.at(spawn), 13, bearing(spawn, near)); f.text(t.at(spawn)[0] + 17, t.at(spawn)[1] + 2.4, 'Boss', anchor='start')
    for n, p in {(0, 4): 'AH', (2, 4): 'KW'}.items():
        for dx, c in zip((-8.4, 8.4), p): f.character(t.at(n)[0] + dx, t.at(n)[1], 7.6, c)
    x = 207
    pile(f, x, 21, 4); f.text(x, 47.6, 'Behaviour deck'); pile(f, x, 75, 3, heat=True); f.text(x, 101.6, 'Heat-up cards')
    f.circle(x, 127, 15, INK, IVORY, .6); f.circle(x, 127, 12.6, 'none', '#9c8141', .5); f.add(f'<path transform="translate({x},128) scale(.8)" d="M0,8.4 C-9,1.6 -9.4,-2.4 -8.2,-5 C-6.6,-8.4 -1.8,-8 0,-4.4 C1.8,-8 6.6,-8.4 8.2,-5 C9.4,-2.4 9,1.6 0,8.4 Z" fill="{IVORY}"/>'); f.text(x, 151.6, 'Health dial')
    return f


def boss_tiles():
    """The printed boss tiles (AST-0098), turned so that the skulls of their spawn nodes stand upright: crowned, the
    main-boss; plain, the mini-boss (compared, point by point, with the boss type icons of the cards)."""
    im = Image.open(OUT / 'ast-0098-boss-behaviour-card-anatomy-2022.png').convert('RGB'); W, H = im.size; im = im.crop((round(W * .091), round(H * .139), round(W * .910), round(H * .891))).rotate(-90, expand=True)
    w = 102; h = w * im.height / im.width; L = 72; f = Fig(252, h + 2); im = ImageEnhance.Brightness(im).enhance(1.35); im = im.resize((round(im.width / 2), round(im.height / 2)), Image.LANCZOS); f.image(im, L, 1, w, h); f.rect(L, 1, w, h, 'none', WALL, 1); x = L + w + 9

    def said(x, y, name, more, anchor):
        f.text(x, y, name, 7.8, anchor=anchor, weight=700, ls=0)
        for i, m in enumerate(more): f.text(x, y + 9.8 * (i + 1), m, 7.8, anchor=anchor, fam='Libre Caslon Text', weight=400, ls=0)
    for y, slug, name in ((.255, 'main-boss-advanced-crowned-skull', 'Main-boss'), (.562, 'mini-boss-standard-skull', 'Mini-boss')):
        Y = 1 + h * y; f.line(L + w * .56, Y, x - 2, Y, IVORY, 2, cap='round'); f.line(L + w * .56, Y, x - 2, Y, RUBRIC, .8, cap='round'); f.image(icon('ast-0069-boss-icon-' + slug), x, Y - 9, 18, 18)
        said(x + 21, Y - 1.2, name, ('spawn node',), 'start')
    # what each encounter is fought on: the whole, or the lower tile alone
    f.add(f'<path d="M{n2(L - 3)},1 h-3.6 V{n2(h + 1)} h3.6 M{n2(L + w + 3)},{n2(1 + h / 2)} h3.6 V{n2(h + 1)} h-3.6" fill="none" stroke="{GOLD}" stroke-width="0.8"/>')
    f.line(L - 11, h - 3.4, L + w * .475, h - 3.4, IVORY, 2, cap='round'); f.line(L - 11, h - 3.4, L + w * .475, h - 3.4, RUBRIC, .8, cap='round'); said(L - 14, h - .8, 'Doorway', (), 'end')
    said(L - 10, h / 2 - 3, 'Main-boss tile', ('both tiles', 'joined'), 'end'); said(x, h * .82, 'Mini-boss tile', ('the lower tile', 'alone'), 'start'); return f


def build_deck():
    f = Fig(252, 67.5); box, a, b = 28, 122, 219; k = dict(w=17)
    pile(f, a, 17, 4, **k); pile(f, b, 17, 3, **k); pile(f, a, 54.5, 3, heat=True, **k); pile(f, b, 54.5, 3, heat=True, **k)
    f.arrow((140, 17), (205, 17), case=None); f.text(171, 12, 'the deck size'); f.arrow((108, 17), (57, 17), case=None); f.text(82, 12, 'the rest'); f.arrow((140, 54.5), (205, 54.5), case=None); f.text(171, 49.5, 'beside the tile'); f.text(107, 57, 'Heat-up cards', anchor='end')
    f.rect(box - 25, 6, 50, 22, TILE, GOLD, .6, 1); f.line(box - 25, 12, box + 25, 12, GOLD, .6); f.text(box, 23, 'The box')
    for x, y, w in ((a, 36.3, 'Other cards'), (b, 36.3, 'Behaviour deck')): f.text(x, y, w)
    return f


def heat_up():
    f = Fig(252, 40); xs = 27, 84, 141, 222; k = dict(w=17)
    pile(f, xs[0], 17, 3, **k); pile(f, xs[1], 17, 2, **k); pile(f, xs[2], 17, 1, heat=True, **k); pile(f, xs[3], 17, 4, **k)
    for x in (55.5, 112.5): f.line(x - 3.2, 17, x + 3.2, 17, INK, 1.4); f.line(x, 13.8, x, 20.2, INK, 1.4)
    f.arrow((158, 17), (205, 17), case=None); f.text(181, 12, 'shuffle')
    for x, t in zip(xs, ('Deck', 'Discard pile', 'Heat-up card', 'New deck')): f.text(x, 37.4, t)
    return f


# figure, AST number, file name, section, what it follows, class, draw, caption, alternative text
FIGURES = [
    ('F1', 164, 'adjacent-nodes', '5.2', 'During an encounter each model', 'beside', adjacent_nodes, '**Adjacent nodes.** Every marked node is adjacent to the character\'s node, the one two rows below included.',
     'A tile seen from above with its thirteen nodes. The Knight stands on the middle node. Eight nodes are marked: the nearest in each of the eight directions. The four corner nodes are not marked.'),
    ('F2', 165, 'range', '5.4', 'Terrain and other models do not block', 'beside', range_, '**Range.** The number on each node is its range from the Assassin. The Assassin\'s own node is at range 0.',
     'A tile with the Assassin on the middle node of the left wall. Five nodes are numbered 1, five are numbered 2, and the two far corners are numbered 3.'),
    ('F3', 166, 'endurance-bar', '3.4', 'A *hollow* character has two hollow cubes', '', endurance_bar, '**The endurance bar.** Above: four stamina cubes, five damage cubes and one free space. Below: a hollow character, with two spaces lost.',
     'Two bars of ten spaces. The upper holds four stamina cubes from the left, one free space, and five damage cubes from the right. The lower has eight empty spaces and two hollow cubes on the right.'),
    ('F4', 167, 'road-to-the-mini-boss', '6.5', 'Place the *fog gate* token at the doorway', 'beside', road, '**The road to the mini-boss.** The bonfire tile, encounter tiles 1 to 4 and the mini-boss tile. The arrow is the order of play and passes through the doorways.',
     'Six tiles in three rows of two. The road runs from the bonfire tile right to tile 1, down to tile 2, left to tile 3, down to tile 4 and right to the mini-boss tile, through a doorway each time. The mini-boss stands on the node by the wall opposite the doorway.'),
    ('F5', 168, 'encounter-set-up', '7.5', 'Place the *aggro* token on the character', '', encounter_set_up, '**An encounter set up.** Each row of the card, 1 to 4, is one node: its icon, then what is placed there. A blank disc is empty. The two spears at the foot mark a trapped encounter: a face-down *trap* token (?) lies on each *basic node* away from the walls with doorways. The characters start on the *entry nodes*, here along the bottom wall.',
     'The encounter card The Forgotten beside its tile. Two Hollow Soldiers stand on the primary spawn node, a Silver Knight Greatbowman at the secondary, a barrel at the primary terrain node; the secondary terrain node is empty. Four trap tokens lie on basic nodes. The four characters stand in pairs on two nodes of the bottom wall.'),
    ('F6', 169, 'push-attack', '8.4', 'The model stays where it is', '', push_attack, '**A push-attack.** Left: the Knight is pushed to the node directly opposite the enemy. Right: no node lies directly opposite; two are equally opposite, and the players choose.',
     'Two tiles. Left: an enemy at the left wall attacks the Knight on the middle node; a dashed arrow shows the Knight pushed on to the node at the right wall. Right: an enemy attacks the Knight, who stands near the right wall; two dashed arrows lead to the two corner-side nodes behind the Knight, of which either may be chosen.'),
    ('F7', 170, 'push-move', '8.4', 'Push each character on the node it enters', 'beside', push_move, '**A push-move.** The Knight holds the *aggro* token. 1 The Assassin is pushed off the enemy\'s node. 2 It moves towards the Knight. 3 It pushes the Knight off the node it enters.',
     'A tile. 1: the Assassin is pushed off the enemy\'s node to the node below. 2: the enemy moves right onto the node of the Knight, who holds the aggro token. 3: the Knight is pushed to the next node on the right.'),
    ('F8', 171, 'attack-icon-anatomy', '9.3', 'A *condition* icon', 'beside', attack_icon, '**An attack icon.** 1 Target. 2 Attack value, on crossed swords for a physical attack. 3 Node attack. 4 Push.',
     'An attack icon: a black shield with the value 4 on crossed swords, and round it a ring for the nearest character, the node attack icon and the push icon, numbered 1 to 4.'),
    ('F9', 172, 'boss-turn', '16', '', 'end', boss_round_played_out, 'The health of Artorias stood at 16. The Assassin now holds the *aggro* token. The deck changes when the next card is due (see §17.6).',
     'Four pictures of one tile. 1 Artorias stands at the foot, facing left. The Knight, at the top, holds the aggro token; the Assassin stands at the left wall. 2 Artorias turns to face up and moves to the middle node. 3 Its front arc is hatched green, its left arc dotted red; the three nodes one away in the front arc are ringed, the Knight on one of them. The attack is physical, of value 6, and staggers. 4 The Assassin has walked onto the left arc of the boss\'s node and holds the aggro token. Three black dice show 2, 2 and 1; less 1, and less the block of 3, that is one wound.'),
    ('F10', 173, 'boss-arcs', '15.6', 'A boss always faces an adjacent', 'beside', boss_arcs, '**Boss arcs.** The boss faces along a column of nodes. The left and back arcs are weak, as in the example. The Assassin stands in two arcs, front and left.',
     'A tile with a boss in the middle facing up and lines that run to the corners and divide the nodes into front, right, back and left arcs. The Herald stands in front, the Knight behind, the Assassin on the line between front and left; left and back are dotted red as weak.'),
    ('F11', 174, 'round-the-boss', '15.6', '**Dodging.** A character who', 'beside', round_the_boss, '**Round the boss.** Three nodes of movement. 1 The Knight steps onto the boss\'s node and keeps the back arc. 2 The Knight moves round to the left arc. 3 The Knight steps off to a node within the left arc.',
     'A tile with a boss in the middle facing up. The Knight goes from the node behind it onto the back of its base, round to the left of the base, and off to the node on the left.'),
    ('F12', 175, 'round-order', '7.5', 'Rounds continue until every enemy', '', round_, '**A round.** Above, an encounter. Below, a boss encounter: the boss takes a turn before each character\'s.',
     'Two rows. Encounter: every enemy, by threat, then every character, in any order. Boss encounter: the boss and then one character, four times over.'),
    ('F13', 176, 'block', '9.4', 'If the sum equals or exceeds', '', block, '**A block.** An attack of 5 against three block dice. The two highest count.',
     'An attack value of 5 on crossed swords, less the two highest dice, 2 and 1, equals two damage. The third die, 0, is struck out.'),
    ('F14', 177, 'character-tokens', '3.5', 'The heroic action, luck and estus flask tokens', '', character_tokens, '**Character tokens.** Heroic action, luck and estus flask show their ready side in front, their used side behind.',
     'The four round tokens of a character: heroic action, luck, estus flask and ember. The first three are shown twice, the bright ready side in front of the dull used side.'),
    ('F15', 178, 'condition-tokens', '8.5', 'Some attacks inflict', '', condition_tokens, '**Condition tokens.** Bleed, poison, frostbite and stagger.',
     'Four black six-sided tokens: a red splash for bleed, a green drop for poison, a blue ice crystal for frostbite, an arrow breaking a shield for stagger.'),
    ('F16', 179, 'nodes-of-a-tile', '5.1', '*Terrain nodes*', 'beside', tile_nodes, '**The nodes of a tile.** Rings without a sign are basic nodes. For a party that comes in by this doorway, the three blue nodes along its wall are the entry nodes.',
     'A tile with a doorway at the bottom and an arrow leading in. Two red signs are spawn nodes and two purple signs terrain nodes; the other nodes are basic. The three nodes along the bottom wall are marked blue as entry nodes.'),
    ('F17', 180, 'boss-set-up', '15.2', 'Place the *aggro* token as in any', '', boss_set_up, '**A boss encounter set up.** The characters stand on entry nodes along the wall of the doorway. The boss stands on its spawn node and faces the adjacent node nearest them. The two piles lie face down.',
     'A tile with its doorway at the bottom. The four characters stand in pairs on two nodes of the bottom wall. The boss stands at the top and faces down, towards the middle node. Beside the tile are the behaviour deck, the heat-up cards and the health dial.'),
    ('F18', 181, 'boss-tiles', '15.3', 'A boss is placed on the *spawn node*', '', boss_tiles, '**The boss tiles.** A main-boss is fought on both, a mini-boss on the lower one alone.',
     'The two printed boss tiles joined along one edge, one above the other. Together they are the main-boss tile, whose spawn node, with a crowned skull, lies in the middle of the upper one. The lower one alone is the mini-boss tile; its spawn node, with a plain skull, lies in the middle of the row farthest from its doorway.'),
    ('F19', 182, 'building-the-behaviour-deck', '15.5', 'Shuffle the heat-up cards and place', '', build_deck, '**Building the behaviour deck.** The heat-up cards are set aside first.',
     'Two rows. Above: the other behaviour cards are shuffled and as many as the deck size are dealt as the behaviour deck; the cards not dealt go to the box. Below: the heat-up cards are shuffled and placed beside the tile.'),
    ('F20', 183, 'heat-up', '15.5', 'Shuffle these cards to form', '', heat_up, '**Heating up.** One heat-up card joins the deck and its discard pile.',
     'The behaviour deck, its discard pile and one heat-up card are shuffled together and form the new deck.'),
    ('F21', 184, 'enemy-data-card', '8.2', 'Each enemy type has a', 'side', enemy_card, '',
     'An enemy data card, the Skeleton Soldier, with ten numbered parts: name, threat, starting health, enemy icon, attack range, block, resist, dodge difficulty, behaviour icons and set symbol.'),
    ('F22', 185, 'boss-data-card', '15.4', 'A boss *data card* holds', 'side', boss_card, '',
     'A boss data card, the Dancer of the Boreal Valley, with eleven numbered parts: name, threat, starting health, boss type icon, behaviour deck size, block, resist, heat-up point, special ability, set symbol, and at the lower left three discs with the numbers 0, 2 and 2, for encounters of Levels 1, 2 and 3.'),
    ('F23', 186, 'behaviour-card', '15.5', 'Every boss *behaviour card* is laid out', 'side', behaviour_card, '',
     'The boss behaviour card Blade Dance with seven numbered parts: name, attack range, dodge difficulty, heat-up symbol, repeat icon, behaviour icons and arc diagram.'),
    ('F24', 187, 'road-to-the-main-boss', '6.6', 'Deal one event card beside each', '', road_on, '**The road to the main-boss.** The bonfire tile, the four encounter tiles and the two boss tiles joined as one. The chain may bend in another way; the arrow is the order of play.',
     'A chain of tiles in two rows. The road runs from the bonfire tile up to tile 1, right through tiles 2 and 3, down to tile 4 and right into the main-boss tile, through a doorway each time. The main-boss tile is two tiles long; the road enters at its short end, and the boss stands in the middle of the far half.'),
    ('F25', 188, 'the-table-set-up', '6', '', 'top', table_set_up, '**The table set up** for the Herald, the Warrior and a mini-boss. The numbers are the steps of the list below.',
     "A plan of the whole table for two characters. In the middle the road of six tiles, three rows of two, with arrows in the order of play: from the bonfire tile at the upper left, where the two characters stand, by four encounter tiles to the mini-boss tile at the lower right, behind the fog gate, on which lie the mini-boss's model and data card. Beside each encounter tile an encounter card, face down, two of Level 1 and two of Level 2, each with two treasure cards on it. At the left the tier one shop: weapons, armour, shields, upgrades, spells and ember cards; below it the tier one and tier two treasure decks and the spark dial at 3. At the right, set aside, the main-boss, its boss treasure and the legendary treasure; below them the mini-boss's behaviour deck, heat-up cards and health dial. Along the foot the dashboards of the Herald and the Warrior, with a shield in the left weapon slot, a weapon in the right and a card in the armour slot; the Herald has a fourth in the back-up slot. A key names the heroic action, luck and estus flask tokens on the dashboard, the ember token beside it, and the white stat cubes on the base tier."),
    ('F26', 189, 'character-dashboard', '3', '', 'top', dashboard_parts, '**A character dashboard,** the Herald\'s, and its parts.',
     'The dashboard of the Herald with eleven parts, named round it: name, illustration, heroic action, equipment slots, endurance bar, stat progression track, threat, and the slots of the heroic action, luck, estus flask and ember tokens. The equipment slots are named on the board: a weapon slot at the left and at the right, between them the back-up slot at the top and the armour slot below it.'),
    ('F27', 190, 'dodge', '9.5', 'Keep the two highest results and work', '', dodge, '**A dodge.** Two green dice against a dodge difficulty of 1: one dodge icon is enough.',
     'One stamina cube is spent. Of two green dodge dice one shows the dodge icon and one is blank. The result, one, equals the dodge difficulty of 1: the attack does not hit and the Assassin moves to an adjacent node.'),
    ('F35', 212, 'parry', '9.6', 'Otherwise the parry fails', '', parry, '**A parry.** The Warrior meets the attack, staggers the Hollow Soldier and strikes back.',
     'One stamina cube is spent. One green dodge die shows the dodge icon and equals the dodge difficulty of 1. The Hollow Soldier receives a stagger token, and crossed swords stand for the riposte.'),
    ('F28', 191, 'a-round-played-out', '10', '', 'end', round_played_out, 'The enemy is dead before the Assassin\'s turn comes, so that turn is not taken.',
     'Four pictures of one tile. 1 A Hollow Soldier stands one node from the Assassin and two from the Warrior; with two characters it has 2 health and attacks for 5. 2 The Soldier moves onto the Assassin\'s node and attacks; the Assassin spends one stamina, rolls one dodge icon against a dodge difficulty of 1 and steps to an adjacent node. 3 The Warrior walks one node and runs one more for one stamina, onto the Soldier\'s node. 4 The Warrior rolls 2 and 2 on two black dice; less the block of 1 that is 3 wounds. The Soldier is struck out.'),
    ('F29', 192, 'boss-arcs-turned', '15.6', 'A boss always faces an adjacent', 'beside', boss_arcs_turned, '**The arcs turn with the boss.** Here it faces along a diagonal.',
     'The same tile with the boss facing the upper right corner. The lines between the arcs run along its row and its column, and the front arc lies at the upper right.'),
    ('F30', 193, 'hollow-soldier-card-read', '9.3', 'An attack on several characters', 'beside', enemy_card_read, '**A card read out.** The Hollow Soldier of the example. 1 It moves one node towards the nearest character. 2 It then attacks the nearest character: physical, value 4. 3 The target must be on its node: range 0. 4 One dodge icon avoids the attack.',
     'The data card of the Hollow Soldier: threat 5, health 1, block 1, resist 1. Four of its parts are numbered: the movement icon with a 1 in its upper arrow and a ring, the attack icon with a 4 on crossed swords and a ring, the range of 0 and the dodge difficulty of 1.'),
    ('F31', 194, 'overhead-cleave-card-read', '16.3', 'An attack without the area icon', 'beside', boss_card_read, '**A behaviour card read out.** 1 A push-move, one node towards the nearest character. 2 An area attack: physical, value 6. 3 It strikes the front arc, in green; the left arc, in red, is weak. 4 A hit staggers. 5 Range 1. 6 Dodge difficulty 1.',
     'The boss behaviour card Overhead Cleave of Artorias. Six of its parts are numbered: the movement icon with a push icon, a 1 and a ring; the attack icon with a 6 on crossed swords and the area icon; the arc diagram, its front arc green, its left arc red and the other two black; the stagger icon; the range of 1 and the dodge difficulty of 1.'),
    ('F33', 210, 'boss-movement', '16.2', '', 'top', boss_steps, '',
     'Six numbered pictures of a tile with a boss and the Knight. 1 Away: the boss in the middle faces the Knight at the left wall; the five nodes further away are ringed and an arrow leads backwards to the one at the right wall. 2 Towards: the boss at the right wall turns to the left and moves to the middle node, the adjacent one nearest the Knight at the left wall. 3 Onto a node: the boss at the foot, which faced right, turns up and moves onto the Knight\'s node; the Knight is on the left side of its base. 4 Turn: the boss has turned from the top to the right; the Knight on its base has not moved and is in its left arc. 5 Rotate: the boss has turned from the top to the foot; the Knight on the node above it is in its back arc. 6 Leap: the boss is placed on the Knight\'s node with its facing unchanged and the Knight is pushed to an adjacent node.'),
    ('F38', 215, 'trap-tokens', '5.5', 'When a character moves or is pushed', '', trap_tokens, '',
     'Three round trap tokens. Face down: two yellow spears in a glowing ring on stone. Blank: bare stone. Sprung: a wall with two white discs on it, a 2 beside a sword for the damage at the left and a 2 beside a rolling figure for the dodge difficulty at the right.'),
    ('F39', 219, 'event-and-trap-cards', '7.8', '', '', event_cards, '',
     'Two cards of the Events Expansion II with their parts named. The event card Emboldened Regiment: the level at the upper left, the set symbol at the upper right, the discard icon below it, and the effect in a panel at the foot. The trap card Howling Tempest: the trap icon at the upper left, the set symbol at the upper right, thirteen nodes of which six are marked with orange spikes, and at the foot, for each of three levels, the damage on a sword, the dodge difficulty and the frostbite icon.'),
    ('F40', 220, 'class-emblem', '6.1', '', '', class_emblem, '',
     'Two pictures joined by a red line. The head of the Cleric\u2019s dashboard, with a small mace on a white disc beside the name; and the starting equipment card Mace, with the same mace on a white disc in its upper right corner.'),
    ('F37', 214, 'special-boss-boards', '15.7', '', '', special_boards, '**The nodes that chapter 17 names,** on the boss sides of their boards. The doorway is at the foot.',
     'Four plans of game boards of seven staggered rows of nodes, each with its doorway at the foot. Asylum Demon: the pillar nodes are the four one step in from each corner along the diagonals. Guardian Dragon: the cage nodes are the four corner nodes. Old Iron King: the Iron King nodes are the middle node of the second row, opposite the doorway, and the outer nodes of the middle row; the first row has only its corner nodes, and the third and fifth rows only their two inner nodes. Executioner\'s Chariot: a wall fills the centre.'),
    ('F34', 211, 'tokens-of-the-core-set', '2.8', '', 'end', token_plate, '**Tokens, tiles and cards.** All are of the core set but the *mega-boss* board and the enemy data card.',
     'Four rows of pieces. First: wound tokens, small black discs with one, three and five skulls; soul tokens, black discs with a white flame and the numbers 1, 3, 5 and 8; aggro, a glowing skull in a red ring; the four round tokens of a character, heroic action, luck, estus flask and ember; a black, a red and a white cube. Second: chest; gravestone and barrel, round tokens that show each; trap, two yellow spears in a ring; fog gate, a long white strip; bleed, poison, frostbite and stagger, black six-sided tokens; first activation, a golden disc. Third: the spark dial, a bonfire with a number in its window; the bonfire tile; an encounter tile with tokens on it; the mini-boss tile; and the forest board of Black Dragon Kalameet. Fourth: the encounter card Demon Ruins, the treasure card Shortsword, the data cards of the Skeleton Soldier and the Dancer of the Boreal Valley, and the behaviour card Blade Dance.'),
]


def table():
    out = []
    for no, ast, slug, sec, after, cls, draw, caption, alt in FIGURES:
        f = draw(); out.append({'figure': no, 'ast': f'AST-{ast:04d}', 'file': f'assets/diagrams/ast-{ast:04d}-{slug}.svg', 'width': f'{n2(f.w)}pt', 'height': f'{n2(f.h)}pt',
                                'section': sec, 'after_text': after, 'class': cls, 'caption': caption, 'alt': alt})
    return out


if __name__ == '__main__':
    if '--list' in sys.argv:
        print(json.dumps(table(), ensure_ascii=False, indent=1))
    else:
        for no, ast, slug, sec, after, cls, draw, caption, alt in FIGURES:
            f = draw(); p = OUT / f'ast-{ast:04d}-{slug}.svg'; p.write_text(f.svg(caption.split('**')[1].rstrip('.,') if '**' in caption else slug.replace('-', ' ').capitalize()), encoding='utf-8')
            print(f'{no:4} {p.relative_to(ROOT)}  {n2(f.w)} x {n2(f.h)} pt  {p.stat().st_size // 1024} KB')
        draw_marks()
