"""
Calibration B - power: how weak a meaning-gender tendency can this corpus reveal?

Uses the trained lemma/subwords-off vectors (no form, no agreement). Plants a
binary pseudo-gender that is tied to a semantic domain with strength delta:
  P(label=1) = 0.5 + delta  for nouns in the target domain(s)
  P(label=1) = 0.5 - delta  for all other nouns
delta = 0 is the null (detection rate should be about alpha).

Detection = label-permutation test on the distance between class centroids
(fast, and it respects non-independence the same way the main tests do).

Also reports the same statistic for the REAL genders (pairwise), as an
effect-size anchor: where on the power curve do actual genders fall?

Usage: python power_curve.py <data_dir> <model_file> <out_tsv>
         [--minfreq 500] [--domains plant artifact] [--reps 100] [--perms 500]
"""
import argparse, itertools
import numpy as np, pandas as pd
from gensim.models import FastText

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("model"); ap.add_argument("out")
ap.add_argument("--minfreq", type=int, default=500)
ap.add_argument("--domains", nargs="+", default=["plant", "artifact", "substance", "food"])
ap.add_argument("--deltas", type=float, nargs="+", default=[0, .05, .1, .15, .2, .3])
ap.add_argument("--reps", type=int, default=100)
ap.add_argument("--perms", type=int, default=500)
a = ap.parse_args()
rng = np.random.default_rng(0)

nouns = pd.read_csv(f"{a.data_dir}/nouns.tsv", sep="\t", keep_default_na=False, quoting=3).set_index("lemma")
kv = FastText.load(a.model).wv
c = nouns[(nouns.freq >= a.minfreq) & (nouns.gender_purity >= .9) & (nouns.supersense != "")
          & ~nouns.supersense.isin(["person", "animal"])]
c = c[[w in kv.key_to_index for w in c.index]]
X = np.stack([kv[w] for w in c.index]); X /= np.linalg.norm(X, axis=1, keepdims=True)
in_dom = c.supersense.isin(a.domains).values
print(f"n={len(c)}  in target domains={in_dom.sum()}")

def stat(y):  # distance between the two class centroids
    return np.linalg.norm(X[y].mean(0) - X[~y].mean(0))
def pval(y):
    obs = stat(y)
    null = np.array([stat(rng.permutation(y)) for _ in range(a.perms)])
    return (1 + (null >= obs).sum()) / (a.perms + 1), obs

rows = []
for d in a.deltas:
    p1 = np.where(in_dom, 0.5 + d, 0.5 - d)
    res = [pval(rng.random(len(c)) < p1) for _ in range(a.reps)]
    ps = np.array([r[0] for r in res])
    rows.append(dict(kind="planted", delta=d, detect_rate_05=(ps < .05).mean(),
                     mean_stat=np.mean([r[1] for r in res])))
    print(rows[-1])
g = c.gender.values
for g1, g2 in itertools.combinations(["F", "M", "N"], 2):
    keep = np.isin(g, [g1, g2]); Xs = X
    X = Xs[keep]; p, s = pval(g[keep] == g1); X = Xs
    rows.append(dict(kind=f"real {g1} vs {g2}", delta=np.nan, detect_rate_05=float(p < .05),
                     mean_stat=s, p=p))
    print(rows[-1])
pd.DataFrame(rows).to_csv(a.out, sep="\t", index=False)
