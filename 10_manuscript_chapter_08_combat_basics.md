# 8. Combat Basics

## 8.1 Target versus Hit

When a character or an enemy attacks, the model defending against the attack is the attack's target. An attack has a single target unless an icon lets it target every model on a *node* or on several nodes. Characters attack other characters only in a player versus player (PvP) encounter (see §20). Enemies never target other enemies.

A model is hit by an attack so long as the attack was in *range* and the model did not *dodge* or *parry* it. An attack that deals zero damage still hits. A model that is not hit is not *pushed* and receives no *condition* token.

## 8.2 Enemy Data Cards

Each enemy type has a *data card*. It gives what is needed to take that enemy's turn and to resolve a character's attack against it:

1. Name.
2. *Threat* {{icon:ast-0026-threat-level}}. Enemies with higher threat take their turn first.
3. Starting health {{icon:ast-0029-starting-health}}. The damage that kills the enemy in a game with one character (see §8.3).
4. Enemy icon, as {{icon:ast-0008-skeleton-soldier}} for the Skeleton Soldier.
5. Attack *range* {{icon:ast-0060-attack-range}}. The maximum range at which the enemy can attack a character.
6. *Block* {{icon:ast-0028-block-resist-shield}}. Reduces the damage the enemy suffers from physical attacks.
7. *Resist*. Reduces the damage the enemy suffers from magical attacks.
8. *Dodge difficulty* {{icon:ast-0062-dodge}}. How hard the enemy's attacks are to *dodge*.
9. Behaviour icons. The movement icons {{icon:ast-0033-enemy-movement-composite-symbol}} and attack icons {{icon:ast-0037-enemy-attack-composite-symbol}} that determine what the enemy does during its turn.
10. Set symbol.

When an enemy suffers damage, place wound tokens on the base of its model to the value of the damage not prevented by its block or resist. The enemy dies when the value of its wound tokens equals or exceeds its scaled health (see §8.3) and is removed from the tile. If the wound tokens run short, spare red damage cubes serve.

The Phalanx of Painted World of Ariamis has no model of its own. Three Phalanx Hollow models on one *node* stand for it. It moves, attacks, takes wounds and is *pushed* as one enemy, and counts as one model for the *node model limit* (see §5.3).

## 8.3 Scaling

Enemies grow stronger with the number of characters in the game, and stronger again once the *mini-boss* has fallen. Dead and *lost* characters are counted.

| Characters | Sparks | Enemy health | Enemy attack damage |
|---|---|---|---|
| 1 | 4 | as printed | as printed |
| 2 | 3 | +1 | +1 |
| 3 | 2 | +2 | +1 |
| 4 | 1 | +2 | +1 |

- The *sparks* are those the party starts with (see §7.4).
- Once the mini-boss has been defeated, both additions are doubled for the rest of the game. In a campaign they are never doubled; the *bonfire ascetic* adds to attack damage instead (see §18.7).
- The damage is added to the attack value of every enemy attack, and of a *push-move* that shows one (see §9.2).
- The skeletons of Gravelord Nito are scaled, but their additions are never doubled (see §17.9).
- Bosses, the enemies set up with the Executioner's Chariot, *mimics*, *invaders*, *summons* and *crystal lizards* are never scaled.
- Nothing else printed on a *data card* changes.

The play aid kept with this book has a two-sided card with the party's line of this table, before and after the mini-boss falls.

*Example.* With three characters, a Hollow Soldier printed with 1 health and an attack of 4 has 3 health and an attack of 5. Once the mini-boss has fallen it has 5 health and an attack of 6.

## 8.4 Pushing

A push moves a model from its *node* to an adjacent node. Being pushed costs no *stamina*. The *push* icon {{icon:ast-0058-push-affected-enemies}} marks *push-attacks* and *push-moves*.

A boss is pushed only when another boss model moves onto its node. A character cannot push it.

### Push-Attacks

Push each model hit to the adjacent node most directly opposite the attacker.

- That node must be further from the attacker than the model's own. If several are equally opposite, the players choose one.
- If the attacker is on the model's own node, the players choose any adjacent node it can enter.
- The model stays where it is if there is no such node, as against a wall or in a corner, if it cannot enter the node, or if the node already holds three models.

*Example.* An enemy hits the Knight with a push-attack from the node to the Knight's left. The Knight is pushed to the node on the right. Where no node lies directly to the right and the two nodes diagonally to the right are equally opposite the enemy, the players choose between them.

### Push-Moves

Carry out these steps for each node of the movement.

1. Push each character on the enemy's own node to an adjacent node it can enter, chosen by the players.
2. Move the enemy one node in the direction its card gives (see §9.2).
3. Push each character on the node it enters, as by a push-attack made from the node the enemy came from.

## 8.5 Conditions

Some attacks inflict *conditions*. When an attack shows a condition icon, place the matching condition token on each model it hits: on an enemy's base or on a character's dashboard. A model holds at most one token of each condition except *poison*.

A *frostbite* {{icon:ast-0064-frostbite}} or *stagger* {{icon:ast-0066-stagger}} token placed during a model's own turn stays until the end of its next turn, even if the model already held one.

### Bleed

- If a second *bleed* {{icon:ast-0063-bleed}} token would be placed on a model, the model suffers three damage and its bleed token is removed.
- Bleed damage is not reduced by *block*, by *resist* or by an *ember* (see §7.3).
- A bleed token is not removed at the end of a turn. It stays until the end of the encounter.

### Poison

- A model may hold any number of poison {{icon:ast-0065-poison}} tokens.
- At the end of its turn a model suffers one damage for each poison token it holds, then removes one token.
- Poison damage is not reduced by block or resist.
- Poison is not resolved once the last enemy has fallen.

### Frostbite

- A frostbitten character recovers no *stamina* by any means and cannot take the *rest* action.
- Each movement of a frostbitten enemy is one *node* shorter, and a movement cut to nothing is skipped. A *leap* is not shortened.
- The token is removed at the end of the model's turn.

### Stagger

- A staggered character subtracts one from each attack value, each block or resist sum and each *dodge* result; a staggered enemy, from each attack value and from its block, resist and *dodge difficulty*.
- The token is removed at the end of the model's turn.

### Calamity

With the Black Dragon Kalameet expansion:

- *Calamity* {{icon:ast-0196-calamity}} reduces each of a model's block and resist sums and dodge results by one.
- A calamity token stays until the end of the encounter.

### Corrosion

With the Gaping Dragon expansion:

- *Corrosion* {{icon:ast-0197-corrosion}} reduces each of a model's block sums by one.
- A corrosion token stays until the affected character takes damage.
