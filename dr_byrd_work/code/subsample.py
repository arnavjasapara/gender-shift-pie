"""
Size-matching: draw random sentences (lemma and surface corpora stay aligned)
until N tokens, then recount lemma frequencies so --minfreq means the same
thing across languages.

Usage: python subsample.py <data_dir> <out_dir> --tokens 1200000 [--seed 1]
"""
import argparse, os, random, shutil
from collections import Counter
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("out_dir")
ap.add_argument("--tokens", type=int, required=True); ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args(); os.makedirs(a.out_dir, exist_ok=True)

L = open(os.path.join(a.data_dir, "corpus_lemma.txt"), encoding="utf-8").read().splitlines()
S = open(os.path.join(a.data_dir, "corpus_surface.txt"), encoding="utf-8").read().splitlines()
idx = list(range(len(L))); random.Random(a.seed).shuffle(idx)
keep, n = [], 0
for i in idx:
    if n >= a.tokens: break
    keep.append(i); n += len(L[i].split())
keep.sort()
freq = Counter()
with open(os.path.join(a.out_dir, "corpus_lemma.txt"), "w", encoding="utf-8") as fl, \
     open(os.path.join(a.out_dir, "corpus_surface.txt"), "w", encoding="utf-8") as fs:
    for i in keep:
        fl.write(L[i] + "\n"); fs.write(S[i] + "\n"); freq.update(L[i].split())
nouns = pd.read_csv(os.path.join(a.data_dir, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3)
nouns["freq"] = nouns.lemma.map(lambda w: freq.get(w, 0))
nouns.to_csv(os.path.join(a.out_dir, "nouns.tsv"), sep="\t", index=False, quoting=3)
src = os.path.abspath(os.path.join(a.data_dir, "form2lemma.tsv"))
dst = os.path.join(a.out_dir, "form2lemma.tsv")
if not os.path.exists(dst):
    try: os.symlink(src, dst)          # Linux / Mac
    except OSError:                    # Windows without symlink rights
        try: os.link(src, dst)
        except OSError: shutil.copy2(src, dst)
print(f"{len(keep):,} sentences, {n:,} tokens")
