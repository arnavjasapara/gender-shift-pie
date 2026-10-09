"""
Control for the sex axis: is it special, or would ANY axis built from animate
nouns separate feminine from masculine inanimates?

Null axes: the same number of pairs, but each pair is two random animate nouns
of the SAME grammatical gender (M->M or F->F), so the axis carries animate-noun
meaning without the male->female contrast. Compare F-M Cohen's d on inanimates
along the real sex axis vs. the null distribution. Also lists the nouns at each
pole of the real axis (averaged over seeds) for inspection.

Usage: python axis_null.py <data_dir> <model_dir> <pairs.tsv> --minfreq N [--labeled_only] [--n_null 1000]
"""
import argparse, glob
import numpy as np, pandas as pd
from gensim.models import FastText

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("model_dir"); ap.add_argument("pairs")
ap.add_argument("--minfreq", type=int, default=500); ap.add_argument("--labeled_only", action="store_true")
ap.add_argument("--n_null", type=int, default=1000)
a = ap.parse_args(); rng = np.random.default_rng(0)
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
def d(x, y):
    s = np.sqrt(((len(x)-1)*x.var(ddof=1) + (len(y)-1)*y.var(ddof=1)) / (len(x)+len(y)-2)); return (x.mean()-y.mean())/s

n = pd.read_csv(f"{a.data_dir}/nouns.tsv", sep="\t", keep_default_na=False, quoting=3).set_index("lemma")
n = n[n.gender_purity >= .9]
pairs = [l.split("\t") for l in open(a.pairs, encoding="utf-8").read().split("\n") if l.strip()]
pw = {w for p in pairs for w in p}
proj_all, rows = [], []
for path in sorted(glob.glob(f"{a.model_dir}/lemma_nosw_s*.model")):
    kv = FastText.load(path).wv; has = lambda w: w in kv.key_to_index
    inan = n[(n.freq >= a.minfreq) & n.index.map(has) & ~n.supersense.isin(["person", "animal"]) & ~n.index.isin(pw)]
    if a.labeled_only: inan = inan[inan.supersense != ""]
    anim = n[(n.freq >= 20) & n.index.map(has) & n.supersense.isin(["person", "animal"]) & ~n.index.isin(pw)]
    X = unit(np.stack([kv[w] for w in inan.index])); g = inan.gender.values
    ok = [p for p in pairs if has(p[0]) and has(p[1])]
    sex = unit(np.mean([unit(kv[f] - kv[m]) for m, f in ok], 0))
    real = d((X @ sex)[g == "F"], (X @ sex)[g == "M"])
    proj_all.append(pd.Series(X @ sex, index=inan.index))
    M = list(anim[anim.gender == "M"].index); F = list(anim[anim.gender == "F"].index)
    null = []
    for _ in range(a.n_null):
        pp = [tuple(rng.choice(M if rng.random() < .5 or len(F) < 2 else F, 2, replace=False)) for _ in ok]
        ax = unit(np.mean([unit(kv[y] - kv[x]) for x, y in pp], 0)); x_ = X @ ax
        null.append(abs(d(x_[g == "F"], x_[g == "M"])))
    null = np.array(null)
    rows.append(dict(model=path.split("/")[-1], real_d_FvM=real, null_median_absd=np.median(null),
                     null_95=np.quantile(null, .95), p_vs_null=((null >= abs(real)).sum() + 1) / (len(null) + 1)))
    print(rows[-1])
p = pd.concat(proj_all, axis=1).mean(1); gg = n.loc[p.index, "gender"]
for G in "MF":
    s = p[gg == G].sort_values()
    print(f"{G}: most 'male':   ", ", ".join(s.index[:12]))
    print(f"{G}: most 'female': ", ", ".join(s.index[-12:]))
