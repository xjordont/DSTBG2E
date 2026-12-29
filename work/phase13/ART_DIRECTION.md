# Art direction, phase 13

For the layout engineer and the illustrator. It takes version 10 as the base and improves it. The rules text is settled and is not touched here; the colophon's legal line stays as it is.

Chapters 1 to 20 and the appendices were built one at a time, with most of what follows, in a scratch copy of the project with the installed WeasyPrint 70.0. **Where a thing was tried, the text says so. The rest is judgement, to be proved in the trial.** The whole book was not built.

Working models are in the phase's scratchpad, for as long as it exists; the producer has the path. `ad2/dg3.py` is a small drawing library (it builds on `artdir/wp/dg2.py`), `ad2/figs3.py` draws figures F1 to F13 as SVG, `ad2/qr/qr7.py` sets the quick reference on one page. Take the code into the project. Every measure needed is also given here.

Node addresses are (column, row), both counted from 0 at the top left. A node stands where column and row are both even or both odd: 13 nodes, in rows of 3, 2, 3, 2, 3.

---

## 1. The idea

**An old book that teaches like a new one.** The leaves, the faces, the paintings and the calm two columns are right. What the book lacks is signs: a head that is found at a glance, a word in red where the eye should stop, a small drawn plan beside each rule that is about space.

Three moves carry it.

1. **Rubric.** One dark red, used as a scribe used it: for the words and numbers a reader looks for.
2. **Plans.** One drawing style for every tile diagram, in line and tint on the parchment, in vector.
3. **Nothing without a neighbour.** A component is shown beside the rule that uses it or not at all.

### What stays

- The parchment leaves, left and right; page 612 x 792 pt, margins 52 / 46 / 50 / 46, two columns of 252 pt with a 16 pt gutter, foot line at 742.
- Cinzel for heads and labels, Libre Caslon Text for everything read. Body 8.9 / 12.2 pt.
- The chapter banner between knotted rules; the section rule with its knot; running heads; the folio on its rule; the closing ornament.
- The frontispieces, whole, with their corner pieces; two are changed (section 4).
- The example frame, the table style, the glossary, the Icon Reference, the back cover.
- Boss miniatures under their headings, and the mega-boss boards large enough to read. Miniatures keep the colour of their plastic.
- No painting between sections; no crop, stretch or blur, and no file that is itself a crop; nothing enlarged past 150 ppi (greatest width in pt = pixels x 0.48).
- One edition: full colour, for screen and home printing.

---

## 2. Type

| Level | Now | Wanted |
|---|---|---|
| Chapter title | Cinzel Bold 20 | unchanged; two-line titles see below |
| Kicker | 7.4, letter-spaced, `#7A622B` | unchanged |
| Section head, h2 | Cinzel SemiBold 10.4 | **Cinzel Bold 11.8 / 1.18**, tracking .015em, ink; margin 13 above, 5 below; number `#7A622B`; rule and knot unchanged |
| h2 of 34 characters or more | same | class `long`: 10.8, tracking 0 (§2.6 otherwise runs to two lines) |
| Sub-head, h3 | Cinzel SemiBold 8.1, `#3A322B` | **Cinzel Bold 8.7 / 1.2**, tracking .06em, **`#5A4416`**; margin 9 above, 3 below; `long` 8.2 |
| Run-in label | bold ink | **bold `#7A2616`**, same size |
| Body | 8.9 / 12.2, justified, hyphenated | unchanged |
| List and step text | 8.9 / 12.2, justified in part | **flush left, no hyphenation** (`hyphens: manual`) |
| Step numeral | bold, brown-black | **bold `#7A2616`** |
| Bullet | 3.1 gold lozenge | unchanged |
| Chapter intro | italic 10 / 13.8, centred | unchanged; see the rule below |
| Example | 8.5 / 11.6, flush left | unchanged |
| Table | 8.1 / 10.6, head 6.5 capitals | unchanged |
| Caption | italic 7.6 / 10, title bold italic | unchanged |
| Diagram lettering | - | Cinzel SemiBold 6.8 for names, Cinzel Bold 6.8 for arcs |

Tested CSS:

```css
h2 { font: 700 11.8pt/1.18 "Caslon Figures","Cinzel"; letter-spacing: .015em; margin: 13pt 0 5pt 0; }
h3 { font: 700 8.7pt/1.2 "Caslon Figures","Cinzel"; letter-spacing: .06em; margin: 9pt 0 3pt 0; color: #5a4416; }
h3.long { font-size: 8.2pt; }
li, li > p { text-align: left; hyphens: manual; }
p.defn > strong:first-child, li > strong:first-child, li > p:first-child > strong:first-child { color: #7a2616; }
ol > li::before { color: #7a2616; }
```

### Rules of use

- **What makes a rule quick to find:** number in gold and head in ink; sub-head in brown capitals; label or step number in red. Four signs, in that order, and no fifth. Colour never works alone: the number, the capitals, the bold weight and the place at the start of the line carry the same sign in a grey print, so **the red label must stay bold**. No boxes round rules, no coloured bands, no icons used as decoration.
- **Only a label that already exists in the text turns red.** Nothing is added to the wording. Defined terms stay italic in ink.
- **A head at the top of a column or page stands flush** with the first line of the column beside it. The `attop`, `newcol` and `newpage` cases must be checked with the new margins: in single-chapter builds §5.2, §6.2 and §8.2 once stood 13 pt low.
- **An intro is an intro.** A first paragraph that introduces a list ("Set up the game in this order.", chapter 6) is body text at the head of its list. `is_intro` must refuse a paragraph followed by `ol` or `ul`.
- **A chapter title of two lines** (Appendix A) must keep both flanking rules. Today the title pushes the right-hand rule off the page. Rules `flex: 1 1 40pt; min-width: 40pt`; title `flex: 0 1 auto; max-width: 400pt`; break the line by hand: "New Treasure Cards / and Boss Encounter Levels". Tried on a page of its own.

### Two bugs that make ugly lines

- **`bind()` ties the last two words of every paragraph.** In a justified paragraph this pulls the line before it wide open (v10 pages 20, 24, 31, 44, 46, 52). Bind only in flush-left text (`li`, `.example`), and only if the last word has fewer than five characters. In justified text leave the last line alone. (Tried without the limit of five characters: the wide lines went.)
- **A list of three items cannot break.** The first item is told to stay with the second and the last with the one before it, so a three-step list breaks inside step 1 (§10.1, 190 pt left empty). Exempt steps that hold a list of their own. Tested; chapter 10 page 1 then fills:

```css
.flow ol > li:nth-child(n):has(> ul) { break-before: auto; break-after: auto; }
.flow ol > li:nth-child(n):has(+ li > ul) { break-after: auto; }
```

---

## 3. Colour

One meaning each. Contrast is measured on the parchment; every colour used as text passes 4.5 : 1. On the darker tile the figure is lower: green 3.4, red 3.8, blue 4.5, node ring and rays 3.2. All pass the 3 : 1 asked of a drawing, and none of them is lettering there.

| Name | Hex | Meaning | Contrast |
|---|---|---|---|
| Ink | `#231F20` | text; enemies and bosses; arrows | 13.6 |
| Rubric | `#7A2616` | a word or step to look for | 8.3 |
| Brown | `#5A4416` | sub-heads, cross-references | 7.7 |
| Gold | `#7A622B` | structure: section numbers, kicker, bullets, the word Example | 4.9 |
| Rule gold | `#9C8141` | rules only, never text | 3.1 |
| Blue | `#1D5F78` | marked nodes: near, within reach | 5.9 |
| Green | `#1F7A55` | attack arc, always with hatching | 4.4 |
| Red | `#B5371F` | weak arc, always with dots; damage cubes, always with a D | 5.0 |
| Badge | `#E2EAAA`, numeral in ink | a number to look up in the caption or list | - |

Grounds: tile `#DCCDA6`, its inner line `#C6B485`, node ring and rays `#8A6A1C`, node paper `#F3EAD2`, ivory `#FBF6E8`, walls and panel bars `#3A322B`.

Green and red are the colours the rules name (§15.6, §16.3), so they are kept. In grey they are the same tone, and to a red-green colour-blind reader near it. **The pattern and the word carry the meaning; the colour only confirms it.** Hatching is attack, dots are weak, and a weak arc is also labelled. The figure sheet was looked at in greyscale and reads.

The badge is the pale green already on the printed plates and on the Blade Dance card. The drawn figures use the same badge, so numbers look alike in the whole book.

---

## 4. Backgrounds and paintings

- **Leaves:** unchanged.
- **Whole files only.** The manifest names some files as crops: every `…-art-only.jpg` is the top of a cover, and `concept-rose-marble-hall-phantoms` and `kalameet-close-from-below` are cut too. None of them is used. Check the manifest line of every painting before it is placed.
- **Frontispieces:** as they are, but for two that are crops today. Chapter 1 runs across the page, chapter 3 shows its dashboard instead, chapter 6 may stand across the page at 300 pt high; the others are one column wide. Where the planner offers a smaller size, 0.86 is the least that may be chosen: narrower than that, a painting looks lost in its column (v10 pages 6 and 32).

| Chapter | New frontispiece, `assets/art/` | Pixels | Size, pt | State |
|---|---|---|---|---|
| 13 | `ast-0129-env-sealed-door-of-light.jpg` | 844 x 846 | 252 x 253 | built; still one page |
| 17 | `ast-0162-vordt-art-vordt-on-black.jpg` | 1261 x 1383 | 252 x 276 | built; opens the chapter well |

- **End paintings are few.** One is set only where a chapter's last page has more than 340 pt empty under the closing ornament, about half a page, after its figures are in. It is whole, centred, with corner pieces, at most 330 pt high, 26 pt clear of the folio. One painting is used once. **Below that measure the foot stays empty, and that is right:** a reader takes a quiet foot for the end of a chapter.

| Chapter | Painting, `assets/art/` | Pixels | Size, pt | State |
|---|---|---|---|---|
| 4 | `ast-0130-kalameet-overgrown-forest-gate.jpg` | 1402 x 1542 | 300 x 330 | built in 355 pt of room; fills the page |
| 7 | `ast-0130-phantoms-procession-sketch.jpg` | 1258 x 760 | 520 x 314 | built in 392 pt of room; fills the page |
| App. A | `ast-0122-ruined-keep-over-graveyard-wide-2017.jpg` | 984 x 900 | 361 x 330 | built; 429 pt of room |

Three in the book. The room measured under the ornament elsewhere is less: chapter 8, 321 pt; 14, 246; the Glossary, 184; 9, 179; 19, 169; and none in 18. So the paintings now set for chapters 6, 9, 18, 19 and 21 in `tuning.json` go. In the code the threshold in `end_panel` is `avail >= 190`; make it a key, `end_min`, compare it with `free`, and set it to 340.

---

## 5. Diagrams

### 5.1 One style

An engraved plan: flat tint, thin line, no shadow, no gradient, no texture. A light tile was compared with a dark one like the printed tiles. The light one sits on the parchment, takes little ink at home and shows arrows; the dark one does none of these. All figures are SVG files, placed with `<img>`. WeasyPrint keeps them vector and uses the book's own fonts in them. No clip paths, patterns or markers: hatching and dots are plain lines and circles, clipped by calculation.

**Tile.** Square of side S. Node pitch u = S / 6; node (c, r) at u(c + 1), u(r + 1).

| Part | Drawing |
|---|---|
| Ground | `#DCCDA6`; no shadow, no paper behind it |
| Wall | 1.4 pt `#3A322B`; inside it, 3 pt in, a line of 0.5 pt `#C6B485` |
| Doorway | a gap in the wall 1.15u wide, at least 12 pt, at the middle of a side, between two jambs of 2.8 x 5.2 pt `#3A322B` |
| Node | ring of radius 0.2u, 1.1 pt `#8A6A1C`, filled `#F3EAD2` |
| Rays | towards each adjacent node a stroke of 0.55 pt `#8A6A1C`, from 1.6 pt outside the ring, 0.2u long, as on the printed tiles |
| Marked node | disc of radius 0.3u `#1D5F78`, ivory edge 0.8 pt; numeral Libre Caslon Bold, ivory, 0.39u |
| Attacked node | its ring drawn 2 pt `#1F7A55`, radius 5 pt; if a character stands on it, the ring lies outside the disc, radius 9.6 |

**Tokens.**

| Who | Drawing |
|---|---|
| Character | ivory disc, radius 7.2 to 8, edge 1 pt ink, a 0.4 pt gold ring 1.6 pt in; initial in Cinzel Bold: **K**night, **A**ssassin, **W**arrior, **H**erald; the name once, above or below the disc, never beside it |
| Enemy | ink disc, radius 7.4, ivory edge 0.7 pt, an ivory helm; the word Enemy above or below |
| Boss | ink disc, radius 12.5 to 14, ivory edge 0.8 pt, a thin gold ring 2 pt in, a crowned skull in ivory; a black pointer 6 pt long at the centre of its front arc |
| Aggro | the book's own skull icon, `ast-0033-aggro…` in `build/icons`, 10 pt high, left of its holder or above |
| Named enemy, terrain (F5 only) | the card's own icon on an ivory disc, radius 8.2; an enemy has a heavy ink rim of 2.2 pt, terrain a thin one of 0.9 |
| Trap token (F5 only) | lozenge of 12 pt `#5C5548`, ink edge 0.8, ivory "?" |

Lettering stands on a small rounded patch in the tile colour, drawn once as live text. (A halo made by setting the text twice is read twice by a screen reader and by a search.) No name may touch a node ring or cross an arrow. In a pair, a character who appears in both tiles is named in the first only.

**Arrows.** Three kinds, never mixed:

| Sign | Means | Drawing |
|---|---|---|
| Solid | a model moves | 1.6 pt ink, swallow head 6 pt, tile-coloured casing 0.9 pt each side |
| Dashed | a model is pushed | the same, dash 3 / 1.5 |
| Open | an attack | ivory body 3.4 pt, ink outline 0.9 pt, head 7.5 pt |

A turn is an arc of 1.4 pt with a 5.2 pt head. An arrow starts and ends clear of discs and nodes.

**Badge.** Disc of radius 5 (4.6 in F11), `#E2EAAA`, edge 0.5 pt gold; numeral Libre Caslon Text, ink. Its number is explained in the caption or in the list beside it. It covers no node.

**Arcs.** Lines between arcs 0.7 pt ink, dash 1.6 / 2, from the boss to the wall. Attack arc: green tint 16%, hatching at 45 degrees, 0.5 pt, 3.2 pt apart. Weak arc: red tint 12%, dots of radius 0.75, 4.2 pt apart.

**Sizes.** Single tile S = 132, caption to its right, foot-aligned (class `beside`). Pair: two tiles of S = 122, 6 pt apart, 252 pt in all, caption below. Two exceptions: the six small tiles of F4, S = 60, which show a road and not nodes; and the tile of F5, S = 154, beside a card. Names and arc labels 6.8 pt; numerals never under 6 pt.

**On the page.** No frame and no panel. 6 pt above, 7 pt below. The figure follows the paragraph or list it explains and precedes the example that uses it.

### 5.2 The figures

"After" names the block the figure follows. The build counts blocks by number, and the count moved in the trials (F4 and F10 fell under the wrong sub-head). **Give `tuning.json` a key `after_text`: the first words of the block.** Give it also a key `alt`; today the alternative text is the caption cut at 120 characters.

Every figure below was checked node by node against the text as it stands on 29 December, and once more against its drawing.

**F1. Adjacent nodes.** §5.2, after "During an encounter each model…". Single, doorway at the bottom.
Knight on (2,2). Marked, without numerals: (2,0), (2,4), (0,2), (4,2), (1,1), (3,1), (1,3), (3,3). The four corners are plain.
Caption: **Adjacent nodes.** Every marked node is adjacent to the character's node, the one two rows below included.

**F2. Range.** §5.4, after "Terrain and other models do not block range." Single, doorway at the bottom.
Assassin on (0,2). Range 1: (0,0), (1,1), (2,2), (1,3), (0,4). Range 2: (2,0), (3,1), (4,2), (3,3), (2,4). Range 3: (4,0), (4,4). Counted by program from the rule of §5.2.
Caption: **Range.** The number on each node is its range from the Assassin. The Assassin's own node is at range 0.

**F3. The endurance bar.** §3.4, after "A *hollow* character has two hollow cubes…". 252 x 84.
Two bars of ten cells, 24 x 18, `#F3EAD2`, in a frame `#4A2A2A`. Upper: S S S S, one empty cell, D D D D D; brackets under it: Stamina, Free, Damage. Lower: eight empty cells, H H; brackets: Eight spaces, Hollow. Stamina cubes black, damage red, hollow white, each with its letter.
Caption: **The endurance bar.** Above: four stamina cubes, five damage cubes and one free space. Below: a hollow character, with two spaces lost.

**F4. The road.** §6.5, after the steps under Encounter Tiles and before the sub-head Encounter Cards. 140 x 206, class `beside`.
Six tiles of S = 60, 8 pt apart, three rows of two. Row 1: bonfire tile, 1. Row 2: 3, 2. Row 3: 4, mini-boss tile. Doorways: bonfire right; 1 left and bottom; 2 top and left; 3 right and bottom; 4 top and right; mini-boss left. The bonfire tile has no nodes; on it stands `ast-0132-token-terrain-bonfire-render.png`, 27 pt high. A 1.7 pt line runs from the bonfire through 1, 2, 3 and 4, through each doorway, with its head at the mini-boss. Badges 1 to 4 of radius 8. The words Bonfire and Mini-boss at the foot of their tiles. The fog gate is not drawn: no picture of the token can be named with certainty.
Caption: **The road to the mini-boss.** The bonfire tile, encounter tiles 1 to 4 and the mini-boss tile. The arrow is the order of play and passes through the doorways.

**F5. An encounter set up.** §7.5, after the steps under Encounter Start. 252 x 160.
Left: the card The Forgotten, `assets/frames/ast-0087-encounter-card-the-forgotten-2017.png`, whole, 78 pt wide (163 px: 78 is its limit). Right: a tile of S = 154, doorways at the bottom and right.
(0,0) primary spawn icon, two Hollow Soldiers. (3,3) secondary spawn icon, one Silver Knight Greatbowman. (1,3) primary terrain icon, a barrel. (3,1) secondary terrain icon, empty. Trap tokens on (2,0), (1,1), (0,2), (2,2): every basic node but those along the two walls with doorways. Assassin and Herald on (0,4), Knight and Warrior on (2,4); (4,4), (4,2) and (4,0) empty. No ring is drawn under a spawn or terrain icon. The two spears lying at the foot of the card are its sign for a trapped encounter; no badge is added to the card, the caption names them. The printed plate `ast-0111` shows the same set-up; it is not placed, because its text is not ours.
Caption: **An encounter set up.** Each row of the card is one node: its icon, then the models or terrain placed there. A blank disc is empty. The two spears at the foot of the card mark a trapped encounter: a face-down *trap* token (?) lies on each *basic node* away from the two walls with doorways. The characters, shown by their initials, start on the *entry nodes*, here along the bottom wall.

**F6. A push-attack.** §8.4, after the list under Push-Attacks and before its example. Single, no doorway.
Enemy (0,2); open arrow, "Attack", to the Knight on (2,2); dashed arrow, "Push", to (4,2). It is the case of the example.
Caption: **A push-attack.** The enemy attacks from an adjacent node. The Knight is pushed to the node directly opposite.

**F7. A push-move.** §8.4, after the steps under Push-Moves. Single, no doorway.
Enemy and Assassin on (0,2); the Knight on (2,2) with the aggro skull above. 1, dashed, the Assassin to (0,4); 2, solid, the enemy to (2,2); 3, dashed, the Knight to (4,2). Without the skull the figure would be wrong: the nearest character would be the Assassin.
Caption: **A push-move.** The Knight holds the *aggro* token. 1 The enemy clears its own node. 2 It moves towards the Knight. 3 It pushes the Knight off the node it enters.

F6 and F7 stand apart, each beside its own rule; a pair would push a section over the page.

**F8. An attack icon.** §9.3, after the list "A skull or a ring…". 130 x 110, class `beside`. Version 10 has no such plate, and `ast-0096` is cut at its top edge.
A black shield with a 4, on crossed swords. Badges: 1 at the ring, top right; 2 at the swords; 3 at the node-attack icon, lower left; 4 at the push icon, top left. Icons from `build/icons`: `ast-0032`, `ast-0054`, `ast-0058`.
Caption: **An attack icon.** 1 Target. 2 Attack value, on crossed swords for a physical attack. 3 Node attack. 4 Push.

**F9. A boss turn.** §16.3, before the example. Pair.
Left: boss on (2,4), facing (1,3); the Assassin on the lower right of its base, which is its back arc; the Knight with the aggro skull on (2,0). 1, a turn from (1,3) to straight ahead; 2, solid arrow to (2,2). Right: boss on (2,2), facing up; front and left arcs green and hatched; attacked nodes ringed: (2,0), (1,1), (3,1), (0,2), (1,3), the nodes within range 1 that lie at least half in a green arc; the Assassin on (2,4); badge 3 in the left arc. (3,3), (4,2) and (2,4) are not ringed. The hatching runs to the walls, because an arc has no end; the rings and the caption show how far the attack reaches. No names in the right tile.
Caption: **A boss turn.** 1 The boss turns to face the adjacent node nearest its target, the Knight. 2 It moves; the Assassin stays on the node it leaves. 3 Its attack has a range of 1 and strikes the ringed nodes in its green arcs: the Knight is attacked, the Assassin is not.

**F10. Boss arcs.** §15.6, after "A boss always faces an adjacent *node*…" and before the sub-head Character Arc Movement. Pair. Replaces the plate `ast-0099`, whose top row of nodes is cut and whose colours are not explained.
Left: boss on (2,2), facing (2,0); lines to the four corners; Herald (2,0), Knight (2,4), Assassin (1,1), on the line; left and back arcs dotted. Labels at the walls: Front, Right, "Left: weak", "Back: weak". Right: boss on (2,2), facing (3,1); lines along its row and column. Labels: Front top right, Left top left, Right bottom right, Back bottom left.
Caption: **Boss arcs.** Left: the boss faces along a column; the left and back arcs are weak, as in the example of this section. Right: the boss faces along a diagonal.

**F11. Round the boss.** §15.6, after the list under Character Arc Movement. Single.
Boss on (2,2), facing up, arc lines to the corners. Knight on (2,4). 1, solid, to the back of the base; 2, an arc to the left of the base; 3, solid, to (0,2).
Caption: **Round the boss.** Three nodes of movement. 1 The Knight steps onto the boss's node and keeps the back arc. 2 The Knight moves round to the left arc. 3 The Knight steps off to a node within the left arc.

**F12. A round.** §7.5, after the steps under Encounter Turn Order. 252 x 98, two rows, each with its name above in gold.
Encounter: a box with three enemies, "Every enemy, by threat"; arrow; a box with K, A, W, H, "Every character, any order". Boss encounter: four boxes, each boss, arrow, one character.
Caption: **A round.** Above, an encounter. Below, a boss encounter: the boss takes a turn before each character's.

**F13. A block.** §9.4, after its list. 252 x 48.
Shield 5, minus, black dice 2 and 1 and a third, 0, grey and struck out; equals two red cubes. Under them: Attack value, Two highest dice, Two damage.
Caption: **A block.** An attack of 5 against three block dice. The two highest count.

**F14. Character tokens.** §3.5, after "The heroic action, luck and estus flask tokens each have…". A strip 252 wide, discs 30 pt across, names in Cinzel 6.8 below. Optional.
From `ast-0132-token-array-souls-wounds-conditions-terrain.png` (3885 x 1359), 543 to 800 down; across: heroic action 487 to 823, luck 0 to 336, estus flask 971 to 1308. Which is which was checked against the dashboard plate of §3.1. The ready side stands in front and is the brighter one; the used side is behind. A faint pink haze round the cuts: set alpha below 128 to 0. The cuts were tried, the strip in the chapter was not.
Caption: **Character tokens.** Heroic action, luck and estus flask show their ready side in front, their used side behind.

**The movement icon**, §9.2, is the plate now there, `ast-0095`, after the sentence it now follows; 112 pt wide, class `beside`.
Caption: **A movement icon.** 1 Target. 2 Nodes moved towards the target. 3 Nodes moved away from the target. 4 Push icon. 5 Leap icon.

### 5.3 What not to draw

A scaled weapon (§10.5) and a push by a boss (§15.6): the example and the text suffice. The wound, soul and condition tokens of §2.8: the strip was set and drives chapter 2 on to a fourth page for things every player knows on sight. No second drawing of the turn order; F12 is enough.

---

## 6. Component pictures

**The rule:** a component stands beside the rule that first uses it. If no rule needs it, it goes.

### Out

The rows at the feet of chapters 1 to 10, 15 and 20, and of the old appendices: Nito and the skeletons; card backs; two dashboards; armour sets; the fan of tiles; the fans of cards and the thief's set; the card spreads and the unnamed token array; the row of enemies; the row of characters; the Level 4 boards; the row of invaders. In `tuning.json`: remove `heroes.*.end` and `.foot` for 01 to 10, 15, 20, `app-a`, `app-b`. They stay in the assets.

### In, or moved

| Section | Picture | How |
|---|---|---|
| 2.7 | the dice, now there | keep |
| 3.1 | dashboard plate | keep at 296 pt; caption cut to its title |
| 3.5 | tokens, ready and used | F14, optional |
| 4.1 | equipment card plate, 142 pt | keep where it is; caption cut to its title |
| 5.5 | gravestone 26 pt wide, barrel 40, chest 72 (`ast-0132-token-terrain-…-render.png`) | right-hand float under each h3; the cut foot stands on a line of 0.6 pt rule gold |
| 7.4 | spark dial, 64 pt, turned 180 degrees as now | right-hand float beside the list |
| 8.2 | enemy data card plate, 126 pt | class `side`: list left, card right; no caption |
| 11 | bonfire tile and bonfire model | keep at the chapter's end |
| 12 | one row of six, 100 pt high: Solaire, Eygon, Siegward; Kirk, Leeroy, Maldron | "Summons" under the first three, "Invaders" under the others, names above. White and red plastic show which is which |
| 13 | mimic closed and open | one pair after the list "Leave it closed…": closed 36 pt high, open 84, on one ground line, so that the mimic outgrows its chest |
| 14 | crystal lizard (at most 72 pt wide: 149 px) and its data card (60 pt: 127 px) | keep at the chapter's foot, as now; no painting below them |
| 15.3 | boss tiles plate | keep |
| 15.4 | boss data card plate, 150 pt | centred above the first paragraph, not a float, no caption |
| 15.5 | Blade Dance card, 126 pt (267 px: 128 is its limit) | class `side`, no caption, seven badges |
| 16 | the boards of Kalameet and the Executioner's Chariot | keep at the chapter's foot, 150 pt, but without the third picture, whose subject is not certain; `ast-0117-…-kalameet-forest.png`, `…-executioners-chariot-arena.png` |
| 17 | mega-boss boards | keep: eight on the chapter's last page, see below |

**A plate whose numbers are explained by the list beside it has no caption.** In version 10 the caption repeats the list word for word (pages 9, 11, 23, 37). `side` is a float: a list left of it, flush left. The full wording goes into `alt`.

Two needs in the code. `figures_for()` must accept a class. `place_in_section()` puts a figure before a sentence that introduces a list; for `side` it must put it **after** that sentence, or the section head is left alone at the column foot. Then the sentence, the float and the first item of the list must stay together: as built, the sentence can be left behind at a column foot, and `break-after: avoid` on the sentence did not hold it across a float. In §15.5 a column break before the section cures it (section 9); elsewhere set the float inside the first list item, and look.

**Blade Dance badges** (§15.5), as fractions of the card, radius .052: 1 (.19, .105); 2 (.285, .515); 3 (.715, .515); 4 (.715, .31); 5 (.39, .425); 6 (.35, .665); 7 (.66, .875). Each stands beside what it names and covers nothing: name, attack range, dodge difficulty, heat-up symbol, repeat icon, behaviour icons, arc diagram.

**Miniatures and boards.** The miniature stands alone under the head of its boss; its width stays as in `tuning.json`. Two become right-hand floats, which keeps §17.8 and §17.9 each on one page: Black Dragon Kalameet at 100 pt after the first paragraph, the Executioner's Chariot at 116 pt directly under its head. Sif, Artorias and the Guardian Dragon keep the fade at their cut edge.

The eight boards stay together on the chapter's last page, under the end of the text, about 150 pt square, each named after its boss. They are there to be read: §17.10 speaks of the cage nodes and of the three Iron King nodes, and at 100 pt nobody could find them.

### Icons

Several icons vanish on the parchment.

- `ast-0048` block and `ast-0050` resist: redraw in vector. Shield, and ring; outline 0.08 of the height in `#7A622B`, ivory inside, same proportions.
- `ast-0059` threat (dashboard) and `ast-0021` trapped encounter: darken the line to `#5A4416`; clear the stray specks in `ast-0059`, `ast-0030` and `ast-0064`.
- `ast-0063` bleed, `ast-0064` frostbite, `ast-0066` stagger: trim the empty margin, so that they stand as high as poison. Stagger to `#3A322B`.
- `ast-0029`, `ast-0030`, `ast-0060`: low resolution. Leave; do not sharpen. `ast-0030`, the heat-up point, may be redrawn as a vector flame on a disc, if the redrawing is true to the card.

---

## 7. Lists, steps, examples, tables

- **Steps** (`ol`): red numeral, flush left, 1.6 pt between steps. A set of steps of up to eight lines is kept on one page.
- **Points** (`ul`): gold lozenge. Points that open with a label: red label. At most two levels.
- **Look-up lists** (§4.5; §7.5 Event Cards; §16.2; §15.6): the red labels do the work; nothing more.
- **Examples:** unchanged. The example stands under its figure, or the figure directly before it.
- **Notes:** the book has none, and gets none.
- **Tables:** unchanged. No table is split; a table keeps its head and the sentence before it.
- **The set-up list of §17.1:** each boss's name in red on its own line; then one line for each of Deck, Track deck, Movement deck, Attack deck, Beside it, Beside them, On the board. The label in small capitals: Cinzel SemiBold 6.9, tracking .08em, `#5A4416`, **the colon kept** (the trial build lost it). The words, their order and their points do not change. Tested; a wall of text becomes a table without rules.
- **The tables of chapter 19:** one grid for all sixteen: 30% section, 40% encounters, 30% boss, names or no names. Today tables that name encounters use another grid, and three widths meet on one page.

---

## 8. The quick reference

Appendix C becomes one page made for the table. Text exactly as in the manuscript; no word added, none left out. Built at full size on the real leaf (`qr7.py`): the last panel ends 714 pt down the page, 28 pt above the foot line at 742. **It must keep at least 26 pt there with its folio on.**

**Frame.** Kicker "Appendix C", title 18 pt, the sentence "A summary for use at the table. The sections named hold the rules." in italic 7.6 under it. Page top margin 44.

**Panel.** Edge 0.6 pt `#7A622B`; ground ivory `#FBF6E8` at 55%; title bar in the gold tint of the table heads, `#E6D8AE`, with a rule of 0.6 pt `#7A622B` under it; the title in Cinzel Bold 9.6 ink at the left, the section reference, without "see", 7.6 `#6B531D` at the right. Nothing is reversed out of black: it would be the only place in the book, and it drinks ink. Text 8.1 / 10.4, tables 8.1 / 10.1, 6 pt between panels. First column of tables in red bold. Condition icons before their names, each centred in a box 13 pt wide, so that the names align. The two points under Bosses and the three under Death stay points.

| Row | Panels, left to right (share of the width) |
|---|---|
| 1 | A Round (.8), A Character's Turn (1.2) |
| 2 | Defending, full width; columns 70, 134, 218, rest |
| 3 | Conditions, full width; columns 62, 300, rest |
| 4 | Bosses (.8), Death (1.2) |
| 5 | Party Size (.96), Rewards and Prices (1.04) |

Order of use: turn, defence, conditions, then what is looked up now and then. Rows are flex boxes with stretched panels, so feet align.

**Place.** The quick reference and the Icon Reference face each other. By the trial counts it falls on page 62, a left-hand page, with the icons on 63. If the count shifts, let the icons come first; the two still face.

**QA.** `tools/qa_pdf.py` passes over headings and tables, so the shortened references need no exception. The contents list shows its panels without "(see §…)".

---

## 9. Chapter by chapter

Page counts are those of the single-chapter trials with the new type and figures. "v10 p." is the page of version 10.

**The measure of a page.** The order of value is fixed: a section or table whole on its page; then figures beside their words; then a full foot. A column may end up to 140 pt short to keep the next section whole, and a little more in the places named below. An empty foot is a fault only where it parts a rule from its list, its table or its figure.

**The planner.** These settings of `section_starts` were built chapter by chapter. They leave **two sections divided in the book, §7.5 and §17.10, both longer than a page.**

| Key | Now | Wanted |
|---|---|---|
| `max_blank` | 140 | **140**, for every chapter. At 110 and 70 more sections break (§6.2, §6.5, §8.5) |
| `cost_split` | 100 | **160** |
| `max_blank_for` | - | new, by section: `sec-9-5` 170, `sec-15-6` 170, `sec-17-4` 150 |

`max_blank_for` is one line in `_plan_whole`: the limit compared with the band is `max_blank_for.get(section, max_blank)`. §15.5 needs a column break before it: `#box-sec-15-5 { break-before: column; }` was tried and works; the key `force` has no effect in the mode `whole`.

| Ch. | Pages | Faults in v10 | Do | Leave alone |
|---|---|---|---|---|
| Colophon, Foreword | 2, 3 | p. 2 "non-/commercial" broken; text low on an empty leaf | no break in the word; colophon block 90 pt higher. **Not a word of it changes** | wording, faces |
| Contents | 4 | p. 4 section numbers stand 13 pt left of chapter numbers; long titles run into them (7.1, 16.2, 18.4) | see below | three columns, leaders |
| 1 | 1 | p. 5 row of miniatures for its own sake | row out | panorama, single column |
| 2 | 3 | p. 6 long list; p. 7 four stacked lists | new type mends it; the last page fills | dice |
| 3 | 2 | p. 9 caption repeats the list; p. 10 the bar only in words, two dim dashboards | F3; caption cut; dashboards out | plate |
| 4 | 3 | p. 11 right column short; p. 12 armour sets that no rule needs | end painting; caption cut; armour out | card plate |
| 5 | 2 | p. 13 adjacency and range without a figure; p. 14 overlapping tiles | F1, F2; terrain floats; fan out | - |
| 6 | 4 | p. 15 half empty; tiny card fans; p. 16 a wall of type; p. 17 thief's set, the road only in words | F4; opening sentence back to its list; fans out; frontispiece across the page. No section divided; feet 80 to 140 short, the last page 230 | table of §6.2 |
| 7 | 4 | p. 19 right column short; pp. 20-21 densest pages, turn order buried; p. 22 half empty | F5, F12, spark dial, end painting | - |
| 8 | 3 | p. 23 caption repeats; p. 24 no push figure, token array unnamed | card at the side; F6, F7. The last page stays half empty | scaling table |
| 9 | 3 | p. 26 no attack icon; row of enemies | F8, F13; row out; frontispiece at 0.86; last foot about 230 short | movement plate |
| 10 | 2 | p. 28 right column half empty; row of characters | list may break between steps; row out; its last page fills | frontispiece |
| 11 | 2 | p. 31 stretched lines | `bind()` | all else: good |
| 12 | 2 | p. 32 painting narrower than its column | row of six | - |
| 13 | 1 | frontispiece is a crop | new frontispiece; mimic pair, if the page holds | all else |
| 14 | 1 | p. 35 half empty, tiny picture and card | nothing: a one-page chapter with a wide painting at its head may end quietly | frontispiece: 628 px, not wider than 301 pt |
| 15 | 3 | p. 37 caption repeats; p. 38 arcs' colours unexplained, boards out of place | data card above its text, Blade Dance at the side; column break before §15.5; F10, F11; row out. The last foot 205 short | boss tiles |
| 16 | 2 | p. 39 dense; p. 40 three quarters empty | F9; two boards at the foot, which fill it | frontispiece |
| 17 | 7 | p. 41 set-up a wall of text; p. 42 Artorias parted from his rule; frontispiece is a crop | set-up list; new frontispiece; §17.4 at the head of page 3; two floats; boards under the end of the text (`end_page` off, `max_row` 152) | miniatures, boards |
| 18 | 2 | p. 48 long paragraphs | new type; both pages fill, so no end painting | all else |
| 19 | 4 | pp. 49-53 three grids; feet a sixth to a third empty | one grid; no end painting | - |
| 20 | 1 | none | row out; fills its page | all else |
| Glossary | 3 | none | no end painting | all |
| App. A | 1 | title loses its rule | title; end painting | - |
| App. B | 1 | p. 61 a third empty. A new fault: the banner alone on a page | two columns, one page: `ref_chapters` still names `app-b`; empty it | - |
| App. C | 1 | p. 62 like any other page; pp. 58-60 are gone | section 8 | - |
| Icons | 1 | pale icons | section 6 | layout |
| Back cover | 1 | p. 64 "face last." alone on its line | bind three words | painting, legal line |

In all 64 pages by these counts, as version 10: a multiple of four, the back cover outermost. Chapters 1, 19, 20, the Glossary and the Appendices were counted in an earlier build of the same type. If the whole book comes out a page or two different, leave it so.

**Contents.** The cause of the wandering numbers was found: with a hanging indent made by a negative `text-indent`, WeasyPrint makes the leader too short by that indent. Build the section lines as the chapter lines are built, which do align: section number in its own box, `position: absolute; left: 0`, no `text-indent`; padding-left 24, padding-right 15; page number at `margin-right: -15pt`. Tested: long and wrapped titles align.

**Chapter 17, order on the page.** Head, miniature, rule. The miniature never parts from its head nor from the first two lines of its rule. §17.4 begins page 3, so that Sif and Artorias stand with their rules; page 2 then ends 143 and 191 pt short. §17.8 and §17.9 share page 4. Only §17.10 runs on.

**Chapter 7, §7.5.** The longest section. Order: Encounter Start with its steps and F5 in one column; Turn Order with F12 at the head of the next. It fell so in the trial.

**Running heads** name the first section of a page only. If it is easily done, name the span: "15.4 to 15.5".

**The records.** Pictures move, go and come: after the build run `tools/mark_asset_placement.py` and renew the "placed" column of `21_asset_manifest.csv`, or `tools/qa_pdf.py` fails. New figures need a manifest line of their own.

**Small repairs.** No-break space in "1x of value 5" (§2.8). Old names to clear in passing: `heroes.app-c`, `app-d`, `tools/build_layout_spec.py`, `layout/art_candidates.json`, `layout/hero_assets.json`, `tools/integrate_chapter.py`.

---

## 10. Workshop 49.4: what can be mended

| Fault | Verdict |
|---|---|
| PDF not tagged | **Mend.** WeasyPrint 70.0 supports it: `write_pdf(…, pdf_tags=True)` |
| Back-cover ground 154 ppi | Leave. Above the 150 the book allows; no better source |
| Sif, Artorias, Guardian Dragon cut | Leave the fade. Nothing is invented |
| Bosses without a miniature | Leave; no stand-ins |
| Nine enemies without an icon | Leave. No source; an invented icon would mislead at the table |
| Quiet feet | **Mend in part:** the three-item list, three end paintings. The rest is the price of whole sections |
| No bleed, RGB | Leave: one edition for screen and home printing |

**Tagging, as tested** on chapters 5, 8 and 15 of the version 10 HTML with `tools/wp_patch.py` in force. No slower, about 40 KB larger. Structure tree, language and marks present; H1 to H3, P, lists, tables with TH and TD, figures with Alt, captions, links; the reading order is right. To do:

1. Turn on `pdf_tags=True`.
2. Real alternative text for every painting, plate, figure and miniature, from the key `alt`. For a painting, what is seen, in one plain sentence. Today frontispieces, end paintings and miniatures have an empty Alt.
3. Ornaments (`endmark`, `ftrule`, corner pieces) are backgrounds, not `<img>`, or they are read as empty figures.
4. Table heads carry no Scope, and list numbers are not tagged as labels. No remedy seen from our side.
5. No validator was at hand. `pdf_variant='pdf/ua-1'` also writes a file, but **make no claim of PDF/UA**.

**For the engineer:** `tools/make_layout_assets.py`, `figures()`, opens every figure with PIL and fails on SVG. Copy `.svg` files to `build/fig/` instead.

**New code, in one list:** in `tuning.json` and `tools/build_pdf.py` the keys `after_text`, `alt`, a class for a figure (`beside`, `side`), `max_blank_for`, `end_min`; in `tools/make_layout_assets.py` the passage of SVG; in `layout/book.css` the type of section 2 and the two classes; one new tool that draws the figures; the quick reference as a page; `pdf_tags`.

---

## 11. The trial

| Chapter | What it must prove |
|---|---|
| **7. Gameplay** | that the longest procedures can be followed at the table: steps, nested lists and labels in the new type; F5 and F12 beside their steps; no list broken inside a step; §7.5 the only divided section; the end painting whole on the last page |
| **15. Boss Encounters** | that plates and figures serve their words: the badges of both cards fall on the right signs; the sentence before a list stays with it and with the card; F10 and F11 agree with the text and read in grey; every section whole on three pages |
| **17. Boss Special Rules** | that a boss is found in a second: the set-up list with labels and colons; miniatures with their rules; §17.4, §17.8 and §17.9 whole; seven pages; the boards large enough to find a cage node; the new frontispiece |

Add Appendix C as a single page: it must be one page, clear of its folio, and readable at arm's length.

All three were built in the scratch copy, and so was chapter 6. The trial repeats them in the real project, with the real code, and adds what was not yet built: `after_text`, `alt`, tags, the darkened icons.

For all of them, at 100% on screen and in a greyscale print on Letter:

1. A rule can be found by its red label or number in a second or two.
2. The figures agree with the text node by node, and stand directly after the words they explain.
3. Diagram lettering can be read at arm's length on a home printer.
4. No head stands low at the top of a column; no stretched lines; no list broken inside its first step.
5. Sections and tables are whole, but for those longer than a page.
6. No picture is cropped, enlarged past 150 ppi or parted from its rule.
7. The tags are there, with alternative text on every picture; a search for "Knight" finds each label once.
8. The build takes no longer than before.

If 1 or 3 fails, change the type sizes before anything else.

---

## 12. Priorities

**Must**

1. Figures F1 to F10, in vector, in one style.
2. Heads, red labels and step numbers.
3. `bind()`, flush-left lists, the three-item list.
4. Sections whole: `cost_split`, `max_blank_for`, the column break before §15.5.
5. No cropped painting: new frontispieces for chapters 13 and 17; end paintings from whole files.
6. The decorative rows out; repeated captions out.
7. Plates beside their lists; Blade Dance with seven badges.
8. The set-up list of §17.1; the miniatures and boards of chapter 17.
9. The quick reference as a page, facing the icons.
10. Appendix B in two columns; the title of Appendix A.
11. The manifest renewed.

**Should**

12. Tagged PDF with alternative text.
13. The pale icons.
14. F11, F12; terrain floats; spark dial.
15. One grid for the campaign tables; numbers of the contents in line.
16. End paintings only above 340 pt.
17. The intro of chapter 6; the h2 class `long`.

**Could**

18. F13, F14.
19. The mimic pair; the row of summons and invaders.
20. The heat-up icon in vector.
21. Running heads that name a span.
22. Condition icons at 12 pt beside the sub-heads of §8.5.

Whatever is not named here is good as it is.

---

## 13. The producer's rulings (they win over what stands above)

1. **A picture that leaves a foot row is first offered a home.** The author asks for art placed beside its rule, not for less art. Where the chapter has room for it without dividing a section or adding a page, set it, small and named, beside the rule or list it belongs to: condition tokens beside the four conditions of §8.5; the pillar, the souls or the wound tokens beside their lines in §2.8 or §7.6; card backs beside the list of cards in §2.6; a dashboard of a class beside §3.2 or §3.3; the enemy miniatures beside §8.2 or §9.1; the invaders and summons in chapter 12. What finds no such home goes.
2. **Half-empty pages are a fault.** `end_min` is 240, not 340. A whole painting, tied to the matter of its chapter, closes a last page with more room than that (chapters 8 and 14 among them, if one fits their shape: wide paintings for shallow rooms). Never two chapters running with the same kind of dark picture, never more than seven in the book, never a crop.
3. **The trial also judges the look of a spread**, not only of a page: left and right pages are seen together.
4. The order in the workshop's section 48 stands: a whole section first, then the figure by its words, then a full foot.
