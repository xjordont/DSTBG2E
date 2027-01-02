# 30 — PDF Production Notes (Class A)

How the book in `31_final_dark_souls_the_board_game_second_edition_v17.pdf` is made, what was substituted, what the automated QA covers, and what a printer or a designer still has to do. Everything here can be repeated from the repository with the commands in §2.

## 1. What was built

| File | Ground | Images | Size | Use |
|---|---|---|---|---|
| `31_final_dark_souls_the_board_game_second_edition_v17.pdf` | the leaves of a tome (parchment pages cut from AST-0141 and AST-0140), full colour | 300 ppi at most at placed size; pictures as JPEG, drawn figures as vectors | 26 MB | reading on screen and printing |

There is one edition, for screen and for print: 78 pages, US Letter (612 x 792 pt), two columns of 252 pt, in full colour on the parchment ground. Internal links (contents, cross-references, glossary keywords, icon reference) and PDF bookmarks are live. Versions 1 to 7 also came as a second file on a white ground for printing; the author retired it on 2026-12-14 (section 46 of `41_rules_workshop.md`), and the file of version 7 was rebuilt as the single edition, with the same text and pagination and its pictures at up to 300 ppi.

Version 14 (2027-01-01) mends what version 13 had left imperfect (section 54 of `41_rules_workshop.md`). For the build it means: `foot_art` in `layout/tuning.json` sets a painting at the foot of a column that a section kept whole leaves short; the lines of a tagged text are joined by a space again (`tools/wp_patch.py`, eighth patch); and `tools/read_aloud.py` writes out what a screen reader says of the book and lists its faults.

Version 13 (2027-01-01) carries the author's rulings on the open issues and recomposes the pages; section 53 of `41_rules_workshop.md` says what changed. For the build it means:

- **The text is 9.4 on 12.9 points** and the book 78 pages. The Glossary, the Index and Appendix A fill five pages, so that the icon pages and the Quick Reference each stay a facing pair.
- **The Index** is made by `book_index()` from the glossary, the boss list, the heads of chapters 17 and 19 and `layout/index.json`. An entry there is a list of sections, or `section|words`: the number printed is the page of the paragraph, step or table row that holds the term, not of the section's head.
- **Paintings stand in two widths**, the column and the measure. `band()` sets a painting that is not broad enough for its place: cut round a line (`keep`, the least share of its height that may be kept, and `y`), or whole on a ground of its own edge colour that darkens to the sides. `back_page()` sets the back cover in the same way. Both write to `build/fig/…-band.jpg`, which `tools/mark_asset_placement.py` traces to its source. `painting: true` in `figures` puts a painting in a column after a named paragraph; `fill: true` on a chapter's painting carries its ground to the width of the column.
- **`wide_sections`** may be `"all"`: the head and the whole short text of a section lie across the page, over the figure that closes the chapter (§15.7).
- **`between: true`** on a figure sets it between a sentence and the list it introduces (the boss data card of §15.4).
- **Campaign tables** stand on two grids: one for the three whose encounters name invaders (`camp_wide` in the tuning file), one for the rest.
- **Captions beside a figure** hang from its head.

Version 12 (2026-12-31) answers the author's list on version 11; section 52 of `41_rules_workshop.md` says what changed. For the build it means:

- **Chapter 17** shows each boss as one unit, its miniature beside its data card (`unit` in a figure of `layout/tuning.json` is the height of both), and `section_starts.force` gives every boss a page or a column of its own. A longer text for the Pursuer, Gravelord Nito, Kalameet or Manus would run over: their columns are full.
- **The back of the book** is two pairs of facing pages: the Icon Reference and the Enemy and Phantom Icons (`enemy_icons` in `tools/build_pdf.py`, which reads names, sets and icons from §2.2 and §2.4), then the Quick Reference on two pages (`break_after` in `quick_reference`). They face each other only while the number of pages before them is odd.
- **Parts.** `parts` in `layout/tuning.json` names the five part pages, their art and the chapters each holds. `part_page()` sets them, `contents()` puts their headings into the Contents, and `PARTS=1` adds them to a trial build. The Contents fits its page with a few lines to spare; if it runs over, every page after it moves and the facing pairs at the back come apart.
- **Parchment.** The painted ground of the pages is on a layer of that name (`finish()`), so that a reader can hide it and print on white. It has no automatic print state: PDF/UA-1 (clause 7.10) forbids the entry that would set one.
- **Running heads and folios** are drawn as artifacts, outside the reading order (`tools/wp_patch.py`).
- **Heads across the page.** A section with no text of its own (§10.6, §16.6: the rounds played out) has its head across both columns, over the figure that closes the chapter. A section named in `wide_sections` (§17.2) has its head and a row of its figures across, and its text in two columns below. Both of the first kind fill their page to the foot: a longer text before them sends them to a page of their own.
- **A figure may carry a title** (`title` in `figures`), as the cards at the end of chapter 8 do.
- **An opening that holds rules** (chapters 2, 19 and 20) is set in roman, not in the italic of the other openings.
- **A figure may stand across the foot of a page** (`at: "foot"` with `section`): it closes the page before a section that `section_starts.force` sends to a new one. None does at present: the four special boards of §15.7 are the figure that ends chapter 15.
- **Cards** are given the rounded corners of the printed ones by `cut_round()` when they are placed; the pictures in `assets/frames/` are not changed.
- **Campaign tables** (chapter 19): the widths are found by `camp_widths()`, those that give the fewest lines. The levels run on in one line, which may break only after a name in brackets.
- **The list of entries** that opens chapter 17 is made by `entry_index()` from the heads of the chapter.
- **Rulings box.** `cardrules across` sets the rulings on cards across the page in two inner columns at the end of chapter 7.
- **Bookmarks** are nested: parts, chapters, sections, sub-heads.
- **`shared_models`** in `layout/tuning.json` names the one picture that may be shown twice: the Dragon Slayer Ornstein model, with which the Old Dragonslayer is also played. QA fails on any other repeat.
- **PDF/UA.** The file declares PDF/UA-1 and passes veraPDF. The validator is not in the repository; it runs from its Maven packages: `java -cp "lib/*" org.verapdf.apps.GreenfieldCliWrapper -f ua1 build/book.pdf`, with `org.verapdf.apps:greenfield-apps` and its dependencies copied to `lib/`.
- **`tools/print_check.py`** tries what a home printer does: the strip it cannot reach, the contrast of each word in colour and in grey, the ink. It counts numbers that lie across a line of a drawing as faint, so its list is to be read, not only counted.
- **New pictures** are recorded in `work/extraction_records_v12.json`, which `tools/build_asset_docs.py` takes into the manifest and the log.

Version 11 (2026-12-29) is the book of the frozen text (section 50 of `41_rules_workshop.md`) in the art direction of `work/phase13/ART_DIRECTION.md` (its section 13 wins); section 51 of the workshop record says what changed and what the reviewers thought. For the build it means:

- **Figures are drawn.** `tools/make_diagrams.py` writes every plan, example and annotated card as SVG to `assets/diagrams/`, in one style: tiles, movement, range, arcs, push, block, dodge, a round played out, boss turns, two cards read out part by part. Change a figure there, not in the SVG.
- **Type.** Section heads are Cinzel Bold; sub-heads are brown capitals; labels and step numbers are red. Lists and steps are set flush left without hyphens, running text is justified.
- **The Quick Reference is one page** (`quick_reference` in `layout/tuning.json`), followed by the Icon Reference.
- **New keys in `layout/tuning.json`:** `figures` places each figure and may give it a width, a caption and a side; `icon_fixes` cleans single icons; `alts` holds the text alternatives; `keep_parts` and `part_pages` keep boss entries whole; `toc_entries` puts sub-heads in the contents; `rule_heads` sets a sub-head as a rule and not as a boss's name; `set_apart` tints a block; `air` gives the spacing of a page some room; `column_at` starts a column; `no_rule` leaves out the line over a boss that heads a column in §17.2 (change it if another boss comes to stand there); `alone` on a chapter's painting gives it the first column; `end_art` places closing paintings, with `min`, `column` and `space`. Short last words are avoided by the `snug` entries of `build/layout_plan.json`; after a change to `.snug` in the CSS build in full.
- **The PDF is tagged:** structure tree, language, a text alternative on every figure, table headers, artifacts, XMP metadata. It opens as two pages with the cover alone. (Since version 12 it declares PDF/UA-1; the reading order is checked with `tools/read_aloud.py`; no person has yet read it with a screen reader.)
- **Trial builds** of single chapters (`--only`) keep their own page map and report beside their PDF; `--start-page N` gives the first page its number and side in the book.

Version 10 (2026-12-15) is the book after the final review (section 49 of `41_rules_workshop.md`): twenty-eight sentences changed to close open cases and mend consistency, no rule changed; 28,771 words. In the layout a list stays with the sentence that introduces it, the last two words of a paragraph and an icon with its neighbours are bound (`Chapter.bind` in `tools/build_pdf.py`), wrapped contents lines hang, a foot gallery keeps 26 pt clear of the folio, a closing painting needs 190 pt, a figure may float beside a list (`float` in `layout/tuning.json`), a chapter may end on a plate page of its own (`end_page`), the plain campaign tables share one grid, and the back cover carries the title, the opening of the Introduction and the legal line on a ground made by `tools/make_layout_assets.py` (`back()`). The planner sets each frontispiece size twice, once refusing any move that adds a page, and keeps the cheaper plan. After a change to the CSS that alters the layout, delete `build/layout_plan.json` and build in full: `--reuse` would keep the old plan.

Version 9 (2026-12-15) is the same text in a reconsidered design (section 48 of `41_rules_workshop.md`). A painting is shown whole or not at all: each chapter opens with one as a frontispiece, in its own shape, at the head of the first column or across the measure, and nothing is cropped, stretched or blurred. No painting stands between sections; every other picture is a component, captioned, in the chapter that uses it. A section stands whole on one page wherever it can: `_plan_whole` in `tools/build_pdf.py` sets each chapter alone for every size its frontispiece may take, moves a section to the next page only when it would otherwise run over the foot of its page, leaves room of 140 pt or less empty, and fills deeper room (to 340 pt) with a row of the chapter's components. The book fell from 70 pages to 64 and from 69 paintings to 25; two numbered sections still run over a page, one of them longer than a page. The band compositor of version 8 (`compose`, `build/band/`) is removed. The older rule for section starts and its column illustrations remain in the build, switched off by `section_starts.mode` = `whole` in `layout/tuning.json`; `tools/assign_plates.py` served that rule and is not part of the build now.

Version 8 (2026-12-14) is version 7 with its paintings reframed (section 47 of `41_rules_workshop.md`): the same text and pagination. The band under a chapter title is 520 x 120.6 pt, more than four times as wide as it is high, and a strip that wide across a portrait painting had cut most figures at the brow or the chest. Sixteen of the 25 bands and four of the five closing paintings are now framed on their subject by `compose` in `tools/make_layout_assets.py`: a figure is shown from the crown to the shoulders, and where the band reaches past the edge of the painting, the painting's own ground is carried on to either side. Three bands changed their painting. The framed copies are written to `build/band/`; the saved HTML still names the asset files.

Version 7 (2026-12-14) is version 6 in a new dress (section 45 of `41_rules_workshop.md`): the same text, the same pagination, the look of the published rulebooks. The book is set on the leaves of a tome, `build/tex/leaf_left.jpg` and `leaf_right.jpg`, which `tools/make_layout_assets.py` cuts from the two parchment leaves of the 2022 rulebook and the build sets as the grounds of left-hand and right-hand pages. Chapter titles stand between two knotted rules above a framed band of the chapter's painting, every painting has a keyline and compass corners, the folio stands on a knotted rule, tables lose their black header bars and example boxes gain a frame. Three things were learnt about the renderer: a page ground is placed from the corner of the text block, not of the sheet, so the leaves are offset by the margins; a gradient given a size fills its whole box, so hairlines in margin boxes and pseudo-elements are drawn from a one-pixel image (`build/tex/ink.png`); and `calc()` is not taken in a background size, so a rule that must stop short of a knot is given as a share of its box. Blend modes are not supported, which is why the five diagrams scanned on a pale ground are given a transparent one.

Version 6 (2026-12-14) is version 5 with its icons made consistent (section 44 of `41_rules_workshop.md`): 232 inline icons where version 5 had 124, no rule changed; 28,699 words. Twenty-two icon files were added by `tools/make_extra_icons.py` or cut from cards outside the repository (a green die, enemy icons for the core set, Darkroot and Painted World of Ariamis, the skull and leap marks), and the Icon Reference page now lists rules icons only, since chapter 2 shows each enemy, boss and phantom icon beside its owner. Nine enemies still have no icon in the list, for want of artwork (44.3).

Version 5 (2026-12-14) is the book after five independent reviews (section 43 of `41_rules_workshop.md`): about a hundred sentences changed to close cases the book did not cover, the F.A.Q. chapter removed (its two answers repeat Appendix C), and the page faults of 43.5 repaired; 28,650 words. The layout gained four things. Digits in display lines are set from Caslon Figures, a font cut by `tools/make_fonts.py figures` from Libre Caslon Text at weight 560 and scaled to the capital height of Cinzel, because Cinzel's figure 1 is a plain stem that reads as a capital I. Italics carry no margin: the right one parted a term from the comma after it, and the left one made WeasyPrint misjudge a line that the italic run exactly filled. The colophon has the page behind the cover to itself and the Foreword opens on the right-hand page after it, so that the book has an even number of pages and the back cover is the outside of the last leaf. An example box is kept in one piece only when it is under 480 characters (700 before), so that a long one cannot leave the foot of a column empty. A figure in `layout/tuning.json` may carry `upscale` and `badges`, with which a small card scan is enlarged and numbered call-outs drawn on it (the behaviour card of §15.5). The builder also stops setting a heading flush at a column head once that heading has left the column head: two settings could otherwise alternate until the pass limit.

Version 4 (2026-12-13) was the book after the design review of section 42 of `41_rules_workshop.md`: the party-size table of §8.3 changed, 22 procedural gaps closed, and two one-page appendices added (C, Changes from the Printed Rules; D, Quick Reference), each with its own title painting; 28,200 words. The layout needed one new setting: §8.3 is listed in `section_starts.never`, so that its table ends the opening page of chapter 8 and the chapter stays on two pages.

Version 3 (2026-11-25) was the book of the rules as finalised: the manuscript rewritten to the settled rules and consolidated (26,700 words; sections 22 and 38 of `41_rules_workshop.md`), laid out with the pipeline of version 2. What the layout needed for the shorter text, and what an independent page review found, is in section 39.4 of that record. Versions 3 (68 pages), 2 (124 pages, the 77,500-word text before the rewrite) and 1 (99 pages) are in the repository history; `17_final_report.md` describes version 2.

## 2. Pipeline

No InDesign-class tool is present in the environment. The book is typeset with the brief's second preferred pipeline: Markdown to HTML with pandoc, structured with BeautifulSoup, laid out by WeasyPrint with a stylesheet that implements `20_layout_spec.md`.

| Step | Tool | Version |
|---|---|---|
| Markdown to HTML | pandoc (`commonmark_x`) | 3.1.3 |
| Structuring, links, figures, section starts, illustrations, galleries | Python, BeautifulSoup | 4.15 |
| Layout and PDF | WeasyPrint | 70.0, with the patch in `tools/wp_patch.py` |
| Image preparation | Pillow | 12.3 |
| QA | PyMuPDF | 2.1 |

```
python3 tools/make_fonts.py                      # static cuts of Cinzel and Libre Caslon Text, and the Caslon Figures font
python3 tools/make_layout_assets.py              # trimmed icons, figure crops, page grounds
python3 tools/make_diagrams.py                   # the drawn figures, as SVG in assets/diagrams/
python3 tools/build_pdf.py                       # build/book.pdf, .html, pagemap.json, layout_plan.json, plan_trace.json (about 7 minutes)
python3 tools/build_pdf.py --reuse               # the same book from the saved layout plan (about 3 minutes)
python3 tools/mark_asset_placement.py            # work/asset_placement.json: where each asset file is used
python3 tools/build_asset_docs.py                # 21_asset_manifest.csv and 22_asset_extraction_log.md
python3 tools/qa_pdf.py                          # automated QA; exits 1 on any failure
python3 tools/build_layout_spec.py               # 20_layout_spec.md
```

`build_pdf.py --only 08,09` builds single chapters for proofing. The build exits 1 if a cross-reference does not resolve or an icon is missing. The final file is a copy of `build/book.pdf` under the `31_final_…` name.

### How a build runs

1. Each `10_manuscript_chapter_NN_*.md` file (and `12_glossary.md` as chapter 21) is converted and wrapped: the title over its painting, intro, one two-column flow, sections, example boxes, tables, figures, the closing ornament.
2. `{{icon:ast-NNNN-slug}}` tokens become inline images. `(see §N.M)` references and italic glossary keywords become links.
3. **Planning (per chapter, in parallel).** Each chapter is rendered alone until its section starts settle. A numbered section that would begin in the right-hand column with 600 pt or less of the column left starts a new page; one that would begin in the left-hand column with 345 pt or less left starts a new column; a section already within 90 pt of a column head is left alone, and a chapter's closing section shorter than 400 pt never starts a new page. The thresholds are in `layout/tuning.json` (`section_starts`).
4. **Measuring passes (whole book).** The build reads back where every element fell. The room left before each section break is measured, largest first, and an illustration is chosen for it: from the chapter's own pictures first, then from the general pool. A painting is set at the full column width or not at all; two may be stacked; none is used twice. A break whose room is larger than 130 pt and takes no picture is given up: the section runs on, and the chapter is measured again. The room under each chapter's closing ornament is measured for its gallery.
5. **Verifying passes.** Illustrations and galleries are set and the book is rendered again. A picture or gallery that slipped to another page or column is withdrawn (one per chapter per pass, since one slip moves everything after it), and so is a closing ornament that now stands alone at the head of a page; the book is rendered until nothing moves. A full build takes between six and fifteen renders. A heading that opens a column after an unforced break is set flush with the column head, so that the two columns start level. Where that would let the heading slip back to the foot of the column before, it is pinned to the column head instead.
6. The contents page takes its page numbers from WeasyPrint's `target-counter`, so they cannot drift from the pages.
7. **Added for version 3.** A chapter with no product pictures of its own closes on a painting set across both columns and cropped to the room left (`heroes.<chapter>.end_art` in `layout/tuning.json`). A chapter named in `ref_chapters` (Appendix B) is set in one wide column so that its seven-column tables fit, and the sentence that introduces a table there stays with it. A chapter named in `no_endmark` has no closing ornament (chapter 20, which then fits on its opening page), and `section_starts.never` lists sections that must not be moved to a new column or page. Italic runs carry a hairline of margin, because the renderer sets the word space beside a change of typeface narrower than the others on a justified line.

The plan is saved in `build/layout_plan.json`; `--reuse` builds the other edition from it, so the two paginate alike.

### The WeasyPrint patch

WeasyPrint balances the last column set of a multi-column container by growing the trial height by the height of the first leftover block. With sections wrapped in blocks, that step is a whole section, and the last page of a chapter ends with one column far longer than the other. `tools/wp_patch.py` makes the step the first line or first unbreakable block. It is applied at import and reports if the WeasyPrint source no longer matches; the build then runs unpatched and says so (`"patch": false` in the build report).

Version 11 adds patches to the same file: the step of the balancing is walked again in smaller ones; a justified line is measured as it will be drawn, so that it ends on the margin; a JPEG passes through without being packed again, and large cut-out pictures are stored as JPEG with a mask; one link is written once and not for every run of text in it; and letter-spaced words, and words at the end of a line, are read out whole when the text is copied.

A second patch in the same file (version 5) concerns a first line that overflows by a rounding error. WeasyPrint's measure of the first line of a text run can exceed the room it was given by a fraction of a pixel. It then treats the line as too long, and where the run follows an italic keyword it moves the keyword and all that follows to the next line, leaving three or four words stretched across the column. A line within 0.75 px of its room is taken as fitting.

## 3. Substitutions

| Brief or source | Used here | Why |
|---|---|---|
| InDesign, or pandoc to LaTeX | pandoc to HTML to WeasyPrint | no InDesign in the environment; WeasyPrint is the brief's named alternative and gives CSS control of the two-column flow |
| OptimusPrinceps (display face of the source books) | Cinzel, SIL OFL | no font file of the source face was supplied; approved at Gate 1 (OQ-33) |
| Figures of the display face | Caslon Figures: the digits of Libre Caslon Text, SIL OFL, at the capital height of Cinzel | Cinzel's 1 reads as a capital I in letter-spaced capitals |
| Adobe Caslon Pro (body) | Libre Caslon Text, SIL OFL | as above |
| Helvetica (small print) | body face | no sans is needed |
| Anatomy diagrams redrawn over the extracted plates (OQ-03) | drawn figures with the printed card inside them and numbered call-outs keyed to the list beside it | the call-outs match the order of the rules, and the lettering is sharp |
| CMYK print master | sRGB | WeasyPrint writes RGB; see §5 |

The substitutions of version 1 that the rights question had forced are gone: the cover is the painted cover composition with the DARK SOULS logo, every chapter opens with a painting, and the anatomy plates show their printed illustrations (author's confirmation of 2026-11-11; `05_gate1_decisions.md`, section 4).

Fonts are cut from the variable OFL files by `tools/make_fonts.py`, which also removes the discretionary and historical ligature features and the `s_t` and `s_p` ligatures of the italic. Licence texts are in `assets/fonts/`.

## 4. Automated QA

`tools/qa_pdf.py` reads the finished PDF, the saved HTML, the page map, the build report, and the manifest. Result: **QA PASSED** (`32_pdf_qa_report.md`).

| Brief criterion | Check | Result |
|---|---|---|
| No unresolved placeholders | no `{{…}}`, `[ASSET…]`, `[MECHANICAL CHANGE]`, tag, or template text in the PDF text; no unresolved reference or missing icon in the build report; every section reference in the text is a live link; every icon token in the manuscript is an icon in the book (281 tokens) | pass |
| No overflow boxes | no text outside the side margins; all fonts embedded; no fallback typeface | pass |
| No orphan headings | no heading within 34 pt of a column foot | pass |
| No widow rows in tables | no body row alone at the head or foot of a column where a table breaks (32 tables, none broken) | pass |
| All cross-references resolve | 1,943 internal links, none dangling; `tools/xref_check.py` reports 0 broken references in the manuscript | pass |
| Page count within 10% of target | 78 pages against a target of 78 (the target follows the text: it was 130 for the 77,500 words of version 2) | pass |
| Style report at zero | `13_style_enforcement_report.md`: 0 violations | pass |
| No external citation | no rulebook, edition, publisher, or page citation in the PDF text (the colophon's nominative statement is the one permitted mention; Appendix B names "the 2017 rulebook" once, to say whom it is for, and cites no page of it) | pass |
| Every extracted asset present | see below | pass, with the deviation stated below |
| (added) completeness | all 1,072 manuscript passages are found in the PDF text | pass |
| (added) privacy | no purchaser watermark, name, or e-mail address in the PDF text | pass |
| (added) no repeats | no painting, miniature, board, or card is shown twice | pass |

**Deviation on "every extracted asset is present".** The manifest holds 764 records of pictures, icons, drawings, fonts and textures. 375 are marked placed (338 picture files of their own, the others drawn into a figure). 365 are not, and each carries a reason in the manifest's placement column: earlier-edition and unused icons, images of components these rules do not use, alternates and details of a picture that is placed, card faces and paintings for which the layout had no room, source diagrams that carry source text, reference frames, type specimens, spare ornaments and textures. QA checks both directions: everything marked `placed` is in the book, and everything extracted but not placed says why.

Informational results (not failures): 19 columns end more than 60 pt short in mid-chapter (several of them only by the test's own tolerance, where a painting runs to the foot), where a table, an example box, a kept list, or a kept heading would not fit, or where a section starts the next column and the room was too small for a picture; measured line length is 53 characters (median).

An independent page-by-page review followed the automated QA of the first version 3 build. It found the body typesetting sound (no text clipped, overlapping or outside the margins; the contents accurate; running heads and folios consistent) and reported two errors and a number of layout faults: the numbered lists beside the enemy and boss data cards no longer matched the call-outs on the cards, one chapter opening was nearly empty, five pictures appeared twice in different crops or files, and several chapter ends were bare. Each was mended and the book rebuilt; the findings and what was done about each are in section 39.4 of `41_rules_workshop.md`. (The reviews of version 2 are `work/phase3/pdf_review_v2.md` and `work/phase3/pdf_review_v2_final.md`; that of version 1 is `work/phase2c/pdf_review.md`.)

## 5. Limits a printer should know

- **Colour.** The files are sRGB. A press needs conversion to its CMYK profile; the palette's CMYK values in `20_layout_spec.md` §4 are the targets for the ink and gold tones. Rich black text will convert to four-colour black unless the conversion maps `#231f20` to K only.
- **Bleed.** The cover and back cover are drawn to the trim with no bleed, and there are no crop marks. For trimmed printing, add 0.125 in of bleed to the first and last pages.
- **Image resolution.** The source PDFs are web exports. Measured at placed size, of the 44 pictures between the covers that take more than 20,000 square points, 11 are 300 ppi or better, 19 are between 200 and 299 and 14 between 150 and 199; none is below 150. Among the small pictures of cards one, on page 18, is at 135. Some scans of cards and the dashboard are soft in the source itself. Higher-resolution originals would drop in under the same file names.
- **Fonts.** Embedded as subsets. Both are OFL.
- **PDF standard.** Tagged PDF 1.7, PDF/UA-1, not PDF/X. WeasyPrint can write PDF/A; a PDF/X file needs a prepress tool.

## 6. Rights and what is not shown

The author confirmed on 2026-11-11 that they own the rights in all source material, painted illustrations, and artwork. The paintings, card faces, dashboards, and card fans that version 1 withheld were then extracted (`22_asset_extraction_log.md`, "Later additions"), and the masks over the anatomy plates were removed.

Two things are still deliberately absent:

- **Art from the two community rulebooks.** Their illustrations are credited to third parties and are outside the author's statement; none was extracted.
- **The purchaser line.** The 2022 rulebook and the expansion booklets print a line naming their purchaser at the top of each page. It is a separate text object, not part of any image. Every Phase 3 file was taken from an embedded image object, and the data cards of version 12 were put together from the layers of the page, without that line, and QA searches the finished PDF for the line.

## 7. Handing the book to a designer

A designer who prefers InDesign can work from the same sources without further questions:

- text: the `10_manuscript_chapter_*.md` files and `12_glossary.md`, in book order (see `20_layout_spec.md` §10);
- styles: `layout/book.css` is the complete paragraph and character style sheet (type scale in `20_layout_spec.md` §3, palette in §4);
- master pages: one chapter-opening master (title over a painting, intro, two columns) and one text master (running head, two columns, folio with knot squares), specified in `20_layout_spec.md` §1, §2, and §6;
- assets: `21_asset_manifest.csv` lists every file, its placement, and its status; `work/asset_placement.json` lists placements file by file; `layout/art_candidates.json` describes every painting, card face, and board (subject, size, suggested chapter); `layout/tuning.json` holds every decision made by eye (figure positions and crops, the painting behind each chapter title, illustration pools, gallery pools, captions, section-start thresholds);
- export: US Letter, two-page spreads off, sRGB for screen or the printer's CMYK profile for press, fonts subset-embedded, bookmarks and hyperlinks on.

## 8. Versioning

The file name carries the version. Version 1 (99 pages) was the book before the final rulings; it is in the repository history. Version 2 was the book of the first final rulings (124 pages); it is in the repository history too. Version 3 (68 pages) was the book of the rules as finalised in section 38; it is in the repository history. Version 4 (70 pages) was the book after the review of section 42; it is in the repository history. Version 5 (70 pages) was the book after the reviews of section 43; it is in the repository history. Version 6 (70 pages) was version 5 with the icons of section 44; it is in the repository history. Version 7 (70 pages) was version 6 in the look of section 45, and from section 46 the only edition; it is in the repository history. Version 8 (70 pages) was version 7 with its paintings reframed (section 47); it is in the repository history. Version 9 (64 pages) was the same text in the design of section 48; it is in the repository history. Version 10 (64 pages) was version 9 after the final review of section 49; it is in the repository history. Version 11 (64 pages) was the book of the frozen rules in a new art direction (sections 50 and 51); it is in the repository history. Version 12 (72 pages) was the book of the author's second list (section 52); it is in the repository history. Version 13 (78 pages) was the book of the author's rulings (section 53); it is in the repository history. Version 14 (78 pages) was the same text before pages 45 and 46 were recomposed; it is in the repository history. Version 15 (78 pages) was the same book with drawn cards in the diagrams of pages 17, 44 and 45; it is in the repository history. Version 16 (78 pages) was the same book with a drawn health dial; it is in the repository history. Version 17 (78 pages) is the finished book (section 54.9). A later build with changed content is saved as `_v18` and the change recorded in `41_rules_workshop.md`; a rebuild with unchanged content replaces the file of the same version.
