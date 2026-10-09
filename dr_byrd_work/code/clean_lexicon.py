"""
Clean the noun lexicon before any analysis.

Drops lemmas that are not really nouns or are proper names:
  - noun_share < 0.5: fewer than half of the lemma's tokens are tagged NOUN
    (catches pronouns, particles and verb roots with stray NOUN tags in DCS:
    tad, ca, eva, bhu, kr ...). Compound-member (Case=Cpd) tokens count as NOUN.
  - DCS only (--dcs_dict): not listed as m/f/n in the DCS dictionary, or every
    nominal dictionary sense is 'name of ...' (Yudhisthira, Kunti, Narada ...).
  - UD: PROPN is already a separate tag, so only the noun_share filter applies.

Writes <out_dir>/nouns.tsv (with noun_share column) and symlinks the corpora,
so the cleaned directory drops straight into analyze.py / axes.py.

Usage: python clean_lexicon.py <data_dir> <out_dir> [--dcs_dict dictionary.csv]
"""
import argparse, csv, os, shutil
from collections import Counter
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("out_dir"); ap.add_argument("--dcs_dict")
ap.add_argument("--min_noun_share", type=float, default=0.5)
a = ap.parse_args(); os.makedirs(a.out_dir, exist_ok=True)

nouns = pd.read_csv(os.path.join(a.data_dir, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3)
noun_tok = Counter()
f2l = pd.read_csv(os.path.join(a.data_dir, "form2lemma.tsv"), sep="\t", keep_default_na=False, quoting=3)
for lemma, c in zip(f2l.lemma, f2l["count"]): noun_tok[lemma] += c
nouns["noun_share"] = [noun_tok[l] / f if f else 0 for l, f in zip(nouns.lemma, nouns.freq)]
keep = nouns.noun_share >= a.min_noun_share
# DCS lemmatizes some derivational suffixes as separate words (abstract -tva, -ta)
keep &= ~nouns.lemma.isin(["tva", "tā", "tara", "tama", "maya", "mātra"])
print(f"noun_share < {a.min_noun_share}: dropping {(~keep).sum():,} of {len(nouns):,}")

if a.dcs_dict:
    NOM = {"m", "f", "n", "mn", "mf", "fn", "mfn", "nm", "fm"}
    senses = {}
    for r in csv.DictReader(open(a.dcs_dict, encoding="utf-8"), delimiter="\t"):
        if r["grammar"] in NOM:
            senses.setdefault(r["word"], []).extend(
                m.strip().lower() for m in (r["meanings"] or "").split(";") if m.strip())
    is_name = lambda w: bool(senses.get(w)) and all(s.startswith(("name of", "n. of")) for s in senses[w])
    dict_noun = nouns.lemma.isin(senses.keys()); name = nouns.lemma.map(is_name)
    print(f"not a dictionary noun: {(keep & ~dict_noun).sum():,}   name-only: {(keep & dict_noun & name).sum():,}")
    keep &= dict_noun & ~name

nouns[keep].to_csv(os.path.join(a.out_dir, "nouns.tsv"), sep="\t", index=False, quoting=3)
for f in ["form2lemma.tsv", "corpus_lemma.txt", "corpus_surface.txt"]:
    dst = os.path.join(a.out_dir, f)
    if not os.path.exists(dst):
        src = os.path.abspath(os.path.join(a.data_dir, f))
        try: os.symlink(src, dst)            # Linux / Mac
        except OSError:                      # Windows without symlink rights
            try: os.link(src, dst)           # hard link: no extra disk space
            except OSError: shutil.copy2(src, dst)
print(f"kept {keep.sum():,}")
