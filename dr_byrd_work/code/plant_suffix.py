"""
Calibration A - false-positive test for form.

Pick a random third of the (inanimate) nouns, independent of gender and meaning,
and append a meaningless suffix ('qz') to every occurrence of their lemma in
the lemma corpus. Train subwords on/off. By construction there is no semantic
basis for the planted class, so:
  - subwords ON  should recover it (that's the form channel working)
  - subwords OFF must stay at chance (if not, the 'semantic' cell is leaking)

Usage: python plant_suffix.py <data_dir> <out_dir> [--minfreq 500] [--seeds 1 2]
"""
import argparse, os, random
import numpy as np, pandas as pd
from gensim.models import FastText
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("out_dir")
ap.add_argument("--minfreq", type=int, default=500)
ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
ap.add_argument("--suffix", default="qz")
a = ap.parse_args(); os.makedirs(a.out_dir, exist_ok=True)

nouns = pd.read_csv(os.path.join(a.data_dir, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3).set_index("lemma")
elig = nouns[(nouns.freq >= 20) & (nouns.gender_purity >= 0.9) & ~nouns.supersense.isin(["person", "animal"])]

def cv_acc(X, y):
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced", C=0.1))
    return cross_val_score(clf, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0),
                           scoring="balanced_accuracy").mean()

rows = []
for seed in a.seeds:
    rnd = random.Random(seed)
    planted = set(w for w in elig.index if rnd.random() < 1 / 3)
    path = os.path.join(a.out_dir, f"corpus_planted_s{seed}.txt")
    with open(os.path.join(a.data_dir, "corpus_lemma.txt"), encoding="utf-8") as fi, \
         open(path, "w", encoding="utf-8") as fo:
        for line in fi:
            fo.write(" ".join(t + a.suffix if t in planted else t for t in line.split()) + "\n")
    for sw in (True, False):
        m = FastText(corpus_file=path, vector_size=100, window=5, min_count=5, sg=1, epochs=5,
                     seed=seed, workers=os.cpu_count(), min_n=3, max_n=6 if sw else 0)
        kv = m.wv
        for band, lo in [("calibration", a.minfreq), ("all>=20", 20)]:
            ws = [w for w in elig.index if elig.loc[w, "freq"] >= lo
                  and (w + a.suffix if w in planted else w) in kv.key_to_index]
            X = np.stack([kv[w + a.suffix if w in planted else w] for w in ws])
            y = np.array([w in planted for w in ws])
            g = elig.loc[ws, "gender"].values
            rows.append(dict(seed=seed, subwords=sw, set=band, n=len(ws), planted=int(y.sum()),
                             planted_acc=cv_acc(X, y),           # should be 0.5 when subwords off
                             gender_acc=cv_acc(X, g)))           # sanity: real gender, same vectors
            print(rows[-1])
    os.remove(path)

d = pd.DataFrame(rows); d.to_csv(os.path.join(a.out_dir, "plant_suffix.tsv"), sep="\t", index=False)
print(d.groupby(["set", "subwords"])[["planted_acc", "gender_acc"]].mean().round(3))
