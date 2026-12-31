# 10. Character Turn

## 10.1 Turn Order

1. Recover one *stamina* and resolve any effect that acts at the start of a turn. Then, if wished, rearrange the cards in the *back-up slot*, the weapon slots and the armour slot; a slot may be left empty. The *inventory* is closed during an encounter.
2. Take any of the *minor actions*, in any order, before or after the *major action*.
   - *Walk*, once a turn: move to an adjacent *node* at no cost.
   - *Run*: move one further node for each stamina spent.
   - *Heroic action*: carry out the ability on the dashboard and flip the heroic action token to its used side.
3. Take up to one major action.
   - Attack: use one attack option from the left weapon slot, the right, or both.
   - *Rest*: remove all stamina cubes. A character who runs in a turn cannot rest in it, and a character who rests cannot then run.
   - *Drink estus*: remove all damage cubes and flip the *estus flask* token to its used side. Stamina cubes stay.
   - *Ember*: discard an ember card from the back-up slot to become *embered* (see §7.3).
   - Cast an *upgrade* *spell* (see §4.2).

At the end of the turn *poison* is resolved, and *frostbite* and *stagger* tokens are removed (see §8.5).

## 10.2 Character Movement

During an encounter a character moves from *node* to node by a *walk*, a *run*, a *dodge* or a *shift* (see §10.3). Movement is limited by terrain (see §5.5) and by the *node model limit* (see §5.3).

## 10.3 Character Attacks

With the attack action a character may make one attack with the weapon or *spell* in each weapon slot. An attack that a card allows from the *back-up slot* takes the place of one of these. The two attacks are made one after the other, in either order, at the same target or at different ones. Spell attacks are limited further (see §4.3).

To make an attack:

1. Choose an attack option on the *equipped* card and pay its *stamina* cost.
2. Name an enemy within the weapon's *range* as the target.
3. Roll the dice shown on the attack option, then use any reroll available, from the *luck* token (see §3.5) or otherwise.
4. Add up the results and apply any modifiers. This is the attack value.
5. Subtract the enemy's *block* from a physical attack value, or its *resist* from a magical one. Both are printed on its *data card*.
6. Place wound tokens on the enemy's base to the value of the damage left (see §8.2).

All weapons do physical damage. An attack option marked with the magical damage icon {{icon:ast-0052-deal-magical-damage}}, as on certain weapons and most spells, does magical damage instead. An attack on a boss also depends on the *arc* it is made from (see §15.6).

Some weapons have special abilities given in the text on their cards or by icons: the magical damage icon, the *push* icon {{icon:ast-0058-push-affected-enemies}} (see §8.4), the *condition* icons {{icon:ast-0063-bleed}} {{icon:ast-0065-poison}} {{icon:ast-0064-frostbite}} {{icon:ast-0066-stagger}} and the icons below.

*Example.* In a game with two characters, the Warrior shares a *node* with a Hollow Soldier that has 2 health and a block of 1. The Warrior holds the Battle Axe, a one-handed weapon with a range of 0, and nothing in the other weapon slot. The Warrior chooses the attack option that costs no stamina and rolls its two black dice, which show 0 and 2. Wielding the axe *two-handed*, the Warrior rerolls the 0 and gets 2 (see §10.4). The attack value is 4. Less the block of 1, the Hollow Soldier takes 3 wounds, more than its health, and dies.

### Range

Some attack options show a range {{icon:ast-0060-attack-range}} that differs from the range of their weapon. That range replaces the weapon's range for that attack.

### Shift

An attack option with the *shift* icon {{icon:ast-0057-shift}} lets the character move up to the number of nodes shown. A shift icon before the dice icons is used before the target is named, and must end with an enemy within range. One after the dice icons is used after the roll. An icon without a number allows one node. A shift costs no stamina and is separate from the character's *walk* and *run*.

### Area-of-Effect

An attack with the *area-of-effect* icon {{icon:ast-0054-node-attack}} targets every enemy on a single node within range in place of one enemy. Make the attack roll once and compare it with the block or resist of each enemy on the node.

### Shaft

An attack with the *shaft* icon {{icon:ast-0056-shaft}} cannot target a model on the character's own node.

### Repeat

The *repeat* icon {{icon:ast-0061-repeat-behaviour-or-attack}} lets the character use the whole attack option the number of times shown in the circle. The stamina cost is paid once. Each use is rolled separately and may have a different target.

### Aid

Some attack options, as those of a Talisman or a Chime, show no dice. Such an option makes no attack roll: pay its stamina cost and do what the card says. An option that helps characters needs no enemy as its target.

## 10.4 Two-Handed Attacks

An attack with a *two-handed* weapon {{icon:ast-0045-two-handed-weapon}} may reroll any single die after the roll. A one-handed weapon {{icon:ast-0043-one-handed-weapon}} *equipped* with nothing in the other weapon slot is wielded two-handed and gains the same reroll.

## 10.5 Stat Scaling

*Stat scaling* gives a weapon extra damage in the hands of a character whose stats far exceed what it asks for.

- A weapon is scaled while the character's value in the stat of the weapon's highest requirement is ten or more above that requirement.
- If two requirements are tied for highest, either stat qualifies. A weapon with no stat requirement is never scaled.
- Mark a scaled weapon with a red damage cube. Remove the cube when the weapon is no longer scaled.
- Every attack option of a scaled weapon gains +1 to its attack value. There is no further bonus for a higher stat.

*Example.* A weapon asks for 16 STR and 12 DEX. A character with 26 STR marks it with a red damage cube and adds 1 to the attack value of each of its attacks. The character's DEX plays no part.
