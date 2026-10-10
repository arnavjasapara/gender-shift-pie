# dr_byrd_work: grammatical gender and meaning in word embeddings

Andrew Byrd's analyses for the gender-shift project: how much of a noun's grammatical gender is
carried by **agreement**, by **word form**, and by **meaning alone**, tested in Sanskrit, Ancient
Greek, Latin, German, Russian, Spanish and Italian. It began as support for Kendal's LSA poster
on Sanskrit.

- **Findings, with all numbers:** `RESULTS.md`
- **Narrative write-up (9 Oct 2026), with case studies and next steps:** `WRITEUP.md`
- **Celtic neuter-loss study (runs locally from the NIL file, no corpora):** `studies/celtic_neuter/README.md`
- **Getting the corpora (not in git):** `DATA.md`, which has step-by-step instructions for Windows and Mac

## Quick start

```
cd dr_byrd_work
python -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\get_corpora.ps1 latin    # Windows; Mac/Linux: bash get_corpora.sh latin
python setup_wordnets.py
bash reproduce/latin.sh                                              # Windows: run this in Git Bash
```

## Layout

| Folder | In git? | Contents |
|---|---|---|
| `code/` | yes | all Python scripts (table below) |
| `reproduce/` | yes | one pipeline script per language; each writes into `results/` |
| `annotations/` | yes | hand-made inputs: male/female pairs, Latin gender and animacy fixes, Latin etymons of Romance nouns |
| `results/` | yes | output tables and logs behind every number in `RESULTS.md` (~5 MB) |
| `corpora/` | **no** | downloaded corpora (`get_corpora.*`, ~5.5 GB) |
| `work/` | **no** | prepared corpora and trained models (rebuilt by `reproduce/*.sh`, up to ~15 GB) |

## Pipelines

Run from `dr_byrd_work/`. On Windows use Git Bash. If your Python command is `py` or `python3`,
put `PY=py` in front, e.g. `PY=py bash reproduce/latin.sh`. Times are rough, for a 4-core laptop.

| Script | Needs (`get_corpora` names) | Time | Produces |
|---|---|---|---|
| `reproduce/sanskrit.sh` | `sanskrit` | 2–3 h | main + no-epics + size checks + calibrations (RESULTS §1–8, 11, 13) |
| `reproduce/german.sh` | `german` | 1–2 h | §1, 5, 7, 11, 13 |
| `reproduce/russian.sh` | `russian` | ~1 h | §1, 5, 7, 13 |
| `reproduce/romance.sh` | `spanish italian` | ~1 h | §7, 9, 13 |
| `reproduce/latin.sh` | `latin` | ~1 h | §7, 10, 11, 13 |
| `reproduce/greek.sh` | `greek` | 1–2 h | §7, 11, 12, 13 |
| `reproduce/scores.sh` | after sanskrit, greek, latin | ~5 min | per-word gender score tables (`results/scores/`) |
| `reproduce/all.sh` | everything | most of a day | all of the above |

Every step is printed as it runs (`+ python code/...`). Models are trained with all CPU cores, so
a rerun can differ from `results/` by about ±0.02 in accuracy (tested: a full Latin rerun stayed within that, with the same conclusions); `git diff results/` shows the differences.

## Scripts in `code/`

| Script | What it does |
|---|---|
| `prep.py` | DCS → lemma corpus, surface corpus, noun lexicon (gender, frequency, stem class, semantic domain). Optional 3rd argument: texts to exclude |
| `prep_ud.py` | the same for UD treebanks (`de`, `ru`, `es`, `it`) |
| `prep_lasla.py` | the same for LASLA (Latin), with Latin WordNet domains and the hand fixes in `annotations/latin/` |
| `prep_glaux.py` | the same for GLAUx (Greek): `--before -300`, `--prose_only`, `--exclude_author` |
| `clean_lexicon.py` | drops non-nouns, name-only entries and suffix lemmas from the noun lexicon |
| `train.py` | trains the 2 × 2 model grid (lemma/surface × subwords on/off), 3 seeds |
| `analyze.py` | gender classifiers per model, silhouette, subword pull, per-domain tests |
| `twoway.py` | meaning-only decoding of two groups (M vs F, N vs M+F, stem-class or custom groups), with plain and within-domain permutation tests |
| `axes.py` | man→woman, animacy and abstractness axes; projections of inanimate nouns |
| `axis_null.py` | control for the man→woman axis: random same-gender pairs |
| `sexscore.py` | per-noun man→woman score with bootstrap interval |
| `offsets.py` | how parallel the male→female pair offsets are |
| `abstract_deriv.py` | abstractness by gender, derived vs. underived nouns (`sa`, `de`, `la`, `grc`) |
| `score_table.py` | per-word scores: gender predicted from form vs. from meaning, neighbour vote, semantic surplus (`results/scores/`) |
| `export_nil.py` | exports DERBi PIE's NIL tables from MySQL into `private/nil/` (git-ignored); `--js` reads the login from the web app's `db.js` |
| `nil_gender_match.py` | gender of each Latin/Greek/Sanskrit NIL reflex (corpus, or DERBi dictionary when the link is to the reflex itself), formations whose reflexes disagree, review workbook in `private/nil/` |
| `nil_branch_compare.py` | Latin/Greek/Sanskrit nouns vs. the same NIL formation in all other branches, using NIL's own genders (`DERBi_PIE/data/etymological_dictionaries/NIL/nil_reflexes.csv`); review workbook in `private/nil/` |
| `greek_decl2.py` | Greek second-declension groups (*-ος* M/F, *-ον* N) for `twoway.py` |
| `whitaker_gender.py` | cross-checks LASLA genders against Whitaker's Words |
| `subsample.py` | cuts a corpus to a given size (size-matching) |
| `downsample.py`, `plant_suffix.py`, `power_curve.py` | calibrations: frequency, fake-suffix detection, power to detect planted meaning–gender links |

## Hand annotations to check

These were made during the analysis and have not been reviewed by anyone else yet:
- `annotations/latin/gender_fixes.tsv`: 32 corrections of LASLA gender tags
- `annotations/latin/animacy_overrides.tsv`: ~80 animacy corrections to the Latin WordNet call
- `annotations/romance/latin_source.tsv` and `annotations/latin/old_class_latin.tsv`: Latin source gender and etymon of Spanish/Italian nouns
- `annotations/pairs/*.tsv`: male/female pairs for the man→woman axis
