# Grammatical gender in embeddings: separating form, agreement, and meaning

Built for Kendal's LSA poster on Sanskrit, then extended to German, Russian, Spanish,
Italian, Latin and Ancient Greek, and to direct tests of semantic masculinity / femininity / neuterness.
**v4** added Spanish and Italian, two-way tests, per-noun man→woman scores and the Romance
old-neuter test (sections 7–9). **v5** adds Latin (LASLA; section 10) and splits the
abstractness test into derived vs. underived nouns in Sanskrit, German and Latin (section 11).
**v6** adds Ancient Greek (GLAUx, before 300 BC; section 12) and a frequency-threshold sweep
of the masculine-vs-feminine test in all seven languages (section 13).

## Design

**2 × 2 grid of models, 3 seeds each** (gensim FastText, skip-gram, dim 100, window 5, 5 epochs):

| | Subwords off (`max_n=0`, = word2vec) | Subwords on (n = 3–6) |
|---|---|---|
| **Lemma corpus** | context meaning only | + stem / derivational form |
| **Surface corpus** | + agreement in context | + stem and inflectional form |

- Lemma corpus: agreeing words collapse to one lemma (*sā → tad*, *sarvā → sarva*);
  gendered pronoun/possessive lemmas that UD keeps apart (*er/sie/es*, *он/она/оно*,
  *sein/ihr*, *его/её*) are collapsed to `PRON3`/`POSS3`.
- Calibration set: inanimate nouns, ≥ 90 % gender-consistent, frequency ≈ 80–110 per million
  tokens (Sanskrit ≥ 500, German ≥ 300, Russian ≥ 130, Spanish ≥ 80, Italian ≥ 55). Animates removed
  via DCS WordSem supersenses (Sanskrit), OdeNet / OMW → WordNet (German, Spanish, Italian; plus a
  short manual list for Romance: *persona, miembro, rey, animale…*), the UD `Animacy` feature (Russian).
  Sanskrit and German: only supersense-tagged nouns, so untagged animates cannot slip in.
- All p-values come from permuting gender labels over words (respects pair dependence).

Corpora: DCS (5.8M tokens), UD German-HDT (2.9M; IT news only), UD Russian-SynTagRus (1.2M),
UD Spanish AnCora + GSD (0.85M; news, Wikipedia), UD Italian ISDT + VIT + ParTUT + MarkIT (0.59M; mostly news, legal),
LASLA via LiLa (1.83M; classical Latin, 24 authors, hand-verified lemmas; prose 1.29M, verse 0.54M),
GLAUx (4.19M; Greek texts dated before 300 BC, Homer to Aristotle; automatic annotation).

## Files

Code, annotations and how to rerun everything: see `README.md` (scripts in `code/`, one pipeline per
language in `reproduce/`, hand annotations in `annotations/`). The tables below come from `results/`.
`annotations/knife_dict.tsv` is a demo list of DCS "knife" words. **Swap in Kendal's 50 lemmas**
(`lemma<TAB>F|M|N`).

---

## 1. How much gender each source carries

Balanced accuracy of a 5-fold logistic classifier (3-seed mean). Chance = 0.333.

| | Sanskrit | Russian | German |
|---|---|---|---|
| n (inanimate calibration nouns) | 452 | 520 | 317 |
| Stem class alone, no embeddings | 0.725 | **0.956** | 0.632 |
| Lemma, subwords off (meaning only) | 0.497 | 0.392 | 0.476 |
| Lemma, subwords on | 0.589 | 0.648 | 0.491 |
| Surface, subwords off | 0.797 | 0.770 | 0.873 |
| Surface, subwords on | 0.852 | 0.889 | 0.867 |
| **Subword gain** | +0.09 | **+0.26** | +0.02 |
| **Agreement gain** | +0.30 | +0.38 | +0.40 |

Robustness of the meaning-only cell:

| | Sanskrit | Russian | German |
|---|---|---|---|
| Full corpus | 0.497 | 0.392 | 0.476 |
| Size-matched to 1.2M tokens | 0.465 | (0.392) | 0.468 |
| Sanskrit without Mahābhārata, Rāmāyaṇa, Harivaṃśa | 0.513 | – | – |
| Form-blind class (SA *-a* M/N, RU *-ь* M/F: chance .5; DE *-C* 3-way: chance .33) | 0.600 | 0.634 | 0.502 |

**Reading:**
- Agreement is the largest source of gender information everywhere. Any model trained on
  inflected forms mostly reports agreement.
- The subword effect tracks how transparent the morphology is: large in Russian, moderate in
  Sanskrit, almost nothing in German. That was the prediction.
- Meaning alone predicts gender modestly above chance in all three languages: Sanskrit ≈
  German > Russian. The silhouette is ≈ 0 everywhere, so this is a weak linear tendency, not clusters.

## 2. The knife words (Sanskrit, demo list; 29 attested)

| Model | silhouette | p | within − between | p |
|---|---|---|---|---|
| lemma, off | −0.038 | 0.13 | 0.004 | 0.34 |
| lemma, on | 0.034 | 0.003 | 0.048 | 0.004 |
| surface, off | −0.061 | 0.31 | −0.009 | 0.62 |
| surface, on | 0.069 | 0.001 | 0.064 | 0.002 |

Gender clustering appears **only with subwords on**: Reviewer 3's confound. Rerun on Kendal's list.

## 3. The subword pull ("poll weights")

Change in a noun's similarity to its own gender centroid when subwords are switched on,
net of the global shift (lemma models, all nouns ≥ 20 tokens).

| Frequency | SA F | SA M | SA N | RU F | RU M | RU N |
|---|---|---|---|---|---|---|
| 20–50 | **+0.026** | +0.004 | −0.003 | +0.015 | +0.019 | **+0.037** |
| 50–100 | +0.022 | +0.004 | −0.001 | +0.013 | +0.018 | +0.034 |
| 100–200 | +0.017 | +0.003 | −0.003 | +0.012 | +0.017 | +0.031 |
| 200–500 | +0.017 | +0.003 | +0.001 | +0.010 | +0.014 | +0.019 |
| 500–1000 | +0.008 | +0.002 | +0.004 | +0.010 | +0.011 | +0.017 |
| ≥ 1000 | +0.001 | +0.002 | +0.004 | +0.008 | +0.009 | −0.015 |

- **Sanskrit:** lopsided toward feminine; largest for *-ikā* (+0.054), *-tā* (+0.036), *-ī*
  (+0.028), *-ā* (+0.019), plus neuter *-as* (+0.023).
- **Russian:** every gender is pulled, most strongly *-ние* (+0.061).
- **German:** small everywhere (F +0.005); largest for *-ung* (+0.014).
- In all three, the pull shrinks as frequency rises: rare words lean on their spelling.
  The downsampling experiment (50 nouns per gender, frequency fixed at K) shows the same
  decline (Sanskrit F: +0.018 at K = 10, +0.010 at K = 100), but it is too small to
  resolve the gender asymmetry.

## 4. Gender clustering within semantic domains (lemma, subwords off)

- **Sanskrit**, p < .01: act, artifact, attribute, cognition, food, location, object, plant,
  quantity, state. Not significant: body, communication, possession, relation, time.
- **German**, p < .01: act, communication, time. Not significant: most others.

Silhouettes are tiny (mostly < 0.05; Sanskrit plant 0.04, object 0.03, quantity 0.15).
22 tests per language need multiple-comparison correction.

## 5. Semantic masculinity, femininity, neuterness: the axis test

Three axes built in the meaning-only model (lemma, subwords off), each defined from words
*other than* the nouns being tested, then the inanimate nouns are projected onto them.
Cohen's d, 3-seed mean; p = max over seeds (label permutation, 2000 permutations).

- **Sex axis**: male → female, from animate pairs (*deva/devī, pitṛ/mātṛ…*; *Vater/Mutter…*; *отец/мать…*).
  Validation on held-out animates, F vs M: Sanskrit d = 1.96, Russian 1.34, German 0.78.
- **Animacy axis**: inanimate → animate, both sides balanced by gender, 50 random splits.
- **Abstractness axis**: concrete (artifact, object, substance, food, plant, body) → abstract
  (attribute, state, feeling, cognition, act, process), gender-balanced, 50 splits.

| Test | Sanskrit | Sanskrit, no epics | German | Russian |
|---|---|---|---|---|
| Sex: F vs M ("personification") | **+0.51** (p < .001) | +0.11 (p = .70) | **−0.59** (p < .001) | −0.20 (p = .06) |
| ↳ vs. random-axis null | p ≈ .02–.04 | p ≈ .49–.86 | p ≈ .02–.11 | p ≈ .16–.22 |
| Animacy: N vs M+F | −0.11 (p = .38) | −0.12 (p = .30) | +0.09 (p = .64) | −0.11 (p = .39) |
| Animacy: F vs M | +0.22 (p = .20) | +0.14 (p = .34) | **+0.71** (p < .001) | +0.02 (p = .86) |
| Abstractness: N vs M+F | **−0.27** (p = .008) | **−0.38** (p < .001) | **−0.45** (p = .005) | n/a |
| Abstractness: F vs M+N | +0.17 (p = .22) | +0.12 (p = .37) | +0.22 (p = .06) | n/a |
| Share of tagged nouns that are abstract (F / M / N) | .56 / .59 / .35 | .53 / .57 / .32 | .83 / .78 / .63 | n/a |

**What holds up:**
1. **No general semantic femininity or masculinity.** The sex-axis effect has opposite signs
   in Sanskrit and German and is absent in Russian. The Sanskrit effect **disappears when the
   epics are removed**. Its poles were war vocabulary (*saṃgrāma, raṇa, ratha, vadha*) at
   the male end and love/domestic/sensory vocabulary (*sneha, vivāha, gandha, lepa*) at the
   female end, a Mahābhārata genre effect. The German effect comes from IT-news topics:
   feminine institution nouns (*Regierung, Behörde, Schule, Polizei*) sit near the male pole.
2. **Neuter = concrete is the one cross-linguistic regularity** (but not in Latin; see section 11).
   Neuters are the least abstract gender in Sanskrit (with and without the epics) and in German,
   on the embedding axis and in plain WordNet counts, also among underived nouns. This fits neuters as the gender of substances, objects
   and things, i.e. the PIE inanimate class read as concreteness rather than lack of animacy.
3. **Neuters are not "less animate"** on the animacy axis, once the lexicon is clean.
4. **No support for feminine = abstract/collective** (the *-eh₂* prediction) at the level of
   gender: feminine vs. masculine shows no difference in abstractness in either language.
   Section 11: in Sanskrit, German and Latin the feminine *derived* abstracts are the most
   abstract nouns, but underived feminines are not. German feminines are
   *more animate* than masculines, apparently because feminine institution and collective
   nouns (*Regierung, Organisation, Behörde*) behave like agents. That *is* a
   collective-like profile, but it rests on one corpus and one genre.

## 6. Calibrations

**A. Planted fake suffix** (a random third of nouns get "-qz"; accuracy at recovering them, chance 0.5; 2 seeds):

| | Sanskrit | Russian | German |
|---|---|---|---|
| Subwords off | 0.487 | 0.481 | 0.487 |
| Subwords on | 0.787 | 0.942 | 0.625 |

The meaning-only cell is blind to pure form in every language.

**B. Power** (lemma/subwords off; planted P(label) = 0.5 ± δ by WordNet domain; detection rate at α = .05):

| δ | 0 | .05 | .10 | .15 | .20 | .30 |
|---|---|---|---|---|---|---|
| Sanskrit (n = 452) | .06 | .07 | .27 | .62 | .97 | 1.00 |
| German (n = 295) | .07 | .05 | .07 | .22 | .48 | .92 |

A 30 %/70 % domain split (δ = 0.2) is detected almost always in Sanskrit; δ ≤ 0.05 is invisible.

## 7. Two-way tests, all five languages (meaning only: lemma, subwords off)

Balanced accuracy, 5-fold CV, 3-seed mean; chance = 0.50. p from 200 label permutations
(floor .005). "Domain" = labels shuffled only within WordNet supersense, so the test asks
whether gender is predictable *beyond* the domain mix.

| | Masculine vs. feminine | Neuter vs. M + F | *-a* stems: M vs. N |
|---|---|---|---|
| Sanskrit | **0.66** (p ≤ .005; domain ≤ .005) | **0.61** (≤ .005; .005) | **0.62** (≤ .005; .02) |
| Sanskrit, no epics | **0.65** (≤ .005; ≤ .005) | **0.62** (≤ .005; .01) | **0.63** (≤ .005; .065) |
| Sanskrit, cut to 0.85M tokens | **0.63** (≤ .005; ≤ .005) | **0.61** (≤ .005; ≤ .005) | – |
| German | **0.66** (≤ .005; ≤ .005) | 0.55 (.025; .02) | – |
| German, cut to 0.85M tokens | **0.61** (≤ .005; .02) | 0.55 (.02; .015) | – |
| Russian | 0.50 (.72) | **0.57** (≤ .005; no WordNet) | – |
| Spanish (0.85M) | 0.50 (.62; .55) | (no neuter) | – |
| Italian (0.59M) | 0.54 (.02; .06) | (no neuter) | – |
| Latin (1.83M) | **0.63** (≤ .005; ≤ .005) | **0.59** (≤ .005; ≤ .005) | 2nd decl. *-us* M vs *-um* N: **0.70** (≤ .005; ≤ .005) |
| Latin, prose only (1.29M) | 0.58 (.025; .02) | **0.61** (≤ .005; ≤ .005) | 0.61 (.025; .045) |
| Greek (4.19M), ≥ 300 tokens | 0.54 (.35; .54) | 0.59 (.015; .01) | 2nd decl. *-ος* M vs *-ον* N: 0.56 (.085; .30) |
| Greek, ≥ 200 tokens | **0.61** (≤ .01; .02) | **0.57** (≤ .01; ≤ .01) | – |
| Greek, prose (3.49M), ≥ 250 | 0.59 (.12; .085) | **0.59** (≤ .005; ≤ .005) | 0.54 (.19) |
| Greek, no Aristotle/Hippocrates (2.79M), ≥ 200 | **0.63** (.01; .065) | 0.59 (.015; .025) | 0.60 (.01; .035) |

- **Masculine vs. feminine:** separable by meaning in Sanskrit, German, Latin and Greek (Greek
  at most thresholds, see section 13), also at Spanish corpus size. Not in Russian, Spanish, or (beyond a trace) Italian. Corpus size does not explain this.
- **Neuter vs. the rest:** separable in Sanskrit (also within *-a* stems, where masculine and
  neuter share almost all forms), Latin (also within the 2nd declension), Greek, Russian, and weakly German.

## 8. Per-noun man→woman scores (`results/out_sexscore/`)

Axis = mean of the unit pair offsets (*devī − deva*, …); score scaled so male pair words
average −1, female +1; 95 % interval from 200 pair bootstraps × 3 seeds; pair words scored
with their own pair left out.

| | Mean cosine between pair offsets (random: ≈ 0) | Held-out male / female pair words on correct side | Usable? |
|---|---|---|---|
| Sanskrit | 0.17 | 86 % / 100 % | yes |
| Sanskrit, no epics | – | 71 % / 94 % | yes |
| Russian | 0.05 | 64 % / 62 % | weak |
| German | 0.07 | 75 % / 71 % (female mean −0.06) | no |
| Spanish | 0.07 | 65 % / 38 % | no |
| Italian | 0.03 | 41 % / 77 % | no |

Sanskrit inanimates: grammatical gender barely moves the score (F −0.14, M −0.26, N −0.24), but
the ends are coherent and survive removing the epics (ρ = 0.85): adornment and love imagery
(*tilaka, nūpura, kapola, lākṣā, kokila*) vs. power, war, sovereignty, sacrifice
(*ojas, bala, vīrya, yaśas, kṣatra, saṃgrāma*) — a cultural gender association that cuts across
grammatical gender. Some female-leaning "inanimates" are names that slipped the animacy filter
(*Jayā, Vijayā, Bhadrā, Rambhā, brāhmaṇī*).

## 9. Spanish and Italian

**Grid** (balanced accuracy, 2 genders, chance 0.50; Sanskrit/German/Russian in §1 are 3-way, chance 0.33):

| | Spanish | Italian |
|---|---|---|
| n (inanimate calibration nouns) | 426 | 491 |
| Stem class alone | 0.908 | 0.928 |
| Lemma, subwords off (meaning only) | 0.495 | 0.543 |
| Lemma, subwords on | 0.689 | 0.778 |
| Surface, subwords off | 0.966 | 0.949 |
| Surface, subwords on | 0.977 | 0.965 |

Same ordering as elsewhere: agreement ≫ form ≫ meaning; meaning alone ≈ chance.

**Axes:** the man→woman axis does not validate on animates (Spanish d = 0.50, Italian −0.04),
so no sex-axis claims for Romance; its Italian "poles" are politics vs. economy news vocabulary.
Abstractness: feminines slightly more abstract in Spanish (d = +0.21, p = .03), not Italian
(+0.09, p = .38). WordNet abstract share F / M: Spanish .73 / .70, Italian .83 / .71.

**Old neuters inside the masculine** (`annotations/romance/latin_source.tsv`, my etymological annotation —
needs checking): calibration masculines from Latin/Greek neuters (*cuerpo, tiempo, precio,
corpo, mare, cuore, sistema…*) vs. from Latin masculines (*año, campo, mundo, anno, muro, sole…*).

| | Spanish | Italian |
|---|---|---|
| n old-neuter / old-masculine | 57 / 54 | 69 / 70 |
| WordNet abstract share, old-N vs. old-M | .58 vs .79 (Fisher p = .11) | .50 vs .75 (p = .048) |
| Abstractness axis (embedding), old-N vs. old-M | d = +0.08 (p = .65) | d = +0.20 (p = .25) |
| Meaning-only decoding, old-N vs. old-M | 0.44 (p = .84) | **0.59** (p = .02; domain .015) |

By WordNet tag, the Romance old neuters look more concrete than the old masculines. In
Romance usage they sit no closer to the concrete pole. Italian shows a weak residual difference
by decoding; Spanish none. **Section 10 tests the same words in Latin: no difference there
either**, so the Romance WordNet difference is not inherited from Latin.

**Collectives from neuter plurals:** untestable with these corpora. The frequent ones are
lexicalized singulars (*arma, obra/opera, fiesta/festa, batalla/battaglia, hoja/foglia, gioia*);
genuine collectives (*leña/legna, frutta*) and the Italian *-a* plurals (*braccia, dita, mura,
uova*: tagged F under a M lemma) occur ≤ 18 times each. A web-scale corpus would be needed.

## 10. Latin (LASLA)

**Data.** 242 LASLA texts (Cicero 26 %, Seneca 17 %, Tacitus, Ovid, Pliny, Virgil, Caesar,
Curtius, Plautus, Lucretius, Horace and 13 others). Calibration set: inanimate,
WordNet-tagged, ≥ 90 % gender-consistent nouns with ≥ 175 tokens (≈ 95 per million, as for
the other languages): 401 nouns, F 177 / N 130 / M 94. Prose-only check: 1.29M tokens,
≥ 123 tokens, 380 nouns. Genre check = prose vs. full (the analogue of no-epics).

Data fixes, all recorded in `annotations/latin/`:
- LASLA's UD gender feature is wrong for some lemmas (*soror* M, *senex* N, *humus* and *fagus* M,
  *maiestas* M). Checked against Whitaker's Words: 98.7 % agreement for nouns ≥ 50 tokens;
  32 errors corrected by hand.
- Double-gender lemmas (*dies*, *populus* 'people' + 'poplar', *sanguis*, *aer*) are tagged
  *Fem,Masc* and drop out at the 90 % purity bar.
- Animacy from the Latin WordNet (person + animal ≥ half of non-"Tops" synsets) plus ~80 hand
  overrides.

**Grid** (3 genders, chance 0.33): stem class alone 0.896; lemma, subwords off 0.473;
lemma, subwords on 0.697; surface, subwords off 0.814; surface, subwords on 0.906.

**Two-way tests:** see section 7. Latin patterns with Sanskrit and German, not with its
Romance descendants: masculine vs. feminine 0.63, neuter vs. the rest 0.59, *-us* vs. *-um*
(identical except in nominative/accusative, like Sanskrit *-a* stems) 0.70, all beyond
domain. All three hold in prose alone.

**Axes** (lemma, subwords off; Cohen's d, p over 3 seeds):

| | Latin | Latin, prose |
|---|---|---|
| Sex-axis validation, held-out animates F vs M | 1.13 | 1.01 |
| Sex: F vs M | −0.35 (p = .013) | −0.48 (p = .002) |
| ↳ vs. random-axis null | p ≈ .47–.57 | – |
| Abstractness: F vs M+N | **+0.40** (p < .001) | **+0.44** (p < .001) |
| Abstractness: N vs M+F | −0.11 (p = .32) | −0.25 (p = .03) |
| WordNet abstract share F / M / N | .73 / .70 / .61 | .86 / .83 / .68 |

- **No personification.** Feminine inanimates lean slightly *male*, but random axes do as
  well (p ≈ .5). The poles are cultural, as in Sanskrit: war and state at the male end
  (*exercitus, senatus, gladius, seditio, uictoria, ciuitas*), nature, body, household at
  the female end (*umbra, luna, gemma, lacrima, mensa, cena*; also masculine *somnus, fons, ramus*).
- **Feminine = abstract** is real but derivational: see section 11.
- **Per-noun sex scores** validate only partly (held-out pair words on the correct side:
  male 62 %, female 87 %; prose 68 % / 50 %). Feminine *-us* trees lean female (*myrtus* +1.34,
  *laurus* +1.30, *ulmus* +1.00, *pinus* +0.55), but they are nearly all from verse and too few to test.

**Old neuters, tested in Latin** (`annotations/latin/old_class_latin.tsv`: the Latin etymons of the
Romance words in section 9; 48 neuter, 42 masculine with ≥ 30 tokens):

| | Latin | Latin, prose |
|---|---|---|
| Meaning-only decoding, N vs M | 0.55 (p = .21; domain .19) | 0.56 (p = .28) |
| WordNet abstract / concrete, N vs M | 29/11 vs 32/12 (Fisher p = 1.0) | – |

These particular words were not semantically distinct in Latin, so the Romance result says
nothing about loss. Only 90 words, though; the 2nd-declension test (254 words) shows that
masculine and neuter in general *are* distinguishable in Latin.

## 11. Abstractness: derived vs. underived nouns

Nouns with a productive abstract-forming suffix are set apart (Latin *-tas, -tio, -tudo, -ia,
-ium, -mentum, -men, -tus/-sus, -or, -ura*; Sanskrit *-tva, -tā, -ana, -ti, -man, -as, -ya, -tra*;
German *-ung, -heit, -keit, -schaft, -ion, -tät, -nis, -tum, -ismus, -ei, -ur, -ment*).
Abstractness axis, gender vs. the other two, Cohen's d (permutation p):

| | F, derived | F, underived | N, derived | N, underived | M, underived |
|---|---|---|---|---|---|
| Sanskrit | **+0.89** (.001) | −0.07 (.62) | **−0.64** (.001) | −0.22 (.08) | +0.21 (.06) |
| Sanskrit, no epics | **+0.90** (.001) | −0.09 (.46) | **−0.76** (< .001) | **−0.39** (.002) | **+0.35** (.001) |
| German | (54 F, 4 N) | +0.02 (.89) | – | **−0.41** (.008) | +0.29 (.03) |
| Latin | **+0.92** (< .001) | +0.22 (.11) | **−0.41** (.014) | +0.10 (.46) | **−0.47** (.004) |
| Latin, prose | **+0.60** (< .001) | +0.25 (.10) | **−0.46** (.003) | +0.04 (.78) | **−0.49** (.01) |
| Greek | **+1.12** (< .001) | **+0.43** (.003) | **−0.73** (.003) | **−0.44** (.002) | −0.00 (.98) |
| Greek, prose | **+0.74** (< .001) | **+0.35** (.02) | **−0.72** (.005) | **−0.37** (.01) | −0.01 (.97) |
| Greek, no Aristotle/Hippocrates | **+1.29** (< .001) | **+0.56** (< .001) | −0.60 (.01) | **−0.41** (.007) | −0.21 (.19) |

Greek suffixes counted as derived: *-σις/-ξις/-ψις, -μα, -ια/-εια, -της, -σύνη, -μός, -ευμα*.
**Greek is the one language where underived feminines are also abstract.** That effect sits
in the first-declension *-η/-α* feminines (+0.49, p = .002; *ὀργή, ἡδονή, λύπη, τιμή, τύχη,
ἀρχή, μάχη, φυγή, τροφή*), which include the old deverbal *-ā* action nouns, i.e. *-eh₂*
abstracts my suffix list does not count. Other underived feminines: +0.30 (p = .17), and even
these lean abstract only through *-τις/-ις* formations (*πίστις, ὕβρις, δύναμις, ἐλπίς*);
consonant-stem feminines are concrete (*χείρ, νύξ, χθών, σάρξ, φρήν*).

- **Feminine = abstract runs through noun formation.** In Sanskrit, German and Latin it exists
  only among derived nouns (the feminine abstract suffixes make the most abstract nouns).
  In Greek it also reaches the *-η/-α* action nouns, which are formations too.
  It is a link between gender and meaning carried by word-formation types.
- **Neuter = concrete survives without derivation** in German, Sanskrit (clearly without the
  epics) and Greek. **Not in Latin**, where underived masculines are the most concrete gender.
- So section 5's "neuter = concrete" holds in 3 of the 4 languages tested, not in Latin.

## 12. Ancient Greek (GLAUx)

**Data.** GLAUx texts with start date before 300 BC: 538 texts, 4.19M tokens (Aristotle 27 %,
Plato 16 %, Hippocratic corpus 10 %, Xenophon, Demosthenes, Homer, Herodotus, Euripides,
Thucydides…). Annotation is mostly automatic (morphology 97 %, lemma 99 %, animacy 89 %,
WordNet senses 82 %, per GLAUx). Gender = majority token tag; animate = ≥ half of tokens
tagged human / ethnonym / animal; domain = most frequent WordNet lexicographer file of the
token senses. Proper names (capitalized lemmas) are kept in the corpus but not tested.
Calibration set at ≥ 300 tokens (≈ 70 per million): 306 nouns, F 140 / N 99 / M 67.
Genre checks: prose only (3.49M), and without Aristotle and the Hippocratic corpus (2.79M).

**Grid** (3 genders, chance 0.33): stem class alone 0.839; lemma, subwords off 0.386;
lemma, subwords on 0.549; surface, subwords off 0.914; surface, subwords on 0.944.

**Two-way tests:** see section 7. Neuter vs. the rest separates in every version (0.57–0.59).
Masculine vs. feminine separates at most frequency thresholds (0.61–0.68; section 13) but not
at the 300-token set, which adds ~75 technical medical/philosophical nouns (*κοιλία, φλέψ, ὑστέρα,
σπέρμα, συλλογισμός*). The same full-corpus models reach 0.65 on the noun list of the
no-Aristotle/Hippocrates run, so this is the noun set, not the genre of the training text.

**Second-declension *-ος* M vs. F** (identical inflection; the most form-opaque test in the
project): 0.58 (p = .025), but **0.54 (p = .40) once the 25 compounds of *ὁδός*** (*ἔξοδος,
μέθοδος, περίοδος, σύνοδος…*) are removed. They inherit both gender and meaning from *ὁδός*.
No evidence that the *-ος* feminines (*νόσος, νῆσος, ψῆφος, ἤπειρος, ἄμπελος*) form a semantic class.
*-ος* M vs. *-ον* N: 0.56 (p = .085), 0.60 (p = .01) without Aristotle/Hippocrates.

**Axes** (lemma, subwords off):

| | Greek | Greek, prose | Greek, no Arist./Hipp. |
|---|---|---|---|
| Sex-axis validation, held-out animates F vs M | 1.13 | 1.23 | 1.29 |
| Sex: F vs M | **−0.63** (p < .001) | −0.43 (p = .009) | **−0.74** (p < .001) |
| ↳ vs. random-axis null | p ≈ .03–.05 | – | – |
| Abstractness: F vs M+N | **+0.68** (p < .001) | **+0.57** (p < .001) | **+0.80** (p < .001) |
| Abstractness: N vs M+F | **−0.56** (p < .001) | **−0.52** (p = .001) | **−0.49** (p = .001) |
| WordNet abstract share F / M / N | .70 / .41 / .36 | | |

- **Feminine inanimates lean male**, as in German and Latin, and here borderline beyond the
  random-axis null. The poles are again cultural: civic and intellectual words at the male end
  (*δῆμος, πόλεμος, λόγος, νόμος, δικαιοσύνη, ἐπιστήμη, πολιτεία*), body, womb, earth, house
  and marriage at the female end (*ὑστέρα, μήτρα, γαστήρ, χθών, νύξ, οἶκος, δόμος, γάμος, τόκος*).
  The feminine civic abstracts (*-σύνη, -ία*) pull the feminine mean toward the male end.
- **Per-noun sex scores validate** (held-out pair words on the correct side: male 83 %,
  female 76 %; mean offset cosine 0.10). Inanimate means: F −0.61, N −0.32, M −0.17.
- **Abstractness:** see section 11; Greek is the only language where it reaches underived feminines.

## 13. Frequency-threshold sweep: masculine vs. feminine

Meaning-only decoding at five frequency floors per language (100 permutations, p floor .01;
domain-preserving p in parentheses where WordNet tags exist). Bold = p ≤ .05 on both.

| | Thresholds (tokens) | Accuracy at each threshold |
|---|---|---|
| Sanskrit | 250 / 350 / 500 / 750 / 1000 | **0.63 / 0.63 / 0.66 / 0.63 / 0.63** |
| German | 150 / 200 / 300 / 450 / 600 | **0.60 / 0.62 / 0.66 / 0.66 / 0.75** |
| Greek | 100 / 150 / 200 / 300 / 450 | **0.68 / 0.67 / 0.61** / 0.54 / **0.61** |
| Latin | 100 / 130 / 175 / 250 / 350 | **0.63 / 0.61 / 0.63** / 0.57 / 0.54 |
| Italian | 30 / 40 / 55 / 80 / 110 | **0.55** / 0.54 / 0.54 / 0.54 / 0.52 |
| Spanish | 40 / 60 / 80 / 120 / 160 | 0.54 / 0.53 / 0.50 / 0.53 / 0.47 |
| Russian | 65 / 90 / 130 / 200 / 260 | 0.51 / 0.51 / 0.50 / 0.51 / 0.49 (no domain test) |

The split is stable: Sanskrit, German, Greek and Latin separate masculine from feminine by
meaning; Spanish and Russian do not at any threshold; Italian shows a trace. Latin's effect
fades among its most frequent nouns (≥ 250 tokens, 183 nouns); Sanskrit's does not even at 146 nouns.

---

## Corrections relative to v1 / v2

1. **Sanskrit noun lexicon was contaminated.** About 30 % of the v1/v2 calibration set was
   pronouns, particles and verb roots with occasional NOUN tags (*tad, ca, eva, bhū, kṛ*),
   proper names (*Yudhiṣṭhira, Kuntī*), and suffix lemmas (*tva, tā*). `clean_lexicon.py` fixes this.
   The headline Sanskrit numbers barely moved (meaning-only 0.514 → 0.497), but the
   v1/v2 "neuters are least animate" result disappeared.
2. **German v2 numbers were wrong.** Lowercasing merged nouns with verbs, so verbs with
   occasional nominal uses (*geben → das Geben*) entered as high-frequency neuters. That
   produced a spurious "strong German semantic signal" (0.59) and a spurious German subword
   pull on *-en*. With case preserved and the lexicon cleaned, German meaning-only is 0.476,
   about the same as Sanskrit. **The v2 claim that German matches Köpcke & Zubin-style
   semantic gender is withdrawn.** These data don't test it.
3. UD lemmatization keeps gendered pronouns apart; these are now collapsed (small effect).

## Caveats

- Each corpus is one genre, or dominated by one (DCS by the epics, HDT by IT news). The
  sex-axis results show genre can create apparent gender semantics. Any claim needs a
  genre check like the no-epics run.
- Russian has no WordNet in the `wn` index, so it has no domain or abstractness tests.
- German has few frequent animate feminines (14); its sex axis does not validate well.
  Spanish and Italian sex axes fail validation outright (small news corpora, few female words).
- Spanish and Italian corpora are small (0.85M, 0.59M); results there are "no effect detected",
  with the size-matched Sanskrit/German runs showing the tests can detect M/F effects at that size.
- `annotations/romance/latin_source.tsv` (Romance → Latin class and Latin etymon) is my own etymological
  annotation; check it. Same for the hand lists in `annotations/latin/`.
- Greek: GLAUx annotation is automatic (gender, animacy and senses can be wrong for rarer
  words); the Greek corpus spans ~500 years and several dialects. Results move with the
  frequency threshold (section 13), so report the sweep, not one cut-off.
- Latin genre: LASLA is classical literary Latin, Cicero-heavy (26 %). Prose vs. full is the
  only genre split run; an author split (without Cicero) is possible with `--exclude_author`.
- The Romance animacy filter uses each word's most common WordNet sense plus a manual list;
  German still includes *Person* among its inanimates.
- Compare patterns across languages, not third decimals: accuracies depend on each set's
  gender balance and semantic makeup.
