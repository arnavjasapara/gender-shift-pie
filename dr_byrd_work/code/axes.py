"""
Step 5: Do grammatical genders carry semantic MASCULINITY / FEMININITY,
ANIMACY, or ABSTRACTNESS? Project inanimate nouns onto axes that are defined
independently of the words being tested.

Axes (built in each model, then applied to held-out inanimate nouns):
  sex       male -> female, from animate pairs (deva/devi, Vater/Mutter ...)
  animacy   inanimate -> animate (person/animal nouns vs. inanimates),
            both sides balanced by grammatical gender so gender cannot define the axis
  abstract  concrete -> abstract (WordNet artifact/object/substance/food/plant/body
            vs. attribute/state/feeling/cognition/act/process), gender-balanced

Animacy and abstractness axes use random construction/test splits (default 50);
every test noun's projection is averaged over the splits in which it was held out.

Tests (label permutation over words, two-sided):
  F - M on the sex axis           personification: do feminine inanimates lean female?
  N - (M+F) on the animacy axis   PIE animate/neuter: are neuters the least animate?
  F - (M+N) on the abstract axis  *-eh2 origin: are feminines the most abstract?
plus every pairwise difference, and Cohen's d.

Validation: the sex axis must separate held-out ANIMATE masculines from feminines.

Usage: python axes.py <data_dir> <model_dir> <pairs.tsv> <out_tsv> --minfreq N
         [--configs lemma_nosw lemma_sw] [--no_abstract]
"""
import argparse, glob, os, re
import numpy as np, pandas as pd
from gensim.models import FastText

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("model_dir"); ap.add_argument("pairs"); ap.add_argument("out")
ap.add_argument("--minfreq", type=int, default=500)
ap.add_argument("--configs", nargs="+", default=["lemma_nosw", "lemma_sw"])
ap.add_argument("--splits", type=int, default=50)
ap.add_argument("--perms", type=int, default=5000)
ap.add_argument("--no_abstract", action="store_true")
ap.add_argument("--labeled_only", action="store_true", help="test only nouns with a supersense tag")
ap.add_argument("--save_proj", help="write per-word projections (mean over seeds, per config) to this TSV")
a = ap.parse_args()
PROJ = []
rng = np.random.default_rng(0)
ANIM = {"person", "animal"}
ABSTRACT = {"attribute", "state", "feeling", "cognition", "act", "process"}
CONCRETE = {"artifact", "object", "substance", "food", "plant", "body"}

nouns = pd.read_csv(os.path.join(a.data_dir, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3).set_index("lemma")
nouns = nouns[nouns.gender_purity >= 0.9]
pairs = [l.split("\t") for l in open(a.pairs, encoding="utf-8").read().split("\n") if l.strip() and not l.startswith("#")]
pair_words = {w for p in pairs for w in p}

def unit(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)
def d(x, y):
    s = np.sqrt(((len(x) - 1) * x.var(ddof=1) + (len(y) - 1) * y.var(ddof=1)) / (len(x) + len(y) - 2))
    return (x.mean() - y.mean()) / s
def perm_p(proj, g, A, B):
    """two-sided p for mean(proj | g in A) - mean(proj | g in B)"""
    inA, inB = np.isin(g, list(A)), np.isin(g, list(B))
    obs = proj[inA].mean() - proj[inB].mean(); cnt = 0
    for _ in range(a.perms):
        h = rng.permutation(g); cnt += abs(proj[np.isin(h, list(A))].mean() - proj[np.isin(h, list(B))].mean()) >= abs(obs)
    return obs, (cnt + 1) / (a.perms + 1)

def balanced_sample(words, k=None):
    """equal numbers per grammatical gender (among genders present with >= 5 words)"""
    g = nouns.loc[words, "gender"]
    groups = {x: list(g[g == x].index) for x in "MFN" if (g == x).sum() >= 3}
    if len(groups) < 2: return list(words)          # too few to balance
    k = k or min(len(v) for v in groups.values())
    return [w for v in groups.values() for w in rng.choice(v, k, replace=False)]

rows = []
for cfg in a.configs:
    for path in sorted(glob.glob(os.path.join(a.model_dir, f"{cfg}_s*.model"))):
        seed = int(re.search(r"_s(\d+)\.model", path).group(1))
        kv = FastText.load(path).wv
        has = lambda w: w in kv.key_to_index
        V = lambda ws: unit(np.stack([kv[w] for w in ws]))
        pool = nouns[(nouns.freq >= a.minfreq).values & np.array([has(w) for w in nouns.index], dtype=bool)]
        pool = pool[~pool.index.isin(pair_words)]
        inan = pool[~pool.supersense.isin(ANIM)]
        if a.labeled_only: inan = inan[inan.supersense != ""]
        anim = pool[pool.supersense.isin(ANIM)]
        out = dict(config=cfg, seed=seed, n_inanimate=len(inan))

        # ---- sex axis
        ok = [p for p in pairs if has(p[0]) and has(p[1])]
        sex = unit(np.mean([unit(kv[f] - kv[m]) for m, f in ok], axis=0))
        out["n_pairs"] = len(ok)
        vp = nouns[(nouns.freq >= 20).values & np.array([has(w) for w in nouns.index], dtype=bool)]
        va = vp[vp.supersense.isin(ANIM) & vp.gender.isin(["M", "F"]) & ~vp.index.isin(pair_words)]
        if (va.gender == "F").sum() >= 5:
            pv = V(va.index) @ sex
            out["valid_animate_d_FvM"] = d(pv[va.gender.values == "F"], pv[va.gender.values == "M"])
            out["valid_animate_nF"], out["valid_animate_nM"] = int((va.gender == "F").sum()), int((va.gender == "M").sum())
        proj = {"sex": pd.Series(V(inan.index) @ sex, index=inan.index)}

        # ---- animacy and abstractness axes, split-averaged
        def split_axis(pos, neg_pool, test_pool):
            acc = pd.Series(0.0, index=test_pool); n = pd.Series(0, index=test_pool)
            for _ in range(a.splits):
                neg = list(neg_pool)
                rng.shuffle(neg); half = len(neg) // 2
                build, test = neg[:half], [w for w in test_pool if w not in set(neg[:half])]
                P = balanced_sample(pos if not callable(pos) else pos(build))
                N = balanced_sample(build if not callable(pos) else [w for w in build if inan.loc[w, "supersense"] in CONCRETE])
                axis = unit(V(P).mean(0) - V(N).mean(0))
                acc[test] += V(test) @ axis; n[test] += 1
            return (acc / n.replace(0, np.nan)).dropna()
        if len(anim) >= 20:
            proj["animacy"] = split_axis(list(anim.index), list(inan.index), list(inan.index))
        if not a.no_abstract:
            tagged = [w for w in inan.index if inan.loc[w, "supersense"] in ABSTRACT | CONCRETE]
            proj["abstract"] = split_axis(lambda b: [w for w in b if inan.loc[w, "supersense"] in ABSTRACT],
                                          tagged, list(inan.index))
            # embedding-free check: gender x abstract/concrete among tagged nouns
            tg = inan.loc[tagged]
            ct = pd.crosstab(tg.gender, tg.supersense.isin(ABSTRACT))
            for gg in ct.index: out[f"share_abstract_{gg}"] = ct.loc[gg, True] / ct.loc[gg].sum()

        for ax, p in proj.items():
            g = inan.loc[p.index, "gender"].values; x = p.values
            for gg in "FMN": out[f"{ax}_mean_{gg}"] = x[g == gg].mean()
            for A, B, name in [("F", "M", "FvM"), ("F", "N", "FvN"), ("M", "N", "MvN"),
                               ("N", "MF", "NvMF"), ("F", "MN", "FvMN")]:
                diff, p_ = perm_p(x, g, set(A), set(B))
                out[f"{ax}_{name}_d"] = d(x[np.isin(g, list(A))], x[np.isin(g, list(B))])
                out[f"{ax}_{name}_p"] = p_
        rows.append(out); print(cfg, seed, "done")
        if a.save_proj:
            pf = pd.DataFrame(proj); pf["config"] = cfg; pf["seed"] = seed; PROJ.append(pf)

r = pd.DataFrame(rows); r.to_csv(a.out, sep="\t", index=False)
if a.save_proj:
    pj = pd.concat(PROJ); pj.index.name = "lemma"
    pj = pj.reset_index().groupby(["config", "lemma"]).mean(numeric_only=True).drop(columns="seed")
    pj = pj.join(nouns[["gender", "freq", "supersense", "stem_class"]], on="lemma"); pj.to_csv(a.save_proj, sep="\t")
cols = [c for c in r.columns if c.endswith("_d") or c.startswith(("valid", "share"))]
print(r.groupby("config")[cols].mean().T.round(3).to_string())
print(r.groupby("config")[[c for c in r.columns if c.endswith("_p")]].max().T.round(4).to_string())
