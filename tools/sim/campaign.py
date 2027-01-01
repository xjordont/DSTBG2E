#!/usr/bin/env python3
"""The First Journey (19.1, Sections One to Three, on the core set alone), played by the rules of chapter 18 on the simulator's own
fights, characters and economy.

  python3 tools/sim/campaign.py campaign [--chars 1 2 3 4] [--games 600] [--probe 400] [--skill 1.0] [--procs 3] [--mods JSON]
  python3 tools/sim/campaign.py standard [...]        the standard game through the same loop: a check on the loop, to be set
                                                      beside cell.py --roster any --worlds core
  --mods takes any field of CAMPAIGN below and any field of the settled ruleset, for example '{"lone_gargoyle": false}'

Played: souls of 2, 3 and 4 for a first clear, 0, 1 and 2 for a later one and 5 for a boss (18.5); stat tiers at 4, 8, 16 and 24
souls (18.6); sparks never above the number at the start (18.3); no shortcut by the fog gate (18.2); the scaling of the standard
game's first half throughout (it is never doubled); two Gargoyles one after the other as the first boss, and one alone for a character
adventuring alone (17.2); one boss treasure card for a boss; the bonfire ascetic for 16 souls, tier two and +1 enemy damage
(18.7); transposition (18.8); the shops restocked and a free rest at the end of a section.

Limits. Read the figures as a comparison between party sizes and between rules, not as a forecast for a table.
- It is one campaign of the book, and its Section Four, which needs the Kalameet expansion, is left out. Level 4 encounters,
  mega-bosses, invaders, summons, chests, traps and event cards are not played, nor do players join or leave.
- All that the simulator itself leaves out is left out here: attacks avoided by position are a fixed share (engine.Policy.evade), set
  so that the printed 2017 game is won about half the time. No campaign has been measured at a table, so nothing anchors these figures.
- The party's plan is picked from 30 by the probe: when to burn the ascetic, which reset encounters to fight again, when to
  rest. The interval printed covers the games played and not that choice; a probe of 150 has been seen to pick a plan that
  wins 7 campaigns in a hundred fewer with two characters.
- The players spend by the greedy rule of characters.py and do not save for a later section. The ascetic and transposition are
  therefore played worse than people would play them.
- The classes are the four of the core box, each party drawn at random. The mini-boss of this campaign is always the same, so the figures
  lean on how the simulator plays the Gargoyle."""
import argparse, collections, json, os, random, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as EN, rules as RU
from cell import GRID, POL, ci
from characters import CORE4, ITEMS, LOOT, MORE, Char, Economy
from compare import SETTLED_CORE
from engine import BOSSES, ENCOUNTERS, Fight
from game import MAINS, MINIS, Table, return_dropped, souls_cleared, souls_failed

TWINS = 'Twin Gargoyles'
FIRST_JOURNEY = [('One', [1, 1, 2], TWINS), ('Two', [1, 1, 2, 2], 'Titanite Demon'), ('Three', [2, 2, 3, 3, 3], 'Ornstein & Smough')]
CAMPAIGN = dict(
    first=[2, 3, 4], again=[0, 1, 2], boss=5,       # 18.5: souls to each character, Levels 1 to 3: first clear, later clear; a boss
    tiers=(4, 8, 16, 24),                           # 18.6: the cost of each stat tier
    fog=False,                                      # 18.2: no shortcut
    lone_gargoyle=True,                             # 17.2: a character adventuring alone fights one Gargoyle, not two
    solo_refill=True,                               # 18.3: a character adventuring alone starts every section with its full number of sparks
    solo_again=0, solo_sparks=0,                    # tests, not rules: souls a character alone gains when a section begins; sparks added to its maximum
    ascetic=16, ascetic_dmg=1,                      # 18.7: its price, and what it adds to the damage of enemies
    plan='probe',                                   # the section (0, 1 or 2) from which the ascetic is burnt, null for never; 'probe' tries all four
    twins_recover=True,                             # 17.3: the characters recover between the two Gargoyles as after a cleared encounter, and deaths are counted afresh
)


class Twins(Fight):
    """17.2: when the first Gargoyle falls the second takes its place on the spawn node: full health, a new behaviour deck and a
    heat-up point of its own. The turn ends there, the characters recover as after a cleared encounter (7.5) and deaths are counted afresh."""
    left = 1; recover = False; acting = cut = False

    def foes_alive(self): return [] if self.cut else super().foes_alive()      # nothing more is done in the turn that felled the first

    def char_turn(self, c):
        self.acting = True; super().char_turn(c); self.acting = self.cut = False

    def check_heat(self, f):
        if f.hp > 0 or not self.left: return super().check_heat(f)
        self.left -= 1
        f.hp = f.max; f.heated = False; f.stagger = f.frost = f.bleed = f.fresh = False; f.poison = 0; f.seen = set(); f.node = EN.IDX[(2, 0)]
        std = [c for c in f.card['cards'] if not c['heatup']]; self.rng.shuffle(std); f.deck = std[:f.card['deck']]; f.discard = []
        if not self.recover: return
        self.cut = self.acting
        for c in self.party:
            c.sta = 0; c.stagger = c.frost = c.bleed = False; c.poison = 0
            if not c.alive and not c.hollow: c.alive = True; c.hollow = True; c.dmg = 0


def fight_class(bname, n, opt):
    """The kind of fight a section's boss gives: two Gargoyles in turn, or one boss as in the standard game."""
    return Twins if bname == TWINS and not (n == 1 and opt['lone_gargoyle']) else Fight


def loot_of(boss): return [dict(i) for i in MORE.values() if i['deck'] == 'boss' and i['boss'] in LOOT.get(boss, (boss,))]


def is_core(card): return card.get('set', 'Core') == 'Core'


def play(n, spec, seed, t, plan, opt):
    """One campaign (or, with opt None, one standard game). `t`: how the players run the road (game.Table); `plan`: dict(asc=the
    section index from which they burn the ascetic, or None). Returns what happened."""
    rng = random.Random(seed); std = opt is None; classes = random.Random('party %d' % seed).sample(CORE4, n)
    r = RU.make(spec if std else dict(spec, scale_at=None, tier_cost=opt['tiers']))
    burnt_r = r if std else r.but(atk=lambda k, a=r.atk: a(k) + opt['ascetic_dmg'])       # ordinary enemies once the ascetic is burnt
    party = [Char(c, r) for c in classes]; eco = Economy(party, r, rng)
    for c in party: c.dropped = {}; c.lost = False; c.souls = r.solo_souls if n == 1 else 0
    top = sparks = r.sparks(n) + (opt['solo_sparks'] if opt and n == 1 else 0); burnt = None; loot = []; legends = []; used = []
    eco.spend(levels=False)
    out = dict(win=False, lost_pos=None, turns=0, fights=0, rests=0, rushed=0, done=0, classes=classes, burnt=None, trans=0, sec=[], repeats=0,
               boss_try=collections.Counter(), boss_lost=collections.Counter())
    if std:
        mini, main = rng.choice([b for b in MINIS if is_core(BOSSES[b])]), rng.choice([b for b in MAINS if is_core(BOSSES[b])])
        sections = [('mini', BOSSES[mini]['levels'], mini), ('main', BOSSES[main]['levels'], main)]
        first, again, fog, boss_souls = [3, 4, 5], [1, 2, 3], True, 6
    else:
        sections = FIRST_JOURNEY; first, again, fog, boss_souls = opt['first'], opt['again'], opt['fog'], opt['boss']

    def burn(sec):
        """18.7: at a rest, once the plan allows it and the characters hold the price between them."""
        nonlocal burnt
        if std or burnt is not None or plan['asc'] is None or sec < plan['asc'] or sum(c.souls for c in party) < opt['ascetic']: return
        for _ in range(opt['ascetic']): max(party, key=lambda c: c.souls).souls -= 1
        burnt = out['burnt'] = sec; eco.shop2 = eco.stock(eco.t2)

    def transpose(sec):
        """18.8: a boss treasure card and four souls for one of five legendary cards, where the card gains enough."""
        if std or sec < 1 or not loot: return
        if not legends: legends.extend(i for i in ITEMS.values() if i['deck'] == 'legendary'); rng.shuffle(legends)
        best = None
        for c in party:
            for it in legends[:5]:
                f = eco.fit(c, it)
                if f and f[0] > 0.6 and f[1] + 4 <= c.souls and (best is None or f[0] / (f[1] + 4) > best[0]): best = (f[0] / (f[1] + 4), c, it, f)
        if best is None: return
        _, c, it, f = best; loot.pop(); c.souls -= 4 + f[1]; legends.remove(it); eco.equip(c, it, f[2], f[3]); out['trans'] += 1

    def rest(sec, free=False):
        nonlocal sparks
        if not free:
            if sparks <= 0: return False
            sparks -= 1; out['rests'] += 1
        for c in party: c.full_rest(); c.lost = False
        burn(sec); transpose(sec); eco.spend(); return True

    for sec, (_, levels, bname) in enumerate(sections):
        boss = 'Gargoyle' if bname == TWINS else bname
        if std: eco.boss_named(boss, sec)
        models = BOSSES[boss].get('models') or [BOSSES[boss]]
        for c in party: c.heavy = (max(m['armor'] for m in models), max(m['resist'] for m in models)); c.refresh()
        cards = []
        for lv in levels:                                       # 18.1: the used cards go back into their decks when a section ends
            e = rng.choice([e for e in ENCOUNTERS[str(lv)] if is_core(e) and not any(e is u for u in (used if std else cards))]); cards.append(e); used.append(e)
        size = len(levels); clears = [0] * size; must = [False] * size; done = [False] * size; seen = False; pos = 0; fresh = True; t0 = out['turns']
        refight = lambda i: levels[i] <= t.regrind and again[levels[i] - 1] > 0
        grindable = lambda: any(clears[i] and refight(i) for i in range(size))
        while True:
            # ---- a voluntary rest before the next fight, as in game.play; with no shortcut the way back to the boss is counted too
            at_boss = pos >= size; want = False
            if sparks > t.reserve and not fresh:
                worn = any(c.hollow or c.lost for c in party) or max(c.dmg for c in party) >= t.worn_at or sum(not c.estus for c in party) * 2 > n
                stage = ('mini' if sec < len(sections) - 1 else 'main') if at_boss else levels[pos]
                goal = t.ready3 if stage in (3, 'main') else t.ready2 if stage in (2, 'mini') else -99
                weak = sum(c._power for c in party) / n < goal; grow = sum(c.souls for c in party) >= 2 * n or grindable()
                if fog: toll = 0 if (at_boss or seen) else sum(not refight(i) for i in range(pos))
                else: toll = sum(not refight(i) for i in range(pos))
                if toll and not any(c.hollow or c.lost for c in party) and max(c.dmg for c in party) - toll < 3: worn = False
                want = (worn and (at_boss or sparks > t.reserve + 1)) or (weak and grow) or (t.bank is not None and sum(c.souls for c in party) >= t.bank * n)
            if want:
                rest(sec); done = [False] * size; fresh = True; pos = size if (fog and seen and not grindable()) else 0; continue
            eco.spend(levels=False)                             # Andre between encounters
            # ---- the road: a cleared encounter is skipped for one damage each, unless a bar is full
            free = fog and seen
            if not at_boss and clears[pos] and not must[pos] and not done[pos] and not refight(pos) and not all(c.lost for c in party) \
                    and all(c.lost or c.dmg < c.cap for c in party) and (free or max(c.dmg for c in party if not c.lost) < 7):
                if not free:
                    out['rushed'] += 1
                    for c in party: c.dmg += not c.lost
                done[pos] = True; pos += 1; continue
            if not at_boss and done[pos]: pos += 1; continue
            # ---- the fight
            here = [c for c in party if not c.lost]; tile = (sec, pos)
            for c in party: c.sta = 0
            if at_boss:
                seen = True; arms = [(c, c.rearm(*c.heavy)) for c in here]
                f = (Fight if std else fight_class(bname, n, opt))(here, r, rng, boss=boss, policy=t, n=n); f.recover = bool(opt and opt['twins_recover']); ok = f.run(200)
                out['boss_try'][bname] += 1; out['boss_lost'][bname] += not ok
                for c, was in arms: c.restore(was)
            else:
                rr = RU.at_place(r, sec, levels[pos]) if std else (burnt_r if burnt is not None else r)
                f = Fight(here, rr, rng, enemies=cards[pos]['enemies'], policy=t, n=n); ok = f.run(); out['repeats'] += clears[pos] > 0
            fresh = False; out['fights'] += 1; out['turns'] += f.char_turns + f.enemy_acts
            if not ok:
                souls_failed(party, r, tile)
                if not rest(sec): out['lost_pos'] = tile; out['sec'].append(out['turns'] - t0); return out
                done = [False] * size; fresh = True
                if not at_boss: must[pos] = True                # a failed encounter cannot be skipped
                pos = size if (at_boss and fog and not grindable()) else 0; continue
            souls_cleared(party, r, tile)
            for c in party: c.souls += boss_souls if at_boss else (again if clears[pos] else first)[levels[pos] - 1]
            if not at_boss:
                for c in party:                                 # a ring that adds a soul to an encounter's reward
                    if 'serpent' in c.traits and c.alive: c.souls += 1; break
                late = sec == 1 if std else burnt is not None
                gold = any('serpent2' in c.traits and c.alive for c in party)      # the Covetous Gold Serpent Ring: one more card, on a first clear only (no chest is played)
                if not clears[pos]: eco.give([eco.draw(2 if late else 1) for _ in range(2 + gold)])
            for c in party:
                if c.lost: continue
                if not c.alive and c.hollow: c.lost = True; continue
                if not c.alive: c.alive = True; c.hollow = True; c.dmg = 0
                c.sta = 0; c.stagger = c.frost = c.bleed = False; c.poison = 0
            if at_boss: break
            clears[pos] += 1; must[pos] = False; done[pos] = True; pos += 1
            if all(c.lost for c in party):
                if not rest(sec): out['lost_pos'] = tile; return out
                done = [False] * size; pos = 0; fresh = True
        # ---- the end of the section
        out['done'] = sec + 1; out['sec'].append(out['turns'] - t0)
        if sec == len(sections) - 1: break
        sparks = sparks + 1 if std else top if n == 1 and opt['solo_refill'] else min(top, sparks + 1)
        for c in party: c.ember = True
        return_dropped(party)
        if std: rest(sec, free=True); eco.after_mini_boss(); continue
        got = rng.choice(loot_of(boss)); fits = [f for f in (eco.fit(c, got) for c in party) if f]
        if any(f[0] > 0.8 for f in fits): eco.give([got])       # a boss card worth wearing is worn; another is kept to transpose
        else: loot.append(got)
        if n == 1: party[0].souls += opt['solo_again']
        rest(sec + 1, free=True); eco.shop1 += eco.stock(eco.t1, eco.shop1)
        if burnt is not None: eco.shop2 += eco.stock(eco.t2, eco.shop2)
    out['win'] = True; return out


def _work(job):
    n, spec, seeds, tk, plan, opt = job; t = Table(**tk); return [play(n, spec, s, t, plan, opt) for s in seeds]


def batch(pool, n, spec, seeds, tk, plan, opt):
    seeds = list(seeds); jobs = [(n, spec, seeds[i:i + 10], tk, plan, opt) for i in range(0, len(seeds), 10)]
    return [y for part in pool.imap_unordered(_work, jobs) for y in part]


def choose(pool, n, spec, opt, probe, skill):
    """The policy and the plan the players do best with, on seeds of their own (a section won counts a tenth of a campaign won):
    first when to burn the ascetic, what to fight again and how many sparks to keep, then when to rest. Returns (policy, plan, best score by plan)."""
    worth = lambda tk, plan: sum(x['win'] + 0.1 * x['done'] for x in batch(pool, n, spec, range(10 ** 6, 10 ** 6 + probe), tk, plan, opt)) / probe
    base = dict(skill=skill, count_dead=True, **POL[n])
    if opt is None: return max((dict(g, **base) for g in GRID), key=lambda tk: worth(tk, dict(asc=None))), dict(asc=None), {}
    plans = (None, 0, 1, 2) if opt['plan'] == 'probe' else (opt['plan'],)
    one = [(dict(GRID[0], **dict(base, regrind=g, reserve=s)), dict(asc=x)) for g in (0, 2, 3) for s in (0, 1) for x in plans]
    got = [worth(*c) for c in one]; tk, plan = one[got.index(max(got))]
    two = [dict(tk, **g) for g in GRID]; tk = max(two, key=lambda k: worth(k, plan))
    return tk, plan, {str(x): round(max(s for s, c in zip(got, one) if c[1]['asc'] == x), 2) for x in plans}


def report(what, label, n, res, tk, plan, by):
    N = len(res); w = sum(x['win'] for x in res) / N; mean = lambda k: sum(x[k] for x in res) / N
    print('%s %s n=%d won %.1f%% +/-%.1f  turns %.0f  fights %.1f (repeats %.1f)  rests %.1f  tiles rushed %.1f' % (
        what, label, n, 100 * w, 100 * ci(w, N), mean('turns'), mean('fights'), mean('repeats'), mean('rests'), mean('rushed')), flush=True)
    if what == 'standard': return
    print('     policy: refight up to Level %d, reserve %d, ready %s/%s, ascetic from section index %s (best probe score by ascetic plan %s); burnt in %.0f%% of games; %.2f transpositions a game' % (
        tk['regrind'], tk['reserve'], tk['ready2'], tk['ready3'], plan['asc'], by, 100 * sum(x['burnt'] is not None for x in res) / N, mean('trans')))
    print('     section reached and won: ' + '  '.join('%s %.0f%%' % (s[0], 100 * sum(x['done'] > i for x in res) / N) for i, s in enumerate(FIRST_JOURNEY)))
    ends = collections.Counter(x['lost_pos'] for x in res if not x['win'])
    print('     campaign ends at: ' + '; '.join('%s: ' % s[0] + ' '.join('%s %.0f%%' % ('T%d' % (p + 1) if p < len(s[1]) else 'boss', 100 * ends[(i, p)] / N) for p in range(len(s[1]) + 1))
                                                for i, s in enumerate(FIRST_JOURNEY)))
    tried, lost = collections.Counter(), collections.Counter()
    for x in res: tried.update(x['boss_try']); lost.update(x['boss_lost'])
    print('     boss fights lost: ' + ', '.join('%s %.0f%% of %d' % (b if not (n == 1 and b == TWINS) else 'Gargoyle (17.2)', 100 * lost[b] / tried[b], tried[b]) for b in tried))
    won = [x for x in res if x['win']]
    if won: print('     turns a section, campaigns won: ' + ' / '.join('%.0f' % (sum(x['sec'][i] for x in won) / len(won)) for i in range(len(FIRST_JOURNEY))))
    sys.stdout.flush()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('what', choices=('campaign', 'standard')); ap.add_argument('--chars', type=int, nargs='*', default=[1, 2, 3, 4])
    ap.add_argument('--games', type=int, default=600); ap.add_argument('--probe', type=int, default=400); ap.add_argument('--procs', type=int, default=3)
    ap.add_argument('--mods', default='{}'); ap.add_argument('--label', default=''); ap.add_argument('--skill', type=float, default=1.0); a = ap.parse_args()
    mods = json.loads(a.mods); opt = None if a.what == 'standard' else dict(CAMPAIGN, **{k: v for k, v in mods.items() if k in CAMPAIGN})
    spec = dict(SETTLED_CORE, **{k: v for k, v in mods.items() if k not in CAMPAIGN})
    with Pool(a.procs) as pool:
        for n in a.chars:
            tk, plan, by = choose(pool, n, spec, opt, a.probe, a.skill)
            report(a.what, a.label, n, batch(pool, n, spec, range(a.games), tk, plan, opt), tk, plan, by)
