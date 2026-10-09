"""
Step 1 (Ancient Greek): build lemma + surface corpora and the noun lexicon from GLAUx
(alekkeersmaekers/glaux: 20M tokens, AGDT-style morphology, lemma, animacy and WordNet 3.0
sense per noun token; mostly automatic: morphology 97 %, lemma 99 %, animacy 89 %, senses 82 %).

Output files match prep.py / prep_ud.py / prep_lasla.py.
  gender      majority of the token gender tags (postag position 7), purity as elsewhere
  supersense  'person' / 'animal' if >= half of the lemma's tokens are tagged human/ethnonym
              or animal; otherwise the most frequent WordNet lexicographer file among the
              token senses (NLTK WordNet 3.0), excluding noun.person / noun.animal
  animacy     majority GLAUx animacy label (extra column)
Proper names (capitalized lemmas) stay in the corpora but are left out of the noun lexicon.
Greek lemmas carry no agreement gender (ὁ, αὐτός, οὗτος, ὅς; adjectives under the masculine),
so no collapsing is needed. Text is converted from NFD to NFC; case is kept.

Usage: python prep_glaux.py <glaux_dir> <out_dir> [--before -300] [--after YEAR]
          [--prose_only] [--exclude_author "Aristoteles et Corpus Aristotelicum" ...]
"""
import argparse, os, re, unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
import pandas as pd

NFC = lambda s: unicodedata.normalize("NFC", s)
ATTR = re.compile(r'(\w+)="([^"]*)"')
GEN = {"m": "M", "f": "F", "n": "N"}

def parse(path):
    lem_lines, sur_lines = [], []
    lemma_freq = Counter(); gender = defaultdict(Counter); anim = defaultdict(Counter)
    sense = defaultdict(Counter); f2l = Counter(); ntok = 0
    lem, sur = [], []
    for line in open(path, encoding="utf-8"):
        s = line.lstrip()
        if s.startswith("<sentence"):
            lem, sur = [], []
        elif s.startswith("</sentence"):
            if lem: lem_lines.append(" ".join(lem)); sur_lines.append(" ".join(sur))
        elif s.startswith("<word"):
            d = dict(ATTR.findall(s))
            pt = d.get("postag", "")
            if not pt or pt[0] in "um-" or not d.get("lemma"): continue  # punctuation, numerals, unknown
            form, lemma = NFC(d.get("form", "")), NFC(d["lemma"])
            if not form or " " in lemma: continue
            lem.append(lemma); sur.append(form); lemma_freq[lemma] += 1; ntok += 1
            if pt[0] == "n" and lemma[:1].islower():
                g = pt[6] if len(pt) > 6 else "-"
                gender[lemma][GEN.get(g, "amb" if g in "c" else "none")] += 1
                if "animacy" in d: anim[lemma][d["animacy"]] += 1
                if "sense" in d: sense[lemma][d["sense"]] += 1
                f2l[(form, lemma)] += 1
    return lem_lines, sur_lines, lemma_freq, gender, anim, sense, f2l, ntok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glaux"); ap.add_argument("out")
    ap.add_argument("--before", type=int, help="keep texts with STARTDATE < this year (e.g. -300)")
    ap.add_argument("--after", type=int, help="keep texts with STARTDATE >= this year")
    ap.add_argument("--prose_only", action="store_true")
    ap.add_argument("--exclude_author", nargs="*", default=[])
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    VERSE = {"Epic poetry", "Tragedy", "Comedy", "Lyric poetry", "Scientific Poetry", "Religious Poetry", "Oracle"}
    m = pd.read_csv(os.path.join(a.glaux, "metadata.txt"), sep="\t", quoting=3, on_bad_lines="skip")
    if a.before is not None: m = m[m.STARTDATE < a.before]
    if a.after is not None: m = m[m.STARTDATE >= a.after]
    if a.prose_only: m = m[~m.GENRE_STANDARD.isin(VERSE)]
    m = m[~m.AUTHOR_STANDARD.isin(a.exclude_author)]
    files = [os.path.join(a.glaux, "xml", f"{t}.xml") for t in m.TLG]
    files = [f for f in files if os.path.exists(f)]


    lemma_freq = Counter(); gender = defaultdict(Counter); anim = defaultdict(Counter)
    sense = defaultdict(Counter); f2l = Counter(); ntok = 0
    with open(os.path.join(a.out, "corpus_lemma.txt"), "w", encoding="utf-8") as fl, \
         open(os.path.join(a.out, "corpus_surface.txt"), "w", encoding="utf-8") as fs, Pool() as pool:
        for L, S, lf, g, an, se, fl2, n in pool.imap(parse, files, chunksize=4):
            fl.write("\n".join(L) + ("\n" if L else "")); fs.write("\n".join(S) + ("\n" if S else ""))
            lemma_freq.update(lf); f2l.update(fl2); ntok += n
            for k, v in g.items(): gender[k].update(v)
            for k, v in an.items(): anim[k].update(v)
            for k, v in se.items(): sense[k].update(v)

    from nltk.corpus import wordnet as wn
    lexcache = {}
    def lexname(s):
        if s not in lexcache:
            try: lexcache[s] = wn.synset(s).lexname().replace("noun.", "")
            except Exception: lexcache[s] = ""
        return lexcache[s]

    def strip_acc(w):
        return "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c))
    SUF = sorted(["ματος", "μα", "σις", "ξις", "ψις", "τις", "ις", "ευς", "τητ", "της", "ος", "ον", "εια", "ια",
                  "ειον", "ιον", "τηριον", "συνη", "η", "α", "ης", "ας", "ων", "ηρ", "ωρ", "ξ", "ψ", "υς", "ους",
                  "ως", "ω", "ι", "υ", "ρ", "ν", "ς", "μος", "σμος", "τρον"], key=len, reverse=True)
    def stem_class(L):
        w = strip_acc(L).lower()
        return "-" + next((s for s in SUF if w.endswith(s) and len(w) > len(s) + 1), "C")

    ANIM = {"human": "person", "ethnonym": "person", "animal": "animal"}
    with open(os.path.join(a.out, "nouns.tsv"), "w", encoding="utf-8") as f:
        f.write("lemma\tgender\tgender_purity\tfreq\tinfl_tokens\tstem_class\tdict_gender\tsupersense\tss_tokens\t"
                "animacy\tanim_share\tlexfiles\n")
        for L, gc in gender.items():
            tot = sum(gc.values()); single = {k: v for k, v in gc.items() if k in ("M", "F", "N")}
            if not single: continue
            g, n = max(single.items(), key=lambda kv: kv[1])
            ac = anim[L]; atot = sum(ac.values())
            an_share = sum(v for k, v in ac.items() if k in ANIM) / atot if atot else 0.0
            lx = Counter()
            for s, c in sense[L].items():
                x = lexname(s)
                if x: lx[x] += c
            if atot and an_share >= 0.5:
                hum = sum(v for k, v in ac.items() if ANIM.get(k) == "person")
                ss = "person" if hum >= ac.get("animal", 0) else "animal"
            else:
                inan = [k for k, _ in lx.most_common() if k not in ("person", "animal", "Tops")]
                ss = inan[0] if inan else ""
            amaj = ac.most_common(1)[0][0] if ac else ""
            desc = ",".join(f"{k}:{v}" for k, v in lx.most_common(4))
            f.write(f"{L}\t{g}\t{n/tot:.3f}\t{lemma_freq[L]}\t{tot}\t{stem_class(L)}\t\t{ss}\t{sum(lx.values())}\t"
                    f"{amaj}\t{an_share:.2f}\t{desc}\n")

    with open(os.path.join(a.out, "form2lemma.tsv"), "w", encoding="utf-8") as f:
        f.write("form\tlemma\tcount\n")
        for (form, L), c in f2l.items(): f.write(f"{form}\t{L}\t{c}\n")
    print(f"files {len(files)}  tokens {ntok:,}  noun lemmas {len(gender):,}")


if __name__ == "__main__":   # needed on Windows, where worker processes re-import this file
    main()
