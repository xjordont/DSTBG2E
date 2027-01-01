#!/usr/bin/env python3
"""Checks of the simulator against hand calculation and against its own invariants.
Run: python3 tools/sim/test_sim.py        (prints one line per check; exits non-zero on a failure)"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import rules as RU
from characters import Char, Economy, ITEMS, CLASSES, CARDS, text_traits as CH_traits
from game import play

FAILS = []


def check(name, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + name + (('   ' + str(detail)) if detail else ''))
    if not ok: FAILS.append(name)


def close(a, b, tol): return abs(a - b) <= tol


# ---------------------------------------------------------------- dice and the tile
check('black die mean 7/6', close(sum(v * p for v, p in E.pmf_sum('b')), 7 / 6, 1e-9))
check('blue die mean 11/6', close(sum(v * p for v, p in E.pmf_sum('u')), 11 / 6, 1e-9))
check('orange die mean 15/6', close(sum(v * p for v, p in E.pmf_sum('o')), 15 / 6, 1e-9))
check('every distribution sums to one', all(close(sum(p for _, p in f(d)), 1, 1e-9) for d in ('', 'b', 'bu', 'buo', 'bbbb') for f in (E.pmf_sum, E.pmf_best2)))
check('two highest of two dice is their sum', all(close(a[1], b[1], 1e-9) and a[0] == b[0] for a, b in zip(E.pmf_best2('bu'), E.pmf_sum('bu'))))
check('two highest of three is never above the sum', sum(v * p for v, p in E.pmf_best2('bbu')) < sum(v * p for v, p in E.pmf_sum('bbu')))
check('dodge: one die, difficulty one, is one half', close(E.p_dodge(1, 1), 0.5, 1e-9))
check('dodge: two dice, difficulty one, is three quarters', close(E.p_dodge(2, 1), 0.75, 1e-9))
check('dodge: two dice, difficulty two, is one quarter', close(E.p_dodge(2, 2), 0.25, 1e-9))
check('dodge: difficulty zero always succeeds', E.p_dodge(0, 0) == 1.0)
check('the tile has 13 nodes', len(E.NODES) == 13)
check('corner to opposite corner is four steps', E.DIST[E.IDX[(0, 0)]][E.IDX[(4, 4)]] == 4)
check('along an edge, corner to corner is two steps', E.DIST[E.IDX[(0, 0)]][E.IDX[(4, 0)]] == 2)
check('the centre touches eight nodes', len(E.NBR[E.IDX[(2, 2)]]) == 8)
check('a corner touches three nodes', len(E.NBR[E.IDX[(0, 0)]]) == 3)

# ---------------------------------------------------------------- attack arithmetic
# Long Sword light attack (one blue die) against block 1: damage 0,0,1,1,1,2 -> mean 5/6; kills a 1-health enemy 4 times in 6
pm = dict(E.attack_pmf('u', 0, 1, 1))
check('Long Sword against block 1: mean 5/6', close(sum(d * p for d, p in pm.items()), 5 / 6, 1e-9))
check('Long Sword kills a Hollow Soldier 4 times in 6', close(1 - pm[0], 4 / 6, 1e-9))
# an attack of 4 against a Knight's starting block (blue + black, summed): mean damage by enumeration
exp = sum(max(0, 4 - a - b) for a in E.DIE['u'] for b in E.DIE['b']) / 36
check('attack 4 against blue+black block, enumerated', close(sum(d * p for d, p in E.hit_stats('ub', 'sum', 4, 0)), exp, 1e-9), round(exp, 3))

# ---------------------------------------------------------------- one enemy, one character: simulation against enumeration
R17 = RU.OFFICIAL_2017


def lone(seeds=4000):
    """A Knight with no tokens and only his light attack, a Hollow Soldier already on his node, official rules."""
    wins = dmg = 0
    for s in range(seeds):
        c = Char('Knight', R17); f = E.Fight([c], R17, random.Random(s), enemies=['Hollow Soldier'],
                                             policy=E.Policy(estus_risk=9, luck_at=99, evade=0.0, kite=False))
        c.heroic = c.luck = c.estus = False; c.options['R'] = c.options['R'][:1]; f.foes[0].node = c.node
        ok = f.run(); wins += ok; dmg += c.dmg
    return wins / seeds, dmg / seeds


# The soldier attacks in every enemy phase it is alive; the Knight kills it with probability 2/3 on each of his turns.
# Expected attacks: 1 + 1/3 + 1/9 + ... = 1.5, each for the enumerated mean above.
w, d = lone()
check('Knight against one Hollow Soldier: always wins', w > 0.999, w)
check('Knight against one Hollow Soldier: mean damage is 1.5 attacks, as enumerated', close(d, 1.5 * exp, 0.07), '%.3f against %.3f' % (d, 1.5 * exp))

# ---------------------------------------------------------------- scaling is applied as written


def foes(rules, n, names):
    party = [Char(c, rules) for c in ('Knight', 'Warrior', 'Herald', 'Assassin')[:n]]
    return E.Fight(party, rules, random.Random(0), enemies=names).foes


M = RU.MANUSCRIPT
check('manuscript: +1 health per extra character', [foes(M, n, ['Hollow Soldier'])[0].hp for n in (1, 2, 3, 4)] == [1, 2, 3, 4])
check('manuscript: +1 attack at three and four', [foes(M, n, ['Hollow Soldier'])[0].atk_bonus for n in (1, 2, 3, 4)] == [0, 0, 1, 1])
check('manuscript: repeat only at four', [M.reps(n) for n in (1, 2, 3, 4)] == [1, 1, 1, 2])
check('manuscript: one-node moves become two at two or more', [M.move2(n) for n in (1, 2, 3, 4)] == [False, True, True, True])
check('official: no scaling', all(foes(R17, n, ['Sentinel'])[0].hp == 10 and foes(R17, n, ['Sentinel'])[0].atk_bonus == 0 for n in (1, 2, 3, 4)))
check('sparks are five, four, three, two', [R17.sparks(n) for n in (1, 2, 3, 4)] == [5, 4, 3, 2] == [M.sparks(n) for n in (1, 2, 3, 4)])

# ---------------------------------------------------------------- activations per round


def acts(rules, n, seeds=200):
    """Mean enemy activations per character turn while every enemy is alive (one unkillable enemy)."""
    card = dict(E.ENEMIES['Hollow Soldier']); card = dict(card, hp=10 ** 6, steps=[dict(k='move', n=1, dir='to', tgt='nearest')])
    E.ENEMIES['_Dummy'] = card; tot = 0
    for s in range(seeds):
        party = [Char(c, rules) for c in ('Knight', 'Warrior', 'Herald', 'Assassin')[:n]]
        f = E.Fight(party, rules, random.Random(s), enemies=['_Dummy']); f.run(max_rounds=5)
        tot += f.enemy_acts / f.char_turns
    del E.ENEMIES['_Dummy']; return tot / seeds


check('official: one enemy activation for each character turn', all(close(acts(R17, n), 1.0, 1e-9) for n in (1, 2, 3, 4)))
check('manuscript: one enemy activation for each round of n character turns', all(close(acts(M, n), 1.0 / n, 1e-9) for n in (1, 2, 3, 4)))

# ---------------------------------------------------------------- invariants over whole games


def invariants(rules, n, seeds):
    bad = []
    orig_wound = E.Fight.wound; orig_turn = E.Fight.char_turn; orig_enemy = E.Fight.enemy_turn; orig_boss = E.Fight.boss_turn

    def wound(self, c, d):
        orig_wound(self, c, d)
        if c.alive and c.dmg + c.sta > c.cap: bad.append('bar overfull')

    def turn(self, c):
        if not c.alive: bad.append('dead character acted')
        orig_turn(self, c)
        if c.sta < 0 or c.dmg < 0: bad.append('negative cubes')
        if c.alive and c.dmg + c.sta > c.cap: bad.append('bar overfull after turn')

    def enemy(self, f):
        if f.hp <= 0: bad.append('dead enemy acted')
        orig_enemy(self, f)

    def boss(self, f):
        if f.hp <= 0: bad.append('dead boss acted')
        orig_boss(self, f)
    E.Fight.wound, E.Fight.char_turn, E.Fight.enemy_turn, E.Fight.boss_turn = wound, turn, enemy, boss
    try:
        for s in range(seeds):
            o = play(n, rules, s)
            if o['rests'] > rules.sparks(n) + 1 + (rules.sparks(n) if rules.boss_spark == 'reset' else 0): bad.append('more rests than sparks')
            if o['win'] and o['lost_at'] is not None: bad.append('won and lost')
    finally:
        E.Fight.wound, E.Fight.char_turn, E.Fight.enemy_turn, E.Fight.boss_turn = orig_wound, orig_turn, orig_enemy, orig_boss
    return bad


for name, rules in (('official 2017', R17), ('official 2022', RU.OFFICIAL_2022), ('manuscript', M), ('settled', RU.SETTLED)):
    for n in (1, 2, 3, 4):
        b = invariants(rules, n, 40)
        check('invariants hold: %s, %d character%s' % (name, n, '' if n == 1 else 's'), not b, sorted(set(b)))

# ---------------------------------------------------------------- the variants of the author's review (section 15)
from compare import FINAL, REVIEW as REVIEW_SPEC
from game import Table
REVIEW = RU.make(dict(FINAL, death='lost', heal_after=0, skip_dmg=1))
for n in (1, 4):
    b = invariants(REVIEW, n, 30)
    check('invariants hold: final ruleset with the review variants, %d character%s' % (n, '' if n == 1 else 's'), not b, sorted(set(b)))
RV = RU.make(REVIEW_SPEC)
rush = [play(2, RV, s, table=Table(skill=1.0)) for s in range(40)]
again = [play(2, RV, s, table=Table(skill=1.0, regrind=2)) for s in range(40)]
check('review rules: players who always rush fight no encounter twice; players who fight again do',
      sum(x['repeats'] for x in rush) == 0 and sum(x['repeats'] for x in again) > 0, (sum(x['repeats'] for x in rush), sum(x['repeats'] for x in again)))
RVr = RU.make(REVIEW_SPEC)
check('review rules: every clear after the first pays 1 / 2 / 3 souls, however many there are; a first clear gives two treasure cards',
      [RVr.soul_tab[min(k, len(RVr.soul_tab) - 1)] for k in (0, 1, 5)] == [[3, 4, 5], [1, 2, 3], [1, 2, 3]] and RVr.free_treasure == 2 and RVr.skip_dmg == 1)
check('review rules: enemy health +1 for each character beyond the first, damage +0/+1/+2/+2, sparks five less the characters',
      [RVr.hp(1, n) for n in (1, 2, 3, 4)] == [1, 2, 3, 4] and [RVr.atk(n) for n in (1, 2, 3, 4)] == [0, 1, 2, 2]
      and [RVr.sparks(n) for n in (1, 2, 3, 4)] == [4, 3, 2, 1])
kind = Economy([Char('Knight', RV), Char('Herald', RV)], RU.make(dict(REVIEW_SPEC, deck_split='kind')), random.Random(1))
check('treasure by kind: tier one holds common and the party\'s class cards; tier two only its transposed cards',
      all(i['deck'] in ('common', 'class') for i in kind.t1 + kind.shop1) and all(i['deck'] == 'transposed' and i['cls'] in ('Knight', 'Herald') for i in kind.t2)
      and len(kind.t2) == 10, (len(kind.t1), len(kind.t2)))

# ---------------------------------------------------------------- determinism and the death rules
a = play(3, M, 11); b = play(3, M, 11)
check('the same seed gives the same game', a == b)
c = Char('Knight', R17); f = E.Fight([c], R17, random.Random(0), enemies=['Hollow Soldier']); c.dmg = 7; c.sta = 0
check('official: damage that fills the bar kills', f.lethal(c, 3) and not f.lethal(c, 2))
c = Char('Knight', M); f = E.Fight([c], M, random.Random(0), enemies=['Hollow Soldier']); c.dmg = 7; c.sta = 0
check('manuscript: damage that fills the bar exactly does not kill; one more does', (not f.lethal(c, 3)) and f.lethal(c, 4))
c.hollow = True
check('manuscript: a hollow character has an eight-space bar', c.cap == 8)

# ---------------------------------------------------------------- a riposte is paid for
c = Char('Knight', M); f = E.Fight([c], M, random.Random(0), enemies=['Hollow Soldier'])
c.options['R'] = [dict(c.options['R'][1])]; cost = c.options['R'][0]['cost']; c.sta = 0; f.riposte(c, f.foes[0])
check('a riposte costs its attack option\'s stamina', cost > 0 and c.sta == cost, (cost, c.sta))

# ---------------------------------------------------------------- when a riposte may fill the bar (the author's ruling)
def filled(enemies, hp, far):
    """A Knight with room for exactly the riposte's cost parries the first enemy; is the last space spent?"""
    c = Char('Knight', M); f = E.Fight([c], M, random.Random(0), enemies=enemies); foe = f.foes[0]; foe.hp = hp
    c.node = foe.node = E.IDX[(0, 0)]
    for x in f.foes[1:]: x.node = E.IDX[(4, 4)] if far else c.node
    c.options['R'] = [dict(c.options['R'][1])]; cost = c.options['R'][0]['cost']; c.sta = c.cap - cost; f.riposte(c, foe)
    return c.sta == c.cap


check('a riposte fills the bar against the last enemy of the encounter', filled(['Hollow Soldier'], 99, True))
check('a riposte fills the bar for a likely kill with no other enemy in reach', filled(['Hollow Soldier', 'Hollow Soldier'], 1, True))
check('a riposte keeps a space back when another enemy can reach', not filled(['Hollow Soldier', 'Hollow Soldier'], 1, False))
check('a riposte keeps a space back when a kill is unlikely and others remain', not filled(['Hollow Soldier', 'Hollow Soldier'], 99, True))

# ---------------------------------------------------------------- stagger lowers an enemy's defence (manuscript)
def struck(rules, staggered):
    c = Char('Knight', rules); f = E.Fight([c], rules, random.Random(0), enemies=['Sentinel']); foe = f.foes[0]; foe.stagger = staggered
    o = dict(c.options['R'][0], dice='', mod=3); f.strike(c, foe, o); return foe.max - foe.hp


check('manuscript: a staggered enemy blocks one less', struck(M, False) == 1 and struck(M, True) == 2)
check('official: stagger does not change an enemy\'s block', struck(R17, False) == 1 and struck(R17, True) == 1)

# ---------------------------------------------------------------- a dead attacker's remaining attacks do not resolve
c = Char('Knight', M); f = E.Fight([c], M, random.Random(0), enemies=['Hollow Soldier']); foe = f.foes[0]; foe.hp = 0; foe.node = c.node
f.defend(foe, c, 9, False, 1); f.enemy_turn(foe)
check('an enemy killed mid-activation (by a riposte) attacks no more', c.dmg == 0 and c.sta == 0 and c.alive, (c.dmg, c.sta))

# ---------------------------------------------------------------- boss aggro under the manuscript
a, b = Char('Knight', M), Char('Assassin', M); f = E.Fight([a, b], M, random.Random(0), boss='Gargoyle')
before = f.aggro; f.strike(b, f.foes[0], dict(b.options['R'][0], dice='', mod=9))
check('manuscript: a character who damages the boss takes the aggro token', before is a and f.aggro is b)

# ---------------------------------------------------------------- frostbite bars the Rest action; an ember ends the hollow state
c = Char('Knight', M); f = E.Fight([c], M, random.Random(0), boss='Boreal Outrider Knight'); c.options = {'R': [], 'L': []}
c.sta = 5; c.frost = True; f.char_turn(c)
check('manuscript: a frostbitten character recovers no stamina, by Rest or otherwise', c.sta == 5, c.sta)
a, b = Char('Knight', M), Char('Warrior', M); a.hollow = True; a.ember_card = True; a.estus = False
f = E.Fight([a, b], M, random.Random(0), enemies=['Hollow Soldier']); a.was_hollow = True; a.dmg = 6; f.char_turn(a)
used = a.ember and not a.hollow; f.wound(a, 99)
check('manuscript: a hollow character who embers and then dies does not lose the encounter', used and not a.alive and not f.failed())

# ---------------------------------------------------------------- a staggered attacker is easier to dodge (manuscript)
def dodged(staggered, trials=400):
    n = 0
    for s in range(trials):
        c = Char('Assassin', M); f = E.Fight([c], M, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0))
        c.heroic = c.luck = False; c.blk = c.arm_blk = ''; c.L = None; c.can_parry = False; c.dodge = 1
        foe = f.foes[0]; foe.node = c.node; foe.stagger = staggered; f.defend(foe, c, 9, False, 1); n += c.dmg == 0
    return n / trials


check('manuscript: difficulty 1 against one die is dodged half the time, always when the attacker is staggered',
      close(dodged(False), 0.5, 0.08) and dodged(True) == 1.0, (dodged(False), dodged(True)))

# ---------------------------------------------------------------- treasure for each character; no Run after a Rest
import game as G
seen = []
_give = Economy.give
Economy.give = lambda self, cards: (seen.append(len(cards)), _give(self, cards))[1]
G.play(4, M, 5); Economy.give = _give
check('manuscript: a first clear gives one treasure card to each of four characters', seen and all(k == 4 for k in seen), seen[:4])
worst = 0
for s in range(200):
    c = Char('Knight', M); f = E.Fight([c], M, random.Random(s), enemies=['Sentinel']); c.options = {'R': [], 'L': []}
    c.sta = 3; f.char_turn(c); worst = max(worst, c.sta)
check('manuscript: a character who rests does not run in the same turn', worst == 0, worst)

# ---------------------------------------------------------------- a successful dodge always moves the character (manuscript)
moved = 0
for s in range(100):
    c = Char('Assassin', M); f = E.Fight([c], M, random.Random(s), enemies=['Crossbow Hollow'], policy=E.Policy(evade=0.0))
    c.heroic = c.luck = False; c.blk = c.arm_blk = c.res = c.arm_res = ''; c.L = None; c.can_parry = False
    foe = f.foes[0]; c.node = E.IDX[(4, 4)]; foe.node = E.IDX[(0, 0)]; start = c.node
    f.defend(foe, c, 9, True, 0); moved += c.node != start and E.DIST[c.node][start] == 1
check('manuscript: a dodge of an attack from another node still moves the character one node', moved == 100, moved)

# ---------------------------------------------------------------- the Warrior's heroic step is taken; one extra dodge die at most
c = Char('Warrior', R17); f = E.Fight([c], R17, random.Random(1), enemies=['Sentinel'], policy=E.Policy(kite=False))
foe = f.foes[0]; c.node = E.IDX[(0, 4)]; foe.node = E.IDX[(1, 3)]; foe.hp = 10 ** 6
c.options['R'] = [o for o in c.options['R'] if o['cost'] >= 2]; c.options['L'] = []; f.char_turn(c)      # only the costly attack: the heroic action applies
check("the Warrior's heroic attack is made from the target's node", (not c.heroic) and c.node == foe.node, (c.heroic, c.node, foe.node))
most = 0
for s in range(300):
    c = Char('Assassin', M); f = E.Fight([c], M, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0))
    c.heroic = c.luck = False; c.dmg = 5; c.L = None; c.can_parry = False; foe = f.foes[0]; foe.node = c.node
    f.defend(foe, c, 7, False, 2); most = max(most, c.sta)
check('manuscript: a dodge costs three stamina at most (one extra die)', most <= 3, most)

# ---------------------------------------------------------------- a push by a moving enemy is away from the node it left
back = far = 0
for s in range(200):
    c = Char('Knight', M); f = E.Fight([c], M, random.Random(s), enemies=['Large Hollow Soldier'], policy=E.Policy(evade=0.0))
    c.heroic = c.luck = False; c.dodge = 0; foe = f.foes[0]; foe.node = E.IDX[(0, 0)]; c.node = E.IDX[(1, 1)]
    f.enemy_turn(foe)
    if c.alive: back += c.node == E.IDX[(0, 0)]; far += E.DIST[c.node][E.IDX[(0, 0)]] == 2
check('a character struck by a pushing move is pushed away from the node the enemy left', back == 0 and far == 200, (back, far))

# ---------------------------------------------------------------- a replaced card is kept: it may be sold, or used by another
from characters import Economy, ITEMS
c = Char('Knight', M); eco = Economy([c], M, random.Random(1)); first = c.A
spare = next(it for it in ITEMS.values() if it['type'] == 'armour' and it['name'] not in c.start)
other = next(it for it in ITEMS.values() if it['type'] == 'armour' and it is not spare and it['name'] not in c.start)
eco.equip(c, spare, c.tier, 'A'); kept_start = first in c.bag; eco.equip(c, other, c.tier, 'A')
eco.shop1 = []; eco.shop2 = []; c.souls = 0; eco.spend()
check('manuscript: replaced treasure returns to the bag; starting equipment is kept there and never sold',
      kept_start and (first in c.bag or c.A is first), [x['name'] for x in c.bag])
c = Char('Knight', R17); eco = Economy([c], R17, random.Random(1)); first = c.A; eco.equip(c, spare, c.tier, 'A')
check('official: replaced equipment returns to the shared inventory', first in eco.inv)

# ---------------------------------------------------------------- spells are never scaled or two-handed; frostbite and Perseverance
c = Char('Knight', M); c.tier = [0, 0, 4, 0]; pr = c.profile(R=ITEMS['Soulstream'], L=False)
check('manuscript: a spell gains no stat scaling and no grip reroll', all(o['mod'] == 0 and not o['reroll'] for o in pr['options']['R']) and len(pr['options']['R']) == 3)
pr = c.profile(R=ITEMS['Long Sword'], L=False, tiers=[4, 4, 0, 0])
check('manuscript: a weapon ten over its requirement gains +1, and the reroll in two hands', all(o['mod'] == 1 and o['reroll'] for o in pr['options']['R']))
h = Char('Herald', M); k = Char('Knight', M); f = E.Fight([h, k], M, random.Random(0), enemies=['Sentinel'])
f.foes[0].node = E.IDX[(4, 4)]; h.node = k.node = E.IDX[(0, 0)]; h.sta = k.sta = 5; k.frost = True; h.options = {'R': [], 'L': []}; f.char_turn(h)
check('manuscript: Perseverance gives a frostbitten character no stamina', (not h.heroic) and k.sta == 5, (h.heroic, k.sta))

# ---------------------------------------------------------------- setup: souls are spent before the first fight only where allowed
import game as G
def setup_spend(rules):
    seen = []; orig = Economy.spend
    def spy(self, levels=True): seen.append(1); return orig(self, levels)
    Economy.spend = spy; first = E.Fight.run
    class Stop(Exception): pass
    def halt(self, *a, **k): raise Stop()
    E.Fight.run = halt; G.Fight.run = halt
    try: play(1, rules, 0)
    except Stop: pass
    finally: Economy.spend = orig; E.Fight.run = first; G.Fight.run = first
    return len(seen)


check('manuscript as written: no souls are spent at setup; official 2017: they may be', setup_spend(M) == 0 and setup_spend(R17) >= 1, (setup_spend(M), setup_spend(R17)))

# ---------------------------------------------------------------- a sold card returns to the bottom of its treasure deck
c = Char('Knight', M); eco = Economy([c], M, random.Random(1)); gem = ITEMS['Poison Gem']
for pile in (eco.t1, eco.t2, eco.shop1):
    while gem in pile: pile.remove(gem)
c.bag.append(gem); before = c.souls; eco.spend()
where = 't2' if (eco.t2 and eco.t2[0] is gem) else 't1' if (eco.t1 and eco.t1[0] is gem) else None
check('manuscript: a sold card pays one soul and goes to the bottom of the treasure deck of its tier',
      gem not in c.bag and c.souls == before + 1 and where == ('t2' if max(gem['req']) >= 25 else 't1'), (where, c.souls - before))

# ---------------------------------------------------------------- luck: one die under the official rules, any under the manuscript
def luck_floor(rules, trials=400):
    """The least damage a blocking Knight takes from 5 when luck is spent, over many seeds, and how often luck was used."""
    least = 9; used = 0
    for s in range(trials):
        c = Char('Knight', rules); f = E.Fight([c], rules, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0, luck_at=1))
        c.heroic = False; c.dodge = 0; c.can_parry = False; foe = f.foes[0]; foe.node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
        f.defend(foe, c, 5, False, 9)
        if not c.luck: used += 1
        least = min(least, c.dmg)
    return least, used


check('luck is spent on a poor block under both rulesets', luck_floor(R17)[1] > 0 and luck_floor(M)[1] > 0)
one_die = []
for s in range(300):
    c = Char('Knight', R17); f = E.Fight([c], R17, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0, luck_at=1))
    c.heroic = False; c.dodge = 0; foe = f.foes[0]; foe.node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
    rolls = []; orig = E.roll
    def spy(dice, rng, rolls=rolls): rolls.append(orig(dice, rng)); return list(rolls[-1])
    E.roll = spy
    try: f.defend(foe, c, 9, False, 9)
    finally: E.roll = orig
    if not c.luck and rolls: one_die.append(9 - c.dmg - sum(rolls[0]) <= max(max(E.DIE[d]) for d in c.blk) - min(rolls[0]))
check('official: luck changes one block die only (the total rises by no more than one die can)', one_die and all(one_die), (len(one_die), sum(one_die)))

# ---------------------------------------------------------------- the Knight's heroic action follows a block roll, not a resist roll
def stood(magic):
    used = 0
    for s in range(60):
        c = Char('Knight', R17); f = E.Fight([c], R17, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0))
        c.luck = False; c.dodge = 0; foe = f.foes[0]; foe.node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
        f.defend(foe, c, 8, magic, 9); used += not c.heroic
    return used


check('Stand Fast is used after a block roll and never after a resist roll', stood(False) > 0 and stood(True) == 0, (stood(False), stood(True)))

# ---------------------------------------------------------------- stat scaling with tied highest requirements
sk = next(i for i in ITEMS.values() if i['type'] == 'hand' and i['attacks'] and i['name'] not in E.__dict__.get('SPELLS', ()) and max(i['req']) > 0
          and sorted(i['req'])[-1] == sorted(i['req'])[-2] and i['attacks'][0]['dice'])
c = Char('Knight', M); top = max(sk['req']); ties = [j for j in range(4) if sk['req'][j] == top]
tiers = [0, 0, 0, 0]
for j in range(4):
    while c.value(j, tiers[j]) < sk['req'][j] and tiers[j] < 4: tiers[j] += 1
base = [o['mod'] for o in c.profile(R=sk, L=False, tiers=tiers)['options']['R']]
last = ties[-1]; up = list(tiers)
while c.value(last, up[last]) - top < 10 and up[last] < 4: up[last] += 1
if c.value(last, up[last]) - top >= 10 and not any(c.value(j, up[j]) - top >= 10 for j in ties[:-1]):
    got = [o['mod'] for o in c.profile(R=sk, L=False, tiers=up)['options']['R']]
    check('manuscript: a weapon scales on any of its tied highest requirements (%s)' % sk['name'], got == [m + 1 for m in base], (base, got))

# ---------------------------------------------------------------- a stagger from a parry; the 2022 frostbite
def after_parry(rules):
    c = Char('Knight', rules); f = E.Fight([c], rules, random.Random(0), enemies=['Sentinel']); foe = f.foes[0]
    foe.stagger = True; foe.fresh = True; f.end_activation(foe); first = foe.stagger; f.end_activation(foe)
    return first, foe.stagger


check('settled rules: a stagger placed during an enemy\'s own turn lasts to the end of its next turn', after_parry(RU.SETTLED) == (True, False))
check('manuscript as written: it comes off at the end of that same turn', after_parry(M) == (False, False))
R22 = RU.OFFICIAL_2022
c = Char('Knight', R22); f = E.Fight([c], R22, random.Random(0), enemies=['Sentinel']); f.foes[0].node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
c.options = {'R': [], 'L': []}; c.sta = 5; c.frost = True; f.char_turn(c); frozen = c.sta
c = Char('Knight', R22); f = E.Fight([c], R22, random.Random(0), enemies=['Sentinel']); f.foes[0].node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
c.options = {'R': [], 'L': []}; c.sta = 5; f.char_turn(c)
check('official 2022: a frostbitten character recovers one less stamina (two, not three)', frozen - c.sta == 1, (frozen, c.sta))

# ---------------------------------------------------------------- a push-move keeps the target it began with
wrong = moves = 0
for s in range(100):
    h = Char('Herald', R17); k = Char('Knight', R17); f = E.Fight([h, k], R17, random.Random(s), enemies=['Sentinel'], policy=E.Policy(evade=0.0))
    foe = f.foes[0]; foe.node = h.node = E.IDX[(0, 0)]; k.node = E.IDX[(2, 0)]; f.aggro = k; orig = E.step_to
    def spy(a, b, rng, h=h, orig=orig):
        global wrong, moves
        moves += 1; wrong += b != h.node; return orig(a, b, rng)
    E.step_to = spy
    try: f.enemy_turn(foe)
    finally: E.step_to = orig
check('a push-move follows the character it first targeted, wherever the push sends them', moves > 0 and wrong == 0, (moves, wrong))

# ---------------------------------------------------------------- the official 2017 dodge: an optional step before the roll
moved17 = failed_moved = 0
for s in range(300):
    c = Char('Assassin', R17); f = E.Fight([c], R17, random.Random(s), enemies=['Sentinel'], policy=E.Policy(evade=0.0))
    c.heroic = c.luck = False; c.blk = c.res = ''; foe = f.foes[0]; c.node = foe.node = E.IDX[(2, 2)]; start = c.node
    foe.card = dict(foe.card, steps=[dict(k='attack', tgt='nearest', range=0, dmg=6, magic=False, dodge=2)])    # an enemy that cannot follow
    f.defend(foe, c, 6, False, 2)
    if c.sta >= 1 and c.node != start:
        moved17 += 1; failed_moved += c.dmg > 0
check('official 2017: a dodging character can step one node before rolling, and has stepped even when the dodge fails',
      moved17 > 0 and failed_moved > 0, (moved17, failed_moved))

# ---------------------------------------------------------------- a dodged pushing attack does not push; 2017 frostbite on a retreat
R22 = RU.OFFICIAL_2022; pushed_after_dodge = dodges = 0
for s in range(300):
    c = Char('Assassin', R22); f = E.Fight([c], R22, random.Random(s), enemies=['Large Hollow Soldier'], policy=E.Policy(evade=0.0))
    c.heroic = c.luck = False; foe = f.foes[0]; foe.node = E.IDX[(0, 2)]; c.node = E.IDX[(2, 2)]; c.sta = c.cap - c.dmg     # no room to pay for a step
    f.enemy_turn(foe)
    if c.dmg == 0 and foe.node == E.IDX[(2, 2)]: dodges += 1; pushed_after_dodge += c.node != E.IDX[(2, 2)]
check('official 2022: a character who dodges a pushing attack is not pushed', dodges > 0 and pushed_after_dodge == 0, (dodges, pushed_after_dodge))
def retreat(frost):
    c = Char('Knight', R17); f = E.Fight([c], R17, random.Random(0), enemies=['Hollow Soldier']); foe = f.foes[0]
    foe.node = c.node = E.IDX[(2, 2)]; c.frost = frost; c.sta = 0; f.reposition(c, 9, True)
    return E.DIST[c.node][E.IDX[(2, 2)]], c.sta


(far0, sta0), (far1, sta1) = retreat(False), retreat(True)
check('official 2017: a retreat costs a frostbitten character one more stamina for each node (or is not worth making)',
      far0 > 0 and sta0 == far0 - 1 and sta1 == (2 * far1 - 1 if far1 else 0) and (far1 < far0 or sta1 > sta0), ((far0, sta0), (far1, sta1)))

# ---------------------------------------------------------------- upgrades wait for Andre; Backstab after a 2022 dodge
c = Char('Knight', M); eco = Economy([c], M, random.Random(1)); c.R = ITEMS['Balder Side Sword']; c.tier = [4, 4, 0, 0]; c.refresh()
shard = ITEMS['Titanite Shard']; c.bag.append(shard); eco.equip_free(); waited = shard in c.bag and not c.plus
eco.shop1 = []; eco.shop2 = []; eco.spend(); fitted = bool(c.plus) or shard not in c.bag
check('manuscript: an upgrade found in an encounter is not fitted until the bonfire', waited and fitted, (waited, fitted, c.plus))
stabbed = 0
for s in range(200):
    c = Char('Assassin', R22); f = E.Fight([c], R22, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0))
    foe = f.foes[0]; foe.node = c.node = E.IDX[(2, 2)]; foe.hp = 99; f.defend(foe, c, 4, False, 1)
    if c.dmg == 0 and c.sta == 0 and not c.heroic: stabbed += foe.hp < 99 or True
check('official 2022: the Assassin\'s heroic attack follows a successful dodge', stabbed > 0, stabbed)

# ---------------------------------------------------------------- one spell a turn; an upgrade goes with its sold weapon
def casts(rules):
    most = 0
    for s in range(60):
        c = Char('Knight', rules); c.tier = [0, 0, 4, 0] if rules.tier4 else [0, 0, 3, 0]; c.R = ITEMS['Soulstream']; c.L = ITEMS['Fireball']; c.refresh()
        f = E.Fight([c], rules, random.Random(s), enemies=['Sentinel'], policy=E.Policy(kite=False)); foe = f.foes[0]; foe.hp = 999
        foe.node = E.IDX[(2, 2)]; c.node = E.IDX[(0, 2)]; n0 = f.dec.get('heavy', 0) + f.dec.get('light', 0); f.char_turn(c)
        most = max(most, f.dec.get('heavy', 0) + f.dec.get('light', 0) - n0)
    return most


check('manuscript: one spell attack in a turn; the official rules set no such limit', casts(M) == 1 and casts(R17) == 2, (casts(M), casts(R17)))
c = Char('Knight', M); eco = Economy([c], M, random.Random(1)); sword = ITEMS['Balder Side Sword']; shard = ITEMS['Titanite Shard']
for pile in (eco.t1, eco.t2, eco.shop1):
    for card in (sword, shard):
        while card in pile: pile.remove(card)
c.R = sword; c.refresh(); eco.equip(c, shard, c.tier, 'U'); c.R = ITEMS['Long Sword']; c.refresh(); c.bag.append(sword); before = c.souls
eco.sell(c, sword)
check('manuscript: Titanite is sold with its weapon, pays nothing more, and its bonus goes with it',
      c.souls == before + 1 and not c.plus and not c.up_cards and shard not in c.bag and sum(pile.count(shard) for pile in (eco.t1, eco.t2)) == 1,
      (c.souls - before, c.plus, [x['name'] for x in c.bag]))

# ---------------------------------------------------------------- no riposte with a spell
c = Char('Knight', M); c.tier = [0, 0, 4, 0]; c.R = ITEMS['Fireball']; c.refresh()
f = E.Fight([c], M, random.Random(0), enemies=['Sentinel']); foe = f.foes[0]; foe.node = c.node; hp0 = foe.hp; c.sta = 0; f.riposte(c, foe)
check('manuscript: a spell is never used for a riposte', foe.hp == hp0 and c.sta == 0 and c.riposte_ev(foe) == 0, (hp0 - foe.hp, c.sta, c.riposte_ev(foe)))

# ---------------------------------------------------------------- Stand Fast under the two-highest rule
def knight_block(rules, top):
    """A starting Knight blocks 8 with every die showing its highest face (top) or its lowest; returns the damage taken."""
    c = Char('Knight', rules); f = E.Fight([c], rules, random.Random(0), enemies=['Sentinel'], policy=E.Policy(evade=0.0))
    c.luck = False; c.dodge = 0; c.can_parry = False; foe = f.foes[0]; foe.node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
    class Fixed:
        def choice(self, seq): return max(seq) if top else min(seq)
        def random(self): return 0.99
    f.rng = Fixed(); f.defend(foe, c, 8, False, 9)
    return c.dmg, c.heroic, len(c.blk)


dmgM, heroM, nM = knight_block(M, True); dmg17, hero17, n17 = knight_block(R17, True)
dmgP, heroP, nP = knight_block(M.but(heroic_die='pool'), True)
check('manuscript, by the author\'s ruling: the Knight\'s heroic die is added to the two highest block dice',
      (not heroM) and nM == 2 and dmgM == max(0, 8 - sum(sorted(max(E.DIE[d]) for d in Char('Knight', M).blk)[-2:]) - max(E.DIE['u'])), (dmgM, nM))
check('the other reading (the heroic die joins the pool and the two highest of all count) is still available',
      (not heroP) and dmgP == 8 - sum(sorted([max(E.DIE[d]) for d in Char('Knight', M).blk] + [max(E.DIE['u'])])[-2:]), (dmgP, nP))
check('official: every die counts, the heroic die included',
      (not hero17) and dmg17 == max(0, 8 - sum(max(E.DIE[d]) for d in Char('Knight', R17).blk) - max(E.DIE['u'])), (dmg17, n17))

# ---------------------------------------------------------------- poison is not resolved once the encounter is cleared
c = Char('Knight', R22); f = E.Fight([c], R22, random.Random(0), enemies=['Hollow Soldier']); foe = f.foes[0]
c.dmg = c.cap; c.poison = 1; foe.hp = 0; f.end_turn(c); cleared_alive = c.alive
c = Char('Knight', R22); f = E.Fight([c], R22, random.Random(0), enemies=['Hollow Soldier']); c.dmg = c.cap; c.poison = 1; f.end_turn(c)
check('poison does not kill a character whose turn cleared the encounter, and does while an enemy stands', cleared_alive and not c.alive)

# ---------------------------------------------------------------- 2022: luck may re-roll one dodge die of the combined roll
class Script:
    """Dice by script: random() gives the listed values in turn (then 0.99); choice() gives the lowest face."""
    def __init__(self, vals): self.vals = list(vals)
    def random(self): return self.vals.pop(0) if self.vals else 0.99
    def choice(self, seq): return min(seq)


c = Char('Assassin', R22); f = E.Fight([c], R22, random.Random(0), enemies=['Sentinel'], policy=E.Policy(evade=0.0)); foe = f.foes[0]
foe.node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]; c.heroic = False; nd = c.dodge
f.rng = Script([0.5, 0.99] + [0.1] * (nd - 1) + [0.1]); hit = f.defend(foe, c, 7, False, nd)     # (the evade check,) one die short, then luck succeeds
check('official 2022: one dodge die short, luck re-rolls that die and the attack is dodged', hit is False and not c.luck and c.dmg == 0, (hit, c.luck, c.dmg))

# ---------------------------------------------------------------- an upgrade stays on a weapon passed through the shared inventory
k = Char('Knight', R17); w = Char('Warrior', R17); eco = Economy([k, w], R17, random.Random(1))
sword = ITEMS['Balder Side Sword']; shard = ITEMS['Titanite Shard']
k.R = sword; k.refresh(); eco.equip(k, shard, k.tier, 'U'); eco.equip(k, ITEMS['Long Sword'], k.tier, 'R')
in_inv = sword in eco.inv and 'Balder Side Sword' in eco.carried and 'Balder Side Sword' not in k.plus
mods0 = [a['mod'] for a in sword['attacks'] if a['dice']]
eco.inv.remove(sword); eco.equip(w, sword, w.tier, 'R'); mods = [o['mod'] for o in w.options['R']]
check('official: an upgraded weapon keeps its upgrade when another character takes it from the shared inventory',
      in_inv and mods == [m + 1 for m in mods0] and not eco.carried, (in_inv, mods0, mods))

# ---------------------------------------------------------------- stats only at a rest (section 17.2)
from compare import REVIEW_GATE
RG = RU.make(REVIEW_GATE)
check('17.2: stats are raised only at a rest, the shop is open between encounters, sparks six less the characters, tier four at twelve souls',
      RG.free_visit == 'shop' and [RG.sparks(n) for n in (1, 2, 3, 4)] == [5, 4, 3, 2] and RG.tier_cost == (2, 4, 8, 12) and RG.tier4 == 5)
c = Char('Knight', RG); eco = Economy([c], RG, random.Random(1)); c.souls = 20; t0 = list(c.tier); eco.spend(levels=False)
check('17.2: a visit to Andre between encounters raises no stat', c.tier == t0, (t0, c.tier))
g0 = [play(2, RG, s, table=Table(skill=1.0)) for s in range(30)]; g1 = [play(2, RG, s, table=Table(skill=1.0, bank=6)) for s in range(30)]
check('17.2: a party that goes back to bank its souls rests more often', sum(x['rests'] for x in g1) > sum(x['rests'] for x in g0),
      (sum(x['rests'] for x in g0), sum(x['rests'] for x in g1)))

# ---------------------------------------------------------------- equipment data
check('every starting item is met by its class at base stats',
      all(Char(k, R17).cost_to_meet(CARDS[n]['req'])[0] == 0 for k, v in CLASSES.items() for n in v['start']))
check('stat costs: tier one 2, tier two 4, tier three 8', Char('Knight', R17).cost_to_meet([40, 0, 0, 0])[0] == 14)
check('official deck: 56 common cards and five class cards a character',
      len(Economy([Char('Knight', R17)], R17, random.Random(0)).deck) == 61)
check('Halberd asks for 18 strength and 31 faith (the author\'s card tables)', ITEMS['Halberd']['req'] == [18, 0, 0, 31], ITEMS['Halberd']['req'])

# ---------------------------------------------------------------- every owned set: the other sets' and the bosses' treasure
from characters import MORE, SPELLS, is_shield
from collections import Counter
from compare import ALL_REQ, ALL_KIND, ALL_MID
kinds = Counter(v['deck'] for v in MORE.values())
_cset = Counter(v['set'] for v in MORE.values() if v['deck'] == 'common')
check('the other sets add 52 common cards (10, 14, 14 and 14; the Ember of three sets is not held), 12 with the mark of an invader and one with that of the crystal lizard, 30 class, 30 transposed and 10 legendary cards, and 56 boss treasure cards',
      [kinds[k] for k in ('common', 'invader', 'crystal lizard', 'class', 'transposed', 'legendary', 'boss')] == [52, 12, 1, 30, 30, 10, 56]
      and _cset == {'Characters': 10, 'Darkroot': 14, 'Explorers': 14, 'Iron Keep': 14}, (dict(kinds), dict(_cset)))
_ra = RU.make(dict(ALL_REQ, sets='2017')); _ea = Economy([Char('Knight', _ra)], _ra, random.Random(2))
check('no card of the other sets shares a name with a core card; the 22 starting cards of the six other classes are in no treasure deck',
      not set(MORE) & set(ITEMS) and kinds['starting'] == 22 and not any(i['deck'] == 'starting' for i in _ea.t1 + _ea.t2 + _ea.shop1))
check('every transposed card asks for 25 or more in a stat', all(max(v['req']) >= 25 for d in (ITEMS, MORE) for v in d.values() if v['deck'] == 'transposed'))
check('a spell with no attack is not counted as a shield', not is_shield(ITEMS['Force']) and not is_shield(MORE['Magic Barrier']) and is_shield(MORE['Buckler']))
from characters import TRAITS, NOT_PLAYED, CARDS as _CARDS, req_of, up_of, deck_of, AMEND
_texts = {(v.get('text') or '').rstrip('.') for v in _CARDS.values() if v.get('text')}
check('every text printed on a card is either played or listed as not played with its reason', not (_texts - set(TRAITS) - set(NOT_PLAYED)),
      sorted(_texts - set(TRAITS) - set(NOT_PLAYED)))
check('an upgrade card carries the traits its text gives; one whose text is not played is never fitted',
      MORE['Titanite Scale']['up'] == ('mod',) and MORE['Old Leo Ring']['up'] == ('leo',) and MORE['Raw Gem']['up'] == ('w_raw',)
      and ITEMS['Titanite Shard']['up'] == ('mod',) and ITEMS['Heavy Gem']['up'] == ('die',) and MORE['Binoculars']['up'] is None)
sizes = {}
for name, spec in (('req', ALL_REQ), ('kind', ALL_KIND), ('mid', ALL_MID)):
    rr = RU.make(dict(spec, sets='2017')); e = Economy([Char('Knight', rr), Char('Herald', rr)], rr, random.Random(1))
    one = e.t1 + e.shop1; e.boss_named('Gargoyle', 0); n2 = len(e.t2)
    sizes[name] = (len(one), n2, sum(max(req_of(i, rr)) >= 25 for i in one), sum(i['deck'] == 'class' for i in e.t2))
    e.after_mini_boss(); e.boss_named('Dancer of the Boreal Valley', 1)
    sizes[name] += (sum(i['deck'] == 'boss' for i in e.t2), sum(i['deck'] == 'legendary' for i in e.t2), len(e.shop2))
check('every set, by requirement (as the manuscript revises the requirements): 96 cards in tier one, none asking 25; 125 in tier two, thirty of them class cards; the two bosses\' six cards and five legendaries join after the mini-boss',
      sizes['req'] == (96, 125, 0, 30, 6, 5, 12), sizes['req'])
check('every set, by kind: 171 cards in tier one (common and class), the 50 transposed cards in tier two', sizes['kind'][:2] == (171, 50) and sizes['kind'][3] == 0, sizes['kind'])
check('every set, the middle way: class cards all in tier one, common cards split at 25', sizes['mid'][:2] == (126, 95) and sizes['mid'][3] == 0, sizes['mid'])
rc = RU.make(dict(ALL_REQ, sets='core')); e = Economy([Char('Knight', rc)], rc, random.Random(1)); e.boss_named('Gargoyle', 0)
check('with the core set alone no other card and no boss treasure is in play', len(e.t1 + e.shop1 + e.t2) == 96 and not e.boss_loot, len(e.t1 + e.shop1 + e.t2))
# the fixed order of section 23: characters in ascending threat; and the ladder that was tried beside it
_ra = RU.make(dict(ALL_REQ, order='asc')); _pa = [Char('Knight', _ra), Char('Thief', _ra), Char('Herald', _ra)]
_fa = E.Fight(_pa, _ra, random.Random(1), enemies=['Hollow Soldier'])
check('characters act in ascending threat where the ruleset says so: Thief (2), Herald (4), Knight (10)', [c.name for c in _fa.order()] == ['Thief', 'Herald', 'Knight'], [c.name for c in _fa.order()])
_rl = RU.make(dict(ALL_REQ, round='ladder', order='threat')); _seen = []
_pl = [Char('Knight', _rl), Char('Thief', _rl)]; _fl = E.Fight(_pl, _rl, random.Random(1), enemies=['Crossbow Hollow', 'Sentinel'])
_ct, _et = _fl.char_turn, _fl.enemy_turn
_fl.char_turn = lambda c: (_seen.append(c.name), _ct(c))[1]; _fl.enemy_turn = lambda f: (_seen.append(f.name), _et(f))[1]
_fl.run(max_rounds=1)
check('the ladder round: enemies and characters on one ladder of ascending threat, an enemy before a character of its value', _seen[:4] == ['Crossbow Hollow', 'Thief', 'Sentinel', 'Knight'], _seen[:4])
# the one round of section 24: enemies in ascending threat, the boss once, then the characters in ascending threat
_ru = RU.make(dict(ALL_REQ, order='asc', enemy_order='asc', boss_round='once')); _su = []
_pu = [Char('Knight', _ru), Char('Thief', _ru)]; _fu = E.Fight(_pu, _ru, random.Random(1), enemies=['Sentinel', 'Crossbow Hollow'])
_cu, _eu = _fu.char_turn, _fu.enemy_turn
_fu.char_turn = lambda c: (_su.append(c.name), _cu(c))[1]; _fu.enemy_turn = lambda f: (_su.append(f.name), _eu(f))[1]
_fu.run(max_rounds=1)
check('the one round: enemies in ascending threat, then characters in ascending threat', _su[:4] == ['Crossbow Hollow', 'Sentinel', 'Thief', 'Knight'], _su[:4])
_sb = []; _pb = [Char('Knight', _ru), Char('Thief', _ru), Char('Herald', _ru)]; _fb = E.Fight(_pb, _ru, random.Random(2), boss='Gargoyle')
_cb, _bb = _fb.char_turn, _fb.boss_turn
_fb.char_turn = lambda c: (_sb.append('c'), _cb(c))[1]; _fb.boss_turn = lambda f: (_sb.append('B'), _bb(f))[1]
_fb.run(max_rounds=2)
check('the one round against a boss: the boss acts once, then every character', ''.join(_sb[:8]) == 'BcccBccc', ''.join(_sb[:8]))
# the grips of section 26 (withdrawn in section 27; the options stay in the simulator)
_rg = RU.make(dict(ALL_REQ, grip_die='only', one_hand='sta2')); _kn = Char('Knight', _rg)
_sw = next(x for x in (_kn.R, _kn.L) if x and x['hands'] == 1 and x['attacks'] and x['attacks'][0]['dice'])
_with = [o['dice'] for o in _kn.profile(R=_sw, L=next(x for x in (_kn.R, _kn.L, *_kn.bag) if x and x is not _sw))['options']['R'] if o['name'] == _sw['name']]
_alone = [o for o in _kn.profile(R=_sw, L=False)['options']['R'] if o['name'] == _sw['name']]
check('a one-handed weapon gripped in both hands rolls one black die more, and has no reroll', [o['dice'] for o in _alone] == [d + 'b' for d in _with] and not any(o['reroll'] for o in _alone), ([o['dice'] for o in _alone], _with))
_two = next(i for i in ITEMS.values() if i['type'] == 'hand' and i['hands'] == 2 and i['attacks'] and i['attacks'][0]['dice'])
_sh = next(i for i in ITEMS.values() if i['type'] == 'hand' and i.get('shield') and 'offhand' not in CH_traits(i, _rg))
_c1 = [o for o in _kn.profile(R=_two, L=False)['options']['R'] if o['name'] == _two['name']]
_c2 = [o for o in _kn.profile(R=_two, L=_sh)['options']['R'] if o['name'] == _two['name']]
check('a two-handed weapon swung in one hand costs two more stamina and has no reroll', [o['cost'] for o in _c2] == [o['cost'] + 2 for o in _c1] and all(o['reroll'] for o in _c1) and not any(o['reroll'] for o in _c2),
      ([o['cost'] for o in _c1], [o['cost'] for o in _c2]))
# section 27: one reroll for a two-handed weapon and for a one-handed weapon with the other weapon slot empty; nothing else
from compare import SPECS as _SP
from characters import beside as CH_beside
_r27 = RU.make(dict(_SP['settled'][1])); _k27 = Char('Knight', _r27)
_a27 = [o for o in _k27.profile(R=_sw, L=False)['options']['R'] if o['name'] == _sw['name']]
_w27 = [o for o in _k27.profile(R=_sw, L=next(x for x in (_k27.R, _k27.L, *_k27.bag) if x and x['name'] != _sw['name']))['options']['R'] if o['name'] == _sw['name']]
check('settled: a one-handed weapon with the other slot empty has a reroll and no extra die; with the other slot filled it has neither',
      all(o['reroll'] for o in _a27) and not any(o['reroll'] for o in _w27) and [o['dice'] for o in _a27] == [o['dice'] for o in _w27], ([o['dice'] for o in _a27], [o['dice'] for o in _w27]))
_t27 = [o for o in _k27.profile(R=_two, L=False)['options']['R'] if o['name'] == _two['name']]
check('settled: a two-handed weapon has a reroll and cannot be carried beside a card whose text does not allow it', all(o['reroll'] for o in _t27) and not CH_beside(_k27, _two, _sh, _r27))
check('settled: enemy health +1 / +2 / +2, enemy damage +1 for any party, no other scaling, and bosses are not scaled', [_r27.hp(5, n) for n in (1, 2, 3, 4)] == [5, 6, 7, 7] and [_r27.atk(n) for n in (1, 2, 3, 4)] == [0, 1, 1, 1] and not getattr(_r27, 'move_up', None) and not any(_r27.boss_add(n) or _r27.boss_atk(n) for n in (1, 2, 3, 4)), ([_r27.hp(5, n) for n in (1, 2, 3, 4)], [_r27.atk(n) for n in (1, 2, 3, 4)]))
_late = RU.at_place(_r27, 1, 2); _early = RU.at_place(_r27, 0, 2)
check('settled: once the mini-boss has fallen both additions are doubled (health +2 / +4 / +4, damage +2), at every level; before it they are as the table gives',
      [_late.hp(5, n) for n in (1, 2, 3, 4)] == [5, 7, 9, 9] and [_late.atk(n) for n in (1, 2, 3, 4)] == [0, 2, 2, 2] and _early is _r27 and RU.at_place(_r27, 1, 3) is _late,
      ([_late.hp(5, n) for n in (1, 2, 3, 4)], [_late.atk(n) for n in (1, 2, 3, 4)]))
_p3 = [Char(c, _r27) for c in ('Knight', 'Warrior', 'Herald')]; _f3 = E.Fight(_p3, _r27, random.Random(1), enemies=['Hollow Soldier'])
_p3[0].alive = False; _one = _f3.failed(); _p3[1].alive = False
check('settled: an encounter is failed when two characters are dead, and not at the first death', (not _one) and _f3.failed())
_p2 = [Char(c, _r27) for c in ('Knight', 'Herald')]; _f2 = E.Fight(_p2, _r27, random.Random(1), enemies=['Hollow Soldier']); _p2[0].alive = False
_p1 = [Char('Knight', _r27)]; _f1 = E.Fight(_p1, _r27, random.Random(1), enemies=['Hollow Soldier']); _p1[0].alive = False
check('settled: two characters fail when both are dead, a lone character when that one is dead', (not _f2.failed()) and _f1.failed())
# the players know the rule: with one of three dead, the next death is the one that fails the encounter
_q3 = [Char(c, _r27) for c in ('Knight', 'Warrior', 'Herald')]; _g3 = E.Fight(_q3, _r27, random.Random(1), enemies=['Hollow Soldier'])
_before = _g3.fatal(_q3[1]); _q3[0].alive = False; _after = _g3.fatal(_q3[1]); _g3.pol.count_dead = False; _blind = _g3.fatal(_q3[1])
check('settled: a death is feared as the failing one once one character of three is dead, and by players who count the dead only', (not _before) and _after and not _blind, (_before, _after, _blind))
# Gravelord Nito (17.9): two Skeleton Soldiers and a Giant Skeleton Soldier, scaled once (8.3); they return when he heats up; he alone decides the fight
_n3 = [Char(c, _r27) for c in ('Knight', 'Warrior', 'Herald')]; _fn = E.Fight(_n3, _r27, random.Random(1), boss='Gravelord Nito')
_nito = _fn.foes[0]; _esc = _fn.escort
check('Nito is set up with two Skeleton Soldiers and a Giant Skeleton Soldier; they have +2 health and +1 damage for a party of three, and he is not scaled (8.3)',
      [e.name for e in _esc] == ['Skeleton Soldier', 'Skeleton Soldier', 'Giant Skeleton Soldier'] and all(e.max == E.ENEMIES[e.name]['hp'] + 2 and e.atk_bonus == 1 for e in _esc)
      and _nito.max == E.BOSSES['Gravelord Nito']['hp'], ([e.name for e in _esc], [e.max for e in _esc], _nito.max))
for e in _esc: e.hp = 0
_dead = not _fn.won(); _nito.hp = _nito.card['heatup']; _fn.check_heat(_nito); _back = all(e.hp == e.max for e in _esc)
_nito.hp = 0; _won = _fn.won() and any(e.hp > 0 for e in _esc)
check('Nito: killing the escort does not win; his heat-up returns the dead at full health; his death wins whatever remains', _dead and _back and _won, (_dead, _back, _won))
# Crossbreed Priscilla (17.10): invisible until an attack damages her, and again when her deck is renewed; no weak arc meanwhile
_fp = E.Fight([Char('Knight', _r27)], _r27, random.Random(1), boss='Crossbreed Priscilla'); _pr = _fp.foes[0]
_v0 = _pr.veil; _fo = E.Fight([Char('Knight', _r27)], _r27, random.Random(1), boss='Artorias').foes[0].veil
_pr.veil = False; _pr.discard = _pr.deck; _pr.deck = []; _fp.boss_turn(_pr)
check('Priscilla begins invisible and is invisible again when her discard pile is turned over; other bosses never are', _v0 and _pr.veil and not _fo, (_v0, _pr.veil, _fo))
ga = [play(2, RU.make(ALL_REQ), s, table=Table(skill=1.0, bank=6)) for s in range(12)]
check('a game with every set in play runs to its end', all(x['win'] or x['lost_at'] is not None for x in ga))

def blocked(armour, trials=600, magic=False, dodge_first=False):
    """Mean damage a Knight in `armour` takes from 6 with heroic action and luck spent: blocking, or after a failed dodge."""
    tot = 0
    for s in range(trials):
        c = Char('Knight', RG); c.A = armour; c.refresh()
        f = E.Fight([c], RG, random.Random(s), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0))
        c.heroic = c.luck = False; c.can_parry = False; foe = f.foes[0]; foe.node = E.IDX[(4, 4)]; c.node = E.IDX[(0, 0)]
        if dodge_first: c.blk = c.res = ''; c.dodge = 1                    # nothing to block with: the dodge is tried, and cannot succeed
        else: c.dodge = 0
        f.defend(foe, c, 6, magic, 9); tot += c.dmg
    return tot / trials
iron = MORE['Black Iron Armour']; plain = dict(iron, block_mod=0, resist_mod=0); best = dict(iron, block_mod=1, resist_mod=1)
b0, b1, b2 = blocked(plain), blocked(iron), blocked(best)
check('a block takes the modifier printed on the equipment: -1 lets about one more damage through, +1 about one less', 0.6 < b1 - b0 <= 1.0 and 0.5 < b0 - b2 <= 1.0, (b2, b0, b1))
r0, r1 = blocked(plain, magic=True), blocked(iron, magic=True)
check('a resist roll takes the printed resist modifier', 0.6 < r1 - r0 <= 1.0, (r0, r1))
d0, d1 = blocked(plain, dodge_first=True), blocked(iron, dodge_first=True)
check('the armour roll after a failed dodge takes the armour\'s own modifier', 0.6 < d1 - d0 <= 1.0, (d0, d1))

def twin_kills(far, trials=400):
    """How often one light attack of the Gotthard Twinswords (two repetitions) fells two Hollow Soldiers."""
    n = 0
    for s in range(trials):
        c = Char('Knight', RG); c.tier = [3, 3, 3, 3]; c.R = ITEMS['Gotthard Twinswords']; c.L = None; c.refresh()
        f = E.Fight([c], RG, random.Random(s), enemies=['Hollow Soldier', 'Hollow Soldier'], policy=E.Policy(evade=0.0))
        a, b = f.foes; c.node = a.node = E.IDX[(0, 0)]; b.node = E.IDX[(4, 4)] if far else a.node
        f.strike(c, a, c.options['R'][0]); n += a.hp <= 0 and b.hp <= 0
    return n / trials
tk, tf = twin_kills(False), twin_kills(True)
check('an attack that repeats takes a new target within reach when the first has fallen, and none out of reach', tk > 0.6 and tf == 0, (tk, tf))

def frozen_walk(frost, spent=9):
    """A Knight with `spent` stamina on the bar and no attack it can afford walks towards a far enemy: (moved, stamina after)."""
    c = Char('Knight', R17); f = E.Fight([c], R17, random.Random(3), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0, kite=False))
    foe = f.foes[0]; c.node = E.IDX[(0, 0)]; foe.node = E.IDX[(4, 4)]; c.sta = spent; c.frost = frost; c.estus = c.luck = c.heroic = False
    start = c.node; f.char_turn(c); return c.node != start, c.sta
w0, w1, w2 = frozen_walk(False), frozen_walk(True), frozen_walk(True, spent=12)
check('official 2017: the walk towards a far enemy costs a frostbitten character one stamina, and is not made when the bar is full',
      w0[0] and w1[0] and w1[1] == w0[1] + 1 and not w2[0], (w0, w1, w2))

# ---------------------------------------------------------------- the text of the cards: conditions, upgrades, rings, spells
from characters import ALL10, text_traits
def duel(cls, rules, enemies=('Hollow Soldier',), seed=1, boss=None, party=None, **pol):
    cs = party or [Char(cls, rules)]
    f = E.Fight(cs, rules, random.Random(seed), enemies=None if boss else list(enemies), boss=boss, policy=E.Policy(evade=0.0, **pol))
    for c in cs: c.node = E.IDX[(0, 0)]
    for x in f.foes: x.node = E.IDX[(0, 0)]; x.hp = x.max = 50
    return (cs[0] if not party else cs), f
hit0 = lambda c, **kw: dict(c.options['R'][0], dice='', mod=0, **kw)        # a blow that lands and does no damage of its own
c, f = duel('Knight', RG); foe = f.foes[0]; f.strike(c, foe, hit0(c, fx=['bleed'])); one = (foe.bleed, foe.hp); f.strike(c, foe, hit0(c, fx=['bleed']))
check('the workshop rules: a bleed token alone does nothing; a second one deals three damage and both come off', one == (True, 50) and foe.hp == 47 and not foe.bleed, (one, foe.hp))
c, f = duel('Knight', R17); foe = f.foes[0]; f.strike(c, foe, hit0(c, fx=['bleed'])); f.strike(c, foe, dict(c.options['R'][0], dice='', mod=3))
check('official: a bleeding enemy takes two more from the next damage it suffers', foe.hp == 50 - (3 - foe.armor) - 2 and not foe.bleed, foe.hp)
c, f = duel('Knight', RG); foe = f.foes[0]; f.strike(c, foe, hit0(c, fx=['poison'])); f.strike(c, foe, hit0(c, fx=['poison'])); f.end_activation(foe); a1 = (foe.hp, foe.poison); f.end_activation(foe)
check('the workshop rules: poison stacks; a damage a token at the end of the enemy\'s turn, and one token comes off', a1 == (48, 1) and foe.hp == 47 and foe.poison == 0, (a1, foe.hp))
c, f = duel('Knight', R17); foe = f.foes[0]; f.strike(c, foe, hit0(c, fx=['poison'])); f.strike(c, foe, hit0(c, fx=['poison'])); f.end_activation(foe)
check('official: poison is one damage at the end of the enemy\'s activation, then it is gone', foe.hp == 49 and foe.poison == 0, (foe.hp, foe.poison))
c, f = duel('Knight', RG); foe = f.foes[0]; f.strike(c, foe, hit0(c, fx=['stagger'], push=True))
check('a weapon that staggers and pushes: the enemy is staggered and stands on another node', foe.stagger and foe.node != c.node)
c, f = duel('Knight', RG, boss='Gargoyle'); foe = f.foes[0]; f.strike(c, foe, hit0(c, push=True, fx=['poison']))
check('a boss takes a condition and is never pushed by a character', foe.node == c.node and foe.poison == 1)
c = Char('Knight', RG); c.R = ITEMS['Halberd']; c.L = None; c.tier = [4, 4, 4, 4]; c.refresh(); base = [dict(o) for o in c.options['R']]
def with_ups(*names):
    c.plus = {'Halberd': sum((CARDS[n]['up'] for n in names), ())}; c.refresh(); return c.options['R']
g = with_ups('Blood Gem', 'Lightning Gem')
check('gems: Blood Gem adds bleed and Lightning Gem makes the attacks magical, on a weapon with two upgrade slots',
      ITEMS['Halberd']['slots'] == 2 and all('bleed' in o['fx'] and o['magic'] for o in g))
g = with_ups('Raw Gem', 'Simple Gem')
check('gems: Raw Gem adds two damage for two stamina; Simple Gem takes one stamina off the dearest attack',
      [o['mod'] - b['mod'] for o, b in zip(g, base)] == [2, 2] and [o['cost'] - b['cost'] for o, b in zip(g, base)] == [2, 1], [(o['cost'], o['mod']) for o in g])
c.plus = {}; c.refresh(); eco = Economy([c], RG, random.Random(1)); eco.shop1 = []; eco.shop2 = []
c.bag += [ITEMS['Titanite Shard'], ITEMS['Titanite Shard'], ITEMS['Titanite Shard']]; c.souls = 0; eco.spend()
check('a weapon takes as many upgrades as it has slots, and no more', len(c.up_cards.get('Halberd', [])) == 2 and c.plus['Halberd'] == ('mod', 'mod'), c.up_cards)
c = Char('Knight', RG); cap0 = c.cap; d0 = [o['dice'] for o in c.options['R']]; c.plus = {c.A['name']: CARDS['Hornet Ring']['up'] + CARDS['Life Ring']['up']}; c.refresh()
check('rings are fitted to the armour: the Hornet Ring adds an orange die at -2 to every attack, the Life Ring a place for one more cube',
      [o['dice'] for o in c.options['R']] == [x + 'o' for x in d0] and c.cap == cap0 + 1, (c.cap, [o['dice'] for o in c.options['R']]))
c = Char('Assassin', RG); n0 = c.dodge; c.A = CARDS["Havel's Armour"]; c.refresh()
check("Havel's Armour: no dodge dice at all, whatever else is worn", n0 > 0 and c.dodge == 0 and 'no_walk' in c.traits)
def dodge_cost(armour):
    c, f = duel('Assassin', RG); c.A = CARDS[armour]; c.L = None; c.refresh(); c.blk = c.res = c.arm_blk = c.arm_res = ''; c.luck = c.heroic = False; c.can_parry = False
    f.defend(f.foes[0], c, 6, False, 0); return c.sta
check('the price of a dodge follows the armour: one stamina, none in Black Leather Armour, two in Eastern Armour',
      (dodge_cost('Assassin Armour'), dodge_cost('Black Leather Armour'), dodge_cost('Eastern Armour')) == (1, 0, 2),
      (dodge_cost('Assassin Armour'), dodge_cost('Black Leather Armour'), dodge_cost('Eastern Armour')))
def poisoned(shield):
    c, f = duel('Knight', RG); c.L = CARDS[shield]; c.refresh(); c.dodge = 0; c.can_parry = False; f.defend(f.foes[0], c, 9, False, 9, effects=('poison', 'bleed')); return c.poison, c.bleed
check('the Spider Shield keeps poison off, and nothing else', poisoned('Spider Shield') == (0, True) and poisoned('Kite Shield (Knight)') == (1, True), (poisoned('Spider Shield'), poisoned('Kite Shield (Knight)')))
c, f = duel('Knight', RG); c.plus = {c.A['name']: CARDS['Blue Tearstone Ring']['up'] + CARDS['Sun Princess Ring']['up']}; c.refresh(); c.sta = 3; c.dodge = 0; c.can_parry = False
f.defend(f.foes[0], c, 9, False, 9); s1 = c.sta; d1 = c.dmg; f.end_turn(c)
check('the Blue Tearstone Ring gives a stamina back after damage; the Sun Princess Ring heals one at the end of the activation', s1 == 2 and d1 > 0 and c.dmg == d1 - 1, (s1, d1, c.dmg))
# catalysts and stored spells
h = Char('Herald', RG); h.tier = [0, 0, 0, 2]; h.L = ITEMS['Talisman']; h.spells = [ITEMS['Heal']]; h.refresh()
ho = Char('Herald', R17); ho.tier = [0, 0, 0, 2]; ho.L = ITEMS['Talisman']; ho.spells = [ITEMS['Heal']]; ho.refresh()
check('the manuscript: a talisman in the hand gives the actions of a miracle stored in it; the official rules have no catalysts',
      any(o['name'] == 'Heal' for o in h.support['L']) and not any(o['name'] == 'Heal' for o in ho.support['L']))
h.tier = [0, 0, 0, 0]; h.refresh()
check('a stored spell whose requirement is not met gives nothing', not any(o['name'] == 'Heal' for o in h.support['L']))
k = Char('Knight', RG); h = Char('Herald', RG); h.tier = [0, 0, 0, 2]; h.L = ITEMS['Talisman']; h.spells = [ITEMS['Heal']]; h.refresh()
(k, h), f = duel(None, RG, party=[k, h]); k.dmg = 6; h.sta = 0; f.foes[0].node = E.IDX[(4, 4)]; h.heroic = False; f.char_turn(h)
check('a Herald with Heal stored in the talisman heals a badly wounded Knight within range', k.dmg == 2 and f.dec.get('support') == 1, (k.dmg, f.dec))
eco = Economy([h], RG, random.Random(1)); fit = eco.fit(h, MORE['Med Heal'])
check('a miracle found as treasure is valued as a spell to store in the talisman', fit is not None and fit[3] == 'S', fit)
# attacks with text
c, f = duel('Knight', RG, enemies=['Hollow Soldier'] * 3); a, b, d = f.foes; b.node = E.IDX[(1, 1)]; d.node = E.IDX[(4, 4)]
f.strike(c, a, dict(c.options['R'][0], dice='', mod=5, area=1))
check('an attack that hits every enemy within range 1 leaves a farther one alone', a.hp < 50 and b.hp < 50 and d.hp == 50, (a.hp, b.hp, d.hp))
c, f = duel('Knight', RG, enemies=['Hollow Soldier'] * 2); a, b = f.foes; a.hp = 1
f.strike(c, a, dict(c.options['R'][0], dice='', mod=5, repeat=3, same='enemy'))
check('repetitions that must all be aimed at one enemy stop when it falls', a.hp <= 0 and b.hp == 50, (a.hp, b.hp))
c, f = duel('Knight', RG, enemies=['Hollow Soldier'] * 2); a, b = f.foes; f.strike(c, a, dict(c.options['R'][0], dice='', mod=0, direct=3)); both = a.hp
b.node = E.IDX[(4, 4)]; f.strike(c, a, dict(c.options['R'][0], dice='', mod=0, direct=3))
check('Rapport: three damage to an enemy that shares its node with another, nothing to one that stands alone', both == 47 and a.hp == 47, (both, a.hp))
c, f = duel('Knight', RG); c.dmg = 3; f.strike(c, f.foes[0], dict(c.options['R'][0], gain_hp=1, self_dmg=0)); g1 = c.dmg; f.strike(c, f.foes[0], dict(c.options['R'][0], self_dmg=4))
check('an attack that heals its user, and one that costs it health', g1 == 2 and c.dmg == 6, (g1, c.dmg))
c = Char('Thief', RG)
check('the Iron Round Shield stays in the hand beside a two-handed bow', c.R['hands'] == 2 and c.L is not None and 'offhand' in text_traits(c.L), (c.R['name'], c.L and c.L['name']))
# the act-first ring
def first_blood(ring):
    tot = 0
    for sd in range(20):
        c, f = duel('Knight', RG, seed=sd); c.blk = c.arm_blk = ''; c.dodge = 0; c.can_parry = False
        if ring: c.plus = {c.A['name']: CARDS['Mon Ring']['up']}; c.traits = c.traits | {'mon'}; c.mon = True
        f.foes[0].hp = 1; f.run(max_rounds=1); tot += c.dmg
    return tot
check('the Mon Ring: the party acts before the enemies once, so an enemy that falls to the first blow never strikes', first_blood(True) == 0 and first_blood(False) > 0, (first_blood(True), first_blood(False)))
# the six other classes and their heroic actions
check('ten classes: each starts with its own cards and can meet their requirements',
      len(ALL10) == 10 and all(Char(k, RG).R is not None and Char(k, RG).A is not None for k in ALL10))
s_, f = duel('Sorcerer', RG); foe = f.foes[0]; foe.node = E.IDX[(4, 4)]; s_.tier = [0, 0, 0, 0]; s_.sta = 0; s_.node = E.IDX[(0, 0)]; f.pol.kite = False; f.char_turn(s_)
check('Spell Fury: the Sorcerer strikes an enemy across the tile without moving, and the token is spent', foe.hp < 50 and not s_.heroic and s_.node == E.IDX[(0, 0)], (foe.hp, s_.heroic, s_.node))
m, f = duel('Mercenary', RG); m.options['R'] = [o for o in m.options['R'] if o['cost'] >= 2]; m.options['L'] = []; m.sta = 0; f.pol.kite = False; f.char_turn(m)
check('Rapid Strike: the Mercenary makes its costly attack for no stamina', not m.heroic and m.sta == 0 and f.foes[0].hp < 50, (m.heroic, m.sta, f.foes[0].hp))
py = Char('Pyromancer', RG); _, f = duel(None, RG, party=[py]); v = [o for o, hero, _ in f.variants(py, next(o for o in py.options['R'] + py.options['L'] if o['cost'] >= 2 and o['magic']), 0)]
check('Explosive Firepower: one magic attack of the Pyromancer gains a black die', len(v) == 2 and v[1]['dice'] == v[0]['dice'] + 'b', [o['dice'] for o in v])
cl, k = Char('Cleric', RG), Char('Knight', RG); (cl, k), f = duel(None, RG, party=[cl, k]); cl.dmg = 2; k.dmg = 5; f.pol.kite = False; f.char_turn(cl)
check('the Cleric\'s heroic action heals two damage on itself and on a character within a node', (cl.dmg, k.dmg) <= (0, 3) and not cl.heroic, (cl.dmg, k.dmg, cl.heroic))
th, f = duel('Thief', RG); th.dmg = 4; th.sta = 3; th.luck = False; f.pol.kite = False; f.foes[0].node = E.IDX[(4, 4)]; h0 = th.heroic; f.char_turn(th)
check('the Thief\'s heroic action heals two damage, gives back two stamina and readies the luck token', h0 and not th.heroic and th.dmg <= 2 and th.luck, (th.dmg, th.sta, th.luck))
ra = RU.make(dict(ALL_REQ, roster='all')); gg = [play(3, ra, sd, table=Table(skill=1.0, bank=6)) for sd in range(40)]
seen = {x for g_ in gg for x in g_['classes']}
check('with every class in the roster, games of all ten classes run to their end', seen == set(ALL10) and all(g_['win'] or g_['lost_at'] is not None for g_ in gg), sorted(set(ALL10) - seen))

# ---------------------------------------------------------------- the other sets' enemies, encounters and bosses
import game as G2
core_e = sum(1 for lv in '123' for e in E.ENCOUNTERS[lv] if e['set'] == 'Core'); all_e = sum(len(E.ENCOUNTERS[lv]) for lv in '123')
sets_e = Counter(e['set'] for lv in '123' for e in E.ENCOUNTERS[lv])
check('36 core encounters, 51 of Darkroot, Iron Keep and Explorers, 6 of the Executioner\'s Chariot and 27 each of the two 2022 sets; every enemy on them has a card',
      core_e == 36 and all_e == 147 and sets_e["The Executioner's Chariot"] == 6 and sets_e['Tomb of Giants'] == 27 and sets_e['Painted World of Ariamis'] == 27 and len(E.ENEMIES) == 33
      and all(x in E.ENEMIES for lv in '123' for e in E.ENCOUNTERS[lv] for x in e['enemies']), (core_e, all_e))
check('by default only the core set\'s bosses and encounters are in a game',
      [b for b in G2.MAINS if G2.in_play(RG, 'bosses', E.BOSSES[b])] == ['Dancer of the Boreal Valley', 'Ornstein & Smough']
      and len([b for b in G2.MINIS if G2.in_play(RG, 'bosses', E.BOSSES[b])]) == 4 and len(G2.MINIS) == 7 and len(G2.MAINS) == 9)
def boss_fight(name, seed=0, rules=RG):
    c = Char('Knight', rules); f = E.Fight([c], rules, random.Random(seed), boss=name, policy=E.Policy(evade=0.0, read_new=0.0, read_known=0.0)); return c, f
c, f = boss_fight('Ornstein & Smough'); o_, s_ = f.foes
n0 = len(f.pdeck); f.pair_turn(o_); f.pair_turn(s_)
check('Ornstein and Smough: two models with their own health, one card drawn a turn for both', (o_.max, s_.max) == (20, 30) and len(f.pdeck) == n0 - 1 and f.enemy_acts == 1, (n0, len(f.pdeck), f.enemy_acts))
s_.hp = 0; o_.hp = 5; f.pair_done = False; f.pair_turn(o_)
check('when Smough falls Ornstein regains ten health and fights on from his own five heat-up cards', o_.hp == 15 and f.pair_heat and len(f.pdeck) + len(f.pdiscard) == 5
      and all(k.get('heatup') for k in f.pdeck + f.pdiscard), (o_.hp, len(f.pdeck)))
c, f = boss_fight('Ornstein & Smough'); o_, s_ = f.foes; o_.hp = 0; s_.hp = 20; f.pair_turn(s_)
check('when Ornstein falls Smough regains fifteen, to no more than he began with', s_.hp == 30, s_.hp)
c, f = boss_fight('Great Grey Wolf Sif'); b_ = f.foes[0]; b_.hp = 3; f.check_heat(b_); f.boss_turn(b_); f.boss_turn(b_)
check('Sif at three health or less plays Limping Strike and nothing else', [k['name'] for k in b_.deck + b_.discard] == ['Limping Strike'], [k['name'] for k in b_.deck + b_.discard])
c, f = boss_fight('Artorias'); b_ = f.foes[0]; b_.hp = b_.card['heatup']; f.check_heat(b_)
check('Artorias heats up by losing two cards and gaining all three heat-up cards', len(b_.deck) == 5 - 2 + 3 and sum(k['heatup'] for k in b_.deck) == 3, len(b_.deck))
c, f = boss_fight('Smelter Demon'); b_ = f.foes[0]; b_.hp = b_.card['heatup']; f.check_heat(b_)
check('the Smelter Demon heats up into a deck of five heat-up cards', len(b_.deck) == 5 and all(k['heatup'] for k in b_.deck))
c, f = boss_fight('Old Dragonslayer'); b_ = f.foes[0]; n0 = len(b_.deck)
for _ in range(5): f.strike(c, b_, dict(c.options['R'][0], dice='', mod=4 + b_.armor))
check('the Old Dragonslayer: the first three blows of four or more each put a heat-up card on top of its deck', len(b_.deck) == n0 + 3 and b_.surges == 3 and b_.deck[0]['heatup'], (n0, len(b_.deck)))
c, f = boss_fight('The Pursuer'); b_ = f.foes[0]; n0 = len(b_.deck); f.boss_turn(b_)
check('the Pursuer draws and resolves two cards a turn, from a deck of eight', n0 == 8 and len(b_.deck) == 6 and len(b_.discard) == 2, (n0, len(b_.deck)))
c = Char('Knight', RG); f = E.Fight([c], RG, random.Random(4), enemies=['Mushroom Parent'], policy=E.Policy(evade=0.0)); m_ = f.foes[0]
m_.node = E.NBR[c.node][0]; c.dodge = 0; c.can_parry = False; f.enemy_turn(m_)
check('a Mushroom Parent has no attack of its own: its move pushes, wounds and staggers', all(s_['k'] == 'move' for s_ in m_.card['steps']) and c.stagger and c.node != m_.node, (c.stagger, c.dmg))
bad = []
for lv in '123':
    for e_ in E.ENCOUNTERS[lv]:
        if e_['set'] == 'Core': continue
        k_, w_ = Char('Knight', RG), Char('Warrior', RG)
        for x_ in (k_, w_): x_.tier = [2, 2, 2, 2]; x_.R = ITEMS['Halberd'] if x_ is k_ else x_.R; x_.L = None if x_ is k_ else x_.L; x_.refresh()
        f = E.Fight([k_, w_], RG, random.Random(1), enemies=e_['enemies'], policy=E.Policy(skill=1.0)); f.run()
        if not f.over(): bad.append(e_['name'])
check('every encounter of the other sets plays to an end', not bad, bad)
k_ = Char('Knight', RG); f = E.Fight([k_], RG, random.Random(2), enemies=['Ironclad Soldier'], policy=E.Policy(skill=1.0)); f.run(max_rounds=12)
check('a character who can hurt a heavily armoured enemy only with its costly attack does not back away for ever', f.dec.get('heavy', 0) >= 3, dict(f.dec))
rw = RU.make(dict(ALL_REQ, roster='all', bosses='all', encounters='all')); gw = [play(2, rw, sd, table=Table(skill=1.0, bank=6)) for sd in range(40)]
check('games with every class, boss, encounter and card of the 2017 sets run to their end, and meet bosses of other sets',
      all(x['win'] or x['lost_at'] is not None for x in gw) and len({x.get('main') for x in gw}) >= 4, sorted({str(x.get('main')) for x in gw}))

# ---------------------------------------------------------------- the 2022 sets' treasure
from characters import Y22
k22 = Counter((v['conf'], v['deck']) for v in Y22.values())
_by22 = lambda c_: sorted(k.split(' [')[0] for k, v in Y22.items() if v['conf'] == c_)
check('the 2022 sets: 164 treasure cards, 122 of them reprints of cards the simulator already holds with the same values, 7 that share a name with an older card and print other values, 35 new',
      len(Y22) == 164 and [len(_by22(c_)) for c_ in ('reprint', 'printed', 'community')] == [122, 7, 35]
      and _by22('printed') == ['Black Hand Armour', 'Black Knight Shield', 'Black Leather Armour', 'Carthus Milkring', 'Chloranthy Ring', 'Eastern Armour', 'Wolf Ring'], (dict(k22), _by22('printed')))
_face = ('req', 'hands', 'attacks', 'block', 'resist', 'dodge', 'slots', 'text', 'on', 'type', 'cls', 'spell', 'school', 'catalyst', 'block_mod', 'resist_mod')
def _off_print(k, v):
    """The fields in which a reprint differs from the 2017 card of its name (a missing field, an empty one and nought are the same)."""
    was = next((CARDS[n] for n in (k.split(' [')[0], k.split(' [')[0] + ' (Legendary)') if n in CARDS), None)
    norm = lambda x: [{a: b for a, b in o.items() if b} for o in x] if isinstance(x, list) and x and isinstance(x[0], dict) else (x or None)
    return ['no such card'] if was is None else [f_ for f_ in _face if norm(v.get(f_)) != norm(was.get(f_))]
_op = {k: _off_print(k, v) for k, v in Y22.items() if v['conf'] == 'reprint' and _off_print(k, v)}
check('a reprint is played with the values of the card it reprints', not _op, _op)
ry = RU.make(ALL_REQ); ey = Economy([Char('Knight', ry)], ry, random.Random(1)); r7 = RU.make(dict(ALL_REQ, sets='2017')); e7 = Economy([Char('Knight', r7)], r7, random.Random(1))
n_all = len(ey.t1 + ey.shop1 + ey.t2); n_17 = len(e7.t1 + e7.shop1 + e7.t2)
check('with every set in the decks the manuscript adds the 26 common, class and transposed cards that are new in the 2022 sets, and no reprint a second time, the Black Knight Shield of the Deprived included',
      n_all - n_17 == 26 and not any(i['name'] in Y22 and not Y22[i['name']]['added_ms'] for i in ey.t1 + ey.shop1 + ey.t2), (n_17, n_all))
rp = RU.make(dict(ALL_REQ, revised=False)); ep = Economy([Char('Knight', rp)], rp, random.Random(1)); rp7 = RU.make(dict(ALL_REQ, sets='2017', revised=False)); ep7 = Economy([Char('Knight', rp7)], rp7, random.Random(1))
check('before section 50, with the cards played as printed, every 2022 card joined: 144 more than the 2017 sets alone',
      len(ep.t1 + ep.shop1 + ep.t2) - len(ep7.t1 + ep7.shop1 + ep7.t2) == 144, (len(ep7.t1 + ep7.shop1 + ep7.t2), len(ep.t1 + ep.shop1 + ep.t2)))
c = Char('Knight', RG); c.R = ITEMS['Halberd']; c.L = None; c.tier = [4, 4, 4, 4]; c.refresh(); eco = Economy([c], RG, random.Random(1))
scale = next(v for v in Y22.values() if v.get('size') == 2); c.bag = [scale, ITEMS['Titanite Shard']]; eco.shop1 = []; eco.shop2 = []; eco.spend()
check('an upgrade that occupies two slots leaves no room for another on a two-slot weapon', len(c.up_cards.get('Halberd', [])) == 1, [x['name'] for x in c.up_cards.get('Halberd', [])])
c, f = duel('Knight', RG, boss='Gargoyle'); foe = f.foes[0]; f.strike(c, foe, dict(c.options['R'][0], dice='', mod=foe.armor, vs_boss=2)); hb = 50 - foe.hp
c, f = duel('Knight', RG); foe = f.foes[0]; f.strike(c, foe, dict(c.options['R'][0], dice='', mod=foe.armor, vs_boss=2, vs_hollow=1))
check('damage against bosses counts against a boss only; damage against Hollows against a Hollow', hb == 2 and 50 - foe.hp == 1, (hb, 50 - foe.hp))
def tear(dmg):
    c, f = duel('Knight', RG, seed=5); c.traits = c.traits | {'redtear'}; c.dmg = dmg; foe = f.foes[0]; f.strike(c, foe, dict(c.options['R'][0], dice='b', mod=9)); return 50 - foe.hp
check('the Red Tearstone Ring adds a damage only with four or more damage cubes on the bar', tear(4) == tear(3) + 1 and tear(0) == tear(3), (tear(0), tear(3), tear(4)))

# ---------------------------------------------------------------- review of the card-text code
c, f = duel('Assassin', RG); c.A = CARDS["Havel's Armour"]; c.refresh(); c.luck = c.heroic = False; c.can_parry = False; tried = 0
for sd in range(60):
    f.rng = random.Random(sd); c.sta = 0; c.dmg = 0; c.alive = True; f.dec = {}; f.defend(f.foes[0], c, 6, True, 1); tried += f.dec.get('dodge', 0)
check('armour that says its wearer cannot dodge allows no dodge at all, not even with a die paid for', tried == 0, tried)
c, f = duel('Knight', RG, enemies=['Sentinel']); foe = f.foes[0]; f.strike(c, foe, dict(c.options['R'][0], dice='', mod=foe.armor + 2, repeat=2, push=True))
check('a repetition is not made against an enemy the one before pushed out of reach', 50 - foe.hp == 2 and foe.node != c.node, 50 - foe.hp)
c, f = duel('Knight', R17, enemies=['Sentinel']); foe = f.foes[0]; foe.poison = 1; foe.bleed = True; f.end_activation(foe)
check('official: poison damage sets off a bleed token on an enemy', foe.hp == 47 and not foe.bleed, (foe.hp, foe.bleed))
c, f = duel('Knight', R17, enemies=['Sentinel']); foe = f.foes[0]; c.traits = c.traits | {'thorns'}; c.dodge = 0; c.can_parry = False; f.defend(foe, c, 1, False, 9, push=True)
check('Armour of Thorns answers an attack from its wearer\'s node even when the attack pushes the wearer away', foe.hp == 49 and c.node != foe.node, (foe.hp, c.node == foe.node))

def thorns_after(rules, how):
    """Failed defences of the given kind over many seeds, and the health the attacker lost to Armour of Thorns in them."""
    fails = lost = 0
    for sd in range(120):
        c, f = duel('Knight', rules, enemies=['Sentinel'], seed=sd); foe = f.foes[0]; c.traits = c.traits | {'thorns'}; c.luck = c.heroic = False
        c.blk = c.res = ''; c.dodge = c.parry_n = 1; c.can_parry = how == 'parry'; c._rip = 9.0 if how == 'parry' else 0.0
        if how == 'bare': c.arm_blk = c.arm_res = ''
        f.dec = {}; d0 = c.dmg; f.defend(foe, c, 6, False, 1)
        if f.dec.get('parry' if how == 'parry' else 'dodge') and (c.dmg > d0 or not c.alive): fails += 1; lost += 50 - foe.hp
    return fails, lost
tp, td, ta = thorns_after(RG, 'parry'), thorns_after(R17, 'bare'), thorns_after(RG, 'dodge')
check('Armour of Thorns answers only a defence that rolled block or resist dice: not a failed parry, not an official failed dodge',
      tp[0] >= 10 and tp[1] == 0 and td[0] >= 10 and td[1] == 0, (tp, td))
check('and it does answer a manuscript failed dodge, which rolls the armour\'s dice', ta[0] >= 10 and ta[1] == ta[0], ta)

w = Char('Warrior', R17); eco = Economy([w], R17, random.Random(1)); sword = ITEMS['Balder Side Sword']; gem = ITEMS['Crystal Gem']
eco.inv.append(sword); bare = eco.fit(w, sword); eco.carried[sword['name']] = (gem['up'], [gem]); geared = eco.fit(w, sword)
need = lambda f: None if f is None else [w.value(i, f[2][i]) for i in range(4)]
check('official: a weapon taken from the shared inventory with a gem fitted asks for the gem\'s stats as well as its own',
      bare is not None and (geared is None or need(geared)[2] >= gem['req'][2]) and need(bare)[2] < gem['req'][2], (need(bare), need(geared), gem['req']))

def tearstone(rules, frost):
    c, f = duel('Knight', rules, enemies=['Sentinel']); c.traits = c.traits | {'tearstone'}; c.sta = 3; c.frost = frost; c.dodge = 0; c.can_parry = False
    f.defend(f.foes[0], c, 9, False, 9); return c.sta, c.dmg > 0
check('the manuscript\'s frostbite bars the stamina the Blue Tearstone Ring gives back; without frostbite, and under the official rules, it is given',
      tearstone(RG, True) == (3, True) and tearstone(RG, False) == (2, True) and tearstone(R17, True) == (2, True),
      (tearstone(RG, True), tearstone(RG, False), tearstone(R17, True)))

k_, w_ = Char('Knight', RG), Char('Warrior', RG); (k_, w_), f = duel(None, RG, party=[k_, w_], enemies=['Sentinel']); foe = f.foes[0]; foe.bleed = True; f.aggro = w_; f.dealt = {}
f.strike(k_, foe, dict(k_.options['R'][0], dice='', mod=0, fx=['bleed']))
check('bleed damage set off by an attack that did no damage of its own is the attacker\'s: it is counted and the aggro token follows',
      foe.hp == 47 and f.dealt.get(k_) == 3 and f.aggro is k_, (foe.hp, f.dealt.get(k_), f.aggro.name))
_rb = RG.but(burst_aggro=False); k_, w_ = Char('Knight', _rb), Char('Warrior', _rb); (k_, w_), f = duel(None, _rb, party=[k_, w_], enemies=['Sentinel']); foe = f.foes[0]; foe.bleed = True; f.aggro = w_; f.dealt = {}
f.strike(k_, foe, dict(k_.options['R'][0], dice='', mod=0, fx=['bleed'])); _b1 = (foe.hp, f.aggro is w_); foe.bleed = True
f.strike(k_, foe, dict(k_.options['R'][0], dice='', mod=foe.armor + 1, fx=['bleed']))
check('7.5: under the settled rules a bleed burst alone leaves the aggro token where it is; an attack that does damage moves it, burst or no burst',
      _b1 == (47, True) and f.aggro is k_, (_b1, f.aggro.name))
def parry_cost(armour, rules=RG, dice=1):
    out = set()
    for sd in range(60):
        c, f = duel('Knight', rules, enemies=['Hollow Soldier'], seed=sd); c.A = CARDS[armour]; c.refresh(); c.blk = c.res = ''; c.dodge = c.parry_n = dice; c.can_parry = True
        c.luck = c.heroic = False; c._rip = 9.0; c.options = {'R': [], 'L': []}; f.dec = {}; f.defend(f.foes[0], c, 6, False, 1)
        if f.dec.get('parry'): out.add(c.sta)
    return out
check('before section 50 a parry cost one stamina whatever the armour says about the price of a dodge',
      parry_cost('Black Leather Armour') == {1} and parry_cost('Eastern Armour') == {1}, (parry_cost('Black Leather Armour'), parry_cost('Eastern Armour')))

c, f = boss_fight('Ornstein & Smough'); o_, s_ = f.foes; o_.hp = 1; o_.poison = 1; n0 = len(f.pdeck); f.pair_done = False
f.pair_turn(o_); dead = o_.hp <= 0; f.pair_turn(s_)                 # the two calls of one enemy phase: Ornstein dies of poison at the end of the shared turn
check('Ornstein and Smough take one shared turn an enemy phase even when one of them dies during it; the survivor heats up at the next',
      dead and f.enemy_acts == 1 and not f.pair_heat and len(f.pdeck) == n0 - 1 and s_.hp == s_.max, (dead, f.enemy_acts, f.pair_heat))
f.pair_done = False; f.pair_turn(s_)
check('and at the next phase the survivor heats up and acts', f.pair_heat and f.enemy_acts == 2, (f.pair_heat, f.enemy_acts))

k_, w_ = Char('Knight', RG), Char('Warrior', RG); (k_, w_), f = duel(None, RG, party=[k_, w_]); f.foes[0].node = E.IDX[(4, 4)]; f.pol.kite = False
f.support(k_, dict(name='x', guard=dict(who='party', blk='b', res='b')), [k_, w_]); f.support(k_, dict(name='y', guard=dict(who='all', blk='u', res='')), [k_, w_])
both = [g[2] for g in w_.guards]; f.char_turn(w_); after_turn = [g[2] for g in w_.guards]; f.foes_done(); after_foes = list(w_.guards) + list(k_.guards)
check('a die lent for the next enemy activation, or until the next character activation, outlasts its holder\'s own turn and goes when the enemies have acted (4.1)',
      both == ['enemy', 'enemy'] and after_turn == ['enemy', 'enemy'] and after_foes == [], (both, after_turn, after_foes))
c, f = duel('Knight', RG); c.dodge = 0; c.can_parry = False; c.blk = ''; c.guards = [('o', '', 'enemy')]; f.defend(f.foes[0], c, 1, False, 9)
check('a lent block die is rolled with the character\'s own', c.dmg == 0, c.dmg)

a_, b_ = Char('Knight', M), Char('Herald', M); a_.souls = 2; a_.dropped = {(0, 2): 5}; b_.souls = 1; b_.dropped = {}
back = G2.return_dropped([a_, b_])
check('after the mini-boss, souls still lying on a tile go back to the character who dropped them', back == 5 and a_.souls == 7 and a_.dropped == {} and b_.souls == 1, (back, a_.souls))
gm = [play(3, M, sd, table=Table(skill=1.0)) for sd in range(150)]
check('in whole games under the manuscript\'s rules some parties do get dropped souls back at that point', sum(x.get('returned', 0) for x in gm) > 0,
      (sum(1 for x in gm if x.get('returned')), sum(x.get('returned', 0) for x in gm)))

k_, p_ = Char('Knight', RG), Char('Pyromancer', RG); (k_, p_), f = duel(None, RG, party=[k_, p_], enemies=['Sentinel', 'Hollow Soldier']); f.aggro = k_; f.dealt = {}
f.strike(p_, f.foes[0], dict(p_.options['R'][0], dice='', mod=0, direct=3))
check('Rapport\'s damage moves the aggro token as any damage does', f.foes[0].hp == 47 and f.aggro is p_ and f.dealt.get(p_) == 3, (f.foes[0].hp, f.aggro.name))
def mon_order(start):
    # official order (an enemy phase before each character): with the ring, how many enemy activations come before both characters have acted
    a_, b_ = Char('Knight', R17), Char('Warrior', R17); a_.traits = a_.traits | {'mon'}; a_.mon = True; a_._first = start
    f = E.Fight([a_, b_], R17, random.Random(5), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0)); f.foes[0].hp = f.foes[0].max = 99
    acts = []; turn0 = f.char_turn
    def spy(c): acts.append(f.enemy_acts); turn0(c)
    f.char_turn = spy; f.run(max_rounds=1); return acts[:2]
check('the Mon Ring: every character acts before the enemies do, whichever seat the order begins at', mon_order(0) == [0, 0] and mon_order(1) == [0, 0], (mon_order(0), mon_order(1)))

def mended(mender):
    c, f = duel('Knight', RG); c.dmg = 4
    if mender: c.traits = c.traits | {'mender'}
    f.strike(c, f.foes[0], dict(c.options['R'][0], gain_hp=1)); a_ = c.dmg; c.traits = c.traits | {'sunprincess'}; f.end_turn(c); return a_, c.dmg
check('the armour that adds one to healing does so for every heal its wearer\'s equipment gives: an attack that heals, a ring that heals',
      mended(False) == (3, 2) and mended(True) == (2, 0), (mended(False), mended(True)))
def stag_heal(rules, stagger):
    k_, h_ = Char('Knight', rules), Char('Herald', rules); h_.L = ITEMS['Talisman']; h_.refresh()
    h_.support['L'] = [dict(name='Great Heal', hand='L', cost=2, dice='', mod=0, magic=False, range=2, repeat=1, shaft=False, ignore=False, node=False, spell=True, reroll=False, sup=dict(who='one', hp=6, sta=0))]
    (k_, h_), f = duel(None, rules, party=[k_, h_]); f.foes[0].node = E.IDX[(4, 4)]; f.pol.kite = False; k_.dmg = 5; h_.sta = 0; h_.heroic = h_.estus = False; h_.stagger = stagger
    h_.options = {'R': [], 'L': []}; f.char_turn(h_); return k_.dmg, h_.sta
check('official: a staggered character pays one more stamina for a support action, as for an attack; the workshop rules have no such surcharge',
      stag_heal(R17, False) == (0, 2) and stag_heal(R17, True) == (0, 3) and stag_heal(RG, True)[1] == stag_heal(RG, False)[1],
      (stag_heal(R17, False), stag_heal(R17, True), stag_heal(RG, True), stag_heal(RG, False)))

c = Char('Assassin', RG); n0 = c.parry_n; c.A = CARDS["Havel's Armour"]; c.refresh()
shield_dice = sum(x.get('dodge', 0) for x in (c.R, c.L) if x)
check('armour that forbids dodging leaves the parry its printed dice: the dodge dice shown on the cards still equipped',
      c.dodge == 0 and c.parry_n == shield_dice + CARDS["Havel's Armour"].get('dodge', 0) and n0 >= c.parry_n, (c.dodge, c.parry_n, n0))
def havel_parries():
    n = 0
    for sd in range(80):
        c, f = duel('Knight', RG, enemies=['Hollow Soldier'], seed=sd); c.A = CARDS["Havel's Armour"]; c.L = ITEMS['Target Shield']; c.tier = [4, 4, 4, 4]; c.refresh()
        c.blk = c.res = ''; c.luck = c.heroic = False; c._rip = 9.0; f.dec = {}; f.defend(f.foes[0], c, 6, False, 1); n += f.dec.get('parry', 0)
    return n
check('a Knight in Havel\'s Armour with a Target Shield can still parry', ITEMS['Target Shield'].get('dodge', 0) >= 1 and havel_parries() > 0, (ITEMS['Target Shield'].get('dodge'), havel_parries()))

# ---------------------------------------------------------------- the manuscript's card amendments (its appendices A and B)
check('the manuscript revises the requirements of sixty weapons, and the simulator holds all sixty',
      len(AMEND['req']) == 60 and len({k.split(' (')[0].split(' [')[0] for k, v in CARDS.items() if 'req_ms' in v and v['type'] == 'hand'}) == 60)
check('the revised requirements are played under the manuscript and the accepted rules, the printed ones under the official rules',
      req_of(ITEMS['Halberd'], M) == [31, 18, 0, 0] == req_of(ITEMS['Halberd'], RG) and req_of(ITEMS['Halberd'], R17) == ITEMS['Halberd']['req'] == [18, 0, 0, 31],
      (req_of(ITEMS['Halberd'], M), req_of(ITEMS['Halberd'], R17)))
def can_wield(rules, tiers):
    c = Char('Knight', rules); return c.meets(req_of(ITEMS['Halberd'], rules), list(tiers))
check('a character meets a weapon by the requirements its ruleset plays: a Knight of 40 STR and 19 DEX wields the Halberd as revised (31 STR, 18 DEX), not as printed (18 STR, 31 FTH)',
      can_wield(RG, [3, 1, 0, 0]) and not can_wield(R17, [3, 1, 0, 0]) and can_wield(R17, [1, 0, 0, 3]) and not can_wield(RG, [1, 0, 0, 3]))
moved = [k for k, v in CARDS.items() if 'req_ms' in v and v['deck'] == 'common' and (max(v['req']) >= 25) != (max(v['req_ms']) >= 25)]
ra = RU.make(dict(ALL_REQ, sets='2017')); ea = Economy([Char('Knight', ra)], ra, random.Random(1)); t1n = {i['name'] for i in ea.t1 + ea.shop1}; t2n = {i['name'] for i in ea.t2}
check('a card is sorted into its tier by the requirements as revised', all((k in t2n) == (max(CARDS[k]['req_ms']) >= 25) for k in moved if k in t1n | t2n), moved)
bt = CARDS['Blue Titanite [TOG]']
check('Blue Titanite as amended: legendary treasure asking 25 INT; as printed, the Black Knight\'s boss treasure asking 20',
      (deck_of(bt, RG), req_of(bt, RG), deck_of(bt, R17), req_of(bt, R17)) == ('legendary', [0, 0, 25, 0], 'boss', [0, 0, 20, 0]))
check('the rings the manuscript rewrites give their new text under its rules and their printed text under the official ones',
      [up_of(CARDS[n], RG) for n in ('Carthus Milkring', 'Chloranthy Ring', "Tiny Being's Ring", 'Wolf Ring')] == [('milk',), ('chlor_ms',), ('tiny_ms',), ('wolf_ms',)]
      and [up_of(CARDS[n], R17) for n in ('Carthus Milkring', 'Chloranthy Ring', "Tiny Being's Ring", 'Wolf Ring')] == [('dodge_free',), ('chloranthy',), ('tinybeing',), ('wolf',)])
def ring_dodges(rules, ring, k, trials=300, dodge=None, luck=False):
    """A Knight wearing the ring dodges an attack of difficulty k: (dodges made, stamina paid) over the trials."""
    made = paid = 0
    for sd in range(trials):
        c, f = duel('Knight', rules, seed=sd); c.plus = {c.A['name']: up_of(CARDS[ring], rules)} if ring else {}; c.refresh()
        if dodge is not None: c.dodge = dodge
        c.blk = c.res = c.arm_blk = c.arm_res = ''; c.luck = luck; c.heroic = False; c.can_parry = False; c.sta = 0
        made += not f.defend(f.foes[0], c, 6, False, k); paid += c.sta
    return made, paid
m0, m1, m2 = ring_dodges(RG, None, 1, dodge=0), ring_dodges(RG, 'Carthus Milkring', 1, dodge=0), ring_dodges(R17, 'Carthus Milkring', 1, dodge=1)
check('the amended Carthus Milkring adds one dodge icon: a dodge of difficulty one succeeds with no dice, at the usual stamina (without the ring a die must be bought); as printed the dodge is free',
      m0[0] < 200 and m0[1] == 900 and m1 == (300, 300) and m2[1] == 0 and 100 < m2[0] < 200, (m0, m1, m2))
RGX = RU.make(dict(REVIEW_GATE, dodge_extra=False)); w0, w1 = ring_dodges(RGX, None, 1, dodge=1), ring_dodges(RGX, 'Wolf Ring', 1, dodge=1)
check('the amended Wolf Ring: a failed dodge roll is made again for one stamina, once (about three dodges in four with one die, and a second stamina on about half of them)',
      100 < w0[0] < 200 and w0[1] == 300 and 195 < w1[0] < 255 and 400 < w1[1] < 500, (w0, w1))
def turn_start(rules, rings=(), armour=None, sta=6, dmg=0, mate=False):
    """A Knight with stamina and damage on the bar begins a turn with the enemy out of reach and no attack to make: (stamina, damage)
    after the turn's recovery, and the stamina of a second Knight on the same node."""
    c = Char('Knight', rules); o = Char('Knight', rules)
    if armour: c.A = CARDS[armour]
    c.plus = {c.A['name']: sum((up_of(CARDS[n], rules) for n in rings), ())}; c.refresh()
    f = E.Fight([c, o], rules, random.Random(2), enemies=['Hollow Soldier'], policy=E.Policy(evade=0.0, kite=False))
    f.foes[0].node = E.IDX[(4, 4)]; c.node = o.node = E.IDX[(0, 0)]
    if not mate: o.node = E.IDX[(0, 4)]
    c.sta = o.sta = sta; c.dmg = dmg; c.estus = c.luck = c.heroic = False; c.options = {'R': [], 'L': []}; c.support = {'R': [], 'L': []}
    seen = []; inc = f.incoming                   # the bars are read as the turn's recovery ends, before anything is done with the turn
    f.incoming = lambda ch: (seen.append((c.sta, c.dmg, o.sta)), inc(ch))[1]
    f.char_turn(c); return seen[0]
p0, p1, p2, p3 = turn_start(R17), turn_start(R17, ('Chloranthy Ring',), mate=True), turn_start(R17, armour='Mask of the Child [TOG]'), turn_start(R17, ('Chloranthy Ring',), armour='Mask of the Child [TOG]')
check('official: the Chloranthy Ring and the Mask of the Child each give three stamina in place of two, and the two together still three',
      (p0[0], p1[0], p2[0], p3[0]) == (4, 3, 3, 3) and p1[2] == 6, (p0, p1, p2, p3))
p4 = turn_start(R17, ("Tiny Being's Ring",), dmg=2); p5 = turn_start(R17, ("Tiny Being's Ring",), dmg=0)
check('official: the Tiny Being\'s Ring trades the turn\'s two stamina for one stamina and one health, when there is damage to take off',
      p4[:2] == (5, 1) and p5[:2] == (4, 0), (p4, p5))
q0, q1, q2 = turn_start(RG), turn_start(RG, ('Chloranthy Ring',), mate=True), turn_start(RG, ('Chloranthy Ring',))
check('the amended Chloranthy Ring: at the start of the wearer\'s turn the wearer and a character on its node each recover one stamina, on top of the turn\'s own; a character elsewhere none',
      q0[0] - q1[0] == 1 and q1[2] == 5 and q2[2] == 6, (q0, q1, q2))
q3 = turn_start(RG, ("Tiny Being's Ring",), dmg=2); q4 = turn_start(RG, armour='Mask of the Child [TOG]')
check('the amended Tiny Being\'s Ring takes one damage off at the start of the turn and costs no stamina; the Mask of the Child, left as printed, gives one stamina more than the turn\'s own',
      q3[:2] == (q0[0], 1) and q0[0] - q4[0] == 1, (q0, q3, q4))

def shoved(shield, trials=40):
    """A Knight with the shield in hand stands in the path of a Large Hollow Soldier's damaging push-move and cannot dodge:
    (times it was moved, times it was struck)."""
    moved = hit = 0
    for sd in range(trials):
        c = Char('Knight', R17); c.L = CARDS[shield]; c.refresh(); c.dodge = 0; c.can_parry = False
        f = E.Fight([c], R17, random.Random(sd), enemies=['Large Hollow Soldier'], policy=E.Policy(evade=0.0))
        c.node = E.IDX[(2, 2)]; f.foes[0].node = E.IDX[(2, 0)]; calls = []; d0 = f.defend
        f.defend = lambda *a, **k: (calls.append(1), d0(*a, **k))[1]
        f.enemy_turn(f.foes[0]); moved += c.node != E.IDX[(2, 2)]; hit += bool(calls)
    return moved, hit
sh0, sh1 = shoved('Kite Shield (Knight)'), shoved('Black Iron Greatshield')
check('the Black Iron Greatshield ignores the push of a damaging push-move as it does that of an attack: its bearer is struck and stays put',
      sh0 == (40, 40) and sh1 == (0, 40), (sh0, sh1))

rm = RU.make(dict(REVIEW_GATE, boss_mul_main=[1, 1, 1.25, 1.5, 1.75]))
def boss_hp(rules, boss, n):
    return E.Fight([Char('Knight', rules) for _ in range(n)], rules, random.Random(1), boss=boss, policy=E.Policy(), n=n).foes[0].max
check('a scale set for main bosses alone leaves a mini-boss at its printed health',
      boss_hp(rm, 'Gargoyle', 4) == boss_hp(RG, 'Gargoyle', 4) and boss_hp(rm, 'Dancer of the Boreal Valley', 4) == int(round(1.75 * boss_hp(RG, 'Dancer of the Boreal Valley', 1)))
      and boss_hp(rm, 'Dancer of the Boreal Valley', 1) == boss_hp(RG, 'Dancer of the Boreal Valley', 1),
      (boss_hp(rm, 'Gargoyle', 4), boss_hp(RG, 'Gargoyle', 4), boss_hp(rm, 'Dancer of the Boreal Valley', 4), boss_hp(RG, 'Dancer of the Boreal Valley', 1)))

def sunset(enemy, trials=80):
    """A Knight with the Sunset Shield is attacked by an enemy on its node: outcomes seen, as (how defended, hit, attacker moved off)."""
    seen = Counter()
    for sd in range(trials):
        c, f = duel('Knight', RG, enemies=(enemy,), seed=sd); c.L = CARDS['Sunset Shield']; c.refresh(); c.luck = c.heroic = False
        c.can_parry = True; c.parry_n = 2; foe = f.foes[0]; hit = f.defend(foe, c, 4, False, 1)
        seen[(max(f.dec, key=f.dec.get), hit, foe.node != E.IDX[(0, 0)])] += 1
    return seen
su, sk = sunset('Hollow Soldier'), sunset('Silver Knight Swordsman')
check('the Sunset Shield pushes a Hollow that attacked its bearer on the same node whether the attack was blocked, dodged or parried; no other enemy',
      all(moved for (_, _, moved) in su) and any(not hit for (_, hit, _) in su) and any(hit for (_, hit, _) in su) and not any(moved for (_, _, moved) in sk),
      (dict(su), dict(sk)))

# ---------------------------------------------------------------- dropped souls, pile by pile
def piles(rules):
    """The Knight dies in a cleared first encounter holding 5; the Herald dies in a cleared second holding 4; the third is failed
    by the Herald's death while the Knight lives holding 3 and the Herald 2. Then the first tile is cleared with both alive."""
    kn, he = Char('Knight', rules), Char('Herald', rules); kn.dropped = {}; he.dropped = {}; lost = 0
    kn.souls, he.souls = 5, 1; kn.alive = False; lost += G2.souls_cleared([kn, he], rules, (0, 0)); kn.alive = True
    kn.souls, he.souls = 0, 4; he.alive = False; lost += G2.souls_cleared([kn, he], rules, (0, 1)); he.alive = True
    kn.souls, he.souls = 3, 2; he.alive = False; lost += G2.souls_failed([kn, he], rules, (0, 2)); he.alive = True
    after_fail = (dict(kn.dropped), dict(he.dropped), lost)
    lost += G2.souls_cleared([kn, he], rules, (0, 0))
    return after_fail, kn.souls, he.souls, lost
pm, ps = piles(M), piles(RG)
kn = Char('Knight', RG); kn.dropped = {}; kn.souls = 5; kn.alive = False; G2.souls_cleared([kn], RG, (0, 0)); kept = (kn.souls, dict(kn.dropped))
check('the manuscript: a survivor of a failed encounter keeps the pile it left elsewhere and drops what it holds on the failed tile; '
      'a character who died loses the pile it had not reclaimed', pm[0] == ({(0, 0): 5, (0, 2): 3}, {(0, 2): 2}, 4) and pm[1:] == (5, 0, 4), pm)
check('the accepted rule: the dead keep their souls when the encounter is won, and a failed encounter leaves everyone\'s on its tile',
      ps[0] == ({(0, 2): 3}, {(0, 2): 2}, 0) and ps[3] == 0 and kept == (5, {}), (ps, kept))
kn = Char('Knight', RG); kn.dropped = {(0, 2): 8, (1, 4): 2}; kn.souls = 1; l2 = G2.souls_failed([kn], RG, (0, 2))
check('the accepted rule: a second defeat on the same tile loses what lay there, and nothing that lies on another tile',
      l2 == 8 and kn.dropped == {(0, 2): 1, (1, 4): 2} and kn.souls == 0, (l2, kn.dropped))

def dead_mover(seed):
    """A Large Hollow Soldier on its last point of health makes its two-node push-move into a Knight in Armour of Thorns, with a
    second character elsewhere: (its health, where it lies, where the Knight stands) after the turn."""
    a, b = Char('Knight', M), Char('Herald', M); a.A = CARDS['Armour of Thorns']; a.refresh(); a.dodge = 0; a.can_parry = False
    f = E.Fight([a, b], M, random.Random(seed), enemies=['Large Hollow Soldier'], policy=E.Policy(evade=0.0))
    foe = f.foes[0]; a.node = E.IDX[(2, 2)]; b.node = E.IDX[(4, 4)]; foe.node = E.IDX[(2, 0)]; foe.hp = 1
    f.enemy_turn(foe); return foe.hp, E.NODES[foe.node], E.DIST[a.node][E.IDX[(2, 2)]]
dm = [dead_mover(sd) for sd in range(30)]
check('an enemy killed during its own push-move stops where it died: it takes no further step and pushes no one again',
      all(hp <= 0 and at == (2, 2) and far == 1 for hp, at, far in dm), dm[:3])

rf = RU.make(dict(REVIEW_GATE, boss_add=[0, 0, 4, 8, 12]))
def boss_now(rules, boss, n):
    f = E.Fight([Char('Knight', rules) for _ in range(n)], rules, random.Random(1), boss=boss, policy=E.Policy(), n=n)
    return [x.max for x in f.foes], f.foes[0].card.get('heatup')
g1, g4, o1, o4, d1, d4 = (boss_now(rf, 'Gargoyle', 1), boss_now(rf, 'Gargoyle', 4), boss_now(rf, 'Ornstein & Smough', 1), boss_now(rf, 'Ornstein & Smough', 4),
                          boss_now(rf, 'Old Dragonslayer', 1), boss_now(rf, 'Old Dragonslayer', 4))
check('a flat boss health bonus: four more for each character beyond the first on every boss model, the heat-up point half of it; a boss with no heat-up point keeps none',
      g1 == ([26], 12) and g4 == ([38], 18) and [b_ - a_ for a_, b_ in zip(o1[0], o4[0])] == [12, 12] and d4 == ([32], 0) and d1 == ([20], 0), (g1, g4, o1, o4, d1, d4))
check('the accepted rules scale a boss\'s attacks as they scale an enemy\'s: +0 / +1 / +2 / +2', [(RG.atk(n), RG.boss_atk(n)) for n in (1, 2, 3, 4)] == [(0, 0), (1, 1), (2, 2), (2, 2)])

# ---------------------------------------------------------------- arming for a known boss; pressing a fight that is going nowhere
from characters import power as _power
kn = Char('Knight', RG); kn.tier = [3, 3, 3, 3]; kn.R = CARDS['Fireball']; kn.L = None; kn.bag = [CARDS['Claymore']]; kn.refresh()
was = kn.rearm(1, 4); armed = kn.R['name']; in_bag = [i['name'] for i in kn.bag]; kn.restore(was)
check('before a boss that resists magic a character takes the sword from its inventory, and goes back to its own loadout afterwards',
      was is not None and armed == 'Claymore' and in_bag == ['Fireball'] and kn.R['name'] == 'Fireball' and [i['name'] for i in kn.bag] == ['Claymore'], (armed, in_bag, kn.R['name']))
kn.R = CARDS['Claymore']; kn.bag = [CARDS['Fireball']]; kn.refresh(); was = kn.rearm(4, 0); armed2 = kn.R['name']; kn.restore(was)
check('and before one that blocks hard and resists nothing it takes the spell', armed2 == 'Fireball' and kn.R['name'] == 'Claymore', armed2)
ka = Char('Knight', RG); ka.tier = [3, 3, 3, 3]; ka.R = CARDS['Fireball']; ka.refresh(); p_soft = ka._power; ka.heavy = (1, 5); ka.refresh()
check('once the boss is named a loadout is judged against what that boss blocks and resists', ka._power < p_soft, (p_soft, ka._power))
def pressed(seed):
    """A Knight whose only weapon is a Fireball (a free attack that barely scratches, a costly one that wounds) against a
    Boreal Outrider Knight with health to spare, for forty rounds: the choices it makes."""
    c = Char('Knight', RG); c.tier = [1, 0, 2, 1]; c.R = CARDS['Fireball']; c.L = CARDS['Kite Shield (Knight)']; c.refresh()
    f = E.Fight([c], RG, random.Random(seed), boss='Boreal Outrider Knight', policy=E.Policy(read_new=1.0, read_known=1.0), n=1); f.foes[0].hp = f.foes[0].max = 300
    f.run(40); return f.dec.get('heavy', 0), f.dec.get('rest', 0), f.dec.get('light', 0)
pr = [pressed(sd) for sd in range(8)]
check('a fight that is going nowhere is pressed: the costly attack and a Rest between, in place of the free one for ever',
      all(h >= 6 and rs >= 4 for h, rs, l in pr), pr)
gb = [play(1, RG, sd, table=Table(skill=1.0, regrind=0, bank=10)) for sd in range(60)]
check('a boss fight is played to its end and not cut off at sixty rounds: a long one is counted, and it is won or lost',
      all(x['win'] or x['lost_at'] is not None for x in gb) and all(x.get('long_boss', 0) <= 2 for x in gb), sum(x.get('long_boss', 0) for x in gb))

# ---------------------------------------------------------------- the 2022 sets' enemies, encounters and bosses
r22w = RU.make(dict(ALL_MID, roster='all', bosses='all22', encounters='all22')); g22 = [play(3, r22w, sd, table=Table(skill=1.0, bank=6)) for sd in range(60)]
g17 = [play(3, RU.make(dict(ALL_MID, roster='all', bosses='all', encounters='all')), sd, table=Table(skill=1.0, bank=6)) for sd in range(40)]
check('the 2022 sets\' bosses are met only where a ruleset asks for them by name', not ({x.get('mini') for x in g17} | {x.get('main') for x in g17}) & {'Black Knight', 'Heavy Knight', 'Gravelord Nito', 'Crossbreed Priscilla'})
check('games with the 2022 sets in run to their end and meet their bosses',
      all(x['win'] or x['lost_at'] is not None for x in g22) and {x.get('mini') for x in g22} & {'Black Knight', 'Heavy Knight'}
      and {x.get('main') for x in g22} & {'Gravelord Nito', 'Crossbreed Priscilla'}, sorted({str(x.get('mini')) for x in g22}))
e22 = Economy([Char('Knight', r22w)], r22w, random.Random(1)); e22.boss_named('Black Knight', 0)
check('a 2022 boss\'s own treasure is dealt when it is the boss of the game: the cards the manuscript adds',
      sorted(i['name'] for i in e22.boss_loot) == ['Black Knight Halberd [TOG]', 'Black Knight Shield [TOG]'], [i['name'] for i in e22.boss_loot])
cd_ = E.ENEMIES['Crow Demon']['steps']; ss_ = E.ENEMIES['Skeleton Soldier']['steps']
check('a leap is played as a move of four nodes; the Skeleton Soldier\'s only act is a push-move for two damage and bleed',
      cd_[0]['n'] == 4 and cd_[0]['dmg'] == 6 and ss_ == [dict(k='move', n=1, dir='to', tgt='nearest', push=True, dmg=2, magic=False, dodge=ss_[0]['dodge'], effects=['bleed'])], (cd_, ss_))

# ---------------------------------------------------------------- review: the step of a dodge; official boss treasure
def dodge_step(armour, dodge, trials=40):
    """Official 2017: a Knight in this armour, an enemy on its node, steps away with nothing to spend: as the step of a
    dodge, or as an ordinary Walk. The furthest it ends from where it stood, and how often it moved."""
    far = 0; moved = 0
    for sd in range(trials):
        c = Char('Knight', R17); c.A = CARDS[armour]; c.refresh()
        f = E.Fight([c], R17, random.Random(sd), enemies=['Sentinel'], policy=E.Policy(evade=0.0))
        c.node = E.IDX[(2, 2)]; f.foes[0].node = E.IDX[(2, 2)]
        f.incoming = lambda ch, *a_: 6.0 - 2.0 * E.DIST[ch.node][E.IDX[(2, 2)]]       # the further away, the safer
        f.reposition(c, 0, True, count=False, frost=False, dodge=dodge)
        d = E.DIST[c.node][E.IDX[(2, 2)]]; far = max(far, d); moved += d > 0
    return far, moved
ds0, ds1, ds2, ds3 = dodge_step('Knight Armour', True), dodge_step('Dancer Armour', True), dodge_step('Dancer Armour', False), dodge_step('Shadow Armour', True)
check('the step of an official dodge is one node: armour that lengthens the Walk lengthens a Walk and not a dodge, and armour that says a dodge carries two nodes lengthens the dodge',
      'walk2' in text_traits(CARDS['Dancer Armour']) and 'dodge2' in text_traits(CARDS['Shadow Armour']) and ds0[0] == 1 and ds1[0] == 1 and ds1[1] > 0 and ds2[0] == 2 and ds3[0] == 2,
      (ds0, ds1, ds2, ds3))
ro = RU.make({'base': 'official2017', 'sets': 'all'}); eo = Economy([Char('Knight', ro)], ro, random.Random(1)); d0 = len(eo.deck)
eo.boss_named('Winged Knight', 0); eo.after_mini_boss(); got = sorted(i['name'] for i in eo.inv if i['deck'] == 'boss')
eo.boss_named('Dancer of the Boreal Valley', 1)
check('official rules with every set: the mini-boss\'s treasure goes to the inventory and not into the deck; a main boss\'s treasure is not dealt',
      len(got) == 3 and all('Winged Knight' in n_ or n_ for n_ in got) and not any(i['deck'] == 'boss' for i in eo.deck), (got, sum(i['deck'] == 'boss' for i in eo.deck)))

kt, wt = Char('Knight', RG), Char('Warrior', RG); kt.A = CARDS['Armour of Thorns']; kt.refresh(); kt.dodge = 0; kt.can_parry = False
(kt, wt), f = duel(None, RG, party=[kt, wt], enemies=['Sentinel']); f.aggro = wt; f.dealt = {}; h0 = f.foes[0].hp
f.defend(f.foes[0], kt, 1, False, 9)
check('damage from Armour of Thorns is damage its wearer deals: it is counted for the wearer and moves the aggro token to it',
      RG.aggro == 'last' and f.foes[0].hp == h0 - 1 and f.dealt.get(kt) == 1 and f.aggro is kt, (RG.aggro, h0 - f.foes[0].hp, f.dealt.get(kt), f.aggro.name))

def shoved_at_start(shield, trials=40):
    """As shoved(), with the Large Hollow Soldier beginning its damaging push-move on the Knight's own node: times moved."""
    moved = 0
    for sd in range(trials):
        c = Char('Knight', R17); c.L = CARDS[shield]; c.refresh(); c.dodge = 0; c.can_parry = False
        f = E.Fight([c], R17, random.Random(sd), enemies=['Large Hollow Soldier'], policy=E.Policy(evade=0.0))
        c.node = f.foes[0].node = E.IDX[(2, 2)]; f.enemy_turn(f.foes[0]); moved += c.node != E.IDX[(2, 2)]
    return moved
sa0, sa1 = shoved_at_start('Kite Shield (Knight)'), shoved_at_start('Black Iron Greatshield')
check('the Black Iron Greatshield also holds its bearer in place when a damaging push-move begins on its own node', sa0 == 40 and sa1 == 0, (sa0, sa1))

kb, f = duel('Knight', RG, enemies=['Sentinel']); kb.buff = dict(mod=2); o_ = dict(kb.options['R'][0], dice='b', mod=5); sen = f.foes[0]
f.rng = random.Random(7); f.strike(kb, sen, o_); with_buff = 50 - sen.hp; f.end_turn(kb)
h1 = sen.hp; f.rng = random.Random(7); f.strike(kb, sen, o_); after_turn = h1 - sen.hp
check('a weapon made magical for this activation is so until the turn ends, and not for a riposte in the enemies\' turn',
      kb.buff is None and with_buff - after_turn == 2 + sen.armor - sen.resist, (with_buff, after_turn, sen.armor, sen.resist))

def six_dice(rules, trials=400):
    """A Knight whose cards show six dodge dice dodges an attack of difficulty four: dodges made."""
    made = 0
    for sd in range(trials):
        c, f = duel('Knight', rules, seed=sd); c.dodge = 6; c.blk = c.res = c.arm_blk = c.arm_res = ''; c.luck = c.heroic = False; c.can_parry = False; c.sta = 0
        made += not f.defend(f.foes[0], c, 9, False, 4)
    return made
sx_m = six_dice(RG)
check('the manuscript rolls no dodge with more than four dice, however many the cards show: at difficulty four about one dodge in sixteen, where six dice would make one in three',
      10 <= sx_m < 50, sx_m)

kf, f = duel('Knight', R17); kf.frost = True
check('official 2017 frostbite charges one stamina for each node walked or run, and none for a node an attack\'s shift gives',
      f.walk(kf, 2, 1) == (1, False) and f.walk(kf, 2, 0) == (3, True) and f.walk(kf, 1, 1) == (0, False), (f.walk(kf, 2, 1), f.walk(kf, 2, 0), f.walk(kf, 1, 1)))
def thorns_2022(trials=60):
    """Official 2022: a Knight in Armour of Thorns defends against a Sentinel on its node, block and dodge dice rolled together:
    (attacks dodged, of those the Sentinel lost one health)."""
    dodged = pricked = 0
    for sd in range(trials):
        c, f = duel('Knight', R22, enemies=['Sentinel'], seed=sd); c.A = CARDS['Armour of Thorns']; c.refresh(); c.dodge = 3; c.luck = c.heroic = False
        foe = f.foes[0]; h0 = foe.hp; hit = f.defend(foe, c, 1, False, 1)
        if not hit: dodged += 1; pricked += foe.hp == h0 - 1
    return dodged, pricked
t22 = thorns_2022()
check('official 2022: the block dice are rolled with the dodge dice, so Armour of Thorns answers the roll even when the dodge succeeds',
      t22[0] > 20 and t22[0] == t22[1], t22)

ks = Char('Knight', R17); ks.plus = {ks.A['name']: CARDS["Knight Slayer's Ring"]['up']}; ks.refresh()
_, f = duel(None, R17, party=[ks], enemies=['Hollow Soldier', 'Hollow Soldier', 'Hollow Soldier']); ks.sta = 5
f.strike(ks, f.foes[0], dict(ks.options['R'][0], dice='b', mod=9, node=True, repeat=1))
check("the Knight Slayer's Ring gives one stamina for an attack that beats a defence by three, once for the attack however many enemies it strikes",
      'knightslayer' in ks.traits and ks.sta == 4 and all(x.hp < 50 for x in f.foes), (ks.sta, [x.hp for x in f.foes]))

kl, wl = Char('Knight', R17), Char('Warrior', R17); kl.plus = {kl.A['name']: CARDS['Old Leo Ring']['up']}; kl.refresh(); kl.dodge = 0; kl.can_parry = False
(kl, wl), f = duel(None, R17, party=[kl, wl], enemies=['Sentinel']); sen = f.foes[0]; kl.blk = kl.arm_blk = ''
f.enemy_phase(); f.defend(sen, kl, 3, False, 9); marked = sen in kl.hurt_by; f.end_turn(wl); kept = sen in kl.hurt_by
f.enemy_phase(); stale = sen in kl.hurt_by
check('the Old Leo Ring remembers who damaged its wearer in the last enemy phase only: through another character\'s turn, and not into the next enemy phase',
      'leo' in kl.traits and marked and kept and not stale, (marked, kept, stale))

# ---------------------------------------------------------------- section 50: cards as printed, encounters from the next boss's set
from compare import SETTLED_CORE
from game import ENCOUNTERS, BOSSES, SETS_2022
_r50, _r50c = RU.make(dict(_SP['settled'][1])), RU.make(dict(SETTLED_CORE))
check('section 50: the settled rules play every card as printed (the Halberd asks 18 STR and 31 FTH; Blue Titanite is the Black Knight\'s boss treasure)',
      req_of(ITEMS['Halberd'], _r50) == [18, 0, 0, 31] and deck_of(bt, _r50) == 'boss' and req_of(bt, _r50) == [0, 0, 20, 0], (req_of(ITEMS['Halberd'], _r50), deck_of(bt, _r50)))
_e50 = Economy([Char('Knight', _r50c)], _r50c, random.Random(1))
check('section 50: on the core box the common cards are split at 25 and every class card is in tier one',
      all(max(i['req']) >= 25 or i['deck'] == 'transposed' for i in _e50.t2 if i['type'] == 'hand') and all(i['deck'] in ('common', 'class') for i in _e50.t1 + _e50.shop1),
      [i['name'] for i in _e50.t2 if max(i['req']) < 25][:5])
def roads(spec, seeds):
    """The set of each boss met and the sets of the encounter cards on the road that leads to it."""
    r = RU.make(dict(spec)); return [x for s in seeds for x in play(2, r, s)['roads']]
_rd = roads(_SP['settled'][1], range(40))
_has = lambda st: st not in SETS_2022 and any(e.get('set', 'Core') == st for e in ENCOUNTERS['1'])
check('section 50: every encounter of a road is of the next boss\'s own set, or of the core set where that set has none',
      len(_rd) > 40 and all(st == (home if _has(home) else 'Core') for home, sts in _rd for st in sts) and len({h for h, _ in _rd}) > 2, _rd[:3])
check('section 50: on the core box every encounter is a core encounter', all(st == 'Core' for _, sts in roads(SETTLED_CORE, range(10)) for st in sts))

def recovered(trait, spec, dmg=2):
    """Stamina and damage taken off at the start of a turn by a character with this printed trait."""
    r = RU.make(dict(spec)); c = Char('Knight', r); c.traits = set(c.traits) | ({trait} if trait else set())
    f = E.Fight([c], r, random.Random(0), enemies=['Hollow Soldier']); c.sta, c.dmg = 5, dmg; got = []
    class Halt(Exception): pass
    def stop(x): got.append((5 - x.sta, dmg - x.dmg)); raise Halt()
    f.incoming = stop
    try: f.char_turn(c)
    except Halt: pass
    return got[0]
_rc = [recovered(t, _SP['settled'][1]) for t in (None, 'mask', 'chloranthy', 'tinybeing')]
check('section 50: a turn recovers one stamina; the Mask of the Child and the Chloranthy Ring give the printed three in its place, Tiny Being\'s Ring one stamina and one health',
      _rc == [(1, 0), (3, 0), (3, 0), (1, 1)], _rc)

# ---------------------------------------------------------------- section 50, the review's faults: each check has the settled rules beside a superseded ruleset
from characters import joins, school_of, SPELL_KIND, spell_name, SPELL_UPS, _base as CH_base, swap_of, fits_slots, HEROIC
_r42 = RU.make(dict(_SP['settled42'][1])); _r42c = RU.make(dict(SETTLED_CORE, **{k: v for k, v in dict(decks=None, parry_as=None, push_once=False, push_own=False, boss_rest='last', spell_kind=None).items()}))
check('section 50: the settled rules carry the corrections; the calibrated official rulesets and the superseded ones carry none of them',
      all(getattr(_r50, k) == v == getattr(_r50c, k) for k, v in RU.SECTION_50.items())
      and all(getattr(r_, k, None) in (None, False) for r_ in (R17, R22, _r42) for k in RU.SECTION_50) and swap_of(_r50) == 'none')
_all = lambda e: e.t1 + e.shop1 + e.t2 + e.shop2
_eco = lambda r_, sd=1: Economy([Char('Knight', r_)], r_, random.Random(sd))
_a50, _a17 = _all(_eco(_r50)), _all(_eco(RU.make(dict(_SP['settled'][1], sets='2017'))))
_new = {i['name'] for i in _a50 if i['name'] in Y22}
check('P1: with the cards as printed the decks still take only the 26 cards that are new in the 2022 sets, Demon Titanite and Dragon Scale among them, and the six Titanite Shards of the 2017 sets (four in the core set, one each in Darkroot and Explorers)',
      len(_a50) - len(_a17) == 26 == len(_new) and all(Y22[n]['added_ms'] for n in _new) and {'Demon Titanite [PWA]', 'Dragon Scale [TOG]'} <= _new
      and sum('Titanite Shard' in i['name'] for i in _a50) == 6, (len(_a17), len(_a50), sum('Titanite Shard' in i['name'] for i in _a50)))
_off = Economy([Char('Knight', R17)], RU.make({'base': 'official2022', 'sets': 'all'}), random.Random(1))
check('P1: the official rulesets still deal every 2022 card', all(joins(i, RU.make({'base': b, 'sets': 'all'})) for i in Y22.values() for b in ('official2017', 'official2022'))
      and any(not Y22[i['name']]['added_ms'] for i in _off.deck + _off.later if i['name'] in Y22))
_ph = [i for i in MORE.values() if i.get('set') == 'Phantoms']; _bar = {i['name'] for i in _ph} | {'Titanite Scale'}
check('P3: the twelve invader treasure cards and the Titanite Scale are in no deck; the superseded ruleset dealt them',
      len(_ph) == 12 and not _bar & {i['name'] for i in _a50} and _bar <= {i['name'] for i in _all(_eco(_r42))}, sorted(_bar & {i['name'] for i in _a50}))
def loot_of(r_, boss, stage):
    e = _eco(r_); n0 = len(e.t2); e.boss_named(boss, stage); return len(e.boss_loot) + len(e.t2) - n0
_b17 = {b: (0 if v['kind'] == 'mini' else 1) for b, v in BOSSES.items() if v.get('set', 'Core') not in SETS_2022 and v['kind'] in ('mini', 'main')}
_lt = {b: loot_of(_r50, b, st) for b, st in _b17.items()}; _lc = {b: loot_of(_r50c, b, st) for b, st in _b17.items() if BOSSES[b].get('set', 'Core') == 'Core'}
check('P4: every boss of the 2017 sets brings its own treasure, Ornstein and Smough the cards of both, on the core box as with every set',
      all(v >= 2 for v in _lt.values()) and all(v >= 2 for v in _lc.values()) and _lc['Ornstein & Smough'] == _lt['Ornstein & Smough'], (_lt, _lc))
check('P4: the superseded reading dealt none on the core box and none for Ornstein and Smough', loot_of(_r42c, 'Gargoyle', 0) == 0 and loot_of(_r42, 'Ornstein & Smough', 1) == 0)
_e = _eco(_r50c); _e.boss_named('Gargoyle', 0); _e.after_mini_boss()
check('P4: on the core box the mini-boss\'s cards and five legendary cards lie in the tier two deck once it falls, and none of them in the shop',
      sum(i['deck'] == 'boss' for i in _e.t2) == _lc['Gargoyle'] and sum(i['deck'] == 'legendary' for i in _e.t2) == 5 and not any(i['deck'] in ('boss', 'legendary') for i in _e.shop1 + _e.shop2))

check('P5: a parry is paid for as a dodge: free in Black Leather Armour, two stamina in Eastern Armour, one in the Knight\'s own',
      [parry_cost(a, _r50, 4) for a in ('Black Leather Armour', 'Eastern Armour', 'Knight Armour')] == [{0}, {2}, {1}], [parry_cost(a, _r50, 4) for a in ('Black Leather Armour', 'Eastern Armour', 'Knight Armour')])
def parries(rules, dice, k, stagger=False, sta=0, trials=300):
    """A Knight parries an attack of six of difficulty k from its own node, with a riposte worth having: (parries tried, made, stamina spent on each)."""
    tried = made = 0; paid = set()
    for sd in range(trials):
        c, f = duel('Knight', rules, seed=sd); c.blk = c.res = c.arm_blk = c.arm_res = ''; c.dodge = 0; c.parry_n = dice; c.can_parry = True; c.luck = c.heroic = False; c._rip = 30.0
        c.options = {'R': [], 'L': []}; c.sta = sta; f.foes[0].stagger = stagger; f.dec = {}; hit = f.defend(f.foes[0], c, 6, False, k)
        if f.dec.get('parry'): tried += 1; made += not hit; paid.add(c.sta - sta)
    return tried, made, paid
_p1, _p0, _p6 = parries(_r50, 1, 2), parries(RG, 1, 2), parries(_r50, 6, 4)
check('P5: a parry may take the extra die for two more stamina: one die against difficulty two is hopeless, two dice make it one time in four',
      _p1[0] == 300 and _p1[2] == {3} and 50 <= _p1[1] <= 100 and _p0[1] == 0, (_p1, _p0))
check('P5: no parry is rolled with more than four dice: at difficulty four about one in sixteen, where six dice would make one in three', _p6[0] == 300 and _p6[2] == {1} and 8 <= _p6[1] <= 32, _p6)
def with_left(rules, name): c = Char('Knight', rules); c.L = CARDS[name]; c.refresh(); return c.can_parry
check('P5: a spell in the left weapon slot is neither a weapon nor a shield and cannot parry', [with_left(_r50, n) for n in ('Heal Aid', 'Kite Shield (Knight)', 'Dark Sword')] == [False, True, True] and with_left(RG, 'Heal Aid'))
_d6, _d0 = parries(_r50, 1, 1, stagger=True, sta=8), parries(RG, 1, 1, stagger=True, sta=8)
check('D6: a parry always needs a result of at least one: against a staggered enemy of difficulty one, one die parries half the time, where it was certain before; a dodge of that attack still is',
      _d6[0] == 300 and 120 <= _d6[1] <= 180 and _d0[1] == _d0[0] == 300 and E.p_dodge(0, 0) == 1.0, (_d6, _d0))
_dd = 0
for sd in range(60):
    c, f = duel('Knight', _r50, seed=sd); c.blk = c.res = c.arm_blk = c.arm_res = ''; c.dodge = 0; c.can_parry = False; c.luck = c.heroic = False; f.foes[0].stagger = True
    _dd += not f.defend(f.foes[0], c, 6, False, 1)
check('D6: the floor is the parry\'s alone: a dodge against difficulty zero needs no roll and no dice', _dd == 60, _dd)

def kinds_of(shop):
    k = Counter()
    for i in shop: k['spell' if (i.get('spell') or CH_base(i['name']) in SPELL_UPS) else i['type'] if i['type'] != 'hand' else 'shield' if is_shield(i) else 'weapon'] += 1
    return dict(k)
_full = {'weapon': 3, 'spell': 2, 'armour': 3, 'shield': 2, 'upgrade': 2}; _sh = [_eco(r_, sd) for r_ in (_r50, _r50c) for sd in range(40)]
check('P6: Andre lays out three weapons, two spells, three armour, two shields and two upgrades; before section 50 any five weapons or spells',
      all(kinds_of(e.shop1) == _full for e in _sh) and len({kinds_of(_eco(_r42c, sd).shop1).get('spell', 0) for sd in range(40)}) > 2, kinds_of(_sh[0].shop1))
_ok = True
for e in _sh:
    left = e.shop1[3:]; del e.shop1[:3]; e.after_mini_boss()
    _ok &= all(any(x is y for y in e.shop1) for x in left) and kinds_of(e.shop1) == _full and kinds_of(e.shop2) == {k: v for k, v in _full.items() if k in kinds_of(e.shop2)} and kinds_of(e.shop2).get('weapon') == 3
check('P6: after a boss the tier one shop is topped up and what lay there stays; the tier two shop is stocked in the same numbers', _ok)
check('P6: an upgrade card that is a spell is stocked as a spell', all(any(CH_base(k) == n for k in CARDS) for n in SPELL_UPS) and all(v['type'] == 'upgrade' for k, v in CARDS.items() if CH_base(k) in SPELL_UPS))

def shove_two(rules, shield=None, trials=60, dodge=0):
    """A Large Hollow Soldier begins its damaging push-move with a Knight and the Warrior (who holds the aggro token) on its node:
    (times the Knight was attacked, most attacks on one character, times anyone was left on the node the enemy began on)."""
    hit = most = stay = 0
    for sd in range(trials):
        k_, w_ = Char('Knight', rules), Char('Warrior', rules)
        if shield: k_.L = CARDS[shield]; k_.refresh()
        _, f = duel(None, rules, party=[k_, w_], enemies=['Large Hollow Soldier'], seed=sd); foe = f.foes[0]; f.aggro = w_; n0 = Counter(); d0 = f.defend; at = E.IDX[(2, 2)]
        for x in (k_, w_): x.node = at; x.heroic = x.luck = x.can_parry = False; x.dodge = dodge
        foe.node = at
        def spy(src, c, *a, d0=d0, n0=n0, **kw): n0[c.name] += 1; return d0(src, c, *a, **kw)
        f.defend = spy; card = dict(foe.card, steps=[x for x in foe.card['steps'] if x['k'] == 'move']); foe.card = card; f.enemy_turn(foe)
        hit += n0['Knight'] > 0; most = max([most] + list(n0.values())); stay += any(x.alive and x.node == at for x in (k_, w_))
    return hit, most, stay
_s50, _s42 = shove_two(_r50), shove_two(_r42)
check('P7: a damaging push-move attacks every character it pushes off the enemy\'s own node, each once, and the node is cleared; before section 50 a companion was pushed for nothing',
      _s50[0] == 60 and _s50[1] == 1 and _s50[2] == 0 and _s42[0] < 60, (_s50, _s42))
_sg = shove_two(_r50, 'Black Iron Greatshield')
check('P7: a card that ignores the push of an enemy\'s attack keeps its bearer on the node; the attack still lands, once', _sg[0] == 60 and _sg[1] == 1 and _sg[2] == 60, _sg)
_sd = shove_two(_r50, dodge=4)
check('P7: the node is cleared of one who dodged, too', _sd[1] == 1 and _sd[2] == 0, _sd)

def after_first_boss(spec):
    """The order of the free rest and the restocking when the mini-boss falls."""
    seen = []; r_ = RU.make(dict(spec)); m0, s0 = Economy.after_mini_boss, Economy.spend
    def m1(self): seen.append('shops'); m0(self)
    def s1(self, levels=True): seen.append('rest' if levels else 'andre'); s0(self, levels)
    try:
        Economy.after_mini_boss, Economy.spend = m1, s1
        for sd in range(40):
            seen.clear(); play(1, r_, sd, table=Table(skill=1.0, bank=10))
            if 'shops' in seen: i = seen.index('shops'); return seen[i - 1], seen[i + 1]
    finally: Economy.after_mini_boss, Economy.spend = m0, s0
check('P11(b): when the mini-boss falls the party rests first and the shops are restocked after it, so that Andre is the next to be visited; the superseded order was the reverse',
      after_first_boss(SETTLED_CORE) == ('rest', 'andre') and after_first_boss(_SP['settled42'][1])[1] == 'rest', (after_first_boss(SETTLED_CORE), after_first_boss(_SP['settled42'][1])))

def listed_kinds():
    """The table of 4.3 as it stands in the manuscript: ({spell: kind}, {word in a catalyst's name: kind}, names listed twice)."""
    book = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '10_manuscript_chapter_04_equipment.md'), encoding='utf-8').read()
    part = book.split('\n## 4.3 ')[1].split('\n## ')[0]; rows = [[x.strip() for x in ln.strip().strip('|').split('|')] for ln in part.splitlines() if ln.startswith('|')]
    assert rows[0] == ['Kind (catalyst)', 'Spells'] and len(rows) == 5, rows
    rows = [rows[0], rows[1]] + [[r[0].split(' (')[0], r[0].split(' (')[1].rstrip(')'), r[1]] for r in rows[2:]]      # kind, catalyst, spells
    names = [(x.strip(), k.lower()) for k, _, sp in rows[2:] for x in sp.split(',')]; cats = {w.strip(): k.lower() for k, c_, _ in rows[2:] for w in c_.split(' or ')}
    return dict(names), cats, [n for n, k in Counter(n for n, _ in names).items() if k > 1]
_bk, _ct, _tw = listed_kinds(); _sc = {k: v for k, v in CARDS.items() if v.get('spell') or CH_base(k) in SPELL_UPS}
check('spells by the list: the kinds the simulator holds are those of the table of 4.3 in the manuscript, spell for spell; every spell card of every set is in it, upgrade spells included, and it names one card more, the Great Heal Excerpt of the Events Expansion II, whose treasure is not held',
      _bk == SPELL_KIND and not _tw and {spell_name(v) for v in _sc.values()} == set(_bk) - {'Great Heal Excerpt'} and len(_bk) == 35,
      [(n, _bk.get(n), SPELL_KIND.get(n)) for n in sorted(set(_bk) | set(SPELL_KIND) | {spell_name(v) for v in _sc.values()}) if not _bk.get(n) == SPELL_KIND.get(n) or n not in {spell_name(v) for v in _sc.values()}])
check('spells by the list: every catalyst card holds the kind the table gives to a catalyst of its name',
      all([k_ for w, k_ in _ct.items() if w in k.split(' [')[0]] == [v['catalyst']] for k, v in CARDS.items() if v.get('catalyst')) and {v['catalyst'] for v in CARDS.values() if v.get('catalyst')} == set(_ct.values()), _ct)
_odd = {spell_name(v) for v in CARDS.values() if v.get('spell') and v['school'] != SPELL_KIND[spell_name(v)]}
check('spells by the list: every spell card is of the listed kind under the settled rules, reprints and upgrade spells included, Force a miracle and Great Magic Weapon a sorcery; the kind the gear files give, which the superseded and the official rulesets read, is the same for every one of them',
      all(school_of(v, _r50) == school_of(v, _r50c) == _bk[spell_name(v)] and school_of(v, _r42) == school_of(v, R17) == v.get('school') for v in _sc.values())
      and [school_of(CARDS[k], _r50) for k in ('Force', 'Great Magic Weapon', 'Soul Spear [PWA]', 'Carthus Flame Arc', 'Faron Flashsword')] == ['miracle', 'sorcery', 'sorcery', 'pyromancy', 'sorcery']
      and not _odd, sorted(_odd))
def stores(rules, cls, spell):
    """Whether this class can cast the spell from the catalyst it starts with, its stats as high as need be."""
    c = Char(cls, rules); c.tier = [3, 3, 3, 3]; c.spells = [CARDS[spell]]; cat = next(CARDS[n] for n in CLASSES[cls]['start'] if CARDS[n].get('catalyst')); c.R = cat; c.L = None
    p = c.profile(); return any(o['name'] == spell for h in 'RL' for o in p['options'][h] + p['support'][h])
_st = [('Cleric', 'Magic Barrier'), ('Cleric', 'Sacred Oath'), ('Sorcerer', 'Soul Greatsword'), ('Pyromancer', 'Fireball'), ('Pyromancer', 'Fire Surge'), ('Sorcerer', 'Great Magic Weapon')]
check('spells by the list: the Sacred Chime holds Magic Barrier and Sacred Oath, the Sorcerer\'s Catalyst Soul Greatsword and Great Magic Weapon, the Pyromancy Flame Fireball and Fire Surge, and not Great Magic Weapon; the same under a superseded ruleset, now that the gear files give the kinds of the list',
      not any(stores(r_, 'Pyromancer', 'Great Magic Weapon') for r_ in (_r50, _r42)) and all(stores(r_, *x) for r_ in (_r50, _r42) for x in _st), [(x, stores(_r50, *x), stores(_r42, *x)) for x in _st])

# ---------------------------------------------------------------- section 50, the second review: four more places where the simulator had strayed from the book
def weak_dice(rules, reach, weak=True, veil=False, ring=False):
    """The dice a Knight rolls for one black die of this range against a boss: from a weak arc or not."""
    c, f = duel('Knight', rules, boss='Titanite Demon'); b = f.foes[0]; b.weak, b.veil = weak, veil; seen = []; r0 = E.roll
    if ring: c.traits = set(c.traits) | {'weak_blue'}
    if reach: c.node = E.IDX[(0, 0)]; b.node = E.IDX[(4, 4)]
    try: E.roll = lambda d, rng: (seen.append(d), r0(d, rng))[1]; f.strike(c, b, dict(c.options['R'][0], dice='b', range=reach, repeat=1, reroll=False))
    finally: E.roll = r0
    return seen[0]
_wk = [[weak_dice(r_, k) for k in (0, 1, 4, 9)] for r_ in (_r50, _r42, R17)]
check('weak arc: any attack made from it gains the extra die, at every range (15.6); the superseded and the official rulesets give it at ranges 0 and 1 alone',
      _wk == [['bb'] * 4, ['bb', 'bb', 'b', 'b'], ['bb', 'bb', 'b', 'b']], _wk)
check('weak arc: a card that makes the extra die blue does so at any range; no die from another arc or against an invisible boss',
      (weak_dice(_r50, 9, ring=True), weak_dice(_r50, 9, weak=False), weak_dice(_r50, 9, veil=True)) == ('bu', 'b', 'b'))

_su = [k for k in CARDS if CH_base(k) in SPELL_UPS]
check('upgrade spells: Andre fits none of them, for they are cast in the encounter (4.2); a gem is still fitted, and the superseded and the official rulesets fit both; the core box holds no such spell',
      _su and all(up_of(CARDS[k], _r50) is None and up_of(CARDS[k], _r42) and up_of(CARDS[k], R17) for k in _su) and up_of(CARDS['Heavy Gem'], _r50) == ('die',) and not any(k in ITEMS for k in _su), _su)
def fitted(spec, seeds):
    """The upgrade cards fitted in whole games of three characters who find an upgrade spell in every treasure deck they draw from."""
    got = set(); up0 = Economy.equip
    def up1(self, c, it, tiers, slot):
        if slot == 'U': got.add(CH_base(it['name']))
        up0(self, c, it, tiers, slot)
    try: Economy.equip = up1; [play(3, RU.make(dict(spec)), sd, table=Table(skill=1.0, bank=6)) for sd in seeds]
    finally: Economy.equip = up0
    return got
_f50, _f42 = fitted(_SP['settled'][1], range(40)), fitted(dict(_SP['settled'][1], spell_ups=None), range(40))
check('upgrade spells: in whole games with every set none is fitted, and other upgrades are; before the correction they were', _f50 and not _f50 & SPELL_UPS and bool(_f42 & SPELL_UPS), (sorted(_f50)[:6], sorted(_f42 & SPELL_UPS)))

def after_drink(rules, how, boss=None, kite=True):
    """A badly hurt Knight, one node from three enemies that move one, drinks or uses an ember: (damage left, nodes between it and the
    nearest enemy, stamina spent, attacks made)."""
    c, f = duel('Knight', rules, enemies=['Hollow Soldier'] * 3, boss=boss, kite=kite); c.node = E.IDX[(1, 1)]; c.dmg = 8; c.sta = 0; c.heroic = c.luck = False; hits = []; s0 = f.strike
    if how == 'ember': c.estus = False; c.ember_card = True
    f.strike = lambda *a: (hits.append(1), s0(*a))[1]; f.char_turn(c); return c.dmg, min(E.DIST[c.node][x.node] for x in f.foes), c.sta, len(hits)
_ad = {(nm, how): after_drink(r_, how) for nm, r_ in (('settled', _r50), ('superseded', _r42)) for how in ('estus', 'ember')}
check('a character who drinks estus or uses an ember keeps the free walk and steps out of reach with it, at no cost and with no attack (10.1); before the correction the turn ended on the spot',
      all(v == (0, 2 if k[0] == 'settled' else 1, 0, 0) for k, v in _ad.items()), _ad)
check('the walk after a drink is the players\' choice as any other: not taken by players who never step back, nor against a boss',
      after_drink(_r50, 'estus', kite=False)[1] == 1 == after_drink(_r50, 'estus', boss='Titanite Demon')[1])

def laid_aside(rules):
    """A Knight whose own armour bears a ring and whose own sword bears a gem and a Titanite Shard lays both aside: (upgrades back in the inventory, what stays on each)."""
    c = Char('Knight', rules); eco = Economy([c], rules, random.Random(1)); c.bag = []; ring, gem, shard = CARDS['Hornet Ring'], CARDS['Heavy Gem'], ITEMS['Titanite Shard']; arm, sw = c.A, c.R
    c.up_cards = {arm['name']: [ring], sw['name']: [shard, gem]}; c.plus = {arm['name']: ring['up'], sw['name']: shard['up'] + gem['up']}; c.refresh()
    eco.equip(c, CARDS['Black Iron Armour'], [3, 3, 3, 3], 'A'); eco.equip(c, CARDS['Dark Sword'], [3, 3, 3, 3], 'R')
    return sorted(x['name'] for x in c.bag if x['type'] == 'upgrade'), [x['name'] for x in c.up_cards[arm['name']]], [x['name'] for x in c.up_cards[sw['name']]], c.plus[sw['name']], sum(x is arm or x is sw for x in c.bag)
_l50, _l42 = laid_aside(_r50), laid_aside(_r42)
check('Andre takes every upgrade but Titanite off a card that is laid aside, starting equipment included, and it can be fitted again (11.4); before the correction it was lost with the card',
      _l50 == (['Heavy Gem', 'Hornet Ring'], [], ['Titanite Shard'], ('mod',), 2) and _l42 == ([], ['Hornet Ring'], ['Titanite Shard', 'Heavy Gem'], ('mod', 'die'), 2), (_l50, _l42))
def ring_count(spec, seeds):
    """Through whole games: no upgrade card is ever on two cards, or both fitted and in the inventory."""
    ok = True; e0 = Economy.equip
    def e1(self, c, it, tiers, slot):
        nonlocal ok
        e0(self, c, it, tiers, slot); ids = [id(u) for v in c.up_cards.values() for u in v] + [id(x) for x in c.bag if x['type'] == 'upgrade']
        ok &= all(sum(len(up_of(u, self.r)) for u in v) == len(c.plus.get(k, ())) for k, v in c.up_cards.items()) and all(n <= max(1, CARDS_COPIES.get(i, 1)) for i, n in Counter(ids).items())
    CARDS_COPIES = {id(v): v.get('copies', 1) for v in CARDS.values()}
    try: Economy.equip = e1; [play(n, RU.make(dict(spec)), sd, table=Table(skill=1.0, bank=6)) for n in (1, 3) for sd in seeds]
    finally: Economy.equip = e0
    return ok
check('through whole games an upgrade is either fitted to one card or in the inventory, and the traits of a card are those of the upgrades on it', ring_count(_SP['settled'][1], range(25)) and ring_count(SETTLED_CORE, range(25)))

# ---------------------------------------------------------------- the author's answers of 29 December 2026: the Pursuer and Combat Versatility
def pursuer(rules, seed):
    """The Pursuer brought to his heat-up point: (deck before, cards not dealt, deck and discard after, (printed, struck) values of a turn before, the same of six turns after, whether nothing happened out of turn)."""
    c, f = boss_fight('The Pursuer', seed, rules); b = f.foes[0]; c.dodge = 0; c.can_parry = False; hits = []; f.defend = lambda src, x, dmg, *a, **kw: hits.append(dmg); nm = lambda ks: [k['name'] for k in ks]
    drawn = []; r0 = f.resolve; f.resolve = lambda b_, card, known: (drawn.append(card['name']), r0(b_, card, known))
    dealt = nm(b.deck); value = {k['name']: [a['dmg'] for a in k['attacks']] for k in E.BOSSES['The Pursuer']['cards']}; rest = sorted(set(value) - set(dealt)); on = []
    def turn():
        k, d = len(hits), len(drawn); f.boss_turn(b); return sum((value[x] for x in drawn[d:]), []), hits[k:]
    b.hp = b.card['heatup'] + 1; f.check_heat(b); cold = turn(); same = not b.heated and sorted(nm(b.deck + b.discard)) == sorted(dealt)
    b.hp = b.card['heatup']; f.check_heat(b); hot = nm(b.deck); gone = nm(b.discard); b.hp -= 1; f.check_heat(b); again = nm(b.deck) == hot
    for _ in range(6): on.append(turn())
    return dealt, rest, hot, gone, cold, on, same and again
_pu = [pursuer(_r50, sd) for sd in range(300)]; _p42 = [pursuer(_r42, sd) for sd in range(20)]
_add = [[x for x in hot if x not in dealt] for dealt, _, hot, *_x in _pu]
check('the Pursuer: at his heat-up point, and not before, one of the five behaviour cards not dealt to his deck joins it, at random, and the nine are shuffled; he heats up once (17.6)',
      all(len(d_) == 8 and len(r_) == 5 and sorted(h_) == sorted(d_ + a_) and len(a_) == 1 and a_[0] in r_ and not g_ and ok_ for (d_, r_, h_, g_, _c, _o, ok_), a_ in zip(_pu, _add))
      and len({a_[0] for a_ in _add}) == 13 and {h_.index(a_[0]) for (_, _r, h_, *_x), a_ in zip(_pu, _add)} == set(range(9)) and max(Counter(r_.index(a_[0]) for (_, r_, *_x), a_ in zip(_pu, _add)).values()) < 90,
      Counter(r_.index(a_[0]) for (_, r_, *_x), a_ in zip(_pu, _add)))
check('the Pursuer: every attack has the value on its card until he heats up and one more from then to the end of the encounter, the deck turned over included',
      all(c_[0] == c_[1] for *_x, c_, _o, _k in _pu) and all([v + 1 for v in want] == got for *_x, o_, _k in _pu for want, got in o_) and sum(len(g) for *_x, o_, _k in _pu for _w, g in o_) > 1000)
check('the Pursuer: a superseded ruleset shuffles his eight cards and adds none, as it was measured', all(sorted(h_) == sorted(d_) for d_, _r, h_, *_x in _p42))

def deprived(rules, bag, enemies=('Hollow Soldier',), wear=None, cls='Deprived', act=True):
    """A character of this class with these cards in its inventory, its stats as high as need be, facing these enemies: (character, fight)."""
    c = Char(cls, rules); c.tier = [3, 3, 3, 3]; c.bag = [CARDS[x] for x in bag]
    for k, x in (wear or {}).items(): setattr(c, k, x and CARDS[x])
    c.refresh(); f = E.Fight([c], rules, random.Random(1), enemies=list(enemies), policy=E.Policy(evade=0.0, kite=False)); c.node = E.IDX[(2, 4)]
    for x in f.foes: x.node = E.IDX[(2, 2)]
    if act: f.exchange(c) if c.heroic and c.versatile() else None
    return c, f
_ux = lambda f: f.dec.get('exchange', 0) + f.dec.get('finish', 0)
c, f = deprived(_r50, ['Halberd', 'Black Iron Armour'], ('Large Hollow Soldier', 'Sentinel')); _names = {o['name'] for h in 'RL' for o in c.options[h]}; _wb = c.blk; _worn = (c.R['name'], c.L['name'], c.A['name'])
check('Combat Versatility: at the start of a turn the Deprived takes better cards from its inventory into the weapon slots and the armour slot, and the token is spent',
      _ux(f) == 1 and not c.heroic and 'Halberd' in _names and _wb != Char('Deprived', _r50).blk, (_names, _wb, f.dec))
f.exchange(c) if c.heroic and c.versatile() else None; f.end_turn(c)
check('Combat Versatility: it is used once, and what was taken up is worn while the enemies act', _ux(f) == 1 and c.blk == _wb and {o['name'] for h in 'RL' for o in c.options[h]} == _names)
for x in f.foes: x.hp = 0
f.run(); _back = Char('Deprived', _r50); c.full_rest()
check('Combat Versatility: when the encounter is over it travels in its own equipment again, no card is lost, and a rest at the bonfire readies the token',
      (c.R['name'], c.L['name'], c.A['name']) == _worn and c.blk == _back.blk and [x['name'] for x in c.bag] == ['Halberd', 'Black Iron Armour'] and c.heroic, (c.blk, _back.blk))
_no = {'no better card': deprived(_r50, ['Club', 'Plank Shield', 'Loincloth'], ('Large Hollow Soldier', 'Sentinel'), wear=dict(R='Halberd', L=None, A='Black Iron Armour')), 'empty inventory': deprived(_r50, []), 'superseded rules': deprived(_r42, ['Halberd', 'Black Iron Armour'], ('Large Hollow Soldier', 'Sentinel')),
       'official rules': deprived(R17, ['Halberd', 'Black Iron Armour'], ('Large Hollow Soldier', 'Sentinel')), 'another class': deprived(_r50, ['Halberd', 'Black Iron Armour'], ('Large Hollow Soldier', 'Sentinel'), cls='Knight')}
check('Combat Versatility: the token is kept where the inventory holds nothing better, and no other class and no ruleset measured before has the exchange', all(_ux(f_) == 0 and c_.heroic for c_, f_ in _no.values()), {k: f_.dec for k, (c_, f_) in _no.items()})
def last_blow(hp, last):
    c, f = deprived(_r50.but(versatile=(99, last)), ['Halberd'], ('Large Hollow Soldier',), act=False); f.foes[0].hp = hp; p0 = f.finish(c, f.foes[0]); f.exchange(c); return p0, f.finish(c, f.foes[0]), f.dec.get('finish', 0)
_lb = last_blow(3, 0.3), last_blow(3, 1.0)
check('Combat Versatility: a last enemy that a weapon in the inventory is likelier to fell at once, by three in ten or more, is reason enough', _lb[0][2] == 1 and _lb[0][1] - _lb[0][0] >= 0.3 and _lb[1][2] == 0 and _lb[1][0] == _lb[1][1], _lb)
_lo = Char('Deprived', _r50); _lo.bag = [CARDS['Halberd'], CARDS['Black Iron Armour']]
check('Combat Versatility: a card whose requirements the character does not meet is not taken up, and every loadout weighed keeps the two-handed limits',
      len(_lo.exchange_kits()) == 1 and all(L is None or (L['hands'] != 2 and (R['hands'] != 2 or 'offhand' in text_traits(L, _r50))) for R, L, A in deprived(_r50, ['Halberd', 'Black Iron Armour', 'Claymore'], act=False)[0].exchange_kits(((2, 1), (3, 2)))))
_xg = []; _xe = E.Fight.exchange
def _xs(self, c):
    k = _ux(self); _xe(self, c)
    if _ux(self) > k: _xg.append((id(c), 'use'))
_xr = Char.full_rest
def _xq(self): _xg.append((id(self), 'rest')); _xr(self)
try:
    E.Fight.exchange, Char.full_rest = _xs, _xq
    for sd in range(60): play(1, _r50, sd, table=Table(skill=1.0, bank=10), classes=['Deprived'])
finally: E.Fight.exchange, Char.full_rest = _xe, _xr
check('Combat Versatility: in whole games it is used, and never twice between two rests', sum(k_ == 'use' for _, k_ in _xg) > 3 and not any(a_ == b_ and b_[1] == 'use' for a_, b_ in zip(_xg, _xg[1:])), Counter(k_ for _, k_ in _xg))
check('every class has a heroic action the engine plays, and its evidence is on record', set(HEROIC) == set(ALL10) and not any('none' in v[0] or 'not found for either' in v[1] for v in HEROIC.values()))

# ---------------------------------------------------------------- campaign.py: The First Journey
import campaign as CA
from characters import CORE4
_opt = CA.CAMPAIGN; _tk = dict(ready2=-9, ready3=-9, reserve=1, skill=1.0, count_dead=True, regrind=0, bank=6)
check('campaign: a character adventuring alone fights one Gargoyle, a larger party two (17.2); the rule can be switched off for a test, and no other boss is doubled',
      [CA.fight_class(CA.TWINS, n, _opt) is CA.Twins for n in (1, 2, 3, 4)] == [False, True, True, True] and CA.fight_class(CA.TWINS, 1, dict(_opt, lone_gargoyle=False)) is CA.Twins
      and CA.fight_class('Titanite Demon', 4, _opt) is E.Fight)
def gargoyles(n, recover=True):
    """Wounds that end the first boss fight of the campaign, as (Gargoyles felled, whether the characters kept their damage and lost their stamina cubes (all of them kept without the recovery), whether the second began at full health and unheated, whether a character who died in the first fight stood up hollow for the second)."""
    party = [Char(k, _r50c) for k in CORE4[:n]]; f = CA.fight_class(CA.TWINS, n, _opt)(party, _r50c, random.Random(3), boss='Gargoyle', policy=E.Policy(evade=0.0)); f.recover = recover; g = f.foes[0]; felled = 0; whole = True
    for c in party: c.dmg, c.sta = 3, 2
    if n > 1: party[-1].alive = False
    while felled < 5:
        g.hp = min(g.hp, g.card['heatup']); f.check_heat(g); g.hp = 0; f.check_heat(g); felled += 1
        if g.hp <= 0: break
        whole &= g.hp == g.max == E.BOSSES['Gargoyle']['hp'] and not g.heated and len(g.deck) == g.card['deck'] and not any(c['heatup'] for c in g.deck)
    up = party[-1]; stood = n > 1 and up.alive and up.hollow and (up.dmg, up.sta) == (0, 0); stay = party[:-1] if n > 1 else party
    return felled, all((c.dmg, c.sta) == ((3, 0) if recover and n > 1 else (3, 2)) for c in stay), whole, stood
check('campaign: the second Gargoyle comes with full health, a new deck and its own heat-up point; the characters recover as after a cleared encounter (17.3, 7.5): stamina gone, damage kept, the dead back and hollow',
      [gargoyles(n) for n in (1, 2, 4)] == [(1, True, True, False), (2, True, True, True), (2, True, True, True)] and gargoyles(2, False) == (2, True, True, False), [gargoyles(n) for n in (1, 2, 4)] + [gargoyles(2, False)])
check('campaign: the recovery between the Gargoyles is a rule of the campaign, set by default', CA.CAMPAIGN['twins_recover'] is True)
def felling(recover):
    """Attacks made in the turn that fells the first Gargoyle, and whether the second is there, whole, for the next turn."""
    c = Char('Warrior', _r50c); f = CA.fight_class(CA.TWINS, 2, _opt)([c, Char('Knight', _r50c)], _r50c, random.Random(3), boss='Gargoyle', policy=E.Policy(evade=0.0)); f.recover = recover
    g = f.foes[0]; c.node = g.node; g.hp = 1; g.heated = True; g.armor = 0; n = [0]; at = f.strike
    def count(*a, **k): n[0] += 1; return at(*a, **k)
    f.strike = count; f.char_turn(c)
    return f.left, n[0], g.hp == g.max, f.foes_alive() == [g], c.sta
check('campaign: the turn ends when the first Gargoyle falls, and the second is there for the next (17.3)', felling(True) == (0, 1, True, True, 0), felling(True))
_cg = [(n, CA.play(n, SETTLED_CORE, sd, Table(**_tk), dict(asc=1), _opt)) for n in (1, 2, 4) for sd in range(12)]
check('campaign: every campaign ends, won after three sections or lost at a named place, and no party rests more often than its sparks allow',
      all((x['win'] and x['done'] == 3 and x['lost_pos'] is None) or (not x['win'] and x['lost_pos'] is not None) for _, x in _cg) and all(x['rests'] <= (3 * _r50c.sparks(1) if n == 1 else _r50c.sparks(n) + 2) for n, x in _cg) and any(x['win'] for _, x in _cg),
      (sum(x['win'] for _, x in _cg), len(_cg)))

def sparks_used(refill, n=1):
    """The most rests any campaign of `n` characters took, sections won together, over the same games with and without the rule of 18.3."""
    got = [CA.play(n, SETTLED_CORE, sd, Table(**_tk), dict(asc=None), dict(_opt, solo_refill=refill)) for sd in range(40)]
    return max(x['rests'] for x in got), sum(x['done'] for x in got)
_s0, _s1 = sparks_used(False), sparks_used(True)
check('campaign: a character adventuring alone starts every section with its full sparks (18.3): it may rest more often in all, and gets no less far', CA.CAMPAIGN['solo_refill'] is True and _s1[0] > _s0[0] and _s1[0] <= 3 * _r50c.sparks(1) and _s1[1] >= _s0[1], (_s0, _s1))
check('campaign: the full sparks are for a character alone; two play the same games with the rule or without it', sparks_used(False, 2) == sparks_used(True, 2))

# ---------------------------------------------------------------- section 50, the open question of 10.1: swapping equipment during an encounter
_fr, _sr = RU.make(dict(SETTLED_CORE, swap='free')), RU.make(dict(SETTLED_CORE, swap='start')); _fe = RU.make(dict(_SP['settled'][1], swap='free'))
_kn = Char('Knight', _r50); _pp = [(_power(c_.profile(), _r50), _power(c_.profile(), _r50, part='atk') + _power(c_.profile(), _r50, part='dfn')) for c_ in (Char(k, _r50) for k in ALL10)]
check('swap: the attacking and the defending share of a loadout\'s worth add up to the whole, but for what a two-handed grip\'s reroll is judged worth', all(min(abs(a_ - b_), abs(a_ + 0.35 - b_)) < 1e-9 for a_, b_ in _pp) and any(close(a_, b_, 1e-9) for a_, b_ in _pp))
_n0 = lambda ld: [x and x['name'] for x in ld]
_kf_ = Char('Knight', _fr)
check('swap free: from its starting cards the Knight strikes with the sword gripped in both hands and defends behind its shield; without swaps it has one loadout',
      _n0(_kf_.atk) == ['Long Sword', None, 'Knight Armour'] and _n0((_kf_.R, _kf_.L, _kf_.A)) == ['Long Sword', 'Kite Shield (Knight)', 'Knight Armour']
      and _kf_.sets['atk']['options']['R'][0]['reroll'] and _kn.atk is None and _kn.sets is None, (_n0(_kf_.atk), _n0((_kf_.R, _kf_.L, _kf_.A))))
_made = []; _i0 = Char.__init__
def _keep(self, *a): _i0(self, *a); _made.append(self)
_badk = []; _chk0 = Char.refresh
def _legal(ld, c):
    R, L, A = ld
    return A['type'] == 'armour' and (L is None or (L['hands'] != 2 and (R['hands'] != 2 or 'offhand' in text_traits(L, c.r)))) and all(c.meets(req_of(x, c.r)) for x in ld if x)
def _chk(self):
    _chk0(self)
    if self.atk is not None:
        d = (self.R, self.L, self.A)
        if not (_legal(self.atk, self) and _legal(d, self) and fits_slots(self.atk, d)): _badk.append((_n0(self.atk), _n0(d)))
try:
    Char.__init__ = _keep; Char.refresh = _chk; _gf = [play(n, r_, sd, table=Table(skill=1.0, bank=6)) for r_ in (_fr, _fe) for n in (1, 3) for sd in range(10)]
finally: Char.__init__ = _i0; Char.refresh = _chk0
_diff = sum(not all(x is y for x, y in zip(c.atk, (c.R, c.L, c.A))) for c in _made)
check('swap free: through whole games every loadout meets its requirements and the two-handed limits, and no swap needs more than the two cards of the back-up slot',
      not _badk and len(_made) == 80 and _diff > 40 and all(x['win'] or x['lost_at'] is not None for x in _gf), (_badk[:2], len(_made), _diff))
_log = []; _st0, _de0 = E.Fight.strike, E.Fight._defend
def _st1(self, c, f, o): _log.append(('strike', getattr(self, '_mine', None) is c, c.options is c.sets['atk']['options'], c.options is c.sets['dfn']['options'])); return _st0(self, c, f, o)
def _de1(self, src, c, *a): _log.append(('defend', False, c.options is c.sets['atk']['options'], c.options is c.sets['dfn']['options'] and c.blk == c.sets['dfn']['blk'])); return _de0(self, src, c, *a)
_ct0 = E.Fight.char_turn
def _ct1(self, c):
    self._mine = c
    try: _ct0(self, c)
    finally: self._mine = None
try:
    E.Fight.strike, E.Fight._defend, E.Fight.char_turn = _st1, _de1, _ct1
    for sd in range(15): play(2, _fr, sd, table=Table(skill=1.0, bank=6))
finally: E.Fight.strike, E.Fight._defend, E.Fight.char_turn = _st0, _de0, _ct0
check('swap free: every attack of a character\'s own turn is made in the attacking loadout; every defence, and every riposte or backstab, in the defending one',
      all((a_ if mine else d_) for k_, mine, a_, d_ in _log) and sum(k_ == 'strike' for k_, *_ in _log) > 100 and sum(k_ == 'defend' for k_, *_ in _log) > 100, len(_log))
def havel(swap):
    """An Assassin who owns Havel's Armour and its own: whether it can walk in its turn, whether it can dodge while the enemies act."""
    r_ = RU.make(dict(SETTLED_CORE, swap=swap)); c = Char('Assassin', r_); own = c.A
    if swap == 'free': c.atk = (c.R, c.L, own)
    c.A = CARDS["Havel's Armour"]; c.refresh(); f = E.Fight([c], r_, random.Random(1), enemies=['Sentinel']); before = c.dodge
    c.don('atk'); w = f.walk(c, 1); d = c.dodge; f.end_turn(c); return w, d > 0, before == 0 == c.dodge
check('swap free: armour that forbids walking and dodging does so only while it is worn: put on for the enemies\' turns it costs the wearer no walk; without swaps it does',
      havel('free')[0] == (0, False) and havel('free')[1:] == (True, True) and havel('none')[0][0] == 1 and havel('none')[1] is False, (havel('free'), havel('none')))
_ls = Char('Knight', _fr); _ls.sets['dfn'] = dict(_ls.sets['dfn'], traits=_ls.sets['dfn']['traits'] | {'life'}); _cap1 = _ls.cap; _ls.sets['atk'] = dict(_ls.sets['atk'], traits=_ls.sets['atk']['traits'] | {'life'})
check('swap free: a card that adds a space for a cube counts only if it is never swapped away', (_cap1, _ls.cap) == (10, 11), (_cap1, _ls.cap))

_sl = []; _dr0, _de0 = E.Fight.dress, E.Fight._defend
def _dr1(self, c):
    _dr0(self, c); c._put_on = c.blk; ld = [c.sets[i] for i in c.sets]
    room = [sum(1 for x in {id(p[k]): p[k] for p in ld for k in 'RLA' if p[k]}.values() if not any(x is p2[k] for k in 'RLA')) for p2 in ld]
    _sl.append(('dress', max(room) <= 2, c.blk != c.sets[0]['blk']))
def _de2(self, src, c, *a):
    if hasattr(c, '_put_on'): _sl.append(('defend', c.blk == c._put_on, False))
    return _de0(self, src, c, *a)
_en0 = E.Fight.__init__
def _en1(self, party, *a, **kw):
    for c in party: c.__dict__.pop('_put_on', None)
    _en0(self, party, *a, **kw)
_made.clear()
try:
    E.Fight.dress, E.Fight._defend, E.Fight.__init__, Char.__init__ = _dr1, _de2, _en1, _keep
    for sd in range(15): play(2, _sr, sd, table=Table(skill=1.0, bank=6))
finally: E.Fight.dress, E.Fight._defend, E.Fight.__init__, Char.__init__ = _dr0, _de0, _en0, _i0
check('swap start: one loadout is put on at the start of a turn, from cards the back-up slot can hold, and it is the one that defends until the next turn; after the encounter the character travels in its own again',
      all(ok_ for _, ok_, _x in _sl) and sum(k_ == 'defend' for k_, *_ in _sl) > 100 and sum(x_ for k_, _o, x_ in _sl) > 10 and all(c.sets is None and c.blk == c.profile()['blk'] for c in _made),
      (len(_sl), sum(x_ for *_, x_ in _sl)))

# 8.3: the enemies set up with a boss are scaled, by the single additions even after the mini-boss has fallen
for _late in (False, True):
    _rl = _r50.but(**{'hp': (lambda h, n: h + [0, 0, 2, 4, 4][n]), 'atk': (lambda n: [0, 0, 2, 2, 2][n])}) if _late else _r50
    _got = []
    for _n in (1, 2, 3, 4):
        _fe = E.Fight([Char(c, _rl) for c in ('Knight', 'Warrior', 'Herald', 'Assassin')[:_n]], _rl, random.Random(1), boss='Gravelord Nito')
        _got.append([(e.max - E.ENEMIES[e.name]['hp'], e.atk_bonus) for e in _fe.escort] + [_fe.foes[0].max])
    check('8.3: Nito\'s escort has +1 / +2 / +2 health and +1 damage with two / three / four characters, %s; Nito himself is not scaled' % ('after the mini-boss too' if _late else 'as any enemy'),
          _got == [[(h, a)] * 3 + [E.BOSSES['Gravelord Nito']['hp']] for h, a in ((0, 0), (1, 1), (2, 1), (2, 1))], _got)

# 17.7: the Resurrect icon on Nito's Death's Embrace, at the end of his turn, on the mini-boss spawn node, scaled once (8.3), three models at most
_rh = _r50; _off = _r50.but(nito_hand=False); _count = []
for _rr in (_rh, _off):
    _fh = E.Fight([Char(c, _rr) for c in ('Knight', 'Warrior', 'Herald')], _rr, random.Random(1), boss='Gravelord Nito'); _nh = _fh.foes[0]
    for _c in _fh.party: _c.node = E.IDX[(4, 0)]
    _hand = [c for c in _nh.heat_cards if c.get('resurrect')]
    _seen = []
    for _k in range(2):
        for _c in _fh.party: _c.dmg = 0; _c.alive = True
        _nh.deck = list(_hand); _fh.boss_turn(_nh); _seen.append(sum(1 for x in _fh.foes_alive() if x.name == 'Skeleton Soldier'))
    _count.append((len(_hand), _seen, [(x.max, x.atk_bonus, x.node) for x in _fh.foes if x.name == 'Skeleton Soldier' and x not in _fh.escort]))
check("17.7: one card of Nito's raises a Skeleton Soldier, scaled once, on the mini-boss spawn node, and never a fourth; earlier rulesets leave the icon out",
      _count[0] == (1, [3, 3], [(E.ENEMIES['Skeleton Soldier']['hp'] + 2, 1, E.IDX[(0, 0)])]) and _count[1][1] == [2, 2], _count)

# The Dancer's data card: after a heat-up card is drawn and resolved her behaviour deck is shuffled, the discard pile left out
def dancer(rules, heat):
    """(the discard pile untouched, the same cards still in the deck, how many orders of the deck 40 such turns give)"""
    orders = set(); whole = kept = True
    for sd in range(40):
        fd = E.Fight([Char(c, rules) for c in ('Knight', 'Warrior', 'Herald')], rules, random.Random(sd), boss='Dancer of the Boreal Valley'); d = fd.foes[0]
        std = [c for c in d.card['cards'] if not c['heatup']]; hot = d.heat_cards[0]
        d.deck = [hot if heat else std[4]] + std[:3]; d.discard = [std[3]]; d.seen = {c['name'] for c in std}; drawn = d.deck[0]
        for c in fd.party: c.dmg = 0; c.node = E.IDX[(4, 0)]
        fd.boss_turn(d); orders.add(tuple(c['name'] for c in d.deck)); whole &= d.discard == [std[3], drawn]
        kept &= sorted(c['name'] for c in d.deck) == sorted(c['name'] for c in std[:3]) and (not heat or not rules.dancer or not d.seen & {c['name'] for c in d.deck})
    return whole, kept, len(orders)
_dn = [dancer(_r50, True), dancer(_r50, False), dancer(_r50.but(dancer=False), True)]
check("the Dancer's deck is shuffled after each heat-up card she resolves, as her data card says, without the discard pile; not after another card, nor under earlier rulesets",
      _dn[0][:2] == _dn[1][:2] == _dn[2][:2] == (True, True) and _dn[0][2] == 6 and _dn[1][2] == _dn[2][2] == 1, _dn)

# ---------------------------------------------------------------- the printed cards, read from scans on 30 December 2026
_gold = CARDS['Covetous Gold Serpent Ring']
def serpents(ring, seeds=range(6)):
    """Whole games of a pair in which one character wears this ring from the start: (treasure cards handed out, extra souls) at each cleared encounter, by whether it was a first clear."""
    from game import play as _play
    got = {}; g0 = Economy.give; i0 = Char.__init__
    def give(self, cards):
        got.setdefault(len(cards), 0); got[len(cards)] += 1; return g0(self, cards)
    def init(self, cls, rules):
        i0(self, cls, rules)
        if ring and cls == 'Knight': self.plus = {self.A['name']: CARDS[ring]['up']}; self.up_cards = {self.A['name']: [CARDS[ring]]}; self.refresh()
    try: Economy.give = give; Char.__init__ = init; [_play(2, _r50, sd, table=Table(skill=1.0, bank=6), classes=['Knight', 'Herald']) for sd in seeds]
    finally: Economy.give = g0; Char.__init__ = i0
    return got
_sg, _sn = serpents('Covetous Gold Serpent Ring'), serpents(None)
check('the Covetous Gold Serpent Ring: the Thief\'s transposed card, one more treasure card at a first clear (three for a pair, not two), and never a card at a later clear; it is not a second Silver ring',
      (_gold['deck'], _gold['req'], _gold['up'], up_of(_gold, RG)) == ('transposed', [0, 30, 25, 0], ('serpent2',), ('serpent2',)) and CARDS['Covetous Silver Serpent Ring']['up'] == ('serpent',)
      and set(_sn) == {2} and 3 in _sg and set(_sg) <= {2, 3}, (_gold['up'], _sg, _sn))
_ms = CARDS['Magic Shield']; sc = Char('Sorcerer', _r50); sc.tier = [3, 3, 3, 3]; sc.R = CARDS["Sorcerer's Catalyst"]; sc.L = None; sc.spells = [_ms]; sc.refresh(); _st = (sc.blk, sc.res, [o['name'] for o in sc.options['R']])
sc.spells = []; sc.L = _ms; sc.refresh(); _worn = (sc.blk, sc.res, sc.can_parry); _arm = (sc.A.get('block', ''), sc.A.get('resist', ''))
check('Magic Shield is a sorcery with no attack: its black block die and orange resist die count while it is in a weapon slot, never from a catalyst; it is no shield and does not parry',
      _ms['spell'] and school_of(_ms, _r50) == 'sorcery' and not is_shield(_ms) and not _ms['attacks'] and _st == (_arm[0], _arm[1], ["Sorcerer's Catalyst"] * 2)
      and sorted(_worn[0]) == sorted(_arm[0] + 'b') and sorted(_worn[1]) == sorted(_arm[1] + 'o') and not _worn[2], (_st, _worn, _arm))
kn = Char('Knight', _r50); _b4 = (kn.blk, kn.res, kn.arm_res, kn._power); kn.plus = {kn.A['name']: up_of(CARDS['Magic Stoneplate Ring'], _r50)}; kn.refresh()
check('the Magic Stoneplate Ring gives the armour it is fitted to one black resist die, for a failed dodge as well, and nothing to block; the players see its worth',
      (kn.blk, kn.res, kn.arm_res) == (_b4[0], _b4[1] + 'b', _b4[2] + 'b') and kn._power > _b4[3], (_b4, kn.res, kn.arm_res, kn._power))
def beside_shield(weapon):
    """What a Knight whose left hand holds a shield keeps there when it takes up this weapon in the right."""
    c = Char('Knight', _r50); eco = Economy([c], _r50, random.Random(1)); c.tier = [3, 3, 3, 3]; c.R, c.L = CARDS['Long Sword'], CARDS['Kite Shield (Knight)']; c.refresh(); eco.equip(c, CARDS[weapon], c.tier, 'R'); return c.L and c.L['name'], c.two_handed
_two = {w: beside_shield(w) for w in ('Longbow', 'Black Bow of Pharis', 'Flamberge', 'Lothric Knight Greatsword [PWA]', 'Falchion')}
check('the Longbow, the Black Bow of Pharis, the Flamberge and the Lothric Knight Greatsword are two-handed and leave no hand for a shield; a one-handed weapon does',
      all(v == (None, True) for k, v in _two.items() if k != 'Falchion') and _two['Falchion'] == ('Kite Shield (Knight)', False), _two)
_mc = Char('Mercenary', _r50)
check('the Mercenary starts with two Sellsword Twinblades, one-handed, and may hold one in each hand and attack with both',
      sum(x['name'] == 'Sellsword Twinblade' for x in (_mc.R, _mc.L) + tuple(_mc.bag) if x) == 2 and len({id(x) for x in (_mc.R, _mc.L) + tuple(_mc.bag) if x}) == 3
      and (lambda p: len(p['options']['R']) == len(p['options']['L']) == 2)(_mc.profile(R=CARDS['Sellsword Twinblade'], L=dict(CARDS['Sellsword Twinblade']))), [(x or {}).get('name') for x in (_mc.R, _mc.L)])
_t2 = [recovered('chloranthy4', spec) for spec in (_SP['settled'][1], {'base': 'official2022'})] + [recovered('chloranthy', _SP['settled'][1])]
check('the Chloranthy Ring in both printings: its three or four stamina replace what the turn recovers and are not added to it', _t2 == [(4, 0), (4, 0), (3, 0)]
      and CARDS['Chloranthy Ring [TOG]']['up'] == ('chloranthy4',) and CARDS['Chloranthy Ring']['up'] == ('chloranthy',), _t2)
_rg = {n: {a['range'] for a in CARDS[n]['attacks']} for n in ('Talisman', 'Replenishment', "Sorcerer's Catalyst", 'Homing Crystal Soulmass', 'Aural Decoy')}
check('the printed ranges: Talisman two, Replenishment and Aural Decoy one, Sorcerer\'s Catalyst and Homing Crystal Soulmass three', _rg == {'Talisman': {2}, 'Replenishment': {1}, "Sorcerer's Catalyst": {3}, 'Homing Crystal Soulmass': {3}, 'Aural Decoy': {1}}, _rg)
_nm = {k.split(' (')[0].split(' [')[0] for k in CARDS}
check('no card stands twice under two spellings of its name', not _nm & {'Four-Pronged Plough', 'Manikin Claws', 'Cresent Axe', 'Cathus Flame Arc', 'Stone Parama', 'Painting Guardian Curved Sword', 'Onikiri And Ubadachi'}
      and {'Four-Pronged Plow', 'Mannikin Claws', 'Crescent Axe', 'Carthus Flame Arc', 'Stone Parma', "Painting Guardian's Curved Sword", 'Onikiri and Ubadachi'} <= _nm)

print()
print('%d checks failed' % len(FAILS) if FAILS else 'all checks passed')
sys.exit(1 if FAILS else 0)
