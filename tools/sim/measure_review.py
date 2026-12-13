#!/usr/bin/env python3
"""The measurements behind section 42 of 41_rules_workshop.md: the official 2017 rules and the settled rules side by
side, place by place along the road.

  python3 tools/sim/measure_review.py [--games 400] [--probe 200] [--only official core every] [--chars 1 2 3 4]

For each ruleset and party size: games won, table time, fights, rests, encounters fought again, and for each place on
the road (four tiles and the mini-boss, four tiles and the main boss) the share of first attempts failed, the share of
fights in which a character died, and the share of all games lost there."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import batch, summary, GRID
from measure_settled import WORLDS, POL

SPECS = {'official': ('Official 2017, core box', {'base': 'official2017'}, None),
         'core': ('Settled rules, core box', WORLDS['core box'], POL),
         'every': ('Settled rules, every 2017 set', WORLDS['every 2017 set'], POL)}
PLACES = [(s, p) for s in (0, 1) for p in range(5)]
NAMES = ['tile 1', 'tile 2', 'tile 3', 'tile 4', 'MINI', 'tile 5', 'tile 6', 'tile 7', 'tile 8', 'MAIN']


def measure(spec, n, games, probe, pol, extra=None):
    top = None
    for g in GRID:
        tk = dict(g, skill=1, **(dict(count_dead=True, **pol[n]) if pol else {}), **(extra or {}))
        w = sum(x['win'] for x in batch(spec, n, probe, tk, seed0=10 ** 6)) / probe
        if top is None or w > top[0]: top = (w, tk)
    res = batch(spec, n, games, top[1]); s = summary(res); N = len(res)
    pos = {}
    for x in res:
        for k, d in x['by_pos'].items():
            a = pos.setdefault(k, dict(n=0, rounds=0, death=0, fail=0, turns=0, first=0, first_fail=0))
            for kk in a: a[kk] += d[kk]
    lost = {}
    for x in res:
        if not x['win']: lost[x['lost_pos']] = lost.get(x['lost_pos'], 0) + 1
    return s, pos, {k: v / N for k, v in lost.items()}, N


def show(key, chars, games, probe, extra=None, label=''):
    name, spec, pol = SPECS[key]
    print('\n' + name + label)
    for n in chars:
        s, pos, lost, N = measure(spec, n, games, probe, pol, extra)
        d = s['dec']; dodge = d.get('dodge', 0) / max(1e-9, d.get('dodge', 0) + d.get('block', 0))
        half = [sum(v for k, v in lost.items() if k[0] == h) for h in (0, 1)]
        print('  %d characters: won %3.0f%% +/-%.0f   table time %4.0f   fights %4.1f   rests %3.1f   fought again %4.1f   deaths %4.1f   dodge share %2.0f%%   lost before / after the mini-boss falls %2.0f%% / %2.0f%%' % (
            n, 100 * s['win'], 100 * s['ci'], s['time'], s['fights'], s['rests'], s['repeats'], s['deaths'], 100 * dodge, 100 * half[0], 100 * half[1]))
        row = lambda f: '  '.join('%5s' % f(pos.get(k), k) for k in PLACES)
        print('      place                 ' + '  '.join('%6s' % x for x in NAMES))
        print('      first try failed    %s' % '  '.join('%5.0f%%' % (100 * pos[k]['first_fail'] / max(1, pos[k]['first'])) if k in pos else '     -' for k in PLACES))
        print('      a character died    %s' % '  '.join('%5.0f%%' % (100 * pos[k]['death'] / max(1, pos[k]['n'])) if k in pos else '     -' for k in PLACES))
        print('      turns a fight       %s' % '  '.join('%6.0f' % (pos[k]['turns'] / max(1, pos[k]['n'])) if k in pos else '     -' for k in PLACES))
        print('      fights there a game %s' % '  '.join('%6.1f' % (pos[k]['n'] / N) if k in pos else '     -' for k in PLACES))
        print('      games lost there    %s' % '  '.join('%5.0f%%' % (100 * lost.get(k, 0)) for k in PLACES), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--games', type=int, default=400); ap.add_argument('--probe', type=int, default=200)
    ap.add_argument('--only', nargs='*'); ap.add_argument('--chars', type=int, nargs='*', default=[1, 2, 3, 4]); a = ap.parse_args()
    for key in (a.only or SPECS): show(key, a.chars, a.games, a.probe)
