"""Per-word semantic masculinity/femininity score on the man->woman axis.
Axis = mean of unit pair offsets (f - m). Score scaled so the pair words' male mean = -1, female mean = +1.
Uncertainty: bootstrap over pairs (200) x 3 seeds. Pair words get leave-their-pair-out scores.
usage: sexscore.py <pairs> <model_dir> <data_dir> <out.tsv> [minfreq]"""
import sys, numpy as np, pandas as pd
from gensim.models import FastText
P, M, D, O = sys.argv[1:5]; mf = int(sys.argv[5]) if len(sys.argv) > 5 else 50
pr = pd.read_csv(P, sep="\t", header=None, comment="#").iloc[:, :2].values
n = pd.read_csv(f"{D}/nouns.tsv", sep="\t", keep_default_na=False, quoting=3)
n = n[n.freq >= mf].set_index("lemma")
rng = np.random.default_rng(0); B = 200; S = []
for s in (1, 2, 3):
    kv = FastText.load(f"{M}/lemma_nosw_s{s}.model").wv
    u = lambda w: kv[w] / np.linalg.norm(kv[w])
    pp = [(m, f) for m, f in pr if m in kv.key_to_index and f in kv.key_to_index]
    words = [w for w in n.index if w in kv.key_to_index]
    X = np.stack([u(w) for w in words]); Mv = np.stack([u(m) for m, _ in pp]); Fv = np.stack([u(f) for _, f in pp])
    off = Fv - Mv; off /= np.linalg.norm(off, axis=1, keepdims=True)
    pairword = {w: i for i, p_ in enumerate(pp) for w in p_}
    for b in range(B):
        idx = rng.integers(0, len(pp), len(pp))
        def score(idx_):
            ax = off[idx_].mean(0); ax /= np.linalg.norm(ax)
            pm, pf = (Mv[idx_] @ ax).mean(), (Fv[idx_] @ ax).mean()
            return lambda v: (v @ ax - (pm + pf) / 2) / ((pf - pm) / 2)
        sc = score(idx)(X)
        # leave-pair-out for pair words
        for j, w in enumerate(words):
            if w in pairword:
                k = pairword[w]; keep = idx[idx != k]
                sc[j] = score(keep)(X[j])
        S.append(pd.Series(sc, index=words))
S = pd.concat(S, axis=1).dropna()
out = n.loc[S.index, ["gender", "freq", "supersense", "stem_class"]].copy()
out["sex_score"] = S.mean(1); out["lo95"] = S.quantile(.025, axis=1); out["hi95"] = S.quantile(.975, axis=1)
out["leaning"] = np.where(out.lo95 > 0, "female", np.where(out.hi95 < 0, "male", "neither"))
out["pair_word"] = out.index.isin([w for p_ in pr for w in p_])
out.sort_values("sex_score").to_csv(O, sep="\t")
print(O, len(out), "words")
