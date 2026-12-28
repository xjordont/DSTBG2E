#!/usr/bin/env python3
"""Build the print-and-play play aid: three party cards and a strip of hollow markers.

Usage: python3 tools/build_pnp_aid.py [--paper letter|a4|both]

A party card shows one line of the scaling table of §8.3. Its light side is used until the mini-boss falls and its
dark side afterwards, so the card on the table is the reminder of what every enemy gains. The hollow markers stand in
for the white cubes of §3.4, which a party of four has none to spare. One sheet, printed double-sided (flip on the
long edge); the markers are blank on the back."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_pnp import ROOT, PAPER, POKER, BASE_CSS, font_face, icon

OUT = ROOT / 'pnp/play_aid'
ROWS = [(2, 'Two', 3, 1, 1), (3, 'Three', 2, 2, 1), (4, 'Four', 1, 2, 1)]      # characters, word, sparks, health, damage (§8.3)
HEALTH, ATTACK = 'ast-0029-starting-health', 'ast-0037-enemy-attack-composite-symbol'
MARKERS = 12; MARK = 10.0                                                    # hollow markers on the sheet, and their side in mm

CSS = """
.page { page-break-after: always; position: relative; }
.cards { position: absolute; top: 22mm; left: 0; right: 0; display: flex; justify-content: center; gap: 0; }
.pc { width: %(w)smm; height: %(h)smm; position: relative; outline: 0.2mm solid #9a9a9a; background: #f5f0e6; text-align: center; }
.pc.late { background: #1c1b20; color: #f3ead6; }
.pc .n { font-family: 'Cinzel', serif; font-weight: 700; font-size: 15pt; letter-spacing: 0.06em; margin-top: 7mm; text-transform: uppercase; }
.pc .c { font-family: 'Cinzel', serif; font-size: 8pt; letter-spacing: 0.2em; text-transform: uppercase; color: #7b715f; }
.pc.late .c { color: #b9975a; }
.pc .when { margin: 6mm 5mm 0; padding: 1.4mm 0 1.1mm; font-family: 'Cinzel', serif; font-weight: 700; font-size: 7.4pt; letter-spacing: 0.12em; text-transform: uppercase;
            color: #fff; background: #2f4a63; border-radius: 1.2mm; }
.pc.late .when { background: #7a2318; }
.pc .row { margin-top: 7mm; font-size: 10.5pt; }
.pc .row img { height: 9mm; vertical-align: middle; margin-right: 2mm; }
.pc.late .row img { background: #f5f0e6; border-radius: 1.6mm; padding: 0.7mm; }
.pc .row b { font-family: 'Cinzel', serif; font-size: 22pt; vertical-align: middle; margin-left: 2mm; }
.pc .sp { position: absolute; left: 0; right: 0; bottom: 9mm; font-size: 8.4pt; }
.pc .foot { position: absolute; left: 0; right: 0; bottom: 3mm; font-family: 'Cinzel', serif; font-size: 5.6pt; letter-spacing: 0.1em; color: #6b6253; text-transform: uppercase; }
.pc.late .foot { color: #b9975a; }
.strip { position: absolute; top: %(strip)smm; left: 0; right: 0; display: flex; justify-content: center; }
.hm { width: %(m)smm; height: %(m)smm; outline: 0.2mm solid #9a9a9a; background: #6f6a7a; color: #fff; font-family: 'Cinzel', serif; font-weight: 700; font-size: 4.6pt;
      display: flex; align-items: center; justify-content: center; letter-spacing: 0; text-transform: uppercase; }
.note { position: absolute; left: 20mm; right: 20mm; top: %(note)smm; text-align: center; font-size: 8.6pt; line-height: 1.35; color: #333; }
.title { position: absolute; top: 9mm; left: 0; right: 0; text-align: center; font-family: 'Cinzel', serif; font-weight: 700; font-size: 11pt; letter-spacing: 0.14em; text-transform: uppercase; }
"""


def card(n, word, sparks, hp, dmg, late):
    k = 2 if late else 1
    when = 'After the mini-boss falls' if late else 'Until the mini-boss falls'
    foot = 'Rulebook §8.3' if late else 'Turn over when the mini-boss falls'
    start = '' if late else f'<div class="sp">The party starts with {sparks} spark{"s" if sparks != 1 else ""}</div>'
    return (f'<div class="pc{" late" if late else ""}"><div class="n">{word}</div><div class="c">characters</div><div class="when">{when}</div>'
            f'<div class="row">{icon(HEALTH, "")}Enemy health<b>+{hp * k}</b></div><div class="row">{icon(ATTACK, "")}Enemy damage<b>+{dmg * k}</b></div>'
            f'{start}<div class="foot">{foot}</div></div>')


def build(paper):
    w, h = PAPER[paper]; cw, chh = POKER; strip = 22 + chh + 12
    css = (font_face() + BASE_CSS + f"@page {{ size: {w}mm {h}mm; margin: 0; }}\nhtml, body {{ width: {w}mm; }}\n.page {{ width: {w}mm; height: {h}mm; }}\n"
           + CSS % dict(w=cw, h=chh, m=MARK, strip=strip, note=strip + MARK + 8))
    front = ''.join(card(*r, late=False) for r in ROWS)
    back = ''.join(card(*r, late=True) for r in reversed(ROWS))               # mirrored for a flip on the long edge
    marks = ''.join('<div class="hm">Hollow</div>' for _ in range(MARKERS))
    note = ('<div class="note"><b>Party card.</b> Lay the card for the number of characters beside the enemy data cards. It shows what every enemy gains (§8.3): '
            'the light side until the mini-boss falls, the dark side afterwards. In a campaign the light side stays up; once the bonfire ascetic is burnt, add 1 to every enemy\'s attack damage (§18.7). Bosses and the enemies set up with them are never scaled.<br>'
            '<b>Hollow markers.</b> Two on the rightmost spaces of the endurance bar mark a hollow character (§3.4). A party of four needs eight.</div>')
    html_ = (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>'
             f'<div class="page"><div class="title">Play aid</div><div class="cards">{front}</div><div class="strip">{marks}</div>{note}</div>'
             f'<div class="page"><div class="cards">{back}</div></div></body></html>')
    OUT.mkdir(parents=True, exist_ok=True); out = OUT / f'play_aid_{paper}.pdf'
    from weasyprint import HTML
    HTML(string=html_, base_url=str(ROOT)).write_pdf(str(out))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--paper', default='both'); a = ap.parse_args()
    for p in (['letter', 'a4'] if a.paper == 'both' else [a.paper]): print(build(p))
