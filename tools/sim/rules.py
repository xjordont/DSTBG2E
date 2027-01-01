#!/usr/bin/env python3
"""Rulesets for the simulator. Each field names the rule it stands for; the sources are quoted in
41_rules_workshop.md, section 12.

  OFFICIAL_2017   the 2017 core rulebook (standard game)
  OFFICIAL_2022   the 2022 core rulebook (Tomb of Giants / Painted World), played on the same enemy cards
  MANUSCRIPT      the author's original manuscript, as written
  variants        built with Rules(base, **changes)
"""


class Rules:
    def __init__(self, base=None, **kw):
        if base is not None: self.__dict__.update(base.__dict__)
        self.__dict__.update(kw)

    def but(self, **kw): return Rules(self, **kw)


def plus(k): return lambda h, n: h + k * (n - 1)


_COMMON = dict(
    bar=10,
    sparks=lambda n: 6 - n,                 # five, four, three, two: the same in every ruleset
    tier_cost=(2, 4, 8),                    # souls to raise one stat to tiers one, two, three
    boss_reshuffle=False,                   # a spent behaviour deck is turned over, not shuffled
)

OFFICIAL_2017 = Rules(
    name='Official 2017', **_COMMON,
    # the round: all enemies activate, then one character; and again for the next character
    round='alternate', order='seat', aggro='active', regen=2, turn='official',
    # defence: every block die counts; a failed dodge takes the full damage; no parry
    block='sum', dodge_fail='full', dodge_extra=False, dodge_move='before', parry=False,     # a dodge can move one node before the roll
    # death: any death defeats the party; a full bar kills; a win clears the whole bar
    death='party', lethal='full', recover='all', hollow_bar=10,
    # no enemy scaling
    hp=lambda h, n: h, atk=lambda n: 0, move2=lambda n: False, reps=lambda n: 1, push_once=False,
    stagger='official', frost='official', poison='single', bleed='official', ember=False, estus='full',
    luck='one',                             # the luck token re-rolls one die of a roll
    scaling=False,                          # no bonus for a stat far above a weapon's requirement
    # economy: one shared soul cache; two souls a character for an encounter; a boss pays a soul a character for
    # each spark left; a treasure card costs one soul, drawn blind; a lone character starts with sixteen souls
    pool=True, souls=lambda level, n, first: 2 * n, boss_souls=lambda n, sparks: n * sparks, solo_souls=16,
    treasure='draw', draw_cost=1, shop_limit=None, free_treasure=lambda level, n: 0.0, tier4=None,
    # the bonfire: a rest costs a spark and resets every encounter; no skipping; the sparks are reset after the mini-boss
    skip_cost=None, fog_gate=False, boss_spark='reset', luck_cost=1, free_visit=True,
)

# 2022: the same combat rules. What changes is the economy and the track (pages 16 to 19 and 26 to 27):
#   rewards are printed on each encounter card (souls, treasure draws); averaged here over the Tomb of Giants deck;
#   Andre shows four cards a visit, one soul each; the spark dial rises by one after the mini-boss.
_R22 = {1: (1.3, 0.3), 2: (3.0, 0.6), 3: (5.0, 1.0)}        # level: (souls beyond one per player, treasure cards)
OFFICIAL_2022 = OFFICIAL_2017.but(
    name='Official 2022',
    souls=lambda level, n, first: n + _R22[level][0], free_treasure=lambda level, n: _R22[level][1],
    boss_souls=lambda n, sparks: 0, treasure='shop4', shop_limit=4, boss_spark='plus1', solo_souls=0, choose_of_two=True,
    regen=3, defence='combined', lethal='overflow',      # 2022: three stamina a turn; one combined dodge-and-block roll
    free_visit=False,
    dodge_move='paid',                                   # 2022: after a successful dodge, 1 stamina buys a move of one node
    frost='2022',                                        # 2022: a frostbitten character recovers one less stamina; no surcharge on moves
)

MANUSCRIPT = Rules(
    name="Author's manuscript", **{**_COMMON, 'tier_cost': (2, 4, 8, 8)},
    # the round: every enemy in descending threat, then every character in descending threat
    round='all', order='threat', aggro='most', regen=1, turn='major',
    # defence: the two highest block dice; a failed dodge still rolls the armour; extra dodge dice for stamina;
    # parry with a shield in the left slot
    block='best2', dodge_fail='armour', dodge_extra=True, dodge_move=True, parry='shield',
    # death: the dead are revived hollow if the encounter is cleared; lost if all die or a hollow character dies
    death='hollow', lethal='overflow', recover='sta+1', hollow_bar=8,
    # enemy scaling, as the manuscript's table
    hp=plus(1), atk=lambda n: 1 if n >= 3 else 0, move2=lambda n: n >= 2, reps=lambda n: 2 if n >= 4 else 1, push_once=True,
    stagger='author', frost='author', poison='stack', bleed='author', ember=True, estus='health',
    luck='any',                             # the luck token re-rolls any or all dice of a roll, chosen at once
    one_spell=True,                         # at most one spell attack option in a turn
    heroic_die='add',                       # the Knight's heroic die is added to the two highest block dice (the author's ruling)
    catalyst=True,                          # spells are stored in a catalyst of their school and cast from it (4.3)
    revised=True,                           # the manuscript's card amendments are played (its appendices A and B)
    free_equip=True,                        # outside an encounter cards move freely between the inventory and the slots (3.2)
    # economy: souls are personal; three, four, five for Levels 1, 2, 3 and six for a boss; a treasure card each on a
    # first clear; Andre's shop at two souls (tier one) and four (tier two); a lone character starts with six souls
    pool=False, souls=lambda level, n, first: {1: 3, 2: 4, 3: 5}[level] // (1 if first else 2), boss_souls=lambda n, sparks: 6,
    solo_souls=6, treasure='author', draw_cost=None, shop_limit=None, free_treasure='each', tier4=5,
    # the bonfire: a rest costs a spark; cleared encounters may be skipped for two stamina each; the fog gate is a
    # shortcut once a boss has been reached; one spark is added for each boss
    skip_cost=2, fog_gate=True, boss_spark='plus1', luck_cost=None, free_visit=False,
    grip_reroll=True, scaling=True,
)

# The ruleset settled in the workshop (section 9.6): the manuscript with the party choosing its turn order, aggro to
# the last character to deal damage, parry with anything in the left slot, and the scaling under test.
SETTLED = MANUSCRIPT.but(name='Settled (section 9.6)', order='free', aggro='last', parry='any', stagger_hold=True,
                         hp=lambda h, n: h + 2 * max(0, n - 2), atk=lambda n: n - 1, move2=lambda n: False,
                         reps=lambda n: 1)


# ---------------------------------------------------------------- building variants by name (picklable specs)
BASES = {'official2017': OFFICIAL_2017, 'official2022': OFFICIAL_2022, 'manuscript': MANUSCRIPT, 'settled': SETTLED}


def make(spec):
    """spec: {'base': name, plus any Rules field; scaling may be given as per-party-size lists:
    hp_add=[_, n1, n2, n3, n4] (added health), hp_mul=[...] (health multiplier), atk=[...], reps=[...], move2=[...]}."""
    spec = dict(spec); r = BASES[spec.pop('base')]; kw = {}
    merged = {}
    for name in spec.pop('mods', []): merged.update(globals()[name])        # named rule modules, applied in order
    merged.update(spec); spec = merged
    add = spec.pop('hp_add', None); mul = spec.pop('hp_mul', None)
    if add or mul:
        kw['hp'] = lambda h, n, add=add, mul=mul: int(round(h * (mul[n] if mul else 1))) + (add[n] if add else 0)
    for k in ('atk', 'reps', 'move2', 'sparks', 'boss_mul', 'boss_mul_main', 'boss_add', 'boss_atk'):
        if k in spec:
            v = spec.pop(k); kw[k] = lambda n, v=v: v[n]
    if 'soul_mul' in spec:
        m = spec.pop('soul_mul'); base_souls = r.souls; base_boss = r.boss_souls
        kw['souls'] = lambda level, n, first: int(round(base_souls(level, n, first) * m))
        kw['boss_souls'] = lambda n, sparks: int(round(base_boss(n, sparks) * m))
    if 'soul_lv' in spec:                                # souls a character for a first clear of Levels 1, 2, 3 and for a boss
        t = spec.pop('soul_lv'); pooled = spec.get('pool', r.pool)
        rep = spec.pop('soul_rep', None)                  # souls a character for fighting a cleared encounter again
        kw['souls'] = lambda level, n, first, t=t, pooled=pooled, rep=rep: (
            t[level - 1] if first else (rep[level - 1] if rep is not None else t[level - 1] // 2)) * (n if pooled else 1)
        kw['boss_souls'] = lambda n, sparks, t=t, pooled=pooled: t[3] * (n if pooled else 1)
    if 'tier4' in spec and spec['tier4']: kw['tier_cost'] = (2, 4, 8, 8)
    # a test lever (section 42): scaling that depends on where the encounter lies. scale_at maps 'S' (half of the game,
    # 0 or 1), 'L<level>' or 'S,L<level>' to dict(hp_add=[...], atk=[...]); the most specific key wins
    at = spec.pop('scale_at', None)
    kw.update(spec)
    out = r.but(**kw)
    if at:
        out.scale_at = {}
        for key, v in at.items():
            ch = {}
            if 'hp_add' in v: ch['hp'] = lambda h, n, add=v['hp_add']: h + add[n]
            if 'atk' in v: ch['atk'] = lambda n, a=v['atk']: a[n]
            out.scale_at[key] = out.but(**ch)
    return out


def at_place(r, stage, lv):
    """The rules an ordinary encounter of this level is fought under in this half of the game."""
    tab = getattr(r, 'scale_at', None)
    if not tab: return r
    for key in ('%d,L%s' % (stage, lv), 'L%s' % lv, '%d' % stage):
        if key in tab: return tab[key]
    return r


# ---------------------------------------------------------------- rule modules, for building hybrids step by step
NO_GRIND = dict(skip_cost=0, fog_gate=True, soul_lv=[3, 4, 5, 6])          # cleared encounters stay cleared; bigger rewards
HOLLOW = dict(death='hollow', hollow_bar=8)                                # the dead return hollow if the encounter is won
ROUND_ALL = dict(round='all', order='free', aggro='last')                  # all enemies, then all characters in any order
TURN_MS = dict(regen=1, turn='major', estus='health', block='best2', dodge_fail='armour', dodge_extra=True, dodge_move=True,
               parry='any', lethal='overflow', stagger='author', frost='author', poison='stack', bleed='author',
               grip_reroll=True, scaling=True, tier4=5, luck='any', stagger_hold=True, one_spell=True, heroic_die='add', catalyst=True, revised=True, free_equip=True)                    # the manuscript's turn and defence rules
# Dropped souls without re-fighting: a character who dies keeps its souls if the encounter is cleared; if the encounter
# is failed, everyone's souls stay on the tile until it is cleared, and a second failure before then loses them.
NO_REFIGHT = dict(skip_cost=0, drop='simple')
DEFENCE_22 = dict(defence='combined')                                      # the 2022 combined dodge-and-block roll
ECON_CACHE = dict(pool=True, treasure='row', shop_limit=4, soul_lv=[3, 4, 5, 6], free_treasure='each', skip_cost=0,
                  fog_gate=True, boss_spark='plus1', free_visit=True, ember=False)   # shared cache; a card each on a first
                                                                           # clear; four cards face up at Andre's, one soul each
ATTRITION = dict(recover='sta+1')                                          # one damage healed after a clear, not all
# Section 50: where the simulator had strayed from the book. The settled rules alone carry these; the calibrated official
# rulesets and every superseded ruleset keep the reading they were measured with.
SECTION_50 = dict(
    decks='book',           # 6.2, 6.3, 6.6: no 2022 reprints, invader treasure or Titanite Scales in the decks; both bosses' treasure
                            # joins tier two on the core box too; the shop holds three weapons and two spells, and is topped up after a boss
    parry_as='dodge',       # 9.6: a parry is paid for and rolled as a dodge, needs a result of at least one, and is not made with a spell
    push_once=True,         # 9.2: a push-move attacks each character once
    push_own=True,          # 9.2: and it attacks those it pushes off the enemy's own node too
    boss_rest='first',      # 16.5, 6.6: the free rest after a boss comes before the shops are restocked
    spell_kind='list',      # 4.3: the book's own list says whether a spell is a pyromancy, a sorcery or a miracle
    weak_die='any',         # 15.6: any attack from a weak arc gains the extra die, whatever its range
    spell_ups='cast',       # 4.2: an upgrade that is a spell is cast during an encounter, never fitted by Andre; the players do not cast it
    major_walk=True,        # 10.1: a character who drinks estus or uses an ember still has the free walk
    andre_off=True,         # 11.4: Andre takes any upgrade but Titanite off a card that is laid aside
    undealt=True,           # 17.6: when the Pursuer heats up, one of the behaviour cards not dealt to his deck joins it
    nito_hand=True,         # 17.7: the Resurrect icon on a card of Nito's places a Skeleton Soldier on the mini-boss spawn node
    escort_add=([0, 0, 1, 2, 2], [0, 0, 1, 1, 1]),   # 8.3: the enemies set up with a boss are scaled, but their additions are never doubled
    dancer=True,            # 17: her data card: the deck, without its discard pile, is shuffled after a heat-up card is resolved (section 53)
    burst_aggro=False,      # 7.5: damage from a condition, a bleed burst among them, does not move the aggro token (section 53)
    versatile=(0.3, 0.3),   # 4.5: the Deprived's Combat Versatility is played; the figures say when it is used (engine.Fight.exchange), a judgement of play
)
# How equipment may be swapped among the back-up slot (two cards), the weapon slots and the armour slot during an encounter
# (section 50, the open question of 10.1; characters.Char.best_kit states the assumptions): swap='none', the default, one
# loadout for the whole encounter; 'free', at any moment of the turn, so that a character attacks in one loadout and has
# another on when the enemies act; 'start', once, at the start of the turn, for the attack and the defence that follows
ECON_MS = dict(pool=False, treasure='author', free_treasure=None, soul_lv=[3, 4, 5, 6], skip_cost=2, fog_gate=True,
               boss_spark='plus1', solo_souls=6, ember=True, free_visit=True)     # personal souls, treasure on the tile, shop
