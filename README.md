# Dark Souls: The Board Game, Second Edition — rulebook production

An unofficial, non-commercial fan rulebook: edited manuscript, final rulings, layout, assets, and the typeset PDF.

| Read this | For |
|---|---|
| `10_manuscript_chapter_*.md`, `12_glossary.md` | **the manuscript: the rules, frozen** (one file per chapter; `tools/word_budget.py` counts it). The voice it is written in: `work/phase12/REWRITE_BRIEF.md`; the review standard: `work/phase12/REVIEW_RUBRIC.md` |
| `31_final_dark_souls_the_board_game_second_edition_v15.pdf` | **the finished book** (78 pages, US Letter, full colour; one edition for screen and home printing), built from the manuscript above. Earlier versions are in the repository history; `30_pdf_production_notes.md` says what each changed |
| `17_final_report.md` | the report on version 2 of the book. Later versions are reported in `41_rules_workshop.md`: version 3 in section 39, 4 in 42, 5 in 43, 6 in 44, 7 in 45 and 46, 8 in 47, 9 in 48, 10 in 49, 11 in 50 and 51, 12 in 52, 13 in 53 |
| `40_bloat_audit.md` | the audit of the rules text against the author's manuscript: where the 57,000 added words are, how they got there, and what should come out |
| `41_rules_workshop.md` | the design record, round by round, with every idea tested and the reason it was kept or dropped. **Search it before changing a rule.** A later section overrides an earlier one. Start with section 50 (cards as printed, the rules as frozen, win rates and their limits) and 51 (the pages, the release reviews, what is not perfect) and 52 (version 12: the author's second list, the later reviews), 53 (version 13: the author's rulings on the open issues, the pages recomposed) and 54 (versions 14 and 15: its imperfections mended); then 38 (the settled rules and the consolidation of the text), 42 (the design set against the printed game, the party-size table) and 43 (five reviews and their rulings). Section 14 compares every rule across the 2017 and 2022 rules, the author's manuscript and 28 house rulesets |
| `pnp/` | **the print-and-play modules** (see `pnp/README.md`): the community Events Expansion II laid out for home printing from its maker's cards, five of them with changed text (`pnp/events/edits.json`), and the Tomb of Giants and Painted World of Ariamis encounter decks of this book (27 cards each); Letter and A4 PDFs; rebuilt with `tools/build_pnp.py`. `pnp/play_aid/` is one sheet with a two-sided party card for two, three and four characters and twelve hollow markers (`tools/build_pnp_aid.py`) |
| `tools/sim/` | the rules simulator: the printed enemy, boss, encounter and equipment cards played move by move under the 2017 and 2022 rules, this book, and any variant. `test_sim.py` checks it (329 checks); `cell.py` measures win rates by party size, `campaign.py` The First Journey. The commands and output behind the published figures are in `work/phase15/sim_final.txt` |
| `06_final_rulings.md` | every rules question that was open, how it was settled, and on what evidence |
| `11_change_log.md` | every change to the source manuscript, with mechanical changes marked |
| `14_open_issues.md` | what remains: no rules question, only facts the supplied files cannot confirm |
| `01_audit_report.md`, `02_audit_table.csv`, `15_finding_status.csv` | the audit and the status of each finding |
| `16_gate2_report.md` | the report on version 1 (superseded in part by `17_final_report.md`) |
| `20_layout_spec.md`, `21_asset_manifest.csv`, `22_asset_extraction_log.md` | layout specification, asset manifest, extraction log |
| `work/phase15/sim_final.txt` | the simulator output behind the win rates of version 13, which versions 14 and 15 keep; the lone character's campaign is in `work/phase16/solo_campaign.txt` |
| `work/phase13/` | the working papers of version 11: the briefs, the rulings on both rounds of rules review, the simulator output and the art direction |
| `30_pdf_production_notes.md`, `32_pdf_qa_report.md` | how the PDF is built and checked, and what a printer needs to know |

Rebuild the book with the commands in `30_pdf_production_notes.md` §2.

Checks: `python3 tools/style_check.py 10_manuscript_chapter_*.md 12_glossary.md`, `python3 tools/xref_check.py`, `python3 tools/word_budget.py`, `PYTHONHASHSEED=0 python3 tools/sim/test_sim.py`, `python3 tools/qa_pdf.py`, `python3 tools/print_check.py` (margins, contrast and ink as a home printer has them), and veraPDF for PDF/UA (`30_pdf_production_notes.md` §4).
