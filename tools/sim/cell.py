#!/usr/bin/env python3
"""One line for each cell of a rules test: games won, with the policy the players do best with, for a world, a party
size and any change to the settled ruleset (section 50 of 41_rules_workshop.md).

  python3 tools/sim/cell.py --mods '{"revised": false}' [--worlds core every] [--chars 1 2 3 4] [--games 400]
                            [--probe 120] [--roster usual any] [--skill 1.0] [--procs 4]

--roster usual: the parties of section 13 (a lone character is a Knight or a Warrior, a party is drawn from the core
four). --roster any: every class the world holds is as likely as any other. The probe picks a policy on one set of
seeds and the figure is measured on another."""
import argparse, json, os, random, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rules as RU
from run import GRID, ci
from measure_settled import WORLDS, POL
from game import play, Table
from characters import CORE4, ALL10

NAMES = {'core': 'core box', 'every': 'every 2017 set'}


def _one(job):
    spec, n, seeds, tk, roster = job
    r = RU.make(spec); t = Table(**tk); out = []
    for s in seeds:
        cls = random.Random('party %d' % s).sample(roster, n) if roster else None
        x = play(n, r, s, table=t, classes=cls)
        out.append((x['win'], x['char_turns'] + x['enemy_acts'], x['lost_pos'][0] if not x['win'] else None, x['fights'],
                    x['dec'].get('dodge', 0), x['dec'].get('block', 0), tuple(x['classes'])))
    return out


def run(pool, spec, n, games, tk, roster, seed0, step=10):
    jobs = [(spec, n, list(range(i, min(i + step, seed0 + games))), tk, roster) for i in range(seed0, seed0 + games, step)]
    return [y for part in pool.imap_unordered(_one, jobs) for y in part]


def cell(pool, world, n, mods, games, probe, who='usual', skill=1.0):
    spec = dict(WORLDS[NAMES[world]], **mods); roster = None if who == 'usual' else (CORE4 if world == 'core' else ALL10)
    top = None
    for g in GRID:
        tk = dict(g, skill=skill, count_dead=True, **POL[n])
        w = sum(x[0] for x in run(pool, spec, n, probe, tk, roster, 10 ** 6)) / probe
        if top is None or w > top[0]: top = (w, tk)
    res = run(pool, spec, n, games, top[1], roster, 0); N = len(res); w = sum(x[0] for x in res) / N
    return dict(world=world, n=n, roster=who, won=w, ci=ci(w, N), turns=sum(x[1] for x in res) / N,
                lost0=sum(x[2] == 0 for x in res) / N, lost1=sum(x[2] == 1 for x in res) / N, fights=sum(x[3] for x in res) / N,
                dodge=sum(x[4] for x in res) / max(1e-9, sum(x[4] + x[5] for x in res)), res=res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--mods', default='{}'); ap.add_argument('--worlds', nargs='*', default=['core', 'every'])
    ap.add_argument('--chars', type=int, nargs='*', default=[1, 2, 3, 4]); ap.add_argument('--games', type=int, default=400)
    ap.add_argument('--probe', type=int, default=120); ap.add_argument('--roster', nargs='*', default=['usual']); ap.add_argument('--skill', type=float, default=1.0)
    ap.add_argument('--procs', type=int, default=4); ap.add_argument('--label', default=''); a = ap.parse_args(); mods = json.loads(a.mods)
    with Pool(a.procs) as pool:
        for who in a.roster:
            for w in a.worlds:
                for n in a.chars:
                    t0 = time.time(); c = cell(pool, w, n, mods, a.games, a.probe, who, a.skill)
                    print('%-22s %-5s %-5s n=%d won %3.0f%% +/-%.0f  turns %3.0f  fights %4.1f  dodge %2.0f%%  lost before/after mini %2.0f/%2.0f  [%.0fs]' % (
                        a.label, who, w, n, 100 * c['won'], 100 * c['ci'], c['turns'], c['fights'], 100 * c['dodge'], 100 * c['lost0'], 100 * c['lost1'], time.time() - t0), flush=True)
