"""
Step 1 (UD version): build corpora + noun lexicon from any Universal Dependencies
treebank (CoNLL-U with LEMMA and Gender= features). Produces the same files as
prep.py, so train.py / analyze.py run unchanged.

Animacy / semantic domain ('supersense' column):
  ru  -> UD Animacy feature (Anim -> 'person'; no domains)
  de  -> OdeNet synsets mapped via ILI to English WordNet lexicographer files
         (noun.person, noun.animal, noun.artifact, ...). Requires `pip install wn`
         and wn.download('odenet'); wn.download('oewn:2024').

Usage: python prep_ud.py <lang: de|ru|es|it> <out_dir> <file.conllu> [more.conllu ...]
"""
import sys, os, re
from collections import Counter, defaultdict

LANG, OUT, FILES = sys.argv[1], sys.argv[2], sys.argv[3:]
# German: keep case, so nouns (capitalized) and homographic verbs/adjectives
# (Unternehmen / unternehmen, Leben / leben) get separate vectors.
KEEP_CASE = LANG == "de"
low = (lambda x: x) if KEEP_CASE else str.lower
os.makedirs(OUT, exist_ok=True)
GEN_MAP = {"Masc": "M", "Fem": "F", "Neut": "N"}

SUFFIXES = {
    "de": ["ung", "heit", "keit", "schaft", "ion", "tät", "ität", "ik", "ur", "ei",
           "chen", "lein", "ment", "um", "nis", "tum", "ling", "ismus", "ist", "or",
           "er", "el", "en", "e"],
    "ru": ["ость", "ние", "тие", "ие", "ство", "ция", "ка", "ок", "ец", "тель",
           "а", "я", "ь", "о", "е", "ё", "й"],
    "es": ["ción", "sión", "dad", "tad", "tud", "umbre", "miento", "aje", "ismo", "ista",
           "or", "ez", "eza", "ma", "ía", "o", "a", "e", "i", "u"],
    "it": ["zione", "sione", "ione", "tà", "tù", "mento", "aggio", "ismo", "ista", "ore",
           "ezza", "ma", "ìa", "ia", "o", "a", "e", "i", "u"],
}[LANG]
SUFFIXES.sort(key=len, reverse=True)
def stem_class(lemma):
    for s in SUFFIXES:
        if lemma.endswith(s) and len(lemma) > len(s) + 1:
            return "-" + s
    return "-C"   # consonant-final / no diagnostic ending

# Anaphoric pronouns and possessives whose LEMMA still encodes gender (UD keeps
# er/sie/es and он/она/оно apart, whereas DCS collapses sa/sā/tat to tad).
# Collapse them so the lemma corpus carries no gender agreement.
COLLAPSE = {
    "de": {("PRON", "er"): "PRON3", ("PRON", "sie"): "PRON3", ("PRON", "es"): "PRON3",
           ("DET", "sein"): "POSS3", ("DET", "ihr"): "POSS3"},
    "ru": {("PRON", "он"): "PRON3", ("PRON", "она"): "PRON3", ("PRON", "оно"): "PRON3",
           ("PRON", "они"): "PRON3", ("DET", "его"): "POSS3", ("DET", "ее"): "POSS3",
           ("DET", "её"): "POSS3", ("DET", "их"): "POSS3"},
    "es": {}, "it": {},
}[LANG]
# Spanish/Italian: every 3rd-person personal pronoun (él/ella/la/lo/lui/lei/essa/esso/...)
# is collapsed by feature, since lemmas vary by treebank.
def collapse(upos, lemma, feats):
    if LANG in ("es", "it") and upos == "PRON" and "PronType=Prs" in feats and "Person=3" in feats \
            and "Reflex=Yes" not in feats:
        return "PRON3"
    return COLLAPSE.get((upos, lemma), lemma)

numgen = Counter()
def refem(form, lemma, feats):
    """Spanish/Italian treebanks often lemmatize feminine person nouns to the
    masculine (ragazza->ragazzo, attrice->attore, maestra->maestro). Undo that.
    Old neuter plurals in -a (dita, braccia, migliaia) keep their masculine lemma."""
    if "Gender=Fem" not in feats or form[:3] != lemma[:3]:
        return lemma
    if "Number=Sing" in feats:
        if form != lemma and re.search(r"(a|trice|triz)$", form) and re.search(r"(o|ore|or|e)$", lemma):
            return form
    elif "Number=Plur" in feats:
        if LANG == "it":
            if form.endswith("trici") and lemma.endswith("tore"): return form[:-1] + "e"
            if form.endswith("e") and re.search(r"(o|ore)$", lemma): return form[:-1] + "a"
        else:
            if form.endswith("trices") and lemma.endswith("tor"): return form[:-3] + "z"
            if form.endswith("as") and re.search(r"(o|or|e)$", lemma): return form[:-1]
    return lemma

lemma_freq = Counter(); noun_gender = defaultdict(Counter)
form2lemma = Counter(); animacy = defaultdict(Counter)

with open(os.path.join(OUT, "corpus_lemma.txt"), "w", encoding="utf-8") as fl, \
     open(os.path.join(OUT, "corpus_surface.txt"), "w", encoding="utf-8") as fs:
    for path in FILES:
        lem, sur = [], []
        for line in open(path, encoding="utf-8"):
            line = line.rstrip("\n")
            if not line:
                if lem: fl.write(" ".join(lem) + "\n"); fs.write(" ".join(sur) + "\n")
                lem, sur = [], []; continue
            if line.startswith("#"): continue
            c = line.split("\t")
            if len(c) < 10 or not c[0].isdigit(): continue
            form, lemma, upos, feats = low(c[1]), low(c[2]), c[3], c[5]
            if upos in ("PUNCT", "SYM", "NUM", "X") or lemma in ("_", ""): continue
            if upos == "NOUN" and LANG in ("es", "it"):
                lemma = refem(form, lemma, feats)
                g0 = re.search(r"Gender=(\w+)", feats); n0 = re.search(r"Number=(\w+)", feats)
                if g0 and n0: numgen[(lemma, n0.group(1), g0.group(1), form)] += 1
            lem.append(collapse(upos, lemma, feats)); sur.append(form); lemma_freq[lemma] += 1
            if upos == "NOUN":
                g = re.search(r"Gender=(\w+)", feats)
                if g and g.group(1) in GEN_MAP:
                    noun_gender[lemma][GEN_MAP[g.group(1)]] += 1
                a = re.search(r"Animacy=(\w+)", feats)
                if a: animacy[lemma][a.group(1)] += 1
                form2lemma[(form, lemma)] += 1
        if lem: fl.write(" ".join(lem) + "\n"); fs.write(" ".join(sur) + "\n")

def supersense_ru(lemma):
    a = animacy.get(lemma)
    return "person" if a and a.most_common(1)[0][0] == "Anim" else ""

if LANG in ("de", "es", "it"):
    import wn
    lex = {"de": "odenet", "es": "omw-es:1.4", "it": "omw-it:1.4 omw-iwn:1.4"}[LANG]
    de, en = wn.Wordnet(lexicon=lex), wn.Wordnet("oewn:2024")
    cache = {}
    def supersense_de(lemma):
        if lemma in cache: return cache[lemma]
        lf = Counter()
        for s in de.synsets(lemma, pos="n"):
            if s.ili is None: continue
            ili = s.ili.id if hasattr(s.ili, "id") else s.ili
            for e in en.synsets(ili=ili):
                lf[e.lexfile().replace("noun.", "")] += 1
        # animate if any person/animal sense dominates; else most common lexfile
        r = lf.most_common(1)[0][0] if lf else ""
        cache[lemma] = r; return r
    supersense = supersense_de
else:
    supersense = supersense_ru

with open(os.path.join(OUT, "nouns.tsv"), "w", encoding="utf-8") as f:
    f.write("lemma\tgender\tgender_purity\tfreq\tinfl_tokens\tstem_class\tdict_gender\tsupersense\tss_tokens\n")
    for lemma, gc in noun_gender.items():
        tot = sum(gc.values()); g, n = gc.most_common(1)[0]
        ss = supersense(lemma) if lemma_freq[lemma] >= 20 else ""
        f.write(f"{lemma}\t{g}\t{n/tot:.3f}\t{lemma_freq[lemma]}\t{tot}\t{stem_class(lemma)}\t\t{ss}\t0\n")

with open(os.path.join(OUT, "form2lemma.tsv"), "w", encoding="utf-8") as f:
    f.write("form\tlemma\tcount\n")
    for (form, lemma), c in form2lemma.items():
        f.write(f"{form}\t{lemma}\t{c}\n")
if numgen:
    with open(os.path.join(OUT, "noun_number_gender.tsv"), "w", encoding="utf-8") as f:
        f.write("lemma\tnumber\tgender\tform\tcount\n")
        for (l, nb, g, fm), c in numgen.items(): f.write(f"{l}\t{nb}\t{g}\t{fm}\t{c}\n")
print(f"tokens {sum(lemma_freq.values()):,}  noun lemmas {len(noun_gender):,}")
