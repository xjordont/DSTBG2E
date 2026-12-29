# The producer's notes for the art direction (phase 13)

What the pages of version 10 look like to the producer, and what is wanted. A starting point: the art director judges the pages afresh.

## Keep

The parchment leaves, the typography (Cinzel, Libre Caslon Text 8.9/12.2 pt), the calm two columns, the opening paintings shown whole.

## Faults seen

1. Hardly any picture teaches a rule. Movement, range, arcs, pushes, boss facing and the turn order are told in words alone.
2. Tokens, miniatures, dashboards and boards stand in rows at page feet, away from the rules they belong to.
3. Setup, encounters and boss rules are long runs of small text with nothing to steer the eye.
4. Uneven pages: §16.5, chapter 14, several boss pages and the last pages of some appendices are half empty beside packed neighbours.
5. The quick reference (Appendix C) looks like any other page. It should be the easiest page to use at the table.
6. Chapter 2 is a stack of dense lists.
7. The workshop's section 49.4: PDF not tagged; back-cover ground 154 ppi; Sif, Artorias and Guardian Dragon cut at the edge of the source; several bosses without a miniature picture; nine enemies without an icon; quiet feet.

## Figures wanted

Drawn in one consistent style, true to the printed tiles. Tile geometry: 13 nodes in staggered rows of 3, 2, 3, 2, 3. The centre touches eight nodes, a corner three. Two nodes two apart in the same row or the same column ARE adjacent (assets/diagrams/ast-0112-node-adjacency-diagram.png; §5.2).

| Section | Caption |
|---|---|
| §5.2 | **Adjacent nodes.** Every marked node is adjacent to the character's node, the one two rows below included. |
| §3.4 | **The endurance bar.** Above: four stamina cubes, five damage cubes and one free space. Below: a hollow character, with two spaces lost. |
| §7.5 | **An encounter set up.** Each row of the card is one node: its icon, then the models or terrain placed there. A blank disc is empty. The characters start on the *entry nodes*, here along the bottom wall. (The plate ast-0111 may serve; its printed text must not be placed.) |
| §6.5 | **The road to the mini-boss.** The bonfire tile, encounter tiles 1 to 4 and the mini-boss tile. The arrow is the order of play and passes through the doorways. (Grid of three rows of two: bonfire, 1 / 3, 2 / 4, mini-boss.) |
| §8.4 | **Pushes.** Left: a push-attack from an adjacent node. Right: a push-move; the enemy clears its own node, moves, then pushes the characters on the node it enters. |
| §16.3 | **A boss turn.** 1 The boss turns to face the node nearest its target. 2 It moves; the Assassin stays on the node it leaves. 3 It attacks its green arcs: the Knight is attacked, the Assassin is not. (Front and left arcs green.) |
| §9.3 | **An attack icon.** 1 Target. 2 Attack value, on crossed swords for a physical attack. 3 Node attack. 4 Push. |

Also worth judging: range counted on the tile (§5.4), the turn order at a glance (§7.5), a worked defence with dice (§9.5), a scaled weapon (§3), a push by a boss (§15.6).

## Known changes the layout must follow

- Appendices are now A New Treasure Cards and Boss Encounter Levels, B Changes from the Printed Rules, C Quick Reference. `layout/tuning.json` still names the old ones (`ref_chapters`: app-b), as do `tools/build_layout_spec.py`, `layout/art_candidates.json`, `layout/hero_assets.json`, `tools/integrate_chapter.py`.
- §15.5's plate (the Blade Dance card) needs seven numbers: 1 Name. 2 Attack range. 3 Dodge difficulty. 4 Heat-up symbol. 5 Repeat icon. 6 Behaviour icons. 7 Arc diagram. The card does show a repeat icon.
- §4.3 has a new table: kind, catalyst, spells. §4.5 is a new look-up list.
