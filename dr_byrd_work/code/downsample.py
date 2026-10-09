"""
Step 4 (optional): How does the subword pull depend on frequency?

Take a sample of well-attested nouns. In a copy of the lemma corpus, keep only
K random occurrences of each under its real lemma, and rename all its other
occurrences to an opaque random token (e.g. 'QXHBTRWA'). One model therefore
contains both a *rare* version of the word (K tokens, real spelling, so
subwords apply) and a *full-data* version (opaque spelling, so effectively no
useful subwords) in the same vector space - no cross-model alignment needed.

For each K, train with subwords on and off, then measure for each word:
  fidelity  = cos(rare vector, full-data vector)
  affinity  = cos(rare, own-gender centroid) - mean cos(rare, other centroids)
Centroids come from the untouched calibration nouns in the same model.
The difference in affinity (subwords on - off) at each K is the correction
weight to apply to a target word of that frequency and stem class.

Usage: python downsample.py <data_dir> <out_dir> [--k 10 30 100] [--n_targets 300] [--seed 1]
"""
import argparse, os, random, string
import numpy as np, pandas as pd
from gensim.models import FastText

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("out_dir")
ap.add_argument("--k", type=int, nargs="+", default=[10, 30, 100])
ap.add_argument("--n_targets", type=int, default=300)
ap.add_argument("--minfreq", type=int, default=500)
ap.add_argument("--exclude_ss", nargs="*", default=["person", "animal"])
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--dim", type=int, default=100); ap.add_argument("--epochs", type=int, default=5)
a = ap.parse_args()
os.makedirs(a.out_dir, exist_ok=True)
rnd = random.Random(a.seed); G = ["F", "M", "N"]

nouns = pd.read_csv(os.path.join(a.data_dir, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3).set_index("lemma")
calib = nouns[(nouns.freq >= a.minfreq) & (nouns.gender_purity >= 0.9) & ~nouns.supersense.isin(a.exclude_ss)]
# stratify targets by gender so F and N are not swamped by M
per_g = a.n_targets // 3
targets = []
for g in G:
    pool = sorted(calib[calib.gender == g].index); rnd.shuffle(pool); targets += pool[:per_g]
anchors = [w for w in calib.index if w not in set(targets)]       # centroid words, untouched
opaque = {w: "".join(rnd.choice(string.ascii_uppercase) for _ in range(8)) for w in targets}

# count target occurrences (lemma corpus)
corpus = os.path.join(a.data_dir, "corpus_lemma.txt")
occ = {w: 0 for w in targets}
with open(corpus, encoding="utf-8") as f:
    for line in f:
        for t in line.split():
            if t in occ: occ[t] += 1

def unit(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)

rows = []
for K in a.k:
    keep_idx = {w: set(rnd.sample(range(n), min(K, n))) for w, n in occ.items()}
    path = os.path.join(a.out_dir, f"corpus_k{K}.txt")
    seen = {w: 0 for w in targets}
    with open(corpus, encoding="utf-8") as fi, open(path, "w", encoding="utf-8") as fo:
        for line in fi:
            out = []
            for t in line.split():
                if t in seen:
                    i = seen[t]; seen[t] += 1
                    out.append(t if i in keep_idx[t] else opaque[t])
                else:
                    out.append(t)
            fo.write(" ".join(out) + "\n")
    for sw in (True, False):
        m = FastText(corpus_file=path, vector_size=a.dim, window=5, min_count=5, sg=1,
                     epochs=a.epochs, seed=a.seed, workers=os.cpu_count(),
                     min_n=3, max_n=6 if sw else 0)
        kv = m.wv
        A = [w for w in anchors if w in kv.key_to_index]
        XA = unit(np.stack([kv[w] for w in A])); yA = calib.loc[A, "gender"].values
        cents = {g: unit(XA[yA == g].mean(0)) for g in G}
        for w in targets:
            if w not in kv.key_to_index or opaque[w] not in kv.key_to_index:
                continue   # K below min_count: the rare version was dropped
            r, full = unit(kv[w]), unit(kv[opaque[w]]); g = calib.loc[w, "gender"]
            def aff(v): return v @ cents[g] - np.mean([v @ cents[h] for h in G if h != g])
            rows.append(dict(K=K, subwords=sw, lemma=w, gender=g,
                             stem_class=calib.loc[w, "stem_class"],
                             fidelity=float(r @ full), affinity_rare=float(aff(r)),
                             affinity_full=float(aff(full))))
        print(f"K={K} subwords={sw}: done")
    os.remove(path)

d = pd.DataFrame(rows); d.to_csv(os.path.join(a.out_dir, "downsample_per_word.tsv"), sep="\t", index=False)
piv = d.pivot_table(index=["K", "gender"], columns="subwords",
                    values=["fidelity", "affinity_rare", "affinity_full"], aggfunc="mean")
piv[("pull", "on-off")] = piv[("affinity_rare", True)] - piv[("affinity_rare", False)]
piv.to_csv(os.path.join(a.out_dir, "downsample_summary.tsv"), sep="\t")
print(piv.round(4).to_string())
