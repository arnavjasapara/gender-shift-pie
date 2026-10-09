"""
Step 1: Build training corpora and a noun lexicon from the DCS CoNLL-U dump.

Outputs (in OUT_DIR):
  corpus_lemma.txt    one sentence per line, every token replaced by its lemma
  corpus_surface.txt  one sentence per line, unsandhied surface forms
  nouns.tsv           lemma, gender, gender_purity, freq, stem_class, dict_gender,
                      supersense (majority WordNet supersense from DCS WordSem tags)
  form2lemma.tsv      surface form -> noun lemma counts (to pool form vectors
                      back into lemma vectors for the surface-form models)

Usage: python prep.py <path/to/dcs/data/conllu> <out_dir> [Text1,Text2 to exclude]
"""
import sys, os, csv, glob, re
from collections import Counter, defaultdict

DCS, OUT = sys.argv[1], sys.argv[2]
# optional 3rd argument: comma-separated text folders to leave out (genre checks)
EXCLUDE = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
os.makedirs(OUT, exist_ok=True)

GEN_MAP = {"Masc": "M", "Fem": "F", "Neut": "N"}

# Stem-class labels from the lemma's ending. Order matters: longest first.
STEM_CLASSES = [
    ("ikā", "-ikā"), ("akā", "-akā"), ("tra", "-tra"), ("ana", "-ana"),
    ("tva", "-tva"), ("tā", "-tā"), ("ā", "-ā"), ("ī", "-ī"), ("ū", "-ū"),
    ("as", "-as"), ("is", "-is"), ("us", "-us"), ("an", "-an"),
    ("in", "-in"), ("ṛ", "-ṛ"), ("i", "-i"), ("u", "-u"), ("a", "-a"),
]
def stem_class(lemma):
    for end, lab in STEM_CLASSES:
        if lemma.endswith(end):
            return lab
    return "-C"  # other consonant stems

def misc_get(misc, key):
    m = re.search(rf"(?:^|\|){key}=([^|]+)", misc)
    return m.group(1) if m else None

# dictionary genders (secondary check)
dict_gender = {}
with open(os.path.join(DCS, "lookup", "dictionary.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter="\t"):
        dict_gender[row["word"]] = row["grammar"]

# WordNet supersense for each DCS sense id (e.g. person, animal, artifact, plant)
sense_ss = {}
with open(os.path.join(DCS, "lookup", "word-senses.csv"), encoding="utf-8") as f:
    next(f)
    for line in f:
        c = line.rstrip("\n").split("\t")
        if c[-1] not in ("_", "") and c[0].isdigit():
            sense_ss[c[0]] = c[-1]
noun_ss = defaultdict(Counter)         # lemma -> Counter(supersense)

lemma_freq = Counter()                 # all POS
noun_gender = defaultdict(Counter)     # lemma -> Counter(M/F/N) over inflected noun tokens
form2lemma = Counter()                 # (form, lemma) for noun tokens

files = sorted(glob.glob(os.path.join(DCS, "files", "**", "*.conllu"), recursive=True))
files = [f for f in files if os.path.basename(os.path.dirname(f)) not in EXCLUDE]
print(f"{len(files)} chapter files")

with open(os.path.join(OUT, "corpus_lemma.txt"), "w", encoding="utf-8") as fl, \
     open(os.path.join(OUT, "corpus_surface.txt"), "w", encoding="utf-8") as fs:
    for path in files:
        lem_sent, sur_sent = [], []
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line:
                    if lem_sent:
                        fl.write(" ".join(lem_sent) + "\n")
                        fs.write(" ".join(sur_sent) + "\n")
                    lem_sent, sur_sent = [], []
                    continue
                if line.startswith("#"):
                    continue
                cols = line.split("\t")
                if len(cols) < 10 or "-" in cols[0] or "." in cols[0]:
                    continue  # multiword token range lines / empty nodes
                form, lemma, upos, feats, misc = cols[1], cols[2], cols[3], cols[5], cols[9]
                if lemma in ("_", "") or upos == "PUNCT":
                    continue
                surface = misc_get(misc, "Unsandhied") or form
                lem_sent.append(lemma)
                sur_sent.append(surface)
                lemma_freq[lemma] += 1
                if upos == "NOUN":
                    g = re.search(r"Gender=(\w+)", feats)
                    if g and g.group(1) in GEN_MAP and "Case=Cpd" not in feats:
                        noun_gender[lemma][GEN_MAP[g.group(1)]] += 1
                    form2lemma[(surface, lemma)] += 1
                    ws = misc_get(misc, "WordSem")
                    if ws:
                        for sid in ws.split(","):
                            if sid in sense_ss:
                                noun_ss[lemma][sense_ss[sid]] += 1
        if lem_sent:
            fl.write(" ".join(lem_sent) + "\n")
            fs.write(" ".join(sur_sent) + "\n")

with open(os.path.join(OUT, "nouns.tsv"), "w", encoding="utf-8") as f:
    f.write("lemma\tgender\tgender_purity\tfreq\tinfl_tokens\tstem_class\tdict_gender\tsupersense\tss_tokens\n")
    for lemma, gc in noun_gender.items():
        tot = sum(gc.values())
        g, n = gc.most_common(1)[0]
        f.write(f"{lemma}\t{g}\t{n/tot:.3f}\t{lemma_freq[lemma]}\t{tot}\t"
                f"{stem_class(lemma)}\t{dict_gender.get(lemma,'')}\t"
                f"{noun_ss[lemma].most_common(1)[0][0] if noun_ss[lemma] else ''}\t"
                f"{sum(noun_ss[lemma].values())}\n")

with open(os.path.join(OUT, "form2lemma.tsv"), "w", encoding="utf-8") as f:
    f.write("form\tlemma\tcount\n")
    for (form, lemma), c in form2lemma.items():
        f.write(f"{form}\t{lemma}\t{c}\n")

print(f"tokens: {sum(lemma_freq.values()):,}  noun lemmas w/ gender: {len(noun_gender):,}")
