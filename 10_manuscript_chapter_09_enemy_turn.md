# 9. Enemy Turn

## 9.1 Overview

A non-boss enemy follows the behaviour icons on its *data card*. A boss follows the icons on its *behaviour card* instead.

- Resolve the icons from left to right.
- Skip an icon that has no target or cannot otherwise be carried out, and go on to the next.
- If the data card shows the *repeat* icon {{icon:ast-0061-repeat-behaviour-or-attack}}, resolve all of the enemy's icons the number of times shown.
- The turn ends once every icon has been resolved.

An enemy placed on the tile during the enemies' turns takes no turn until the enemies next act.

## 9.2 Enemy Movement

The movement icon {{icon:ast-0033-enemy-movement-composite-symbol}} shows how an enemy moves. Smaller icons around it modify the movement, so that different enemies move towards or away from characters in different patterns and at different speeds.

- An arrow pointing up moves the enemy towards the target character. An arrow pointing down moves it away from the target character.
- The number in the arrow is how many *nodes* the enemy moves in that direction.
- The small icon at the top right gives the target character: a skull {{icon:ast-0033-aggro-target-skull}} for the character with the *aggro* token, a ring {{icon:ast-0032-target-nearest-character}} for the nearest character.

Movement follows these rules.

- **Nearest character.** Find the nearest character at the start of the movement, not at each node. If several are tied, the target is the one with the aggro token. If none of them holds it, the target is the one with the highest *threat*.
- **Choice of node.** An enemy takes the shortest way to its target through nodes it may enter (see §5.5), and does not move if there is none. When two nodes take it equally close to where it is going, the players choose which it enters.
- **Already there.** An enemy does not move towards a character whose node it shares, unless the movement is a *push-move*: that one first clears the enemy's own node (see §8.4).
- **Moving away.** Each node the enemy enters must be further from the character than the node it leaves. If there is none, it stays.

### Push-Move

If the movement icon includes the *push* icon {{icon:ast-0058-push-affected-enemies}}, the movement is a push-move and pushes characters out of the enemy's way (see §8.4).

If the push icon includes a number {{icon:ast-0031-push-with-damage-satellite-glyph}}, the push-move is also a physical attack with that number as its attack value.

- It attacks each character it pushes, whether from the enemy's own node or from a node the enemy enters.
- The character defends before being pushed, and a successful *dodge* avoids the push.
- It attacks each character once only, however many nodes the movement covers. If the enemy then enters the node of a character it has already attacked, that character is pushed without a second attack, even after a dodge.

### Leap

Some enemies of Tomb of Giants and Painted World of Ariamis leap. An enemy whose movement icon shows the *leap* icon {{icon:ast-0033-leap}} in place of a number is placed on its target's node, however far away the target is. If the leap is also a push-move, it pushes and attacks the characters on that node only.

## 9.3 Enemy Attacks

The attack icon {{icon:ast-0037-enemy-attack-composite-symbol}} shows the attack an enemy makes. Crossed swords mark a physical attack, and four flames round a white circle {{icon:ast-0042-deal-magical-damage}} mark a magical attack. The number in the centre of the icon is the attack value. Smaller icons beside it modify the attack.

- A skull or a ring gives the target, as it does for movement (see §9.2). If the target is beyond the enemy's *range*, the attack is skipped.
- The *area-of-effect* icon {{icon:ast-0054-node-attack}} makes a node attack, which targets every character on the target's *node*. Each defends separately.
- The *push* icon {{icon:ast-0058-push-affected-enemies}} makes a *push-attack* (see §8.4).
- A *condition* icon {{icon:ast-0063-bleed}} {{icon:ast-0065-poison}} {{icon:ast-0064-frostbite}} {{icon:ast-0066-stagger}} marks each character hit with the matching condition token (see §8.5).

A character attacked by an enemy must choose a defence: *block* or *resist*, *dodge*, or *parry*. Only an attack that shows an attack value can be dodged or parried.

When the character is hit, resolve the attack in this order.

1. Place the damage.
2. Resolve the push.
3. Place the condition token.

An attack on several characters is resolved for one character at a time. If the attacker dies, the rest of that attack and of its turn is not resolved. Wherever several things happen at once and no rule gives their order, the players choose it.

*Example.* In a game with two characters, a Hollow Soldier stands one node from the Assassin and two from the Warrior. Its card has a range of 0 and shows a movement of 1 towards the nearest character, then a physical attack of 4 on the nearest character. The Hollow Soldier moves onto the Assassin's node. It then attacks the Assassin for 5: the 4 on the card and 1 for a party of two (see §8.3). Had the Assassin also been two nodes away, the Hollow Soldier would have moved one node, found nobody within range and skipped the attack.

### Resurrect

The Necromancer of Tomb of Giants shows the Resurrect icon {{icon:ast-0199-raise-skeleton}}. At the end of each of its turns, place a Skeleton Soldier on the enemy *spawn node* closest to the Necromancer; the players choose between nodes equally close. If all three Skeleton Soldier models are on the tile, nothing is placed. A Skeleton Soldier placed this way must be killed like any other before the encounter is *cleared*. A card of Gravelord Nito shows the same icon (see §17.9). The Black Hollow Mage's Raise Skeleton icon is explained with its boss (see §17.12).

## 9.4 Block and Resist

- *Block* dice {{icon:ast-0048-block}} are used against physical attacks. *Resist* dice {{icon:ast-0050-resist}} are used against magical attacks.
- Roll every die of that type shown on the character's *equipped* cards.
- Keep the two highest results and add any fixed modifiers. Further dice are ignored, but a die added by a *heroic action* is added to those two.
- The damage is the attack value less that sum. The character places that many damage cubes on the *endurance bar* (see §3.4).
- If the sum equals or exceeds the attack value, the character takes no damage.

## 9.5 Dodge

- A *dodge* costs one *stamina*.
- Roll the dodge dice {{icon:ast-0062-dodge}} shown on the character's *equipped* cards against the attacker's *dodge difficulty*.
- Before rolling, the character may spend two more stamina to add one die, even if their cards show none. A dodge is never rolled with more than four dice.
- Against a dodge difficulty of zero the dodge succeeds without a roll and needs no dodge dice.

The dodge result is the number of dodge icons rolled. If it equals or exceeds the dodge difficulty, the attack does not hit.

- No damage is taken.
- No *condition* is applied.
- No *push* is applied.
- The character must move to an adjacent *node* of the player's choice. A *heroic action* that answers a dodge may be used before this step.

If the dodge result is less than the dodge difficulty, the attack hits.

- The character rolls only the *block* {{icon:ast-0048-block}} or *resist* {{icon:ast-0050-resist}} dice of the armour card and its *upgrades*. The dice of weapons, shields and *spells* are left out.
- Keep the two highest results and work out the damage as for a block or resist (see §9.4).

*Example.* In a game with two characters, a Hollow Soldier with a dodge difficulty of 1 attacks the Assassin for 5. The Assassin's armour shows one dodge die and one block die, and the Target Shield shows another dodge die. The Assassin places one stamina cube and rolls a result of 1 on the two dodge dice: the attack does not hit, and the Assassin steps to an adjacent node. On a result of 0 the Assassin rolls the armour's one block die and suffers 5 damage less the result.

## 9.6 Parry and Riposte

A character may *parry* an attack only when all of these hold.

- The character has a weapon or shield in the left weapon slot and is not wielding that card *two-handed* (see §10.4).
- The attacker is on the character's *node*.
- The attacker is not a boss.
- The attack is not a *push-attack*, a *push-move* or a node attack.

A parry is paid for and rolled as a *dodge* (see §9.5), but it always needs a result of at least 1. A card that forbids its wearer to dodge does not forbid a parry.

If the result equals or exceeds the attacker's *dodge difficulty* {{icon:ast-0062-dodge}}, the attack is parried.

- No damage is taken.
- No *condition* is applied.
- Place a *stagger* token {{icon:ast-0066-stagger}} on the attacker's base.
- The character may at once make a *riposte* out of turn: one attack option of the weapon in the right weapon slot against that attacker, paying its *stamina* cost. The attacker is already staggered when the riposte is rolled.

Otherwise the parry fails.

- The character suffers the full attack value as damage. No dice are rolled.
- Place a stagger token on the character's dashboard.

*Example.* In a game with two characters, a Hollow Soldier with a dodge difficulty of 1 attacks the Warrior for 5 from the Warrior's own node. The Warrior carries the Round Shield in the left weapon slot and the Battle Axe in the right, and wears armour that shows one dodge die. The Warrior places one stamina cube and rolls a dodge result of 1: the attack is parried and the Hollow Soldier is staggered. The Warrior then ripostes with the Battle Axe's attack option that costs no stamina. On a result of 0 the Warrior suffers 5 damage and is staggered.
