#!/usr/bin/env python3
"""Derive the layout's working images from the logged source assets (never edits the sources).
 - build/tex/lava_scales_clean.jpg : logo-free crop of AST-0142 (the 2017 lava-scale texture carries the game's
   logo lock-up in its upper half; the wordmark is used nominatively only, so banners and the cover use the
   lower, logo-free field of scales)
 - build/tex/leaf_left.jpg, leaf_right.jpg : the page grounds, cut from the parchment
   leaves of the 2022 rulebook (AST-0141, AST-0140): the leather edge and the stack of page edges on the outer
   side are drawn narrower than in the source, so that they stand clear of a text block with equal side margins
 - build/icons/*.png : each icon in assets/icons trimmed to its inked bounds, so that inline icons share a
   consistent optical height
Derivatives are regenerated on demand and are not tracked; they are recorded in 22_asset_extraction_log.md."""
import pathlib
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'build'


def lava():
    src = Image.open(ROOT / 'assets/textures/ast-0142-lava-scale-cover-texture.png').convert('RGB')
    w, h = src.size
    crop = src.crop((int(w * 0.13), int(h * 0.455), int(w * 0.87), int(h * 0.845)))
    (OUT / 'tex').mkdir(parents=True, exist_ok=True)
    crop.save(OUT / 'tex/lava_scales_clean.jpg', quality=90)
    return crop.size


def leaves(dpi=250):
    """Page grounds, fine enough for the printer (250 ppi, close to the source's own). Each source leaf is resized in nine parts: the outer edge (leather and
    page stack) and the head and foot bands are set to fixed widths in points, the parchment field fills the rest."""
    (OUT / 'tex').mkdir(parents=True, exist_ok=True)
    k = dpi / 72; W, H = round(612 * k), round(792 * k)
    edge, head, foot = round(LEAF['edge'] * k), round(LEAF['head'] * k), round(LEAF['foot'] * k)
    for name, src_name, outer_left in (('leaf_left', 'ast-0141-parchment-left-page-bg.png', True),
                                       ('leaf_right', 'ast-0140-parchment-right-page-bg.png', False)):
        src = Image.open(ROOT / 'assets/textures' / src_name).convert('RGB')
        if not outer_left: src = src.transpose(Image.FLIP_LEFT_RIGHT)
        w, h = src.size
        x0, x1 = LEAF['src_x']; y0, y1, y2, y3 = LEAF['src_y']
        cols = [(x0, x1, 0, edge), (x1, w, edge, W)]
        rows = [(y0, y1, 0, head), (y1, h - y2, head, H - foot), (h - y2, h - y3, H - foot, H)]
        out = Image.new('RGB', (W, H))
        for sx0, sx1, dx0, dx1 in cols:
            for sy0, sy1, dy0, dy1 in rows:
                out.paste(src.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS), (dx0, dy0))
        r, g, b = out.split()      # a little warmth: the scan is nearly neutral and reads as white
        out = Image.merge('RGB', (r.point(lambda v: round(v * LEAF['warm'][0])), g.point(lambda v: round(v * LEAF['warm'][1])),
                                  b.point(lambda v: round(v * LEAF['warm'][2]))))
        if not outer_left: out = out.transpose(Image.FLIP_LEFT_RIGHT)
        out.save(OUT / 'tex' / f'{name}.jpg', quality=86, optimize=True)
    # one pixel of ink, drawn out into the hairline rules of the folio and the front-matter titles
    Image.new('RGB', (4, 4), (88, 78, 62)).save(OUT / 'tex/ink.png')
    return W, H


# the leaf in points: outer edge (leather and page stack), head and foot bands; and where those parts lie in the source (px)
LEAF = {'edge': 29, 'head': 13, 'foot': 14, 'src_x': (72, 285), 'src_y': (62, 128, 128, 56), 'warm': (0.995, 0.975, 0.925)}


def icons():
    (OUT / 'icons').mkdir(parents=True, exist_ok=True)
    n = 0
    import json
    from PIL import ImageDraw, ImageFilter
    fixes = json.loads((ROOT / 'layout/tuning.json').read_text(encoding='utf-8')).get('icon_fixes', {})
    for p in sorted((ROOT / 'assets/icons').glob('*.png')):
        im = Image.open(p).convert('RGBA')
        # stray marks cut in with the icon (fragments of neighbouring text in the source plate) are erased
        for l, t, r, b in fixes.get(p.stem, {}).get('erase', []):
            ImageDraw.Draw(im).rectangle((int(im.width * l), int(im.height * t), int(im.width * r), int(im.height * b)), fill=(0, 0, 0, 0))
        # an icon cut out with a half-transparent square of parchment around it loses the square: everything
        # joined to a corner and less than fully opaque is cleared
        al = im.getchannel('A'); w, h = im.size
        corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
        if max(al.getpixel(c) for c in corners) > 8:
            # background = not fully opaque AND (nearly clear OR close to the corner's own grey); a pale disc
            # behind a silhouette is a different colour and stays
            refs = [im.getpixel(c)[:3] for c in corners if al.getpixel(c) > 8]
            px = im.load(); m = Image.new('L', im.size, 0); mp = m.load()
            for y in range(h):
                for x in range(w):
                    r_, g_, b_, a_ = px[x, y]
                    if a_ < 40 or (a_ < 235 and min(max(abs(r_ - q[0]), abs(g_ - q[1]), abs(b_ - q[2])) for q in refs) < 48):
                        mp[x, y] = 128
            for c in corners:
                if m.getpixel(c) == 128:
                    ImageDraw.floodfill(m, c, 255)
            keep = m.point(lambda v: 0 if v == 255 else 255).filter(ImageFilter.GaussianBlur(0.7))
            im.putalpha(Image.composite(al, Image.new('L', im.size, 0), keep.point(lambda v: 255 if v > 127 else 0)))
        box = im.getchannel('A').point(lambda a: 255 if a > 12 else 0).getbbox()
        if box:
            im = im.crop(box)
        if im.height > 160:   # 160 px is ample for a 10 pt inline icon at 600 dpi
            im = im.resize((max(1, round(im.width * 160 / im.height)), 160), Image.LANCZOS)
        im.save(OUT / 'icons' / p.name); n += 1
    return n


def figures():
    """Figures placed by layout/tuning.json: composite onto the parchment ground and apply the crop given there
    (fractions of width and height: left, top, right, bottom). Written to build/fig/<source name>.png."""
    import json
    tun = json.loads((ROOT / 'layout/tuning.json').read_text(encoding='utf-8'))
    (OUT / 'fig').mkdir(parents=True, exist_ok=True); n = 0
    for f in tun.get('figures', []):
        im = Image.open(ROOT / f['file']).convert('RGBA')
        if f.get('crop'):
            l, t, r, b = f['crop']; w, h = im.size
            im = im.crop((int(w * l), int(h * t), int(w * r), int(h * b)))
        if max(im.size) > 1600:
            s = 1600 / max(im.size); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        if f.get('upscale'):    # a small scan is enlarged first, so that the call-out badges drawn on it are sharp
            k = f['upscale']; im = im.resize((im.width * k, im.height * k), Image.LANCZOS)
        im = withhold(im, f.get('masks', []), f.get('badges', []))
        im = clear_ground(im)
        for side in f.get('fade', []):
            im = fade_edge(im, side)
        im.save(OUT / 'fig' / pathlib.Path(f['file']).name); n += 1
    return n


def clear_ground(im, tol=20, light=222):
    """A diagram scanned with the pale ground of the page it came from is given a transparent ground, so that it
    stands on the leaf of this book and not on a pale box: the ground is the region that touches the picture's
    edge and stays within `tol` of the edge's own colour. A picture with a dark or transparent edge is left alone."""
    import numpy as np
    from PIL import ImageDraw, ImageFilter
    a = np.asarray(im.convert('RGBA')).astype(np.int16)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if edge[:, 3].mean() < 250 or edge[:, :3].mean() < light:
        return im
    ground = np.median(edge[:, :3], axis=0)
    near = (np.abs(a[:, :, :3] - ground).max(axis=2) <= tol) & (a[:, :, 3] > 250)
    # one flood from a rim added round the picture reaches every part of the ground that touches an edge
    rim = np.pad(near, 1, constant_values=True)
    mask = Image.fromarray((rim * 255).astype('uint8')).convert('L').copy(); ImageDraw.floodfill(mask, (0, 0), 128)
    bg = np.asarray(mask)[1:-1, 1:-1] == 128
    # how far a pixel is from the ground colour decides how much of it stays: pale fringes fade, ink stays whole
    dist = np.abs(a[:, :, :3] - ground).max(axis=2).astype(np.float32)
    soft = (np.asarray(Image.fromarray((bg * 255).astype('uint8'), 'L').filter(ImageFilter.MaxFilter(5))) > 0) & ~bg
    alpha = np.where(bg, 0, 255).astype(np.float32)
    alpha[soft] = np.clip((dist[soft] - tol * 0.4) / 42.0, 0, 1) * 255
    out = a.copy(); out[:, :, 3] = alpha.astype(np.int16)
    return Image.fromarray(out.astype('uint8'), 'RGBA')


def fade_edge(im, side, share=0.14):
    """Fade one edge of a cut-out to nothing. Used where the source render is cut off by its own frame (a wing
    tip, a sword point): the model then leaves the picture softly instead of ending in a straight cut."""
    im = im.convert('RGBA'); w, h = im.size
    n = max(2, int((w if side in ('left', 'right') else h) * share))
    ramp = Image.new('L', (w, h), 255); px = ramp.load()
    for i in range(n):
        v = int(255 * (i / n) ** 1.5)
        if side == 'right':
            for y in range(h): px[w - 1 - i, y] = v
        elif side == 'left':
            for y in range(h): px[i, y] = v
        elif side == 'top':
            for x in range(w): px[x, i] = v
        else:
            for x in range(w): px[x, h - 1 - i] = v
    from PIL import ImageChops
    im.putalpha(ImageChops.multiply(im.getchannel('A'), ramp))
    return im


def withhold(im, masks, badges):
    """Blank the areas of a plate that are withheld from the book (painted illustrations under provenance
    review) and redraw any call-out badge the blanking removed. Boxes and badge centres are fractions of the
    cropped plate. A mask is {"box": [l, t, r, b], "shape": "rect" | "ellipse", "fill": "auto" | "#rrggbb",
    "feather": px}; "auto" takes the median colour of a thin ring just outside the box."""
    from PIL import ImageDraw, ImageFilter, ImageFont
    if not masks and not badges:
        return im
    im = im.convert('RGBA'); w, h = im.size; orig = im.convert('RGB')
    for m in masks:
        l, t, r, b = m['box']; box = (int(w * l), int(h * t), int(w * r), int(h * b))
        fill = m.get('fill', 'auto')
        if fill == 'auto':
            g = max(4, w // 160); px = im.convert('RGB').load(); ring = []
            for x in range(max(0, box[0] - g), min(w, box[2] + g), 3):
                for y in (max(0, box[1] - g), min(h - 1, box[3] + g - 1)):
                    ring.append(px[x, y])
            for y in range(max(0, box[1] - g), min(h, box[3] + g), 3):
                for x in (max(0, box[0] - g), min(w - 1, box[2] + g - 1)):
                    ring.append(px[x, y])
            ring.sort(key=lambda c: sum(c)); fill = ring[len(ring) // 2]
        if isinstance(fill, dict):
            # ground-matched fill: every row takes the colour the plate has at a clean reference column, so the
            # blanked area follows the card's own gradient and leaves no seam
            rx = int(w * fill['ref_x']); src = orig.load(); layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); lp = layer.load()
            for y in range(max(0, box[1] - 12), min(h, box[3] + 12)):
                px = sorted(src[x, y] for x in range(max(0, rx - 4), min(w, rx + 5)))
                col = px[len(px) // 2] + (255,)
                for x in range(max(0, box[0] - 12), min(w, box[2] + 12)):
                    lp[x, y] = col
            mk = Image.new('L', im.size, 0); d = ImageDraw.Draw(mk)
        else:
            layer = Image.new('RGBA', im.size, fill); mk = Image.new('L', im.size, 0); d = ImageDraw.Draw(mk)
        (d.ellipse if m.get('shape') == 'ellipse' else d.rectangle)(box, fill=255)
        if m.get('feather', 8):
            mk = mk.filter(ImageFilter.GaussianBlur(m.get('feather', 8)))
        im.paste(layer, (0, 0), mk)
        if m.get('outline'):
            d = ImageDraw.Draw(im)
            (d.ellipse if m.get('shape') == 'ellipse' else d.rectangle)(box, outline=m['outline'], width=m.get('outline_width', max(2, w // 300)))
    if badges:
        font_file = ROOT / 'assets/fonts/static/LibreCaslonText-Regular.ttf'
        for x, y, label, *rest in badges:
            rad = int(w * (rest[0] if rest else 0.03)); cx, cy = int(w * x), int(h * y)
            glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(226, 234, 170, 255))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(1, rad // 9))))
            font = ImageFont.truetype(str(font_file), int(rad * 1.45))
            d = ImageDraw.Draw(im); bb = d.textbbox((0, 0), str(label), font=font)
            d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), str(label), font=font, fill=(52, 54, 40, 255))
    return im


if __name__ == '__main__':
    print('lava crop', lava(), '· page leaves', leaves(), '· icons trimmed', icons(), '· figures', figures())


def compose(src, box, aspect, at=0.5, mode='auto', px_h=503, feather=0.5):
    """A painting framed on its subject for a slot of a given shape (width / height).

    `box` is the part of the painting that must be seen, as fractions (x0, y0, x1, y1). A box wider than the slot
    grows upwards and downwards; a box narrower than the slot is given the painting on either side of it, with the
    box standing at `at` across the slot (0 left, 0.5 centre, 1 right). Where the slot then reaches past the edge
    of the painting, the painting's own ground is carried on: a flat ground as its colour, any other ground as a
    blurred mirror of the painting, and the last part of the painting fades into it. Nothing is stretched."""
    import numpy as np
    from PIL import ImageFilter
    im = Image.open(ROOT / src).convert('RGB'); W, H = im.size
    x0, y0, x1, y1 = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    if (x1 - x0) / (y1 - y0) > aspect:
        nh = (x1 - x0) / aspect; c = (y0 + y1) / 2
        y0 = min(max(c - nh / 2, 0), max(H - nh, 0)); y1 = min(y0 + nh, H)
    sh = y1 - y0; ww = aspect * sh
    if W < ww <= W * 1.05:
        # a strip that asks for a sliver more than the painting has is made a little lower instead
        c = (y0 + y1) / 2; sh = W / aspect; y0, y1 = c - sh / 2, c + sh / 2; ww = W
    wx0 = (x0 + x1) / 2 - at * ww
    if ww <= W:
        wx0 = min(max(wx0, 0), W - ww)
    y0, y1 = int(round(y0)), int(round(y1)); sh = y1 - y0; ww = int(round(aspect * sh)); wx0 = int(round(wx0))
    strip = np.asarray(im.crop((0, y0, W, y1)), dtype=np.float32)
    left, right = max(0, -wx0), max(0, wx0 + ww - W)
    if left or right:
        edge = max(4, W // 50)
        flat = lambda a: float(a.reshape(-1, 3).std(axis=0).max()) < 7 and float(a.mean()) < 40
        fl, fr = flat(strip[:, :edge]), flat(strip[:, -edge:])
        if mode == 'flat' or (mode == 'auto' and (fl or not left) and (fr or not right)):
            canvas = np.empty((sh, left + W + right, 3), np.float32)
            canvas[:, :left + W // 2] = np.median(strip[:, :edge].reshape(-1, 3), axis=0)
            canvas[:, left + W // 2:] = np.median(strip[:, -edge:].reshape(-1, 3), axis=0)
            fpx = int(edge * 2)
        else:
            pad = np.pad(strip, ((0, 0), (left, right), (0, 0)), mode='symmetric')
            soft = Image.fromarray(pad.astype('uint8')).filter(ImageFilter.GaussianBlur(sh / 7))
            canvas = np.asarray(soft, dtype=np.float32) * 0.82
            # the carried-on ground darkens away from the painting, so that it reads as shadow and not as picture
            fall = np.ones(left + W + right, np.float32)
            if left: fall[:left] = np.linspace(0.3, 1, left) ** 1.2
            if right: fall[left + W:] = np.linspace(1, 0.3, right) ** 1.2
            canvas *= fall[None, :, None]
            fpx = int(min(W * 0.3, sh * feather))
        alpha = np.ones(W, np.float32)
        ramp = np.linspace(0, 1, fpx, dtype=np.float32) ** 1.5
        if left: alpha[:fpx] = ramp
        if right: alpha[-fpx:] = np.minimum(alpha[-fpx:], ramp[::-1])
        a = alpha[None, :, None]
        canvas[:, left:left + W] = strip * a + canvas[:, left:left + W] * (1 - a)
        strip = canvas; wx0 += left
    out = Image.fromarray(strip[:, wx0:wx0 + ww].clip(0, 255).astype('uint8'))
    if sh > px_h:
        out = out.resize((int(round(px_h * aspect)), px_h), Image.LANCZOS)
    return out
