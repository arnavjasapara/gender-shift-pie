# Per-word gender scores (Sanskrit, Greek, Latin)

One row per noun with at least 20 tokens. Made by `code/score_table.py` (`reproduce/scores.sh`).
All scores are out-of-sample: a word never helps predict itself.

| Column | Meaning |
|---|---|
| `gender`, `gender_purity`, `freq`, `stem_class`, `supersense` | from the noun lexicon (`supersense` = WordNet / DCS semantic domain) |
| `animate` | person or animal by the domain tag. **Sanskrit: 42 % of nouns are untagged, and untagged names (*Dhṛtarāṣṭra, Suyodhana*) are not caught; filter on `supersense != ""` for Sanskrit.** |
| `p_morph_M/F/N` | probability of each gender from **form** alone: last 1–5 letters of the lemma + stem class. Captures inflection class and derivational suffixes (mechanism a). |
| `p_sem_M/F/N` | probability of each gender from **meaning** alone: lemma vectors with subwords off (no form, no agreement), trained on inanimate nouns, averaged over 3 model seeds. |
| `nb_M/F/N` | gender shares of the 10 nearest inanimate nouns in meaning space: the local neighbour pull (mechanism c). |
| `sex_score` | position on the man→woman axis (RESULTS §8); only well validated for Sanskrit and Greek. |
| `p_morph_actual`, `p_sem_actual` | the two probabilities for the gender the word actually has |
| `sem_surplus` | `p_sem_actual − p_morph_actual`: how much better meaning than form accounts for the actual gender. High = the gender is unexpected from form but fits the meaning. |
| `morph_pred`, `sem_pred` | most probable gender by form / by meaning |
| `in_training` | in the meaning model's training set (inanimate, tagged, ≥ 90 % pure, ≥ 50 tokens) |

Out-of-fold balanced accuracy on the training sets (3 genders, chance 0.33):

| | Form | Meaning |
|---|---|---|
| Sanskrit (1,767 nouns) | 0.876 | 0.552 |
| Greek (1,202) | 0.874 | 0.476 |
| Latin (904) | 0.921 | 0.534 |

**Reading the scores.** Meaning scores are weak predictors (about 0.5 against 0.33) and noisy for
rare words: interpret them for nouns with ≥ 50 tokens, and compare groups of words rather than
single values. Animates are scored by a model trained on inanimates, so their `p_sem` is not meaningful.

Examples of high `sem_surplus` (form points elsewhere, meaning fits): Latin *aes, aequor, marmor*
(N), *humus, pinus* (F); Greek *χεῖλος, ὄρος, ἔθνος* (N), *βάσανος, ἄρκτος, γνάθος* (F); Sanskrit
*-ana* fire words *hutāśana, jvalana, anala* (M), gold and metal *śātakumbha, heman, trapu* (N).
