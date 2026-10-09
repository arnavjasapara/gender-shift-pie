"""Two-way meaning-only decoding (lemma, subwords off) between two groups of inanimate nouns.
Balanced accuracy, 5-fold CV, 3 seeds. p from label permutation (seed 1); if the nouns carry
WordNet supersenses, also a domain-preserving permutation (labels shuffled within supersense).
usage: twoway.py <data_dir> <model_dir> <minfreq> <labeled 0|1> <A> <B> [--stem CLASS] [--groups file.tsv --lang xx]
  A, B: gender codes, e.g. M F, N MF;  or group names from --groups (column latin_class)."""
import sys, argparse, numpy as np, pandas as pd
from gensim.models import FastText
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedKFold, cross_val_score
ap = argparse.ArgumentParser(); ap.add_argument("D"); ap.add_argument("M"); ap.add_argument("mf", type=int)
ap.add_argument("lab", type=int); ap.add_argument("A"); ap.add_argument("B")
ap.add_argument("--stem"); ap.add_argument("--groups"); ap.add_argument("--lang"); ap.add_argument("--np", type=int, default=200)
a = ap.parse_args()
n = pd.read_csv(f"{a.D}/nouns.tsv", sep="\t", keep_default_na=False, quoting=3)
n = n[(n.gender_purity >= .9) & (n.freq >= a.mf) & ~n.supersense.isin(["person", "animal"])]
if a.lab: n = n[n.supersense != ""]
if a.stem: n = n[n.stem_class.isin(a.stem.split(","))]
if a.groups:
    g = pd.read_csv(a.groups, sep="\t"); g = g[g.lang == a.lang].set_index("lemma").latin_class
    n = n[n.lemma.isin(g.index)].copy(); n["grp"] = n.lemma.map(g)
else:
    n = n.copy(); n["grp"] = n.gender
n = n[n.grp.apply(lambda x: x in a.A or x in a.B) if not a.groups else n.grp.isin([a.A, a.B])]
n["y"] = np.where(n.grp.isin(list(a.A)) if not a.groups else n.grp == a.A, "A", "B")
def acc(X, y):
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced", C=0.1))
    k = min(5, pd.Series(y).value_counts().min())
    return cross_val_score(clf, X, y, cv=StratifiedKFold(k, shuffle=True, random_state=0), scoring="balanced_accuracy").mean()
rng = np.random.default_rng(0); accs = []
for s in (1, 2, 3):
    kv = FastText.load(f"{a.M}/lemma_nosw_s{s}.model").wv
    d = n[n.lemma.isin(kv.key_to_index)].reset_index(drop=True)
    X = np.stack([kv[l] / np.linalg.norm(kv[l]) for l in d.lemma]); y = d.y.values
    accs.append(acc(X, y))
    if s == 1:
        null = np.array([acc(X, rng.permutation(y)) for _ in range(a.np)]); p = (1 + (null >= accs[0]).sum()) / (1 + a.np)
        pd_ = np.nan
        ss = d.supersense.values
        if a.lab and (ss != "").all():
            def strat():
                yy = y.copy()
                for v in np.unique(ss):
                    i = np.where(ss == v)[0]; yy[i] = rng.permutation(yy[i])
                return yy
            nd = np.array([acc(X, strat()) for _ in range(a.np)]); pd_ = (1 + (nd >= accs[0]).sum()) / (1 + a.np)
            ndm = np.median(nd)
        nA, nB = (y == "A").sum(), (y == "B").sum()
tag = f"{a.D} {a.A} vs {a.B}" + (f" [{a.stem}]" if a.stem else "")
print(f"RESULT\t{tag}\tnA={nA}\tnB={nB}\tacc={np.mean(accs):.3f}\tseeds={','.join(f'{x:.3f}' for x in accs)}\tp={p:.3f}\tp_domain={pd_:.3f}" + (f"\tdomain_null_med={ndm:.3f}" if a.lab else ""))
