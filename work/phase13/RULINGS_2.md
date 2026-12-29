# Rulings on review round two (phase 13)

Six fresh reviewers, two sceptics. **Section 1 wins over section 2.** A finding not listed was refused.

## 1. The producer's rulings

1. **D1 is refused.** The black cube stays on a cleared encounter card: the author's rule, and it shows at a glance what may be skipped. All texts below that mention it stand.
2. **§10.1 step 1** takes the joint text of D3 and N6.
3. **Tiles (L-05).** Chapter 2's opening says "their encounter tiles, encounter cards and event cards are not used", and §6.5 step 1 says "Draw four encounter tiles at random and lay each with either side up." No list of excepted sets in §6.5.
4. **§4.5** takes E4's text, with L-08's clause added under Wearer ("one that is consumed may also be used from the *back-up slot* by a character who meets its requirements"). L-07, N9, C-01, C-02, C-10 and C-12 are met by it.
5. **§7.5 Encounter Resolution** takes E1's text with L-01's sentence in step 3 ("A later clear gives no treasure."); K14 is then applied.
6. **Twin Gargoyles (P2).** A character adventuring alone fights only one. Text as the sceptic gives it, in §17.2 and the opening of §19.
7. **Appendix A** loses the enemy table (K24) and the boss table (K1): what is left is the list of 36 cards and "Boss Encounter Levels". Its title follows its content. Pointers elsewhere (§6.5, §17, pnp/README.md, the brief) are mended.
8. **§5.5 Traps** takes E6, **§8.5** K18, **§9.2** E8 and N5, **§9.3** E7, **§15.1** E12, **§15.6** E11, **§17.10 Vordt** E10, **§6.5** E9.
9. **§15.5 list of a behaviour card's parts (N10)**: applied. Add to your report that the plate's numbers and the caption in layout/tuning.json must follow.
10. The figures (ND1 to ND7) belong to the art phase: no change to the text for them.
11. **Simulator**: P5, P6, P8 and P9 are applied with a check each. P1: the code stays; the limit is recorded in the workshop and in the final report. P7: recorded only.
12. Words won by the cuts are not to be spent on anything but these rulings.
13. **The author's answers, 29 December 2026** (already in the text; they win over everything above and below):
    - Spells are sorted by kind in a list, not by colour (§4.3). The kinds were looked up: the Dark Souls 3 wiki for all but three; Great Chaos Fireball and Pursuers are from the first game, Blinding Bolt from the second.
    - The Pursuer adds a card when he heats up and hits one harder (§17.6). Card images of all his behaviour cards show no heat-up symbol; other bosses' heat-up cards show it.
    - Combat Versatility (§4.5; it replaces C-01's text). 2017: "Once per spark at the start of his activation, the Deprived may change equipment as if he had visited Blacksmith Andre." 2022: "This character exchanges any number of equipment cards between their dashboard and the inventory."
    - Terrain models (§2.8): 17 for the tokens, one bonfire.

## 2. The accepted findings

### D2 · 10_manuscript_chapter_23_appendices.md · §Appendix B, The Bonfire; also §15.1 and glossary 'Fog gate' · polish

**Now:** Once the party has reached a boss, the *fog gate* leads straight back to it (see §15.1).

**Fault:** §15.1 moves the token 'The first time the party passes through the fog gate', that is, once the boss has been fought. Appendix B says 'reached'. A party that clears the fourth tile, is badly hurt and has a spark left will rest or not according to which line it read. By Appendix B it returns fresh to the boss. By §15.1 it walks the road again, for four damage each or four more fights.

**Replacement:**

- Once the party has passed through the *fog gate*, it may go straight from the *bonfire* to the boss (see §15.1).

### D3 · 10_manuscript_chapter_10_character_turn.md · §§10.1 · minor

**Now:** Recover one *stamina*, then swap equipment cards, if wished, among the *back-up slot*, the weapon slots and the armour slot.

**Fault:** Several cards act 'at the start of your activation' (Sanctus: gain 1 health; Ring of Blades: 1 damage to ready luck). The step does not say whether that comes before or after the swap, and §9.3 lets the players order things no rule orders. A character with Sanctus in the back-up slot can swap it in, claim the health at once, and next turn claim it again and swap it out. That is two heals for one enemy phase with Sanctus in hand. Recovery already uses the cards worn before the swap, and these effects should match it.

**Replacement:**

1. Recover one *stamina* and resolve any effect of the start of a turn. Then, if wished, rearrange the cards in the *back-up slot*, the weapon slots and the armour slot; a slot may be left empty. The *inventory* is closed during an encounter.

Appendix C, A Character's Turn, step 1: 'Recover one *stamina*, then rearrange *equipped* cards and back-up cards.'

### D5 · 10_manuscript_chapter_06_setup.md · §§6.6, step 10 · polish

**Now:** With the Phantoms expansion, place the *invader* tokens if any character is *embered* (see §12.2).

**Fault:** This is a dead condition. §16.5 step 5 makes every character embered when the mini-boss falls, before this setup begins, so the tokens are always placed. A reader stops to look for the case where nobody is embered, and there is none.

**Replacement:**

With the Phantoms expansion, place the *invader* tokens (see §12.2).

### D6 · 10_manuscript_chapter_07_gameplay.md · §§7.7, with §13 · polish

**Now:** If it cannot agree, the character holding the *aggro* token decides. This holds for every shared reward in the book.

**Fault:** The tie-break covers rewards only, so §13 has to state it again for opening a chest. Other joint choices have none: which drawn summon to keep (§12.1, 'must agree'), whether to rest, and whether to skip. One wider sentence covers them all and removes the repeat.

**Replacement:**

§7.7: 'The party decides which character takes each treasure card it gains. If it cannot agree, the character holding the *aggro* token decides. This holds for every choice the book gives to the party.'

§13: delete 'If it cannot agree, the character holding the *aggro* token decides.'

### L-01 · 10_manuscript_chapter_07_gameplay.md · §§7.5 Encounter Resolution, step 3; same words in the tables of §7.6 and §18.5 · minor

**Now:** On a first clear, the party takes the tile's treasure cards. A *reset* encounter fought again gives no treasure.

**Fault:** A rest resets every cleared and failed encounter, and the glossary says 'reset' is said of both. So an encounter that was failed, reset and is now won is literally a 'reset encounter fought again', which gives no treasure here and 1 soul in the table. By the sentence above the list it is a first clear: two cards and 3 souls. Concrete case: a party loses the first Level 1 encounter, rests and wins it. The table column 'Reset encounter fought again' tells them 1 soul. This is one of the commonest situations in the game.

**Replacement:**

§7.5 step 3: "On a first clear, the party takes the tile's treasure cards. A later clear gives no treasure."

§7.6 table heading: "| Souls for each character | First clear | Later clear |"

§18.5 table heading: "| Souls for each character | First clear | Later clear |"

Appendix C, Rewards and Prices, second row label: "Souls, later clear"

(Saves a few words.)

### L-02 · 10_manuscript_chapter_04_equipment.md · §§4.2 Upgrades · minor

**Now:** The upgrade spell must be in one of the character's weapon slots or stored in their catalyst (see §4.3).
- It is attached to a weapon or armour card *equipped* by the same character.

**Fault:** Nothing says whether a cast upgrade spell needs an upgrade slot. An upgrade spell is an upgrade card, and the bullet above says 'A card holds no more upgrades than it has upgrade slots'. Read as written, a Sorcerer cannot cast Crystal Magic Weapon on a weapon with no slot, such as the Long Sword, nor on one whose slot holds a gem. The Pyromancer's Carthus Flame Arc meets the same wall. Also, 'stored in their catalyst' allows a catalyst lying in the back-up slot, while §4.3 lets stored spells be used only while the catalyst is in a weapon slot.

**Replacement:**

- The upgrade spell must be in one of the character's weapon slots, or stored in a catalyst that is (see §4.3).
- It is attached to a weapon or armour card *equipped* by the same character and takes up no upgrade slot.

### L-03 · 10_manuscript_chapter_07_gameplay.md · §§7.5 Skipping an Encounter · minor

**Now:** The party cannot skip while any character's endurance bar is full.

**Fault:** A lost character's bar is always full: they died because a cube found no space, and §7.5 clears the cubes only of the dead who are 'not lost'. So one lost character stops the whole party from skipping, although §7.2 says a lost character suffers no damage when an encounter is skipped. Case: three characters fight encounters 1 and 2 again after a rest, and one of them dies in both and is lost. Encounters 3 and 4 carry black cubes, but by the letter the party may not skip them.

**Replacement:**

- The party cannot skip while any character who is not *lost* has a full endurance bar.

### L-04 · 10_manuscript_chapter_04_equipment.md · §§4.2 Upgrades (with §11.4 and §3.2) · minor

**Now:** Upgrades are fitted to equipment only by Blacksmith Andre (see §11.4).

**Fault:** An upgrade's stat requirements are tested only when Andre fits it. §3.2 lets characters trade cards, and an upgrade stays on its weapon. So a Warrior with 25 STR has a Heavy Gem (+1 black die on every attack) fitted to a weapon, then trades the weapon to an Assassin, who uses the gem without ever meeting its requirement. The same works for the Crystal, Sharp and Blessed Gems.

**Replacement:**

- A character *equips* a card only if they also meet the requirements of the upgrades fitted to it.

### L-05 · 10_manuscript_chapter_06_setup.md · §§6.5 Encounter Tiles, step 1 · minor

**Now:** Draw four encounter tiles at random from those of every set the party owns, and lay each with either side up.

**Fault:** The opening of chapter 2 says that of Tomb of Giants and Painted World of Ariamis 'this game uses the characters, the enemies, the bosses and the treasure cards'. Their tiles are not in that list, yet 'every set the party owns' puts them in the draw. A party owning Tomb of Giants has two answers in its first five minutes.

**Replacement:**

1. Draw four encounter tiles at random from those of every set the party owns but Tomb of Giants and Painted World of Ariamis, and lay each with either side up.

### L-06 · 10_manuscript_chapter_18_campaign_play.md · §§18.1 Level 4 Encounters · minor

**Now:** Fight two Level 4 encounters of one section on the same board, one after the other.

**Fault:** The book never says what happens to the first encounter's terrain and traps when the second is set up. A reset moves no terrain (§11.5) and tiles are cleared only when a section ends. In Call of the Abyss, Section Five (4, 4), and Into the Depths, Section Five, the second card is laid on a board that still holds the first card's barrels, gravestones, chests or trap tokens, and a terrain node may be asked to hold two pieces.

**Replacement:**

- Fight two Level 4 encounters of one section on the same board, one after the other. Clear the board between them.

### L-07 · 10_manuscript_chapter_04_equipment.md · §§4.5 Reading Printed Cards · minor

**Now:** Health gained is damage removed; health lost is damage suffered.

**Fault:** Many cards say a character 'gains' stamina, the Herald's starting Talisman among them ('All characters within range gain 1 stamina'). In this book stamina is black cubes that fill the bar, so 'gain 1 stamina' can be read as placing a cube, which is the opposite of what the card means. The section explains health gained but not stamina gained. It also leaves unsaid that a frostbitten character gets nothing from such a card, because §8.5 speaks only of recovering.

**Replacement:**

- Health gained is damage removed; health lost is damage suffered; stamina gained is stamina recovered. "Characters within range" include the user.

### L-08 · 10_manuscript_chapter_04_equipment.md · §§4.5 Reading Printed Cards · minor

**Now:** An *upgrade* that is not consumed works only while so fitted, and a card that its text discards returns to the box.

**Fault:** The sentence says where an upgrade works if it is not consumed and is silent about one that is. Homeward Bone and Divine Blessing are upgrades used 'during your activation' by discarding them. A player who holds one in the back-up slot in a losing fight cannot tell whether it may be used from there or must first have been fitted by Andre.

**Replacement:**

An *upgrade* that is not consumed works only while so fitted; one that is consumed may also be used from the *back-up slot* by a character who meets its requirements. A card that its text discards returns to the box.

### L-09 · 10_manuscript_chapter_23_appendices.md · §Appendix B, Souls and Treasure · polish

**Now:** Each character holds their own *souls*, and the reward rises with the encounter's level (see §7.6).

**Fault:** The list of changes omits two changes to the core rules that a returning player would play wrong from habit. The printed game has one inventory shared by the party; here each character has their own, and cards pass only by a trade of one for one. In the printed game a trap leaves enemies unharmed and is sprung only by a character's own movement; here a push springs it and it hits every model on the node.

**Replacement:**

- Each character holds their own *souls* and *inventory*, and cards are traded one for one (see §3.2). The soul reward rises with the encounter's level (see §7.6).

Under Defence:

- *Traps* hit enemies too, and a *push* springs them (see §5.5).

### L-10 · 10_manuscript_chapter_03_characters.md · §§3.2 Equipment Slots · polish

**Now:** Outside an encounter, two characters may trade cards between their inventories, one card for one card, if both players agree.

**Fault:** A card 'counting as one with whatever is attached to it' is said of the back-up slot alone. A player who trades a weapon carrying a fused Titanite Shard, or a catalyst holding three spells, for a single card has no answer to whether that is one card or several. Titanite cannot come off, so the trade must either count as one card or be impossible.

**Replacement:**

Outside an encounter, two characters may trade cards between their inventories, one card for one card, attached cards going with it, if both players agree.

### L-11 · 10_manuscript_chapter_23_appendices.md · §Appendix C, A Round · polish

**Now:** In a boss encounter the boss takes a turn before each character's turn (see §16.1).

**Fault:** §7.5 gives the whole order of a round in one sentence: the boss before each character, a summon and an invader after. The quick reference copies only the first half. A table with the Phantoms expansion that plays from the summary leaves the invader out of the round, or places it among the enemies by threat.

**Replacement:**

A boss takes a turn before each character's turn; a *summon* and an *invader* take one after it (see §16.1, §12.1, §12.2).

### C-01 · 10_manuscript_chapter_04_equipment.md · §4.5 (with 10.1 and 11.4) · minor

**Now:** Taunt is *threat*, a heroic ability is the *heroic action* and a stamina bar is the *endurance bar*.

**Fault:** The Deprived's heroic action, Combat Versatility, lets it change equipment once a spark, at the start of its turn, as if it had visited Blacksmith Andre. In this book a visit to Andre is only "to buy, to sell and to fit *upgrades*" (11.4), equipping is not part of it, and "The *inventory* is closed during an encounter" (10.1). Read literally, the action either gives nothing or opens the shop in the middle of a fight. Nothing in 4.5 reads it.

**Replacement:**

- A character who changes equipment "as if visiting Blacksmith Andre" opens their *inventory* for that moment and may also fit *upgrades*. Nothing is bought or sold.

### C-02 · 10_manuscript_chapter_04_equipment.md · §4.5 (with 4.4) · major

**Now:** Where the text of a treasure card, an *event card* or a dashboard differs from this book, the card or dashboard is followed.

**Fault:** The ember card is printed "Immediately gain an Ember token and discard this card". 4.4 says it may be kept, must be in the back-up slot to be used in an encounter, and costs the major action. By the sentence quoted, the card wins and 4.4 is void. Embers are bought in ordinary play, so most tables will meet the contradiction.

**Replacement:**

Where the text of a treasure card, an *event card* or a dashboard differs from this book, the card or dashboard is followed, except the *ember* card (see §4.4). Its terms are read as follows.

### C-03 · 10_manuscript_chapter_07_gameplay.md · §7.5 Event Cards · minor

**Now:** Some cards need a further rule.

**Fault:** Wrong Turn (Level 3) removes two enemies and places a random mini-boss on the centre node of an ordinary encounter. The book does not say how a boss acts beside enemies, whether it heats up, or whether its fall is the defeat of a boss. By 16.5 its fall would end the encounter and move the campaign to its next stage. It may also be the very mini-boss the party has chosen to fight later. Only tables using the Events Expansion II meet this.

**Replacement:**

- **Wrong Turn.** Draw the mini-boss from those the party did not choose. It is fought as a boss beside the enemies left, but its fall is not the defeat of a boss (see §16.5). The encounter is cleared when it and every enemy have fallen, and the card then gives its reward.

### C-04 · 10_manuscript_chapter_07_gameplay.md · §7.5 Event Cards · polish

**Now:** Some cards need a further rule.

**Fault:** Hidden Wall (Level 3) asks for three shuffled Explorers chests on a new tile. The Explorers expansion has five ambush cards and four are already beside the tiles, so one is spare and the card cannot be set up as printed.

**Replacement:**

- **Hidden Wall.** Shuffle the spare *ambush card* with those still face down beside other tiles and deal one to each of the three chests. Afterwards shuffle them all and deal those tiles their cards again.

### C-05 · 10_manuscript_chapter_07_gameplay.md · §7.5 Event Cards · minor

**Now:** - **Treasure.** The expansion's treasure cards never enter a treasure deck or the *shop*.

**Fault:** Reparations and Transposition give the treasure of an "inactive" boss. The word is read nowhere in the book, and 6.2 says the treasure of bosses not chosen is not used, so a table may think the reward does not exist.

**Replacement:**

- **Treasure.** The expansion's treasure cards never enter a treasure deck or the *shop*. An inactive boss is one the party did not choose.

### C-06 · 10_manuscript_chapter_07_gameplay.md · §7.5 Event Cards · minor

**Now:** - **Reparations** is fought by the rules of player versus player (see §20.2). Dying in it carries no penalty, and the encounter is then cleared.

**Fault:** The reader is not told what the characters look like afterwards. A character killed in the duel has a full bar. "No penalty" does not say whether it returns hollow, keeps its damage or is restored. 20.2, the section cited, does not cover restoring.

**Replacement:**

- **Reparations** is fought by the rules of player versus player (see §20.2). Dying in it carries no penalty: when it ends, put each character's cubes and tokens back as they stood before it. The encounter is then cleared.

### C-07 · 10_manuscript_chapter_07_gameplay.md · §7.5 Event Cards · minor

**Now:** A Hollowing card limits each character's endurance bar to the number of spaces it names, hollow cubes included.

**Fault:** "Hollow cubes included" can be read two ways for a hollow character: that the cubes count towards the named number, or that they are taken off it. One table plays eight spaces and another fewer. The workshop (25.4) settles it as a cap, so that a hollow character is touched only by Hollowing III.

**Replacement:**

A Hollowing card leaves each character's endurance bar no more than the number of spaces it names. A hollow character already has only eight, so only Hollowing III takes one more.

### C-08 · 10_manuscript_chapter_07_gameplay.md · §7.5 Event Cards · minor

**Now:** - Read a node diagram with the foot of the card towards the entry nodes.

**Fault:** Undead Settlement replaces the encounter with six named enemies, and names no nodes. The table must guess where they stand.

**Replacement:**

- Read a node diagram with the foot of the card towards the entry nodes. Enemies that a card adds without naming a node go on *spawn nodes* the players choose.

### C-09 · 10_manuscript_chapter_05_tiles_and_nodes.md · §Trap Cards · polish

**Now:** The card hits every model on a node it marks, enemies included, with the damage and dodge difficulty it gives for the encounter's level.

**Fault:** The eight trap cards give values for Levels 1 to 3 only. A Level 4 encounter with a trap token also draws one and finds no value.

**Replacement:**

2. The card hits every model on a node it marks, enemies included, with the damage and dodge difficulty it gives for the encounter's level, or for Level 3 in a Level 4 encounter.

### C-10 · 10_manuscript_chapter_04_equipment.md · §4.5 · polish

**Now:** Health gained is damage removed; health lost is damage suffered.

**Fault:** Many printed cards say "gain N stamina", and 4.5 reads health but not stamina. Stamina cubes go on the bar when stamina is spent, so "gain 6 stamina" can be read backwards. Nor is it said that such a gain is a recovery, which frostbite prevents.

**Replacement:**

Health gained is damage removed; health lost is damage suffered; *stamina* gained is stamina recovered.

### C-11 · 10_manuscript_chapter_10_character_turn.md · §10.3 (with 4.3 and 4.5) · minor

**Now:** With the attack action a character may make one attack with the weapon or *spell* in each weapon slot.

**Fault:** Three printed cases are left open. A catalyst has its own option and up to three stored spells, all used from one slot: do its own option and a spell both attack in one turn? Caestus has an option usable from the back-up slot, and Clear Bluestone Ring opens the back-up slot to one-handed magic attacks: is that a third attack, or one in place of a weapon slot's? A generous table gains an attack every turn. The fix is a proposal: I found no recorded ruling on the back-up slot cards.

**Replacement:**

With the attack action a character may make one attack with the weapon or *spell* in each weapon slot. An attack that a card allows from the *back-up slot* takes the place of one of these.

### C-12 · 10_manuscript_chapter_04_equipment.md · §4.5 · minor

**Now:** An activation is a turn.

**Fault:** Mon Ring says "the party may take their first activation before the enemies' first activation". In a boss encounter turns alternate, so it is unclear whether one character or every character acts before the boss's first turn.

**Replacement:**

An activation is a turn; the party's first activation is one turn of every character.

### N1 · 10_manuscript_chapter_06_setup.md · §§6.6 step 3 (and §18.1 setup step 3) · major

**Now:** Lay them in a straight line that starts at the bonfire tile and ends at the main-boss tile, which is the two boss tiles joined as one.

**Fault:** A tile in the middle of a straight line needs doorways in two opposite walls. At least one printed core tile has doorways in two adjoining walls only, so it cannot be laid in the line with both doorways used. After the mini-boss, and in every campaign section, the table stalls: does it bend the road, redraw the tile or ignore the doorways? §6.6 says nothing of doorways, while §5.1 says the characters travel by them. The same doubt exists in the S grid of §6.5, where all four encounter tiles turn a corner, if any tile face has only opposite doorways. I could not confirm that such a face exists.

**Replacement:**

§6.6 step 3: Shuffle the four encounter tiles and flip each to its other side. Lay them in a chain, doorway to doorway, from the bonfire tile to the main-boss tile, which is the two boss tiles joined as one. The chain bends where the doorways ask for it.

§18.1 step 3: replace 'lay them in a line from' with 'lay them in a chain (see §6.6) from'.

### N2 · 10_manuscript_chapter_16_boss_turns.md · §§16.2, Onto a character's node · minor

**Now:** the character is placed on the boss's base in the arc the character was in when the boss's movement began.

**Fault:** A boss first turns and then moves, and the text does not say whether the turn is part of the movement. Case: the Warrior stands on the adjacent node in the boss's left arc, and the card moves the boss 1 towards the Warrior, then makes an area attack on the front arc. If the arc is read before the turn, the Warrior is placed in the left arc and is not attacked. If it is read after the turn, the Warrior is in the front arc and is attacked. The two readings also give opposite answers about weak arcs. This comes up most times a boss walks onto a character.

**Replacement:**

- **Onto a character's node.** Unless a push-move pushes the character away (see §8.4), the character is placed on the boss's base in the arc the character was in before the boss turned or moved. If the character was on a node split between two arcs, the player chooses either.

### N3 · 10_manuscript_chapter_16_boss_turns.md · §§16.2, Turn and Rotate · major

**Now:** The rotate icon {{icon:ast-0036-turn-around}} turns the boss 180 degrees to face its rear.

**Fault:** The book does not say whether characters on the boss's base turn with it. The Dancer's Blade Dance shows a movement of 2, a Rotate icon, then an area attack with an arc diagram. The Assassin is on the Dancer's base in the back arc when the Dancer rotates. If the models turn together, the Assassin is still behind. If the Assassin stays still, the Assassin is now in front. The answer decides who is attacked and who has the weak arc.

**Replacement:**

Delete "The character model stays still while the boss model turns beneath it." from the bullet Towards a target on the boss's node, and add after Rotate:

- **Characters on the base** stay still whenever the boss model turns beneath them.

### N4 · 10_manuscript_chapter_09_enemy_turn.md · §§9.5 · minor

**Now:** The character must move to an adjacent *node* of the player's choice.

**Fault:** The Assassin's heroic action, printed on a core dashboard, reads 'after making a successful dodge, the Assassin may attack the enemy he dodged … must have range to the enemy'. In my second round the Assassin dodged a Hollow Soldier on the Assassin's own node. The book then makes the Assassin step away, and the starting Estoc has a range of 0, so the free attack is out of range. If the attack comes before the step it works. The book gives no order, and the choice decides whether the heroic action can be used at all against an attacker on the Assassin's node.

**Replacement:**

- The character must move to an adjacent *node* of the player's choice. A *heroic action* that answers a dodge may be used before this step.

### N5 · 10_manuscript_chapter_09_enemy_turn.md · §§9.2, As far as it can go · minor

**Now:** An enemy does not move away from a character who is already at the greatest distance.

**Fault:** 'The greatest distance' may mean the furthest node on the tile or the furthest the enemy can reach with this move. My Crossbow Hollow stood by a wall with no adjacent node further from the Warrior, but another corner of the tile was further off. It either stays, or it walks round by a node that is no further or even nearer. The Choice of node bullet does not help, since it speaks of the 'way to its target'. The Crossbow Hollow and the Silver Knight Greatbowman, two of the six core enemies, move away every turn.

**Replacement:**

- **Moving away.** Each *node* the enemy enters must be further from the character than the node it leaves. If there is none, it stays.

### N6 · 10_manuscript_chapter_10_character_turn.md · §§10.1 step 1 (and Appendix C) · minor

**Now:** Recover one *stamina*, then swap equipment cards, if wished, among the *back-up slot*, the weapon slots and the armour slot.

**Fault:** 'Swap' reads as one card for another. The first thing I wanted was to put the Warrior's Round Shield in the empty back-up slot and hold the Battle Axe two-handed for the reroll. I could not tell whether a card may simply be put away and its slot left empty. The timing of the swap is settled and is not questioned here.

**Replacement:**

1. Recover one *stamina* and resolve any effect of the start of a turn. Then, if wished, rearrange the cards in the *back-up slot*, the weapon slots and the armour slot; a slot may be left empty. The *inventory* is closed during an encounter.

### N7 · 10_manuscript_chapter_07_gameplay.md · §§7.1 (also §7.2) · minor

**Now:** The players lose if an encounter is *failed* and no *spark* remains.

**Fault:** With one spark on the dial I failed an encounter, spent the spark and looked back at this line: no spark remains, so have we lost? The intended answer is no, since the spark paid for the rest. A party of four starts with one spark, so the wrong reading ends its game at the first failure.

**Replacement:**

- The players lose if an encounter is *failed* and the party has no *spark* to spend on the *rest*.

### N8 · 10_manuscript_chapter_09_enemy_turn.md · §§9.5 · minor

**Now:** Before rolling, the character may spend two more stamina to add one die.

**Fault:** The Knight's starting cards show no dodge die. May the Knight pay three stamina and dodge or parry with the bought die alone? 'Add one die' suggests there must be a die to add to. 'Against a dodge difficulty of zero the dodge … needs no dodge dice' suggests that any other dodge does need one on a card. The Knight has the highest threat of the core characters and is attacked first, so the question comes up early.

**Replacement:**

- Before rolling, the character may spend two more stamina to add one die, even if their cards show none. A dodge is never rolled with more than four dice.

### N9 · 10_manuscript_chapter_04_equipment.md · §§4.5 · minor

**Now:** Health gained is damage removed; health lost is damage suffered.

**Fault:** The Herald's dashboard says 'each character gains 2 Stamina' and the starting Talisman says 'gain 1 stamina' and 'gains 6 stamina'. In this book black stamina cubes fill the bar as stamina is spent, so 'gain 2 stamina' can be read as placing two cubes. The list explains 'health gained' and does not explain 'stamina gained', which is on one of the four core characters from the first turn.

**Replacement:**

- Health gained is damage removed; health lost is damage suffered; stamina gained is stamina recovered. "Characters within range" include the user.

### N10 · 10_manuscript_chapter_15_boss_encounters.md · §§15.5 · minor

**Now:** 5. Behaviour icons, for movement {{icon:ast-0033-enemy-movement-composite-symbol}} and for attacks {{icon:ast-0037-enemy-attack-composite-symbol}}.

**Fault:** The list names five parts of a behaviour card, but the card shows two more: the repeat icon between the range and the dodge difficulty, and the small arc diagram under the attack. The arc diagram is what a new player needs on every boss turn, for who is attacked and which arc is weak. I had to search §15.6 and §16.3 to learn that the red and green mark was that diagram.

**Replacement:**

5. *Repeat* icon {{icon:ast-0061-repeat-behaviour-or-attack}}, on some cards.
6. Behaviour icons, for movement {{icon:ast-0033-enemy-movement-composite-symbol}} and for attacks {{icon:ast-0037-enemy-attack-composite-symbol}}.
7. Arc diagram, below an attack (see §16.3).

### N11 · 10_manuscript_chapter_18_campaign_play.md · §§18.1, The End of a Section · polish

**Now:** If a boss ended the section, carry out steps 1 to 5 of §16.5.

**Fault:** At the end of Section One I followed this list step by step. §16.5 pays six souls and mentions no treasure. The campaign's five souls and its boss treasure card are only in §18.5, four sections later, so I had finished the list and laid out Section Two before I found that a card was owed.

**Replacement:**

1. If a boss ended the section, carry out steps 1 to 5 of §16.5, with the rewards of §18.5.

### E1 · 10_manuscript_chapter_07_gameplay.md · §§7.5 Encounter Resolution · polish

**Now:** FROM "An encounter is cleared when every enemy model has been killed." TO "The party goes straight back to it when it sets out again."

**Fault:** The most consulted rule in the book opens with five sentences in one paragraph and then a riddle: "It is a first clear while the treasure cards dealt to its tile still lie there; they stay on the tile until the party takes them." A reader who has just won must work out what a first clear is before step 1. The mimic decision, which comes before every step, is found only two sections later in §7.7. The paragraph on an encounter ended by a card holds six rules.

**Replacement:**

### Encounter Resolution

An encounter ends the moment it is cleared or failed: no further action or turn is taken.

- It is cleared when every enemy model has been killed.
- It is failed when two characters have died in it, or when its last character dies. If the last enemy dies at the same moment, it is cleared instead.

When an encounter is cleared, carry out these steps in order. With the Explorers expansion, an unopened *chest* is settled first (see §13).

1. Each character takes back their dropped *souls* (see §7.6).
2. Each character gains the soul reward for the encounter's level, those who died in the encounter included.
3. On a first clear, the party takes the treasure cards dealt to the tile. They lie there until the encounter is cleared for the first time.
4. The party takes the treasure card under each chest it opens (see §5.5).
5. Mark the encounter card with a black cube.
6. The characters recover.

(The failed list and the paragraph on an encounter ended by a card stand as they are.)

### E4 · 10_manuscript_chapter_04_equipment.md · §§4.5 Reading Printed Cards · polish

**Now:** FROM "- An activation is a turn. An effect \"during the next enemy activation\"" TO "\"Any entry node\" is any *basic node* along a wall that has a doorway."

**Fault:** This is a look-up list with nothing to look up by. A player with a card in hand must read nine bullets to find the word on it. The bullet that begins "The wearer of a card has it, or the card it is fitted to, *equipped*" carries four separate rules (wearer, upgrades, discards, rewards), and another joins the treasure deck to a defeated party.

**Replacement:**

## 4.5 Reading Printed Cards

Where the text of a treasure card, an *event card* or a dashboard differs from this book, the card or dashboard is followed, except the *ember* card (see §4.4). Its terms are read as follows.

- **Activation.** An activation is a turn; the party's first activation is one turn of every character. An effect "during the next enemy activation" or "until the next character activation" lasts until every enemy has taken its next turn. "During the last enemy activation" means on each enemy's latest turn.
- **Gained and lost.** Health gained is damage removed; health lost is damage suffered; *stamina* gained is stamina recovered.
- **Within range.** "Characters within range" include the user.
- **Bonuses.** "+1 damage" adds 1 to the attack value, "+1 success" adds 1 to the result of a roll, and "1 dodge" is one dodge die. No cost falls below 0.
- **Instead of 2.** What a card gives "instead of 2" stamina replaces the 1 recovered at the start of a turn.
- **Once per spark.** Once between two *rests* at the *bonfire*. A treasure card so used is turned face down until the next rest.
- **Wearer.** The character who has the card, or the card it is fitted to, *equipped*. An *upgrade* that is not consumed works only while so fitted.
- **Discard.** A card that its text discards returns to the box.
- **Rewards.** *Souls* or treasure that a card adds to a reward go to its wearer, the treasure on a first clear only (see §7.5). An event card's cost in souls is paid by one character; its reward in souls goes to each.
- **As if visiting Blacksmith Andre.** The character opens their *inventory* for that moment and may also fit upgrades. Nothing is bought or sold.
- **Other terms.** The treasure deck is the deck of the current tier. A party that is defeated or perishes has *failed* the encounter. Taunt is *threat*, a heroic ability is the *heroic action* and a stamina bar is the *endurance bar*. A green drop and a green cloud are both *poison*. "Any entry node" is any *basic node* along a wall that has a doorway.

### E6 · 10_manuscript_chapter_05_tiles_and_nodes.md · §§5.5 Traps · polish

**Now:** FROM "- If an encounter card is marked with the *trap* icon" TO "A character who dodges a trap stays on the node."

**Fault:** Placing the tokens and springing them are run together in one list, with "Traps do not affect movement" tacked to the description of the token. Players place traps once and spring them many times: these are two look-ups.

**Replacement:**

An encounter card with the *trap* icon {{icon:ast-0021-trapped-encounter}} marks a trapped encounter. Place its trap tokens when the encounter is set up.

- Shuffle all the trap tokens face down and deal one to each *basic node* of the tile, except the nodes along a wall that has a doorway.
- If several encounters have traps and the tokens do not go round, fill the basic nodes furthest from the tile's entry first and stop when the tokens run out.

When a character moves or is pushed onto a node with a face-down trap token, flip the token. A blank token does nothing. Any other shows a damage value and a *dodge difficulty*, and the trap is sprung.

- The trap hits every model on that node, enemies included, for the damage shown.
- That damage cannot be *blocked* or *resisted*.
- A character may dodge the trap (see §9.5). A character who dodges it stays on the node.

Traps do not affect movement.

### E7 · 10_manuscript_chapter_09_enemy_turn.md · §§9.3 Enemy Attacks, the two paragraphs before the example · polish

**Now:** FROM "A character attacked by an enemy must decide how to defend: *block* or *resist*, *dodge*, or *parry*." TO "no rule gives their order, the players choose it."

**Fault:** The order damage, push, condition is needed on nearly every hit, and it is hidden mid-paragraph beside three rarer rules. "The enemy's attack value is fixed, so the character's dice decide the result" explains and rules nothing.

**Replacement:**

A character attacked by an enemy must choose a defence: *block* or *resist*, *dodge*, or *parry*. Only an attack that shows an attack value can be dodged or parried.

When the character is hit, resolve the attack in this order.

1. Place the damage.
2. Resolve the push.
3. Place the condition token.

An attack on several characters is resolved for one character at a time. If the attacker dies, the rest of that attack and of its turn is not resolved. Wherever several things happen at once and no rule gives their order, the players choose it.

### E8 · 10_manuscript_chapter_09_enemy_turn.md · §§9.2 Push-Move, second paragraph · polish

**Now:** FROM "If the push icon includes a number {{icon:ast-0031-push-with-damage-satellite-glyph}}" TO "that character is pushed without a second attack, even after a dodge."

**Fault:** Six rules in one block of 100 words, for the enemy behaviour that beginners most often play wrong.

**Replacement:**

If the push icon includes a number {{icon:ast-0031-push-with-damage-satellite-glyph}}, the push-move is also a physical attack with that number as its attack value.

- It attacks each character it pushes, whether from the enemy's own node or from a node the enemy enters.
- The character defends before being pushed, and a successful *dodge* avoids the push.
- It attacks each character once only, however many nodes the movement covers. If the enemy then enters the node of a character it has already attacked, that character is pushed without a second attack, even after a dodge.

### E9 · 10_manuscript_chapter_06_setup.md · §§6.5 Encounter Cards, which cards are used · polish

**Now:** FROM "First settle which *encounter cards* are used." TO "For any other boss the players may choose either, or neither."

**Fault:** The choice is between two sources, printed or print-and-play, but the reader learns that only from the second bullet. The rule that one source serves the whole road stands in the middle of that bullet, and the last bullet is one exception and one general case back to back.

**Replacement:**

First settle which *encounter cards* are used. All those on the road to one boss come from one source.

- **Printed cards.** Use those of the mini-boss's set. If that set has no encounter cards of Levels 1 to 3, or is Tomb of Giants or Painted World of Ariamis, use those of the core set.
- **A print-and-play deck.** Players who have such a deck and the enemies of its set may use it instead, and decide this at the start of setup. With the Black Knight or Gravelord Nito, it is the Tomb of Giants deck; with the Heavy Knight or Crossbreed Priscilla, the Painted World of Ariamis deck; with any other boss, either.

The deck chosen supplies every level of the road. A print-and-play card and a printed card are never shuffled together.

### E10 · 10_manuscript_chapter_17_boss_special_rules.md · §§17.10 Vordt of the Boreal Valley · polish

**Now:** FROM "Vordt draws from two behaviour decks and heats up twice." TO "Frostbreath is then turned face down again and joins neither deck."

**Fault:** Only one of the four bullets has a label, the discard rule is given twice ("kept apart" and "goes to the discard pile of its own deck"), and the layout is written as a statement and not as an instruction.

**Replacement:**

Vordt has two behaviour decks, one for movement and one for attacks, and heats up twice. Lay out Frostbreath, the movement deck and the attack deck in that order from left to right.

- **Vordt's turn.** Draw and resolve the top card of the movement deck, then the top card of the attack deck. The attack card shows the weak arcs.
- **Discards.** Each deck has a discard pile of its own. When a deck is empty as its card is due, turn its discard pile face down without shuffling.
- **Icy Blows.** A character who *blocks* or *resists* one of Vordt's attacks and prevents four or more damage gains a *frostbite* token (see §8.5). The damage prevented is the attack value or the character's block or resist sum, whichever is lower. A character who dodges gains no token.
- **Heat-up.** Vordt's data card shows two heat-up points {{icon:ast-0030-heat-up-point}}. At the higher, gather the attack deck and its discard pile, add one heat-up attack card taken at random, and shuffle them as the new attack deck. At the lower, do the same for the movement deck with one heat-up movement card.
- **Frostbreath.** After each heat-up Vordt resolves Frostbreath once, at the start of its next turn, before it draws its movement card. Then turn Frostbreath face down again. It joins neither deck.

### E11 · 10_manuscript_chapter_15_boss_encounters.md · §§15.6 Character Arc Movement · polish

**Now:** FROM "In a boss encounter characters move by these further rules." TO "onto any arc of the boss's base."

**Fault:** Six bullets that all begin "A character ..." for six different moves. The player who wants to know what happens when pushed off the boss's node must read all six. Lead-ins make it a look-up and save words.

**Replacement:**

In a boss encounter characters move by these further rules.

- **On the boss's node.** The character's model stands on the base of the boss model, in one of its four arcs.
- **Moving on.** A character keeps the arc of the node they leave. If that node is split between two arcs, the player chooses either.
- **Moving round.** A character on the boss's node may move to an adjacent arc of the base in place of moving off the node. With several nodes of movement, as in a *run*, they may do so more than once: from the front arc to a side arc, for instance, and then to the back arc.
- **Moving off.** A *walk* or a run takes the character to an adjacent node within the arc they leave.
- **Pushed off.** A character *pushed* off the boss's node moves to the adjacent node at the centre of their arc. If they cannot enter it, the players choose any adjacent node.
- **Dodging.** A character who *dodges* a boss's attack need not keep their arc. They move to any adjacent node or, from the boss's node or a node adjacent to it, onto any arc of the boss's base.

### E12 · 10_manuscript_chapter_15_boss_encounters.md · §§15.1 The Fog Gate · polish

**Now:** FROM "Once the party has reached a boss encounter it must pass through the *fog gate*" TO "The token stays on the bonfire tile until the boss is defeated."

**Fault:** The chapter opens on a subordinate clause and says "pass through the fog gate" three times. The rule that the token stays until the boss falls is cut off from the shortcut it controls.

**Replacement:**

The *fog gate* stands in the doorway of the boss tile, and the party passes through it to fight the boss. Before it does, an *embered* character may call a *summon* (see §12.1).

The first time the party passes through, move the fog gate token from the doorway to the *bonfire* tile. It stays there until the boss is defeated. While it does, the party may go from the bonfire tile straight to the boss encounter, or travel the road again through its encounter tiles for *souls*.

### K1 · 10_manuscript_chapter_23_appendices.md · §Appendix A, Boss Data and Behaviour Cards · polish

**Now:** ## Boss Data and Behaviour Cards

The four bosses of the same sets (see §17.7, §17.10) print no encounter levels on their data cards; use those below.

| Boss | Type | Set | Health | Heat-up point | Block | Resist | Deck size | Encounter levels |
|---|---|---|---|---|---|---|---|---|
| Black Knight | Mini-boss | ToG | 20 | 10 | 3 | 2 | 4 | 1, 1, 2, 2 |
| Heavy Knight | Mini-boss | PWA | 25 | 15 | 2 | 2 | 4 | 1, 1, 2, 2 |
| Gravelord Nito | Main-boss | ToG | 30 | 15 | 2 | 2 | 5 | 2, 2, 3, 3 |
| Crossbreed Priscilla | Main-boss | PWA | 40 | 25 | 2 | 1 | 5 | 2, 2, 3, 3 |

**Fault:** Of nine columns only the last is not on the printed data card, and it holds two values for four bosses. Type and set are in §2.3. A list that can be a sentence.

**Replacement:**

## Boss Encounter Levels

The four bosses of the same sets print no encounter levels on their data cards. The road to the Black Knight or the Heavy Knight has Levels 1, 1, 2, 2; the road to Gravelord Nito or Crossbreed Priscilla has Levels 2, 2, 3, 3.

### K2 · 10_manuscript_chapter_15_boss_encounters.md · §§15.2 Overview · polish

**Now:**  It is a large model, or for a few bosses several (see §17). It has far more health and attack power than other enemies and a special ability of its own. There are three types of boss: *mini-boss*, *main-boss* and *mega-boss*.

**Fault:** By chapter 15 the reader has chosen a boss, set its model out and read all three types in §1, §2.3 and §6.5. Nothing here is a rule.

**Replacement:**

delete

### K3 · 10_manuscript_chapter_15_boss_encounters.md · §§15.5 Boss Behaviour Cards · polish

**Now:** A boss's behaviour is dictated entirely by the behaviour card revealed from the top of its behaviour deck on its turn. The behaviour icons are like those on an enemy *data card*, but they include a few new icons, take account of the way the boss faces and are generally more powerful. Each behaviour card sets

**Fault:** The first sentence is §16.1 steps 2 and 3. The second describes what §16.2 and §16.3 then rule. Only the third sentence is a rule.

**Replacement:**

Each behaviour card sets

### K4 · 10_manuscript_chapter_15_boss_encounters.md · §§15.4 Boss Data Cards, end · polish

**Now:** - The special ability gives the boss a theme and often a power of its own (see §17).
- A boss data card may also print the levels of the encounters on the road to that boss; for the bosses of Tomb of Giants and Painted World of Ariamis, Appendix A gives them (see §6.5).

A boss is never scaled (see §8.3).

**Fault:** Three repeats: the special ability is item 9 of the list above and is printed on the card; the encounter levels are §6.5 step 2 almost word for word; the scaling is §8.3.

**Replacement:**

delete

### K5 · 10_manuscript_chapter_15_boss_encounters.md · §§15.5 Boss Behaviour Cards · polish

**Now:**  Heat-up cards are typically more powerful, and they are not in the behaviour deck at the start.

**Fault:** Step 1 of building the deck, four lines below, sets every heat-up card aside. "Typically more powerful" rules nothing.

**Replacement:**

delete

### K6 · 10_manuscript_chapter_18_campaign_play.md · §§18.5 Encounter Rewards · polish

**Now:** (1) "- Every soul reward is one lower than in the standard game.\n- A *reset* encounter is fought again or skipped as in the standard game (see §7.5).\n"  (2) "Each reward is paid in *souls* to each character.\n\n"

**Fault:** The table gives every reward in full, and its first column is headed "Souls for each character". §18.1 already says that a campaign is played as the standard game except as the chapter states, so the second bullet is not needed.

**Replacement:**

(1) delete (2) delete

### K7 · 10_manuscript_chapter_17_boss_special_rules.md · §§17.7 Tomb of Giants · polish

**Now:** The Black Knight and Gravelord Nito are played from their cards, special abilities included. Their encounter levels are in Appendix A.

**Fault:** §17.1 says that every boss is played from its cards and that a boss not named has no rule of its own. §6.5 step 2 gives the place of the levels at the moment they are needed.

**Replacement:**

delete

### K8 · 10_manuscript_chapter_17_boss_special_rules.md · §§17.10 Heavy Knight and Crossbreed Priscilla · polish

**Now:** (1) "### Heavy Knight and Crossbreed Priscilla"  (2) "The Heavy Knight and Crossbreed Priscilla, of Painted World of Ariamis, are played from their cards, special abilities included. Their encounter levels are in Appendix A."

**Fault:** The same repeat as in §17.7. The Heavy Knight then has no rule in the section that names it.

**Replacement:**

(1) ### Crossbreed Priscilla  (2) delete

### K9 · 10_manuscript_chapter_09_enemy_turn.md · §§9.1 Overview · polish

**Now:** Each round of an encounter begins with every enemy model taking a turn, highest *threat* first (see §7.5). The characters then take theirs.

**Fault:** §7.5 Encounter Turn Order owns this and states it in full with its ties. The section reads well from "A non-boss enemy follows the behaviour icons on its data card."

**Replacement:**

delete

### K10 · 10_manuscript_chapter_10_character_turn.md · §§10.3 Character Attacks, Shaft and Repeat · polish

**Now:** (1) "Many weapons simply deal damage. Some have special abilities"  (2) " This is a rapid flurry of blows, as from an agile sword or a repeating crossbow."  (3) "Bows, polearms and other unwieldy weapons are hard to use at close quarters. "

**Fault:** Description beside icons that the rule already explains. If the author wants to keep one line of colour, keep (3).

**Replacement:**

(1) Some weapons have special abilities  (2) delete  (3) delete

### K11 · 10_manuscript_chapter_11_returning_to_the_bonfire.md · §§11.1 The Bonfire · polish

**Now:** (1) "- The characters set out from the bonfire at the start of the game and again after every *rest*.\n"  (2) "- Each character pays the Firekeeper and Andre with their own souls.\n"

**Fault:** (1) is §7.5 (the party starts from the tile closest to the bonfire) and §11.5. (2) is §7.6: each character tracks their own souls, and souls cannot be given to another character.

**Replacement:**

(1) delete (2) keep: "- Each character pays the Firekeeper and Andre with their own souls."

### K12 · 10_manuscript_chapter_11_returning_to_the_bonfire.md · §§11.4 Shop Rules · polish

**Now:** (1) "- The cards of the *shop* lie face up. The *tier one* shop is open from the start of the game and the *tier two* shop from the defeat of the *mini-boss* (see §6.3)."  (2) "- A card bought is not replaced until the shops are restocked (see §6.3).\n"  (3) "returns to the tier one shop"

**Fault:** §6.3 says that the tier two shop is empty until the mini-boss falls and that the shops are restocked at no other time. Both rules stand twice.

**Replacement:**

(1) - The cards of the *shop* lie face up (see §6.3).  (2) delete  (3) returns to the *tier one* shop

### K13 · 10_manuscript_chapter_04_equipment.md · §§4.1 Equipment Cards and §4.2 Upgrades · polish

**Now:** (1) "Each equipment card lists four stat requirements. A character"  (2) "The attack options are the attacks and special effects the card offers during an encounter. Each line on the card is a separate attack option that the character may use as their *major action* (see §10.3)."  (3) "- Upgrades are fitted to equipment only by Blacksmith Andre (see §11.4).\n- A card holds no more upgrades than it has upgrade slots.\n"

**Fault:** (1) repeats item 6 of the list above it. (2) says one thing in two sentences. (3) The slot limit is stated three times: in §4.1 ("The upgrade slots show how many upgrade cards may be fitted"), here, and in §11.4 ("only where the equipment has a free upgrade slot").

**Replacement:**

(1) A character (2) Each line of the attack options is a separate attack or special effect, used as part of the character's *major action* (see §10.3). (3) no change: both bullets stay

### K14 · 10_manuscript_chapter_07_gameplay.md · §§7.7 Treasure Rewards, last two bullets · polish

**Now:** - With the Explorers expansion, a *chest* may hide a *mimic*. Before it recovers or collects any reward, the party decides whether to open the chest (see §13).
- With the Iron Keep expansion, a *crystal lizard* killed during the encounter gives *Titanite* (see §14).

**Fault:** Both repeat the opening of §13 and the third bullet of §14. The first is also in the wrong place: it governs what happens before the steps of §7.5, which the reader has finished by §7.7.

**Replacement:**

delete

### K15 · 10_manuscript_chapter_07_gameplay.md · §§7.6 Souls · polish

**Now:** (1) "- Every soul reward is paid in full to each character.\n"  (2) "- When the party later clears that encounter, each character takes their own souls back.\n"  (3) "- When a boss is defeated, dropped souls on any tile go back to their owners at once (see §16.5)."

**Fault:** (1) is the heading of the table below it, "Souls for each character". (2) and (3) are two cases of one rule, and each is also a step of its own list (§7.5, §16.5).

**Replacement:**

(1) delete (2) delete (3) - Dropped souls go back to their owners when the party clears the encounter where they lie or defeats a boss (see §7.5, §16.5).

### K16 · 10_manuscript_chapter_06_setup.md · §§6.6 Setup After the Mini-Boss, step 11 · polish

**Now:** 11. Place all character models on the bonfire tile. The party sets out again from the encounter tile nearest the bonfire tile.

**Fault:** The rest that comes before this setup placed the models there (§11.2 step 1), and the road is always walked from the tile closest to the bonfire (§7.5, §11.5).

**Replacement:**

delete

### K17 · 10_manuscript_chapter_05_tiles_and_nodes.md · §§5.5 Barrels · polish

**Now:** - No model may move onto a node containing a *barrel* {{icon:ast-0013-barrel}} except by a dodge or a push.
- Models may dodge or be pushed onto a node containing a barrel. The barrel is then destroyed and its token removed.

**Fault:** The two bullets give one rule from both sides.

**Replacement:**

- A model enters a node containing a *barrel* {{icon:ast-0013-barrel}} only by a dodge or a push. The barrel is then destroyed and its token removed.

### K18 · 10_manuscript_chapter_08_combat_basics.md · §§8.5 Conditions · polish

**Now:** (1) "- A model holds at most one *bleed* {{icon:ast-0063-bleed}} token.\n- If a second bleed token"  (2) "- A model holds at most one frostbite token.\n"  (3) "- A model holds at most one stagger token.\n"  (4) "- A model holds at most one *calamity* token.\n- Calamity reduces"  (5) "- A model holds at most one *corrosion* token.\n- Corrosion reduces"  (6) "on an enemy's base or on a character's dashboard.\n"

**Fault:** One limit is written five times. Said once in the introduction, with poison as its exception, it is also easier to learn.

**Replacement:**

(1) - If a second *bleed* {{icon:ast-0063-bleed}} token  (2) delete  (3) delete  (4) - *Calamity* reduces  (5) - *Corrosion* reduces  (6) on an enemy's base or on a character's dashboard. A model holds at most one token of each condition except *poison*.

### K19 · 12_glossary.md · §§21 Boss treasure · polish

**Now:** A treasure card that belongs to one mini-boss, main-boss or mega-boss, marked with that boss's silhouette over an orange light (see §6.2).

**Fault:** The mark is the table of §6.2, to which the entry points.

**Replacement:**

A treasure card that belongs to one boss (see §6.2).

### K20 · 12_glossary.md · §§21 Transposed treasure · polish

**Now:** A treasure card marked with a blue light and a white class emblem; every such card belongs to tier two (see §6.2).

**Fault:** It repeats the row of the table in §6.2.

**Replacement:**

A tier two treasure card that bears a class emblem (see §6.2).

### K21 · 12_glossary.md · §§21 Chest · polish

**Now:** A terrain piece that no model may enter, with a treasure card under it for clearing the encounter (see §5.5).

**Fault:** The rule on entering a chest's node is restated in place of being pointed to.

**Replacement:**

A terrain piece with a treasure card under it (see §5.5).

### K22 · 12_glossary.md · §§21 Failed · polish

**Now:** Said of an encounter that the party has lost because two characters have died in it, or its last character has (see §7.5).

**Fault:** The whole rule of §7.5 stands in the entry that points to it.

**Replacement:**

Said of an encounter that the party has lost by its characters' deaths (see §7.5).

### K23 · 12_glossary.md · §§21 Heat-up · polish

**Now:** The change in a boss whose health first falls to its heat-up point or below: a heat-up card joins its behaviour deck before it next draws (see §15.5).

**Fault:** It restates the trigger, the effect and the timing of §15.5, and is untrue for the several bosses whose heat-up replaces the deck (§17).

**Replacement:**

The change in a boss, most often to its behaviour deck, when its health falls to its heat-up point (see §15.5).

### K24 · 10_manuscript_chapter_23_appendices.md · §Appendix A, Enemy Data Cards (the producer's option) · polish

**Now:** | Enemy | Set | Threat | Health | Block | Resist |
|---|---|---|---|---|---|
| Giant Skeleton Archer | ToG | 1 | 5 | 1 | 1 |
| Giant Skeleton Soldier | ToG | 2 | 5 | 1 | 1 |
| Necromancer | ToG | 7 | 5 | 1 | 2 |
| Skeleton Archer | ToG | 3 | 1 | 1 | 1 |
| Skeleton Beast | ToG | 6 | 5 | 2 | 2 |
| Skeleton Soldier | ToG | 5 | 1 | 2 | 1 |
| Bonewheel Skeleton | PWA | 7 | 1 | 1 | 1 |
| Crow Demon | PWA | 9 | 5 | 1 | 2 |
| Engorged Zombie | PWA | 8 | 1 | 2 | 2 |
| Phalanx | PWA | 4 | 5 | 1 | 1 |
| Phalanx Hollow | PWA | 4 | 1 | 1 | 1 |
| Snow Rat | PWA | 1 | 1 | 0 | 1 |

**Fault:** The sentence above the table says that these enemies are played from their printed data cards, and the table then copies four values off those cards. It leaves out range, dodge difficulty and behaviour, so nobody can play from it. No other set's enemies are tabled. The table is a remnant of the time when the appendix listed revised cards.

**Replacement:**

delete

### P1 · engine.py · §line 322, Fight._defend; book §5.4 · major

**Now:** if not src.boss and rng.random() < pol.evade: return False

**Fault:** At skill 1.0 the players avoid 60% of every ordinary enemy's attacks 'by positioning finer than a node', attacks of unlimited range included. Under §5.4 such an attack reaches any model in the encounter, and terrain and models do not block it, so position cannot avoid it. The Crossbow Hollow and Silver Knight Greatbowman (core), the Alonne Bow Knight and other archers are therefore played far too softly. This raises the win rate a great deal, and unevenly between encounter cards. The proof that the table lands at 50 to 70 rests on it.

**Replacement:**

Add to the workshop: "The simulator lets three in five ordinary attacks miss by position, attacks of unlimited range included, though by §5.4 position cannot avoid those. The share was set so that the printed 2017 game is won about half the time, and it stands for all the play the model leaves out. With such attacks never avoided and the share for the others raised to 0.9, the printed game is won 41 / 50 / 71 / 47 and the settled rules about 42 / 42 / 45 / 50 on the core box. The absolute win rate is therefore uncertain by some ten to twenty points; the comparison between rules is firmer."

### P2 · 10_manuscript_chapter_17_boss_special_rules.md · §§17.2 Twin Gargoyles · minor

**Now:** Where a campaign *section* lists the Twin Gargoyles, two Gargoyles are fought one after the other as one mini-boss encounter.

**Fault:** The first boss of The First Journey is a wall for a lone character. After only three encounters at campaign rewards the character must take 52 health off a boss on one endurance bar, one estus flask and one heroic action. A second failure in a row there loses the souls dropped by the first, and with no shortcut every new attempt begins with 3 damage from skipping the road. A pair feels the same thing more mildly.

**Replacement:**

§17.2: "Where a campaign *section* lists the Twin Gargoyles, two Gargoyles are fought one after the other as one mini-boss encounter; a character adventuring alone fights only one. The one model and health dial serve for both." §19, opening: replace "Where a section lists the Twin Gargoyles, two are fought (see §17.2)." with "The Twin Gargoyles have a rule of their own (see §17.2)."

### P3 · 10_manuscript_chapter_18_campaign_play.md · §§18.7 · minor

**Now:** The bonfire ascetic is burnt once in a campaign, while the party *rests* at the *bonfire*.

**Fault:** This reads as something the party has to do, and does not say when. §18.6 says the party 'may also burn' it. A table that takes §18.7 as an order pays 16 souls and gives every enemy +1 damage in return for tier two cards it can seldom equip: most common tier two cards ask for 25 or more in a stat, which costs 12 to 28 souls to reach at campaign prices. The price and the damage are decided and are not questioned here.

**Replacement:**

- The party may burn the bonfire ascetic once in a campaign, while it *rests* at the *bonfire*.

### P5 · engine.py · §line 798, Fight.strike; book §15.6 · polish

**Now:** if (f.boss and f.weak and not f.veil and o['range'] <= 1 and o['dice'])

**Fault:** The extra die for a weak arc is given only to attacks of range 0 or 1. §15.6 gives it to any attack made from a weak arc, and every node of the tile lies in an arc. This lowers the figures of bows and long-range spells against bosses.

**Replacement:**

            dice = o['dice'] + (('u' if 'weak_blue' in tr else 'b') if (f.boss and f.weak and not f.veil and o['dice']) else '')

### P6 · characters.py · §line 199; book §4.2, §10.1 · polish

**Now:** if _i['type'] == 'upgrade': _i['up'] = text_traits(_i) or None

**Fault:** Crystal Magic Weapon, Carthus Flame Arc and Faron Flashsword are fitted by Andre for good, like gems. §4.2 says Andre does not fit them: each is cast as a major action, from a weapon slot or a catalyst, and lasts one encounter. This raises the win rate with every set in play; the core box holds none of them.

**Replacement:**

    if _i['type'] == 'upgrade': _i['up'] = None if _base(_i['name']) in ('Crystal Magic Weapon', 'Carthus Flame Arc', 'Cathus Flame Arc', 'Faron Flashsword') else text_traits(_i) or None      # 4.2: a spell upgrade is cast in the encounter, not fitted; not played

### P7 · engine.py · §line 1226, Fight.run; book §16.1 · polish

**Now:** c = self.party[self.turn_i % self.seats]; self.turn_i += 1

**Fault:** Against a boss the characters act in fixed seat order. §16.1 lets the party choose the order each round, so that a badly hurt character can drink before the boss acts again. This lowers the win rate of parties slightly, if at all.

**Replacement:**

No change to the code is needed. Add to the list of what the simulator does not play: "Against a boss the characters act in seat order. Letting the most hurt act first changes no figure by more than a point."

### P8 · engine.py · §lines 1004 and 1020, Fight.char_turn; book §10.1 · polish

**Now:** else: self.end_turn(c); return                           # a major action: the turn ends

**Fault:** A character who drinks estus or uses an ember ends the turn on the spot. §10.1 leaves the free walk, so the character may still step out of reach. This lowers the win rate slightly, if at all.

**Replacement:**

            else:                                        # a major action: the free walk is left
                if pol.kite and not self.is_boss and self.foes_alive(): self.reposition(c, 0, walk_free=True)
                self.end_turn(c); return

Make the same change on line 1004 for the ember.

### P9 · characters.py · §Economy.equip; book §11.4 · polish

**Now:** else: c.bag.append(old)                     # starting equipment is kept too: it can be taken up again, never sold

**Fault:** A gem or ring fitted to a card later laid aside comes back only when that card is sold. Starting equipment is never sold, so a ring fitted to starting armour is lost once better armour is worn. §11.4 lets Andre remove any upgrade but Titanite at no cost. This lowers the win rate slightly, if at all.

**Replacement:**

            else:
                c.bag.append(old)                       # starting equipment is kept too: it can be taken up again, never sold
                ups = c.up_cards.get(old['name'], [])   # 11.4: Andre takes off any upgrade but Titanite
                off = [u for u in ups if 'Titanite' not in u['name']]
                if off:
                    keep = [u for u in ups if 'Titanite' in u['name']]; c.up_cards[old['name']] = keep
                    c.plus[old['name']] = tuple(t for u in keep for t in up_of(u, self.r)); c.bag.extend(off)
