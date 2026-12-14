#!/usr/bin/env python3
"""Instantiate static weights from the OFL variable fonts in assets/fonts (Cinzel, Libre Caslon Text),
so that the PDF build embeds true regular and bold cuts rather than synthesised ones, and cut the figures font
Caslon Figures. `python3 tools/make_fonts.py figures` rebuilds only the latter."""
import pathlib
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'assets/fonts'; OUT = SRC / 'static'; OUT.mkdir(exist_ok=True)
JOBS = [('Cinzel-VF.ttf', 'Cinzel', [(400, 'Regular'), (600, 'SemiBold'), (700, 'Bold')]),
        ('LibreCaslonText-VF.ttf', 'LibreCaslonText', [(400, 'Regular'), (700, 'Bold')]),
        ('LibreCaslonText-Italic-VF.ttf', 'LibreCaslonText', [(400, 'Italic'), (700, 'BoldItalic')])]
def drop_features(path, tags):
    """Remove discretionary and historical ligatures (the st, ct and sp forms) from the cut: the renderer applies
    them in running italic text, which makes keywords such as 'stamina' and 'catalyst' hard to read."""
    from fontTools import subset
    f = TTFont(path)
    keep = sorted({fr.FeatureTag for tbl in ('GSUB', 'GPOS') if tbl in f for fr in f[tbl].table.FeatureList.FeatureRecord} - set(tags))
    opts = subset.Options(); opts.layout_features = keep; opts.glyph_names = True; opts.notdef_outline = True
    opts.name_IDs = ['*']; opts.name_languages = ['*']; opts.hinting = True; opts.legacy_kern = True
    sub = subset.Subsetter(opts); sub.populate(glyphs=f.getGlyphOrder()); sub.subset(f)
    # The italic also files st, ct and sp under standard ligatures: keep only the f-ligatures.
    removed = []
    for lk in f['GSUB'].table.LookupList.Lookup:
        for st in lk.SubTable:
            st = getattr(st, 'ExtSubTable', st)
            if hasattr(st, 'ligatures'):
                for first in list(st.ligatures):
                    kept = [l for l in st.ligatures[first] if first.startswith('f') or len(l.Component) == 0]
                    removed += [l.LigGlyph for l in st.ligatures[first] if l not in kept and '_' in l.LigGlyph]
                    kept += [l for l in st.ligatures[first] if l not in kept and '_' not in l.LigGlyph]
                    if kept: st.ligatures[first] = kept
                    else: del st.ligatures[first]
    f.save(path)
    if removed: print('   ligatures removed:', ', '.join(sorted(set(removed))))


def cuts_all():
    for src, fam, cuts in JOBS:
        for wght, name in cuts:
            f = TTFont(SRC / src)
            axes = {a.axisTag: (a.minValue, a.maxValue) for a in f['fvar'].axes}
            lo, hi = axes['wght']
            inst = instancer.instantiateVariableFont(f, {'wght': max(lo, min(hi, wght))}, inplace=False)
            out = OUT / f'{fam}-{name}.ttf'; inst.save(out)
            drop_features(out, {'dlig', 'hlig'})
            print(out.relative_to(ROOT), out.stat().st_size, f'wght axis {lo:g}-{hi:g}')


def figures(wght=560, scale=0.925):
    """Caslon Figures: the ten figures and the space of Libre Caslon Text, scaled to Cinzel's cap height. Cinzel's own
    figure 1 is a plain stem and reads as a Roman I in letter-spaced caps ("CHAPTER II" for chapter 11), so the
    stylesheet names this family before Cinzel wherever a number is set in the display face."""
    from fontTools import subset
    f = instancer.instantiateVariableFont(TTFont(SRC / 'LibreCaslonText-VF.ttf'), {'wght': wght}, inplace=False)
    opts = subset.Options(); opts.layout_features = []; opts.name_IDs = ['*']; opts.notdef_outline = False; opts.glyph_names = True
    sub = subset.Subsetter(opts); sub.populate(unicodes=[ord(c) for c in '0123456789  ']); sub.subset(f)
    glyf, hmtx = f['glyf'], f['hmtx']
    for g in f.getGlyphOrder():
        gl = glyf[g]
        if gl.numberOfContours > 0:
            gl.coordinates.scale((scale, scale)); gl.coordinates.toInt(); gl.recalcBounds(glyf)
        w, l = hmtx[g]; hmtx[g] = (int(round(w * scale)), int(round(l * scale)))
    # the space keeps Cinzel's width: the renderer takes the spaces beside a figure, and in practice every space of
    # these lines, from the first family that has one
    cz = TTFont(OUT / 'Cinzel-SemiBold.ttf'); sp = cz['hmtx'][cz.getBestCmap()[0x20]][0] / cz['head'].unitsPerEm
    for cp in (0x20, 0xa0):
        g = f.getBestCmap().get(cp)
        if g: hmtx[g] = (int(round(sp * f['head'].unitsPerEm)), 0)
    for n in f['name'].names:
        if n.nameID in (1, 4, 16): n.string = 'Caslon Figures'
        elif n.nameID == 6: n.string = 'CaslonFigures-Regular'
        elif n.nameID in (2, 17): n.string = 'Regular'
    for t in ('GSUB', 'GPOS', 'kern', 'STAT', 'avar', 'fvar', 'gvar', 'HVAR', 'MVAR'):
        if t in f: del f[t]
    out = OUT / 'CaslonFigures.ttf'; f.save(out)
    print(out.relative_to(ROOT), out.stat().st_size, f'wght {wght}, scale {scale}')


if __name__ == '__main__':
    import sys
    if 'figures' not in sys.argv[1:]: cuts_all()        # `make_fonts.py figures` rebuilds only Caslon Figures
    figures()
