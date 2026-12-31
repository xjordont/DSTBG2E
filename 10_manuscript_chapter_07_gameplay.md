# 7. Gameplay

## 7.1 Objective and Loss Conditions

- The players win when the final boss is defeated. The victory is shared.
- The final boss is the *main-boss*, or the *mega-boss* if the party chose one at setup.
- A player versus player (PvP) encounter is fought after every boss if two or more characters can take part (see §20).
- The players lose if the party must *rest*, because an encounter is *failed* or every character is *lost* (see §7.2), and it has no *spark* to spend.

## 7.2 Death and Hollowing

- A character who dies is removed from the encounter and takes no further turns in it.
  - The character keeps their *souls*.
  - Remove the *ember* token from the dashboard, if present.
  - Place the character model on its side next to the *bonfire*.
  - If the character held the *aggro* token, it passes to the living character with the highest *threat*.
- If the encounter is *cleared*, or a card ends it, the characters who died in it return *hollow* (see §7.5).
  - Hollow cubes are removed by a *rest* at the bonfire or by an ember.
- A hollow character who dies is *lost*: out of play until the party next rests at the bonfire.
  - A lost character still gains the souls of every reward.
  - A lost character suffers no damage when an encounter is skipped.
  - If every character is lost, the party must rest at once.

## 7.3 Embering

- A character discards an *ember* card to become *embered* (see §4.4).
  - Remove all damage cubes.
  - Remove all *hollow* cubes.
  - Place the ember token on the character's dashboard.
- While a character is embered:
  - If the character suffers three or more damage from one attack, reduce that damage by one.
  - With the Phantoms expansion, the character may call a *summon* before a boss encounter (see §12.1) and provokes *invaders* (see §12.2).
- The ember token stays on the dashboard until the character dies.
- When a boss is defeated, every character becomes embered without discarding a card: place the token and remove no cubes.

## 7.4 Sparks

- The party begins with *sparks* equal to five less the number of characters.
- Each boss defeated adds one spark.
- Sparks cannot be gained by any other means, unless an *event card* gives one.
- A *rest* at the *bonfire* costs one spark (see §11.2).

## 7.5 Encounters

### Encounter Start

The party fights the encounters in order, from the tile closest to the *bonfire* towards the boss tile. It may skip one that it has *cleared* before. To begin an encounter:

1. The characters enter the tile by placing their models on its *entry nodes* (see §5.1). No more than three characters may start on the same *node*.
2. Reveal the tile's *encounter card*. With the Phantoms expansion, flip the tile's *invader* token first (see §12.2).
3. With the Events Expansion II, reveal the tile's *event card*.
4. Place the enemy models on the *spawn nodes* {{icon:ast-0006-primary-spawn-node}} and the terrain on the *terrain nodes* {{icon:ast-0014-primary-terrain-node}} that the encounter card shows. Each icon on the card matches the icon printed on a node of the tile. Deal *trap* tokens to a trapped encounter that has none yet (see §5.5).
5. Place one face-down treasure card under each *chest* {{icon:ast-0009-treasure-chest}} placed for the first time. Draw from the *tier one* treasure deck before the *mini-boss* is defeated and from the *tier two* treasure deck afterwards.
6. Place the *aggro* token on the character with the highest *threat* {{icon:ast-0059-taunt}}. The party settles a tie.

### Encounter Turn Order

An encounter is fought in rounds.

1. Each enemy model takes a turn, one by one, in descending threat order.
   - If several enemies share a threat value, the one closest to a character takes its turn first.
   - If those enemies are equally close, the one with the most wounds takes its turn first.
   - If they are still tied, the players decide.
2. Each character takes a turn, in any order the party chooses each round.
3. Rounds continue until every enemy model is dead or the encounter is *failed*.

Whenever a character deals damage, the aggro token passes to that character; damage from a trap or a *condition* does not move it. If no character deals damage, it stays where it is.

A boss takes a turn before each character's turn; a *summon* and an invader take one after it (see §16.1, §12.1, §12.2).

### Encounter Resolution

An encounter ends the moment it is cleared or failed: no further action or turn is taken.

- It is cleared when every enemy model has been killed.
- It is failed when two characters have died in it, or when its last character dies. If the last enemy dies at the same moment, it is cleared instead.

**Cleared.** Carry out these steps in order. With the Explorers expansion, an unopened chest is settled first (see §13).

1. Each character takes back their dropped *souls* (see §7.6).
2. Each character gains the soul reward for the encounter's level, those who died in the encounter included.
3. On a first clear, the party takes the treasure cards dealt to the tile. They lie there until the encounter is cleared for the first time. A later clear gives no treasure.
4. The party takes the treasure card under each chest it opens (see §5.5).
5. The party may look at one hidden card if the tile holds a *gravestone* (see §5.5).
6. Mark the encounter card with a black cube.
7. The characters recover.

**Failed.** Carry out these steps in order.

1. Place every character's souls on the tile (see §7.6).
2. The party gains no souls and no treasure.
3. Flip the encounter card face down and remove its black cube, if it has one. After a first clear, every clear is a later one.
4. The party must spend a *spark* and *rest* at the bonfire.

**Ended by a card.** An encounter that a card ends, as Homeward Bone does, is neither cleared nor failed. Nothing is gained, no souls are dropped and no spark is spent. The characters recover and return to the bonfire tile without resting. The encounter is *reset* (see §11.5), and a boss is set up afresh. The party goes straight back to it when it sets out again.

### Encounter Recovery

When an encounter is cleared, or a card ends it, the characters recover.

- For each character who survived it:
  - Remove all *stamina* cubes.
  - Remove all *condition* tokens.
  - No damage is healed.
- Each character who died in it and is not *lost* returns *hollow*.
  - Place the character model upright with the surviving characters.
  - Remove all damage cubes, stamina cubes and condition tokens.
  - Place two hollow cubes on the *endurance bar* (see §3.4).
- *Estus flask*, *luck* and *heroic action* tokens are not restored.
- The hollow cubes of a character who was already hollow stay.

After a cleared encounter the party goes on to the next tile. It may first visit Blacksmith Andre (see §11.4). It may rest at the bonfire instead, and then sets out again from the first tile (see §11.2, §11.5).

### Skipping an Encounter

A reset encounter that has been cleared before carries a black cube on its encounter card. The party may fight it again, any number of times over the game, or skip it.

- To skip it, each character suffers one damage and the party passes through to the next tile. A skipped encounter gives no souls and no treasure.
- Several encounters may be skipped one after another, each at the same cost.
- The party cannot skip while any character who is not lost has a full endurance bar.
- A failed encounter cannot be skipped. Once reset, it must be fought.

## 7.6 Souls

- Each character tracks their own *souls* by placing soul tokens on their dashboard. A written tally serves as well, for souls held and souls dropped.
- Souls cannot be given to another character.
- When an encounter is *failed*, every character's souls are dropped on that tile, each character's in a separate pile.
- If the party fails an encounter where dropped souls already lie, those souls are lost before the new ones are placed.
- Dropped souls go back to their owners when the party clears the encounter where they lie or defeats a boss (see §7.5, §16.5).

### Soul Reward Table

| Souls for each character | First clear | Later clear |
|---|---|---|
| Level 1 encounter | 3 | 1 |
| Level 2 encounter | 4 | 2 |
| Level 3 encounter | 5 | 3 |

- A Level 4 encounter and a boss give six souls.
- A standard *invader* gives three souls and an advanced invader four, in addition to the encounter's reward.

## 7.7 Treasure Rewards

- The party decides which character takes each treasure card it gains. If it cannot agree, the character holding the *aggro* token decides. This holds for every choice the book gives to the party.
- A treasure card goes into the *inventory* of the character who takes it.
- Souls or treasure that a character's *equipped* card adds to a reward go to that character, and the treasure on a first clear only. The treasure deck it names is that of the current tier.

## 7.8 Event Cards

The Events Expansion II (see §2.6) is in play if the party owns it. Its cards are used as printed, but for five whose text is changed in the print-and-play file kept with this book: Fatal Gaffe, Propitious Cartographer, Reinforcements, Undead Settlement and Vitiated Boon.

- Reveal a tile's event card each time the party enters the tile, and resolve it as its text says. It lasts for that encounter unless the card gives another end.
- Read a node diagram with the foot of the card towards the entry nodes. Enemies that a card adds without naming a node go on spawn nodes the players choose.
- Discard and replace a card that calls for an invader or a *mimic* if the party lacks the Phantoms or the Explorers expansion.

When the encounters are reset:

1. Gather every revealed event card.
2. Set aside each card with the discard icon {{icon:ast-0200-discard}} until a boss is defeated.
3. Shuffle the others into the decks of their levels.
4. Deal a new card face down to each encounter whose card was revealed, unless it has ever been *cleared*.

### Trap Cards

In each encounter, a trap card takes the place of the first trap token that is flipped and is not blank (see §5.5).

1. Draw the top trap card and lay it with its foot towards the *entry nodes*.
2. The card hits every model on a node it marks, enemies included, with the damage and dodge difficulty it gives for the encounter's level, or for Level 3 in a Level 4 encounter.
3. A character may dodge, and one who dodges stays on the node. A character who does not dodge, or whose dodge fails, blocks or resists with the armour card and its *upgrades* alone. An enemy subtracts its block or resist.
4. Each model hit takes the *condition* the card shows or, if the card shows a push, is pushed to an adjacent node of the players' choice.
5. Shuffle the card back into the trap deck.

Some cards need a further rule.

- **Costs and rewards.** A card's cost in *souls* is paid by one character; its reward in souls goes to each. A party is defeated, or perishes, when it has *failed* the encounter.
- **Any entry node** on a card is any *basic node* along a wall that has a doorway.
- **Travellers.** Rebirth, Maiden of the Sable Church, Loyal Swindler, Transposition, Draw Out True Strength and The Great Deceiver each bring a traveller to the bonfire. The card stays beside the bonfire tile for the rest of the game. A traveller is visited whenever the party may visit Blacksmith Andre.
- **Yuria** (Maiden of the Sable Church) holds all six Purging Stones and sells no more than four for each boss. She gives the Irreverent Morion Blade as her card says.
- **Patches** (The Great Deceiver) sells the Red Tearstone Ring, Divine Blessing, Great Heal Excerpt and the Horsehoof Ring, and the three Masks once his card allows.
- **Treasure.** The expansion's treasure cards never enter a treasure deck or the *shop*. An inactive boss is one the party did not choose.
- **Hollowing.** A Hollowing card leaves each character's endurance bar no more than the number of spaces it names. A hollow character already has only eight, so only Hollowing III takes one more. Only one applies at a time. A Purging Stone removes that limit, and every hollow cube, from the character who uses it.
- **Reparations** is fought by the rules of player versus player (see §20.2). Dying in it carries no penalty: when it ends, put each character's cards, cubes and tokens back as they stood before it. The encounter is then cleared.
- **Wrong Turn.** Draw the mini-boss from those the party did not choose. It is fought as a boss beside the enemies left, but its fall is not the defeat of a boss (see §16.5). The encounter is cleared when it and every enemy have fallen, and the card then gives its reward.
- **Hidden Wall.** Shuffle the spare *ambush card* with those still face down beside other tiles and deal one to each of the three chests. Afterwards shuffle them all and deal those tiles their cards again.
