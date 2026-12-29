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


def back():
    """The back-cover ground, its pale panel warmed to the parchment of the pages (build/tex/back.jpg). The dark
    stone around the panel is left as it is: the warmth is given in proportion to the lightness."""
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(ROOT / 'assets/textures/ast-0143-back-cover-dark-stone-bg.png').convert('RGB')).astype(np.float32)
    k = (im.mean(axis=2, keepdims=True) / 255.0) ** 1.5
    warm = im * (1 - k) + im * np.array([0.975, 0.925, 0.80], np.float32) * k
    (OUT / 'tex').mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(warm, 0, 255).astype(np.uint8)).save(OUT / 'tex/back.jpg', quality=92)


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
        if fixes.get(p.stem):
            im = redraw(im, fixes[p.stem])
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


def redraw(im, fix):
    """An icon cut from a printed card carries that card's sample number, and often a pale disc with a thin ring. In a
    line of text the number would read as part of the rule and the disc as a blot, so both go (`icon_fixes` in the
    tuning file; boxes are fractions of the icon: left, top, right, bottom):
    ink      keep the dark drawing alone, as ink on a clear ground; the number is the darkness below which it counts
    fill     light holes wholly inside the drawing are closed (a number cut out of a black shape)
    keep     joined parts of the ink smaller than this share of the largest go (what is left of a ring or a ground)
    clear    boxes made clear
    rim      what lies farther from the middle than this share of the width is made clear
    paint    boxes set in the drawing's own ink
    inpaint  boxes smoothed over from their rims (a number on a shaded ground)"""
    import numpy as np
    from PIL import ImageDraw, ImageFilter
    a = np.asarray(im.convert('RGBA')).astype(np.float32).copy(); h, w = a.shape[:2]
    at = lambda b: (slice(int(h * b[1]), int(h * b[3])), slice(int(w * b[0]), int(w * b[2])))
    for b in fix.get('inpaint', []):
        r = at(b); part = a[r]; dark = part[:, :, :3].mean(axis=2); ref = np.median(dark)
        if fix.get('whole_box'): hole = np.ones_like(dark, bool); hole[0] = hole[-1] = False; hole[:, 0] = hole[:, -1] = False
        else:
            hole = np.abs(dark - ref) > fix.get('off', 34)
            hole = np.asarray(Image.fromarray((hole * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5))) > 0
        fillv = part[~hole].mean(axis=0) if (~hole).any() else part.mean(axis=(0, 1)); part[hole] = fillv
        for _ in range(900):
            q = np.pad(part, ((1, 1), (1, 1), (0, 0)), mode='edge'); avg = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4
            part[hole] = avg[hole]
        a[r] = part
    if fix.get('ink'):
        lum = a[:, :, :3].mean(axis=2) * a[:, :, 3] / 255 + 238 * (1 - a[:, :, 3] / 255); lim = float(fix['ink'])
        cov = np.clip((lim + 26 - lum) / 52, 0, 1)
        for b in fix.get('clear', []): cov[at(b)] = 0
        if fix.get('rim'):                                             # the printed ring, a circle about the middle
            yy, xx = np.mgrid[0:h, 0:w]; cov[np.hypot((xx + .5) / w - .5, (yy + .5) / h - .5) > fix['rim']] = 0
        cov[cov < .12] = 0
        for b in fix.get('paint', []): cov[at(b)] = 1
        solid = Image.fromarray((np.pad(cov > .5, 1) * 255).astype('uint8')).copy()
        if fix.get('keep'):
            m = np.asarray(solid).copy(); parts = []
            while (m == 255).any():
                y, x = np.argwhere(m == 255)[0]; t = Image.fromarray(m).copy(); ImageDraw.floodfill(t, (int(x), int(y)), 100); got = np.asarray(t) == 100
                parts.append((got.sum(), got)); m[got] = 0
            top = max((n for n, _ in parts), default=0); best = np.any([g for n, g in parts if n >= max(1, top * fix['keep'])], axis=0)
            grown = np.asarray(Image.fromarray((best * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5)))[1:-1, 1:-1] > 0; cov = cov * grown
        if fix.get('fill'):
            m = solid.copy(); ImageDraw.floodfill(m, (0, 0), 128); hole = np.asarray(m)[1:-1, 1:-1] == 0
            grown = np.asarray(Image.fromarray((hole * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5))) > 0; cov = np.where(grown, np.maximum(cov, 1.0), cov)
        if fix.get('colour'): a[:, :, 3] = cov * 255                 # the drawing keeps its colours, the ground goes
        else: a[:, :, :3] = (30, 26, 25); a[:, :, 3] = cov * 255
    return Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA')


def icons_stale():
    """True if an icon has no trimmed copy, or one older than its source or the fixes of layout/tuning.json's making."""
    made = max((ROOT / 'layout/tuning.json').stat().st_mtime, pathlib.Path(__file__).stat().st_mtime)
    for p in (ROOT / 'assets/icons').glob('*.png'):
        q = OUT / 'icons' / p.name
        if not q.exists() or q.stat().st_mtime < max(made, p.stat().st_mtime):
            return True
    return False


def figures():
    """Figures placed by layout/tuning.json: composite onto the parchment ground and apply the crop given there
    (fractions of width and height: left, top, right, bottom). Written to build/fig/<source name>.png. A vector
    figure (.svg) is copied as it is and stays vector in the PDF. The pictures of a row are prepared one by one.
    A picture is made again only if its source, its settings or this file has changed (build/fig/recipes.json)."""
    import hashlib, json
    tun = json.loads((ROOT / 'layout/tuning.json').read_text(encoding='utf-8'))
    (OUT / 'fig').mkdir(parents=True, exist_ok=True); n = 0
    book = OUT / 'fig/recipes.json'; made = json.loads(book.read_text(encoding='utf-8')) if book.exists() else {}
    tool = hashlib.sha1(pathlib.Path(__file__).read_bytes()).hexdigest()
    for f in [x for e in tun.get('figures', []) for x in (e.get('row') or [e])]:
        if f['file'].endswith('.svg'):
            import shutil
            shutil.copyfile(ROOT / f['file'], OUT / 'fig' / pathlib.Path(f['file']).name); n += 1
            continue
        name = pathlib.Path(f['file']).name; st = (ROOT / f['file']).stat()
        recipe = json.dumps([tool, st.st_mtime_ns, st.st_size, {k: f.get(k) for k in ('file', 'crop', 'upscale', 'masks', 'badges', 'fade', 'rotate', 'tone', 'lift')}], sort_keys=True)
        if made.get(name) == recipe and (OUT / 'fig' / name).exists():
            continue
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
        if f.get('tone'):       # the photographed and the rendered models in one neutral grey, of one depth
            im = grey_model(im)
        if f.get('lift'):       # a board printed almost black is lightened, so that its nodes can be seen
            im = Image.merge('RGBA', [c.point(lambda v: round(255 * (v / 255) ** f['lift'])) for c in im.split()[:3]] + [im.getchannel('A')])
        if f.get('rotate'):     # a component photographed upside down
            im = im.rotate(-f['rotate'], expand=True)
        im.save(OUT / 'fig' / name); made[name] = recipe; n += 1
    book.write_text(json.dumps(made, indent=0), encoding='utf-8')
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


def grey_model(im, mean=112.0, spread=50.0):
    """A miniature without its colour cast, its tones set to one mean and one spread: the makers' pictures range from
    blue-grey photographs to grey renders, and side by side they read as different things."""
    import numpy as np
    a = np.asarray(im.convert('RGBA')).astype(np.float32).copy(); on = a[:, :, 3] > 200
    if not on.any(): return im
    g = a[:, :, :3] @ np.array([.3, .59, .11], np.float32); m, d = g[on].mean(), max(g[on].std(), 1.0)
    g = np.clip(mean + (g - m) * min(1.6, max(.7, spread / d)), 6, 246)
    a[:, :, :3] = g[:, :, None] * np.array([1.0, .985, .955], np.float32)
    return Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA')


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
        font_file = ROOT / 'assets/fonts/static/LibreCaslonText-Bold.ttf'
        for x, y, label, *rest in badges:
            rad = int(w * (rest[0] if rest else 0.03)); cx, cy = int(w * x), int(h * y)
            glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(122, 38, 22, 255), outline=(251, 246, 232, 255), width=max(2, rad // 9))
            im.alpha_composite(glow)
            font = ImageFont.truetype(str(font_file), int(rad * 1.4))
            d = ImageDraw.Draw(im); bb = d.textbbox((0, 0), str(label), font=font)
            d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), str(label), font=font, fill=(251, 246, 232, 255))
    return im


if __name__ == '__main__':
    print('lava crop', lava(), '· page leaves', leaves(), '· icons trimmed', icons(), '· figures', figures())
