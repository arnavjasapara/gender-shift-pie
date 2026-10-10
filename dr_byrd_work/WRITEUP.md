# Gender, Form and Meaning in Indo-European

Andrew Byrd · write-up of 9 October 2026 (exported from the shared doc; detailed tables in `RESULTS.md`)

In word embeddings trained on lemmas, meaning alone predicts masculine vs. feminine in Sanskrit, German, Latin and Greek (balanced accuracy about 0.61–0.68), but not in Russian or Spanish. The signal runs through word-formation types and semantic classes, not through any general "femininity" of meaning. Among inherited nouns whose gender differs from cognates, almost none is a gender shift driven by meaning: form and inheritance win.

## 1. Question and design

We ask how much of a noun's grammatical gender can be recovered from its meaning alone, once agreement and the noun's own shape are taken out. The project began as Kendal's LSA poster on Sanskrit and was extended to German, Russian, Spanish, Italian, Latin and Ancient Greek.

The core device is a 2 × 2 grid of embedding models (gensim FastText, skip-gram, 100 dimensions, window 5, 3 seeds per cell):

|  | Subwords off | Subwords on (n = 3–6) |
| --- | --- | --- |
| Lemma corpus | context meaning only | + stem and derivational form |
| Surface corpus | + agreement in context | + stem and inflectional form |

In the lemma corpus every agreeing word collapses to its lemma, and gendered pronouns (*er/sie/es*, *он/она/оно*) are merged to one token. With subwords off the model cannot see spelling. The lemma / subwords-off cell is therefore the "meaning-only" model, and a planted fake suffix confirms it is blind to form (recovery 0.48–0.49, chance 0.50).

Tests, all on inanimate nouns that are at least 90 % consistent in gender:

- **Decoding**: 5-fold logistic regression on the vectors, balanced accuracy, p from label permutations. A stricter null shuffles labels only within WordNet domains, so a pass means gender is predictable beyond the mix of domains.
- **Axes**: a male → female axis from animate pairs (*deva/devī, pater/mater*), an inanimate → animate axis, and a concrete → abstract axis, each built from words other than those tested. Effects are Cohen's d with permutation p and a random-axis null.
- **Per-word scores**: for Sanskrit, Greek and Latin, out-of-fold probabilities of each gender from form (endings and stem class) and from meaning (vectors), plus a 10-neighbour vote.

## 2. Data

| Language | Corpus | Tokens | Calibration nouns | Gender annotation |
| --- | --- | --- | --- | --- |
| Sanskrit | DCS (Vedic to medieval) | 5.8M | 452 | hand, per token |
| Ancient Greek | GLAUx, before 300 BC | 4.19M | 306 | automatic, per token |
| German | UD German-HDT (IT news) | 2.9M | 317 | treebank |
| Latin | LASLA via LiLa (24 classical authors) | 1.83M | 401 | lexical, 32 lemmas corrected |
| Russian | UD SynTagRus | 1.2M | 520 | treebank |
| Spanish | UD AnCora + GSD | 0.85M | 426 | treebank |
| Italian | UD ISDT + VIT + ParTUT + MarkIT | 0.59M | 491 | treebank |

Calibration nouns are inanimate, at least 90 % gender-consistent, and frequent (roughly 70–110 per million tokens). Animates were removed with the best resource per language: DCS WordSem supersenses, OdeNet and Open Multilingual WordNet, the UD Animacy feature, the Latin WordNet (person + animal senses ≥ half, about 80 hand overrides), and GLAUx token animacy.

Data repairs worth knowing about:

- About 30 % of the first Sanskrit noun list was pronouns, particles, roots, names and suffix lemmas; `clean_lexicon.py` removes them.
- German had to keep case, or nominalized verbs (*das Geben*) entered as frequent neuters and inflated the German result.
- LASLA's UD gender is wrong for some lemmas (*soror* M, *senex* N, *humus* and *fagus* M); 32 were corrected against Whitaker's Words (98.7 % agreement otherwise).
- Genre checks: Sanskrit without the Mahābhārata, Rāmāyaṇa and Harivaṃśa; Latin prose only; Greek prose only and without Aristotle and the Hippocratic corpus.

## 3. How much gender each source carries

Agreement carries far more gender than anything else; form comes second; meaning alone is weak everywhere. Balanced accuracy, 3-way (chance 0.33) except Spanish and Italian (2-way, chance 0.50):

|  | Sanskrit | Greek | Latin | German | Russian | Spanish | Italian |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stem class alone | 0.725 | 0.839 | 0.896 | 0.632 | 0.956 | 0.908 | 0.928 |
| Meaning only (lemma, subwords off) | 0.497 | 0.386 | 0.473 | 0.476 | 0.392 | 0.495 | 0.543 |
| Lemma, subwords on | 0.589 | 0.549 | 0.697 | 0.491 | 0.648 | 0.689 | 0.778 |
| Surface, subwords off (agreement) | 0.797 | 0.914 | 0.814 | 0.873 | 0.770 | 0.966 | 0.949 |
| Surface, subwords on | 0.852 | 0.944 | 0.906 | 0.867 | 0.889 | 0.977 | 0.965 |

- Any model trained on inflected text mostly reports agreement (+0.30 to +0.40 over meaning only).
- How much subwords add tracks how transparent the morphology is: large in Russian (+0.26), moderate in Sanskrit (+0.09), almost nothing in German (+0.02).
- The subword pull toward a word's own gender is strongest for rare words and for feminine suffixes in Sanskrit (*-ikā*, *-tā*, *-ī*). Rare words lean on their spelling.
- Gender clustering in Kendal's knife words appears only with subwords on (silhouette p = .001–.003, vs .13–.31 with subwords off). That is the confound Reviewer 3 raised: the clustering comes from form, not meaning.

## 4. Meaning separates masculine from feminine in four languages

In Sanskrit, German, Greek and Latin a meaning-only classifier tells masculine from feminine inanimates apart above chance and beyond the WordNet domain mix. Russian and Spanish show nothing at any frequency floor; Italian shows a trace.

Meaning-only decoding, M vs F, balanced accuracy at five frequency floors (chance 0.50; bold = p ≤ .05 on label and domain-preserving permutations; 100 permutations, p floor .01; Russian has no domain test):

| | Thresholds (tokens) | Accuracy at each threshold |
| --- | --- | --- |
| German | 150 / 200 / 300 / 450 / 600 | **0.60 / 0.62 / 0.66 / 0.66 / 0.75** |
| Sanskrit | 250 / 350 / 500 / 750 / 1000 | **0.63 / 0.63 / 0.66 / 0.63 / 0.63** |
| Greek | 100 / 150 / 200 / 300 / 450 | **0.68 / 0.67 / 0.61** / 0.54 / **0.61** |
| Latin | 100 / 130 / 175 / 250 / 350 | **0.63 / 0.61 / 0.63** / 0.57 / 0.54 |
| Italian | 30 / 40 / 55 / 80 / 110 | **0.55** / 0.54 / 0.54 / 0.54 / 0.52 |
| Spanish | 40 / 60 / 80 / 120 / 160 | 0.54 / 0.53 / 0.50 / 0.53 / 0.47 |
| Russian | 65 / 90 / 130 / 200 / 260 | 0.51 / 0.51 / 0.50 / 0.51 / 0.49 |

The split does not follow corpus size: Sanskrit and German cut to the Spanish corpus size (0.85M tokens) still separate (0.63, 0.61). Greek dips at the 300-token floor, which adds about 75 technical medical and philosophical nouns. Latin fades among its most frequent nouns.

Neuter vs. the rest is also separable wherever there is a neuter: Sanskrit 0.61, Latin 0.59, Greek 0.57–0.59, Russian 0.57, German 0.55. Within forms that are nearly identical, meaning still separates genders: Sanskrit *-a* stems M vs. N 0.62–0.63, Latin 2nd-declension *-us* vs. *-um* 0.70. Greek *-ος* M vs. F reaches 0.58, but 0.54 (n.s.) once the 25 compounds of ὁδός are removed.

## 5. What the semantic signal is

The meaning signal is real but specific: feminine = abstract through derivational suffixes, neuter = concrete in three of four old languages, and no personification of feminine or masculine nouns.

**Feminine = abstract is carried by word formation.** Splitting nouns into derived (productive abstract suffixes) and underived shows where the effect lives. Abstractness axis, Cohen's d against the other two genders:

|  | F derived | F underived | N derived | N underived | M underived |
| --- | --- | --- | --- | --- | --- |
| Sanskrit | **+0.89** | −0.07 | **−0.64** | −0.22 | +0.21 |
| Sanskrit, no epics | **+0.90** | −0.09 | **−0.76** | **−0.39** | **+0.35** |
| German | (few) | +0.02 | – | **−0.41** | +0.29 |
| Latin | **+0.92** | +0.22 | **−0.41** | +0.10 | **−0.47** |
| Greek | **+1.12** | **+0.43** | **−0.73** | **−0.44** | −0.00 |

Bold = p < .05. Greek is the one language where underived feminines are also abstract, and that sits in the first-declension *-ē/-ā* nouns (*ὀργή, ἡδονή, τιμή, τύχη, φυγή*), i.e. the old deverbal *-eh₂* action nouns. Greek consonant-stem feminines are concrete (*χείρ, νύξ, χθών, σάρξ*). Underived masculine vs. feminine still decodes above chance by meaning (Sanskrit 0.67, Latin 0.66, German 0.63, Greek 0.58), so derivation is not the whole story.

**Neuter = concrete** holds without derivation in Sanskrit, German and Greek, not in Latin, where underived masculines are the most concrete. Within Sanskrit *-a* stems, masculine and neuter share nearly every form, yet meaning separates them (0.62–0.67): neuters are substances, metals and results; masculines are processes, drives, fire and the body. The *ghañ* (vṛddhi, masculine) formations are a caveat here.

**No personification.** The male → female axis validates on animates (d = 1.0–2.0 in Sanskrit, Latin, Greek), but inanimate feminines do not lean female. In Latin, German and Greek they lean slightly male, and random axes often do as much. The Sanskrit "female" effect disappears without the epics. Its poles were a Mahābhārata genre effect: war vocabulary vs. love and domestic vocabulary.

**Cultural poles cut across gender.** Per-word sex scores have coherent ends in every old language: power, war, state and civic life at the male end (Sanskrit *ojas, bala, kṣatra*; Latin *exercitus, senatus*; Greek *δῆμος, νόμος*), adornment, body, household, earth and marriage at the female end (*tilaka, nūpura*; *gemma, mensa*; *χθών, οἶκος, γάμος*). These are cultural associations, and grammatical gender barely moves them (Sanskrit inanimate means: F −0.14, M −0.26, N −0.24).

**Trees.** Feminine trees are a real IE pattern (Latin *-us* and Greek *-ος* feminine trees). Latin *myrtus, laurus, ulmus* lean female on the sex axis, but they come almost only from verse and are too few to test. Sanskrit tree names follow the *-a* stem default (masculine), the clearest case of form overriding an inherited semantic class.

**Romance.** By WordNet tag the Romance old neuters (*cuerpo, tiempo, corpo, mare*) look more concrete than old masculines (Italian p = .048). The same Latin etymons show no difference in Latin (decoding 0.55, p = .21), so this is not inherited.

## 6. Inherited nouns: score table and NIL comparison

The study's main question for Arnav: among inherited nouns in Latin, Greek and Sanskrit whose gender differs from their cognates, does meaning explain the difference beyond form?

**Score table** (`results/scores/`). One row per noun with ≥ 20 tokens. All scores are out-of-fold (a word never predicts itself):

|  | Nouns | Form accuracy | Meaning accuracy |
| --- | --- | --- | --- |
| Sanskrit | 1,767 | 0.876 | 0.552 |
| Greek | 1,202 | 0.874 | 0.476 |
| Latin | 904 | 0.921 | 0.534 |

Columns: probability of each gender from form (last 1–5 letters + stem class) and from meaning (lemma vectors, subwords off), the gender shares of the 10 nearest inanimate neighbours, the sex score, and `sem_surplus` = how much better meaning than form accounts for the actual gender. High-surplus examples: Latin *aes, aequor, marmor* (N), *humus, pinus* (F); Greek *χεῖλος, ὄρος* (N), *βάσανος, γνάθος* (F); Sanskrit *-ana* fire words (M), gold and metals (N).

**NIL comparison** (`code/nil_branch_compare.py`, output in git-ignored `private/nil/`). From the NIL source file we take every Latin, Greek and Vedic/Sanskrit reflex with a gender and compare it with the other branches:

- one vote per branch; a double gender (Vedic *nīḍá-* m. n.) counts half for each;
- branches without a neuter (Lithuanian, Latvian, Brittonic, Albanian) cannot vote against a neuter; Anatolian common gender is handled separately;
- o-stem vs. *-eh₂* formations from one root are "expected" M/N vs. F alternations, not shifts;
- person nouns are set aside; Romance is not a witness for Latin.

| Status | Greek | Latin | Vedic/Sanskrit |
| --- | --- | --- | --- |
| Same as other branches | 109 | 78 | 102 |
| Differs | 21 | 16 | 23 |
| Witnesses split | 17 | 17 | 14 |
| Expected (o / *-eh₂*) | 5 | 3 | 5 |
| Person | 15 | 17 | 16 |
| No witness | 270 | 154 | 274 |

1,159 targets in all; 60 differ, 20 of them with at least two supporting branches. A first pooled test found no difference in semantic surplus between "differs" and "same" nouns (−0.34 vs. −0.35).

## 7. Case studies: Sanskrit

In every Sanskrit case the gender is already fixed in Vedic and stays stable across the DCS periods. Nothing shifts inside the attested history; the differences are older or lie in the formations.

| Noun | Explanation | Mechanism |
| --- | --- | --- |
| *sáhas-* N | s-stem neuter; Sanskrit is likely the conservative one | inheritance |
| *nákṣatra-* N | *-tra* formation, not the same word as the cognates | different formation |
| *bhitti-*, *bhṛtí-* F | *-ti* abstracts are regularly feminine | form (a) |
| *sādá-* M | *ghañ* (vṛddhi) formation, masculine by rule | form (a) |
| *dvāra-* N | thematic replacement of Vedic *dvā́r-* F | form (a) |
| *sarít-* F 'river' | 12 of 15 meaning-space neighbours are feminine river words | neighbour pull (c) |
| *ákṣi-* N 'eye' | neighbours are neuter sense organs (*cakṣus, śrotra, rasana*); possibly an inherited neuter dual | (c) or inheritance |
| *abhrá-* N | profile distorted: 45 % of tokens mean 'mica' in medieval alchemical texts | distribution |
| *pṛṣṭhá-* N | clusters with Vedic sāman names | semantic class |
| *dáuhitra-* | a person noun | not a case |

The remaining Sanskrit cases are too rare in DCS for the model to say anything. Only *sarít-* and *ákṣi-* show a meaning-space neighbourhood that matches their deviant gender.

## 8. Case studies: Greek and Latin

Greek and Latin give the same answer as Sanskrit, more clearly: almost no case is a gender shift in the target language. Where meaning and gender conflict, form or inheritance keeps the gender.

**Greek.** GLAUx tags gender per token, so gender can be followed from Archaic to Late; nearly every frequent case is stable throughout.

| Noun | What the data show | Reading |
| --- | --- | --- |
| ἵππος F 'cavalry' | F is 10–15 % of tokens in every period (Archaic 85 F / 609 M); neighbours ἀγέλη, φάλαγξ, ἅμαξα | collective and 'mare'; not a shift |
| ὁδός F | F in 6,409 of 6,417 tokens; meaning predicts M (0.72); the only witness against it is Vedic *sādá-* M, a *ghañ* formation | inherited feminine o-stem (see below) |
| ὄψ F | corpus lemma is 'voice' (neighbours αὐδή, φόρμιγξ), NIL gloss is 'eye'; later M tokens look mis-lemmatized | lemma collision; 'voice' F matches *vōx*, *vā́c-* |
| ἄκρα F / ἄκρον N | substantivized adjectives | gender by ellipsis |
| Ἀπατούρια N pl | festival names are regularly neuter plurals in -ια | semantic-class rule |
| πούς, μισθός, δῶρον, ὄνειρος | one dissenting witness each, probably the innovator (Celtic F 'foot', Slavic *darъ* M) | Greek conservative |
| συβώτης, γνωτή, παρθενοπίπης | person nouns the filter missed | not cases |

**ὁδός as an archaism.** ὁδός is best read as an inherited feminine o-stem, not a Greek innovation. Neither form nor meaning predicts its gender, which is what a relic looks like. It belongs with the Greek feminine *-ος* nouns that are fully feminine in GLAUx: νόσος, νῆσος, ἤπειρος, ψάμμος, δρόσος, ψῆφος, κόπρος, σποδός, ῥάβδος. The other path words are feminine too: κέλευθος F (78 %, with neuter plural κέλευθα), ἀτραπός F (100 %); οἶμος and τρίβος are mostly M. The masculine comparanda are weak: Vedic *sādá-* is a vṛddhi derivative and OCS *xodъ* is a regular masculine o-stem. A transparent masculine *-os* turning into an opaque feminine *-os* would be the odd direction. Whether ὁδός pulled κέλευθος and ἀτραπός into the feminine, or all three are old, is open.

**Greek split cases** point the same way:

- ἀφρός stays M though 9 of 12 neighbours are feminine substance words (δρόσος, ψάμμος, τέφρα).
- πέδον stays N among feminine earth words (αἶα, χθών, χέρσος).
- χθών, χιών, χείρ are old athematic feminines that form (0.82–0.84 M for χθών and χιών) and meaning both fail to predict. They are inherited and simply hold.

**Latin.** LASLA gender is lexical, so only form, meaning and neighbours can be compared.

| Noun | What the data show | Reading |
| --- | --- | --- |
| *dens* M | agrees with ὀδούς M and *dánt-* M (not in this NIL entry); meaning M 0.72, neighbours *unguis, guttur, lacertus* | Latin conservative |
| *axis* M | agrees with ἄξων, *ákṣa-*; Balto-Slavic F is the innovation | Latin conservative |
| *forum*, *verbum* N | Indo-Iranian N; Gothic *waurd* N | Latin conservative |
| *aurum* N | neighbours *argentum, aes, ebur*; meaning N 0.62; the Baltic vote is suspect | metals = neuter class |
| *aevum* N | Plautus has *aevus* M; Gothic *aiws* M | M/N variation inside Latin |
| *familia, orbis, sale, conditus, iugulus* | different formations (Latin also has *iugulum* N) | not cases |
| *fētiālis, mātruēlis, patrīnus, prōneptis* | person nouns | not cases |

**Latin split cases:** *nebula* stays F although 10 of 12 neighbours are masculine (*fumus, vapor, imber, nimbus, auster*). Latin weather vocabulary is masculine, but the *-ula* form holds. *imber* M fits that weather class, and its Sanskrit cognate *abhrá-* (N) was one of the Sanskrit cases. *hiems* F (inherited) and *sōl* M sit in mixed neighbourhoods.

## 9. Mechanisms of gender change, revisited

The working model had four mechanisms. The data support (a) strongly, support (c) only in a class-level form, and add a fifth.

| Mechanism | Evidence so far |
| --- | --- |
| (a) Morphophonological | Explains most deviant genders: *-ti* F, *ghañ* M, thematic replacements (*dvāra-*), *-ula* F (*nebula*), Sanskrit tree names as *-a* masculines. Form also wins every conflict with meaning. |
| (b) Cultural | Cultural gender poles exist (war and state vs. body, household, adornment) but cut across grammatical gender. No case of a cultural shift found yet. |
| (c) Pull from related nouns | Not as single words drifting. It shows up as gender assigned by semantic class: festival names N pl, metals and substances N, Latin weather words M, Vedic sāman names. Possible single-word cases: *sarít-* F, *ákṣi-* N. |
| (d) Word felt as feminine for other reasons | No clear case. |
| (e) Ellipsis (new) | Substantivized adjectives take the gender of an understood noun (ἄκρα F, sc. 'height'). |

Two further points matter for interpretation. First, archaisms look like noise to the model: ὁδός, χθών, χιών, χείρ are predicted by neither form nor meaning, which is a useful diagnostic for inherited gender. Second, in the NIL comparison the target language is often the conservative one; the dissenting witness innovated.

## 10. Caveats

- Each corpus is dominated by one genre (DCS by the epics, HDT by IT news, LASLA by Cicero at 26 %, GLAUx by Aristotle at 27 %). The sex-axis results show genre can create apparent gender semantics, so every claim needs a genre check.
- Meaning predicts gender only modestly (0.48–0.55 vs. 0.33 chance, 3-way). Per-word meaning scores are noisy below about 50 tokens; compare groups, not single values.
- Greek annotation is automatic, and Greek results move with the frequency threshold; report the sweep, not one cut-off.
- Russian has no WordNet in the `wn` index, so no domain or abstractness tests. Spanish and Italian corpora are small; their nulls are "no effect detected", though size-matched Sanskrit and German runs show the tests work at that size.
- The NIL comparison inherits NIL's selection of cognates: a reflex missing from an entry (Greek ὀδούς under *dens*) cannot vote. The person filter misses gloss-only persons, and Old Prussian neuters are not separated from Lithuanian.
- Hand annotations (Romance → Latin etymons, Latin animacy and gender fixes) need checking.

## 11. Next steps

The cross-branch "differs" list is too thin and too noisy to test semantic pull on its own. The stronger design tests semantic classes within each language.

**For the NIL comparison**

- [ ] Filter persons by gloss (Sohn, Tochter, -in, Pate, Herold) and rerun
- [ ] Give Old Prussian its own vote on neuters, apart from Lithuanian
- [ ] When NIL omits a cognate, bring in Greek and Vedic reflexes from their own entries (*dens*, *axis*)
- [ ] Flag a mismatch between the corpus sense and the NIL gloss (ὄψ)
- [ ] Andrew and Arnav review the Differs sheet by hand

**For Arnav's project**

- [ ] Within each language, list the semantic classes whose gender cuts across the morphological default (high `sem_surplus`): Latin and Greek feminine trees and *-ος* feminines, metals, weather, festivals
- [ ] Test whether the meaning model recovers those classes beyond domain (the same permutation design as section 4)
- [ ] Use "predicted by neither form nor meaning" as a diagnostic for archaic gender, checked against reconstructed PIE gender
- [ ] Tabulate tree names with cognates across branches

**For the article and the poster**

- [ ] Swap Kendal's 50 lemmas into `annotations/knife_dict.tsv` and rerun the knife test
- [ ] Robustness: Latin without Cicero; Greek Homer vs. Attic
- [ ] Decide the article's frame: "meaning carries gender only through formation types and semantic classes" is the result the data support best

**Long term: feminine o-stems and a PIE semantic space**

- [ ] Tag the Greek and Latin feminine o-stems as inherited / probable substrate / adjectival (ellipsis), with NIL cognates and their genders. Greek has 33 non-compound feminine *-ος* nouns with ≥ 20 tokens, clustering in earth and ground (νῆσος, ἤπειρος, χέρσος, ψάμμος), trees, paths (ὁδός, κέλευθος, ἀτραπός) and containers; Latin outside the trees has essentially *humus* (plus *alvus, colus, vannus*).
- [ ] Hypotheses to test: attraction to an old feminine head noun (*dʰéǵʰōm 'earth' for the ground words); sorting by meaning when the feminine split from the animate gender (Anatolian has none); gender by class for substrate loans; ellipsis.
- [ ] Align the Greek, Latin and Sanskrit spaces on translation equivalents (GLAUx WordNet 3.0 senses ↔ Latin WordNet synsets; IndoWordNet for Sanskrit), not on cognates, so the cognate sets stay clean for testing. Each reconstruction then gets a vector from its attested reflexes (about 515 NIL formations at ≥ 20 tokens; the 47 with reflexes in two languages check the alignment). More DERBi links add vectors without redoing the alignment.

Code, annotations and reproduction scripts are in this folder (`RESULTS.md` sections 1–13; `DATA.md` for the corpus downloads).
