# Brief for version 11 (phase 13)

You are one specialist on a small production team finishing a rulebook: *Dark Souls: The Board Game, Second Edition*, an unofficial fan rulebook that replaces the original rulebook and every expansion rulebook. The producer decides; you report. Unless your task says you are the editor of a named file, **edit nothing in the repository** and run no git command.

## Where things are

- The rules: `10_manuscript_chapter_*.md` (one file per chapter) and `12_glossary.md` (chapter 21). `{{icon:…}}` is an inline icon. `(see §N.M)` is a live link.
- The design record: `41_rules_workshop.md` (long: search it with grep, do not read it whole). Section 38 has the settled rules, 42 and 43 the balance and the review rulings, 48 and 49 the design of the pages. Many ideas were tested and rejected there, with reasons. **Search it before proposing any rule change.** Where it and `work/phase12/REWRITE_BRIEF.md` differ, the later workshop section wins.
- Voice and form: section 2 of `work/phase12/REWRITE_BRIEF.md`. Review standard: `work/phase12/REVIEW_RUBRIC.md`.
- Printed card data: `tools/sim/gear.json` (core treasure and starting equipment), `gear_more.json` (2017 expansions), `gear_2022.json` (Tomb of Giants, Painted World), `cards.json` (enemies, bosses, encounters). Each item has its printed `text`, `req` (STR, DEX, INT, FTH), dice, `deck`, `set`. `tools/sim/amendments.json` lists the treasure cards new in the 2022 sets. Further printed facts: `work/phase7/`, `06_final_rulings.md`, sections 23, 26 and 41 of the workshop.
- The simulator: `tools/sim/` (`rules.py` rulesets, `engine.py` a fight, `game.py` a whole game, `test_sim.py` its tests, `cell.py` one line of results for any change to the settled rules).

## Fixed constraints

1. Printed cards, dice, dashboards, tiles, boards and tokens never change. Every rule must work with them exactly as printed. When a rule and a component conflict, the rule changes.
2. Cards are played as printed, by the readings of §4.5. The old table of new weapon requirements and the Revised Treasure table are gone and do not return.
3. Never invent card text, a value or a component count. If the repository cannot confirm a fact, say so.
4. An average table wins 50 to 70 games in a hundred at every party size from 1 to 4, on the core box alone and with every set. No optional rules.
5. British English, in the author's terse voice. The whole manuscript may not pass 28,905 words by `tools/word_budget.py`, and each file has its own ceiling there: text added must be paid for by text cut elsewhere; clarity beats brevity where they conflict.
6. The author's recorded rulings stand unless a fixed constraint overrides them.

## Decided in this phase: do not reopen

- Equipment is swapped only at the start of a character's turn (swapped at any moment, it lifted the win rate to 78 to 91 in a hundred).
- A card that gives 3 stamina "instead of 2" gives 3, in place of the turn's 1.
- The kind of a spell is given by the list in §4.3, which follows the video games (the author's ruling, 29 December 2026). The colour of its art and its stat requirements do not matter.
- The Pursuer heats up (the author's ruling; his data card reads "After heat up, add 1 card to the behavior deck, and increase all damage by +1"). None of his thirteen behaviour cards bears the heat-up symbol, so the card added is one of the five not dealt.
- Combat Versatility, the Deprived's heroic action, is read as §4.5 gives it (both printed texts supplied by the author).
- The 18 terrain models of Explorers are 17 for the chest, gravestone and barrel tokens and one bonfire.
- A parry is paid for and rolled as a dodge and always needs a result of at least 1.
- The bonfire ascetic costs 16 souls and adds 1 to attack damage; the doubling of the additions is for the standard game.
- The author's own rules, kept on purpose: no shortcut by the fog gate in campaigns, cards traded one for one, a red cube on a scaled weapon, one treasure card for the Level 4 encounter, the free heal of a character who stalls the last enemy.

## Severity

- **blocker**: the game cannot be played on, or two rules contradict each other in ordinary play.
- **major**: many tables would stall, guess or play it wrong; or a rule fails against a printed component.
- **minor**: a rare case, or a sentence that can be misread but usually is not.
- **polish**: wording, order, consistency.

A finding names the file, quotes the words at fault, says what goes wrong at the table in a concrete case, and gives the replacement text ready to paste, in the author's voice. Report only what you have checked yourself. Do not pad: a short list of real faults is worth more than a long one.
