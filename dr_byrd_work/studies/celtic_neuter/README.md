# Celtic neuter loss: one set of nouns, two reassignments

**Question.** Old Irish keeps the inherited neuter. Brittonic (Middle Welsh, Breton, Cornish) lost it
before the records begin. Irish lost it later, in the Middle Irish period. For cognate nouns that are
neuter in Old Irish, did Brittonic and Irish move them to the same gender, masculine or feminine,
more often than chance? If they did, the reassignment followed something systematic (form, meaning,
or an older pattern). If not, it was arbitrary. Latin → Romance is a third neuter loss we have
already measured (`RESULTS.md` §9–10).

Everything here runs on your own computer. No corpora or embeddings are needed: the inputs are the
NIL source file from DERBi PIE and dictionary lookups.

## Steps

From the `dr_byrd_work` folder (PowerShell or Git Bash):

```
python -m pip install -r requirements.txt
python code/celtic_neuter.py candidates
```

This reads `..\..\DERBi_PIE\data\etymological_dictionaries\NIL\nil_reflexes.csv` (pass
`--nil_source <path>` if yours is elsewhere) and writes, in the git-ignored folder
`private/celtic/`:

- `celtic_neuter_review.xlsx`: a README sheet and one row per Old Irish noun that NIL marks neuter
- `celtic_neuter_candidates.tsv`: the same rows as plain text

Each row has the PIE stem and a rough stem type, the Old Irish form and gloss, the Brittonic reflexes
with NIL's genders, any Middle or Modern Irish reflex NIL lists, and one gender vote per other branch.

**Fill in by hand** (in the xlsx, sheet "Old Irish neuters"):

| Column | What to enter | Source |
|---|---|---|
| `mir_gender` | M or F (N if still neuter, MF if variable) for the Middle Irish word | eDIL (dil.ie) |
| `nir_gender` | M or F in Modern Irish; blank if the word did not survive | focloir.ie, Ó Dónaill, Dinneen |
| `brit_gender_checked` | M or F, only to confirm or correct NIL's Brittonic gender | GPC (Welsh), Breton/Cornish dictionaries |
| `sem_class` | optional label (body, place, substance, abstract, artifact…) | your judgement |

**Drafts.** `candidates` pre-fills `nir_gender`, some `brit_gender_checked` and a draft `sem_class` from
`annotations/celtic/draft_fill.tsv`. Claude typed these values from memory; none has been checked
against a dictionary. Those rows have `fill_status = draft`. Check each value, correct it, and set
`fill_status` to `checked`. A `?` after a gender marks a low-confidence draft. `VN` in `sem_class`
marks verbal or action nouns. Spelling variants of one noun (áu/ó, teg/tech) share a row, listed in
`oir_variants`.

**Automatic checks.** Most drafts can be checked against open dictionary data on your own computer:

```
python code/celtic_lookup.py fetch    # one-time download (~60 MB) into corpora/celtic/ (git-ignored)
python code/celtic_lookup.py check    # fills *_auto columns in the review sheet; keeps a backup
```

- **Modern Irish:** gender from BuNaMo, the Irish National Morphology Database (Měchura 2014; about
  30,000 nouns, the data behind teanglann.ie), for the form in `nir_form`. This checks the gender of the
  form; whether that form really continues the Old Irish word is still a judgement to check.
- **Welsh, Breton, Cornish, Old Irish, Middle Irish:** gender from English Wiktionary, via the
  kaikki.org extracts. Old Irish coverage is fair; Middle Irish coverage is thin.
- Rows where every drafted value is confirmed get `fill_status = auto-checked`. Rows where a source
  disagrees get `CONFLICT`, and `auto_check` explains why. Rows you have marked `checked` are never
  changed. An empty `nir_gender` is filled from BuNaMo when BuNaMo gives a single gender.
- **Middle Irish gender (eDIL) has no open machine-readable source,** so `mir_gender` is still a manual
  step.

Then:

```
python code/celtic_neuter.py stats                  # all filled rows
python code/celtic_neuter.py stats --checked_only   # only rows you have verified
```

This prints the Irish × Brittonic 2 × 2 table, the agreement rate against the chance rate implied by
the margins, Cohen's kappa, a one-sided Fisher test and a permutation test. It repeats them for each stem
type and meaning class with at least 8 nouns, and writes `private/celtic/celtic_neuter_pairs.tsv`.

## What a first run on NIL shows (10 Oct 2026)

- 46 Old Irish nouns marked neuter in NIL (44 formations), after merging spelling variants. 19 have a
  Brittonic reflex with a known gender and 2 more have Brittonic reflexes of both genders. NIL lists a Middle or Modern Irish reflex for only 2, so the
  Irish side has to come from eDIL.
- **Brittonic sent nearly all of them to the masculine: 18 of 19.** With a margin that lopsided,
  agreement with Irish will mostly reflect how many neuters Irish made masculine, and kappa has little
  room to move. The informative cases are the Brittonic feminines (*mkymr. bad* F ← OIr *bath* N) and
  the Irish neuters that became feminine.
- So the sharper question is probably on the Irish side: **which Old Irish neuters went feminine, and
  is that predicted by stem type (s-stems, o-stems, *-men*), by meaning, or by the gender in other
  branches?** The sheet supports this: `stats` reports by `stem_type` and `sem_class`.

## Widening the list

NIL covers only nouns with a PIE formation. eDIL marks gender for every Old Irish noun, so a much longer
list of Old Irish neuters (several hundred) can be made from it. Append them as new rows in the same
sheet: `oir`, `oir_gloss`, `mir_gender`/`nir_gender` and, where a cognate exists, the Brittonic gender.
`stats` uses any row that has both an Irish and a Brittonic M/F, and the per-class breakdowns use the
rest.

## Caveats

- NIL genders for Brittonic are sometimes missing ("?"). Check those rows before trusting the
  margins.
- `stem_type` is a rough guess from the reconstructed stem's ending. Correct it where it matters.
- Middle Irish gender is often variable. Record MF rather than forcing a choice; `stats` then falls
  back to the Modern Irish gender.

## Wide version: every Old Irish neuter in Wiktionary

```
python code/celtic_lookup.py fetch        # also downloads Scottish Gaelic and Manx now
python code/celtic_lookup.py wide         # writes private/celtic/celtic_wide.xlsx and prints the tables
python code/celtic_lookup.py widestats    # tables again after you edit the sheet (exclude = x, sem_class)
```

English Wiktionary marks about 415 Old Irish nouns neuter. Most entries give the **Old Irish declension**
(the synchronic class, e.g. `o-neut`, `s-neut`, `n-n`) and a **Descendants** list with the Middle Irish,
Modern Irish, Scottish Gaelic and Manx forms. `wide` takes the descendants' genders from BuNaMo (Irish)
and Wiktionary (the others). Where the word is also in NIL, it adds NIL's **etymological** stem class.
The tables then show the outcome by each class separately. `class_mismatch` lists the nouns where the
synchronic and etymological classes disagree (*leth*: o-stem in Old Irish, s-stem in NIL), which are
the cases that show which class the reassignment followed.

First run (10 Oct 2026, Modern Irish, 136 nouns with a gender): s- and n-stem neuters went feminine
13 times out of 20, o-stem neuters 8 out of 70 (Fisher p ≈ 5 × 10⁻⁶). Among the class mismatches, *leth*
(→ *leath* F) and *aicned* (→ *aigne* F) went feminine despite being o-stems in Old Irish. Only 141
nouns have a Modern Irish descendant listed, so lost words drop out. Middle Irish coverage in
Wiktionary is thin (27 forms).
