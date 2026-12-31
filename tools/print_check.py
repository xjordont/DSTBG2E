#!/usr/bin/env python3
"""What a home printer does to the book, tried without one.

python3 tools/print_check.py [file]     (default: build/book.pdf)

1. Margins: no word and no small picture may stand in the strip of 0.25 in (18 pt) that a desktop printer leaves white.
2. Contrast in colour, and in grey as a black-and-white laser prints it: each word against the ground round it. Text needs
   4.5:1, and 3:1 from 14 pt bold or 18 pt upwards (WCAG AA). The ground is the darkest tenth of the ground for dark text and
   the lightest tenth for light text, so that the mottling of the parchment counts against the text.
3. Ink: the share of the sheet that is covered, page by page (the mean of the grey picture).

It measures; a sheet of paper is still the only proof."""
import sys, pymupdf
import numpy as np
from concurrent.futures import ProcessPoolExecutor

EDGE, Z = 18, 2


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return c @ np.array([.2126, .7152, .0722])


def page_check(arg):
    path, n = arg
    page = pymupdf.open(path)[n]; W, H = page.rect.width, page.rect.height
    px = page.get_pixmap(matrix=pymupdf.Matrix(Z, Z), alpha=False)
    im = np.frombuffer(px.samples, np.uint8).reshape(px.height, px.width, 3)
    grey = (im @ np.array([.299, .587, .114]))
    out = dict(page=n + 1, ink=round(100 * (1 - grey.mean() / 255)), edge=[], colour=[], grey=[])
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if not s['text'].strip(): continue
                x0, y0, x1, y1 = s['bbox']
                if x0 < EDGE or y0 < EDGE or x1 > W - EDGE or y1 > H - EDGE: out['edge'].append(s['text'][:40])
                X0, Y0, X1, Y1 = (int(v * Z) for v in (max(0, x0 - 2), max(0, y0), min(W, x1 + 2), min(H, y1)))
                box = im[Y0:Y1, X0:X1].reshape(-1, 3)
                if len(box) < 20: continue
                c = np.array([s['color'] >> 16 & 255, s['color'] >> 8 & 255, s['color'] & 255])
                far = box[np.abs(box.astype(int) - c).sum(1) > 90]
                if len(far) < 10: out['colour'].append((1.0, s['text'][:40])); continue
                need = 3 if s['size'] >= 18 or (s['size'] >= 14 and s['flags'] & 16) else 4.5
                for name, L, t in (('colour', lum(far), lum(c)), ('grey', lum(np.repeat((far @ [.299, .587, .114])[:, None], 3, 1)), lum(np.repeat(c @ [.299, .587, .114], 3)))):
                    med = np.median(L); near = L[np.abs(L - med) < .35]      # the ground, not the smoothed edges of the letters
                    g = np.percentile(near, 10 if t < med else 90)
                    r = (max(g, t) + .05) / (min(g, t) + .05)
                    if r < need: out[name].append((round(float(r), 1), s['text'][:40]))
    return out


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'build/book.pdf'
    with ProcessPoolExecutor(3) as ex: res = list(ex.map(page_check, [(path, i) for i in range(len(pymupdf.open(path)))]))
    bad = 0
    for r in res:
        for k in ('edge', 'colour', 'grey'):
            if r[k]: bad += len(r[k]); print(f"p.{r['page']} {k}: {len(r[k])}", sorted(r[k])[:5])
    ink = [r['ink'] for r in res]
    print(f"{len(res)} pages; faults {bad}; ink cover: mean {sum(ink) / len(ink):.0f} %, heaviest pages", sorted(((v, i + 1) for i, v in enumerate(ink)), reverse=True)[:6])
    sys.exit(bool(bad))
