"""Takes the language flag of the scans' website off the boss data cards (it is not printed on the cards).

Under the flag the printed design is symmetrical: the corner of the text frame is the mirror of the corner at the left,
and the symbols that are symmetrical are mirrored on their own axis. The Iron Keep symbol is not quite: its rock is completed
by the small clean scan of the same card (ast-0088). Nothing else of a card is touched."""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/frames/ast-0201-boss-card-')

def flag(a):
    """Centre of the flag: the best place for its disc, by its saturated reds and blues."""
    s = a[1100:1240, 760:890].astype(int); R, G, B = s[..., 0], s[..., 1], s[..., 2]
    m = (((B > 90) & (B - R > 45) & (G < 110)) | ((R > 170) & (G < 90) & (B < 110))).astype(float)
    ys, xs = np.where(m); 
    if m.sum() < 90: return None
    yy, xx = np.mgrid[:140, :130]; best = None
    for cy in range(40, 110):
        for cx in range(40, 100):
            v = m[(yy - cy) ** 2 + (xx - cx) ** 2 <= 27 ** 2].sum() - m[((yy - cy) ** 2 + (xx - cx) ** 2 > 27 ** 2)].sum() * .3
            if best is None or v > best[0]: best = (v, cx + 760, cy + 1100)
    return best[1:]

def mend(a, cx, cy, src, r=33):
    """Lay `src` (the same size) over the disc, levelled to the card round it, with a soft edge."""
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; d = np.hypot(yy - cy, xx - cx); ring = (d > r) & (d < r + 9)
    w = np.clip((r + 1.5 - d) / 3, 0, 1)[..., None]
    lev = np.median(a[ring].astype(float) - src[ring], axis=0)
    return np.clip(a * (1 - w) + (src + lev) * w, 0, 255).astype('uint8')

def mirror(a, cx, cy, guess, r=33):
    """The card mirrored about the vertical axis near `guess` (and shifted a little in height) that fits the ring round the flag best."""
    f = a.astype(float); yy, xx = np.mgrid[cy - 52:cy + 53, cx - 52:cx + 53]; d = np.hypot(yy - cy, xx - cx)
    ok = (d > r + 1) & (d < 52) & (yy < a.shape[0]) & (xx < a.shape[1] - 10); best = None
    for two in range(int(2 * guess) - 24, int(2 * guess) + 25):
        for dy in range(-5, 6):
            Y = np.clip(yy + dy, 0, a.shape[0] - 1); X = np.clip(two - xx, 0, a.shape[1] - 1)
            e = np.abs(f[np.clip(yy, 0, a.shape[0] - 1), np.clip(xx, 0, a.shape[1] - 1)] - f[Y, X])[ok].mean()
            if best is None or e < best[0]: best = (e, two, dy)
    e, two, dy = best; Y, X = np.mgrid[:a.shape[0], :a.shape[1]]
    return f[np.clip(Y + dy, 0, a.shape[0] - 1), np.clip(two - X, 0, a.shape[1] - 1)], best

def rock(a):
    """The Iron Keep symbol: at the right of the bell the rock rises without a gap to the edge of the disc, as on the small clean scan of the card."""
    k = 4; big = Image.new('L', (a.shape[1] * k, a.shape[0] * k)); d = ImageDraw.Draw(big)
    d.polygon([(x * k, y * k) for x, y in ((812, 1180), (822, 1166), (834, 1154), (850, 1146), (852, 1160), (846, 1178), (836, 1192), (812, 1192))], fill=255)
    w = np.asarray(big.resize((a.shape[1], a.shape[0]), Image.LANCZOS)).astype(float)[..., None] / 255
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; w = w * (np.hypot(xx - 786, yy - 1144) < 67)[..., None]
    return np.clip(a * (1 - w) + np.array([8, 9, 10]) * w, 0, 255).astype('uint8')

if __name__ == '__main__':
    for g in sorted(glob.glob(A + '*.png')):
        im = Image.open(g); al = im.getchannel('A') if im.mode == 'RGBA' else None; a = np.asarray(im.convert('RGB')); c = flag(a); n = os.path.basename(g)[19:-4]
        if not c: print('clean ', n); continue
        mark = any(k in n for k in ('asylum', 'pursuer', 'old-dragonslayer', 'smelter')); axis = 786 if mark else 450
        if mark: c = (829, 1187)
        src, fit = mirror(a, *c, axis); m = mend(a, *c, src); out = Image.fromarray(rock(m) if 'smelter' in n else m)
        if al: out.putalpha(al)
        print('mended', n, c, [round(float(x), 1) for x in fit]); out.save(sys.argv[1] + '/' + os.path.basename(g) if len(sys.argv) > 1 else g)

# The crystal lizard's card is a smaller scan (738 pixels wide) of the same series, run once:
#   python3 -c "import clean_card_flags as c; c.lizard('<scan>.png', '<out>.png')"
def lizard(src, out):
    """The same two steps on the smaller scan: the symbol mirrored on its axis, and its rock as on the small clean scan (ast-0088)."""
    a = np.asarray(Image.open(src).convert('RGB')); cx, cy, r, ax = 691, 968, 26, 656
    f = a.astype(float); Y, X = np.mgrid[:a.shape[0], :a.shape[1]]; m = mend(a, cx, cy, f[Y, np.clip(2 * ax - X, 0, a.shape[1] - 1)], r)
    k = 4; big = Image.new('L', (a.shape[1] * k, a.shape[0] * k)); z = 700 / (738 * .28)
    P = [(495, 346), (510, 350), (530, 331), (548, 312), (590, 262), (612, 250), (640, 300), (600, 428), (495, 428)]
    ImageDraw.Draw(big).polygon([((531 + x / z) * k, (852 + y / z) * k) for x, y in P], fill=255)
    w = np.asarray(big.resize((a.shape[1], a.shape[0]), Image.LANCZOS)).astype(float)[..., None] / 255 * (np.hypot(X - 655.9, Y - 932.6) < 57)[..., None]
    Image.fromarray(np.clip(m * (1 - w) + np.array([8, 9, 10]) * w, 0, 255).astype('uint8')).save(out)
