"""
Step 3: Measure how much grammatical gender each model encodes, and how far
turning subwords on pulls words toward their gender (the "poll weights").

Usage:
  python analyze.py <data_dir> <model_dir> <out_dir>
        [--minfreq 500] [--purity 0.9] [--perms 1000]
        [--wordlist knife.tsv]   # optional: lemma<TAB>gender(M/F/N) per line

Outputs (out_dir):
  summary.tsv          per model x seed: classifier accuracies, silhouette, affinities
  summary_by_config.tsv  the same averaged over seeds (mean, sd)
  shift_by_stem.tsv    mean pull toward F/M/N centroids when subwords are switched on,
                       by stem class x gender  (lemma models)
  shift_by_freq.tsv    the same by log-frequency band, for all nouns >= 20 tokens
  wordlist_results.tsv permutation tests on the target word list in every model
  per_word_shift.tsv   word-level shifts (for inspection / plotting)
"""
import argparse, os, glob, re
from collections import defaultdict
import numpy as np, pandas as pd
from gensim.models import FastText
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import make_pipeline

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("model_dir"); ap.add_argument("out_dir")
ap.add_argument("--minfreq", type=int, default=500)
ap.add_argument("--purity", type=float, default=0.9)
ap.add_argument("--perms", type=int, default=1000)
ap.add_argument("--wordlist")
ap.add_argument("--exclude_ss", nargs="*", default=["person", "animal"],
                help="WordNet supersenses dropped from calibration (the sex-based semantic core)")
ap.add_argument("--labeled_only", action="store_true",
                help="keep only calibration nouns that have a supersense tag")
ap.add_argument("--domain_minfreq", type=int, default=50)
ap.add_argument("--opaque_class", default="-a",
                help="stem class whose form does not reveal gender (Sanskrit -a: M vs N)")
ap.add_argument("--opaque_genders", default="MN")
ap.add_argument("--opaque_minfreq", type=int, default=None,
                help="frequency floor for the opaque-class test (default: --minfreq)")
a = ap.parse_args()
os.makedirs(a.out_dir, exist_ok=True)
rng = np.random.default_rng(0)
G = ["F", "M", "N"]

nouns = pd.read_csv(os.path.join(a.data_dir, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3)
nouns = nouns[(nouns.gender_purity >= a.purity)].set_index("lemma")
f2l = pd.read_csv(os.path.join(a.data_dir, "form2lemma.tsv"), sep="\t", keep_default_na=False, quoting=3)
forms_of = defaultdict(list)
for form, lemma, c in f2l.itertuples(index=False):
    forms_of[lemma].append((form, c))

# ---------------------------------------------------------------- vectors
def unit(x):
    n = np.linalg.norm(x, axis=-1, keepdims=True); n[n == 0] = 1; return x / n

def lemma_vectors(model, lemmas, surface):
    """Unit vectors for lemmas. Surface models: count-weighted mean of the
    lemma's in-vocabulary noun forms (pooled back to the lemma)."""
    kv, out = model.wv, {}
    for l in lemmas:
        if not surface:
            if l in kv.key_to_index: out[l] = kv[l]
        else:
            fs = [(f, c) for f, c in forms_of.get(l, []) if f in kv.key_to_index]
            if fs:
                w = np.array([c for _, c in fs], float)
                out[l] = (unit(np.stack([kv[f] for f, _ in fs])) * w[:, None]).sum(0)
    return {k: unit(v) for k, v in out.items()}

# ---------------------------------------------------------------- measures
def cv_acc(X, y, k=5):
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced", C=0.1))
    k = min(k, pd.Series(y).value_counts().min())
    return cross_val_score(clf, X, y, cv=StratifiedKFold(k, shuffle=True, random_state=0),
                           scoring="balanced_accuracy").mean()

def centroid_affinity(X, y):
    """Leave-one-out: cos to own-gender centroid minus mean cos to the others."""
    y = np.asarray(y); sums = {g: X[y == g].sum(0) for g in set(y)}
    cnt = {g: (y == g).sum() for g in set(y)}; aff = np.empty(len(y))
    for i, (x, g) in enumerate(zip(X, y)):
        own = unit((sums[g] - x) / max(cnt[g] - 1, 1))
        others = [x @ unit(sums[h] / cnt[h]) for h in sums if h != g]
        aff[i] = x @ own - np.mean(others)
    return aff

def silhouette_cos(S, y):
    """Mean silhouette from a precomputed cosine-similarity matrix S (vectorised)."""
    D = 1 - S; y = np.asarray(y); labs = np.unique(y)
    M = (y[None, :] == labs[:, None]).astype(float)        # k x n
    sums, cnt = D @ M.T, M.sum(1)                            # n x k, k
    gi = np.searchsorted(labs, y)
    own_n = cnt[gi] - 1
    a_ = sums[np.arange(len(y)), gi] / np.maximum(own_n, 1)
    other = sums / cnt[None, :]; other[np.arange(len(y)), gi] = np.inf
    b_ = other.min(1)
    s = (b_ - a_) / np.maximum(a_, b_)
    s[own_n == 0] = 0
    return s.mean()

def within_minus_between(S, y):
    y = np.asarray(y); same = y[:, None] == y[None, :]
    iu = np.triu_indices(len(y), 1)
    return S[iu][same[iu]].mean() - S[iu][~same[iu]].mean()

def perm_test(S, y, stat, n):
    """Permute gender labels over words (not pairs), so pair dependence is respected."""
    obs = stat(S, y); y = np.asarray(y)
    null = np.array([stat(S, rng.permutation(y)) for _ in range(n)])
    return obs, null.mean(), null.std(), (1 + (null >= obs).sum()) / (n + 1)

# ---------------------------------------------------------------- load
paths = sorted(glob.glob(os.path.join(a.model_dir, "*.model")))
models = {}
for p in paths:
    m = re.match(r"(.+)_s(\d+)\.model", os.path.basename(p))
    models[(m.group(1), int(m.group(2)))] = p
configs = sorted({c for c, _ in models})
print("models:", sorted(models))

keep = (nouns.freq >= a.minfreq) & ~nouns.supersense.isin(a.exclude_ss)
if a.labeled_only: keep &= nouns.supersense != ""
calib_all = nouns[keep].index.tolist()
print(f"calibration: freq>={a.minfreq}, excluding {a.exclude_ss}"
      + (", supersense-tagged only" if a.labeled_only else ""))
broad_all = nouns[nouns.freq >= 20].index.tolist()
wl = None
if a.wordlist:
    wl = pd.read_csv(a.wordlist, sep="\t", header=None, names=["lemma", "gender"]).set_index("lemma").gender

vecs = {}
for key, p in models.items():
    model = FastText.load(p)
    surface = key[0].startswith("surface")
    targets = set(broad_all) | (set(wl.index) if wl is not None else set())
    vecs[key] = lemma_vectors(model, targets, surface)
    del model
    print("loaded", key, len(vecs[key]))

# use only words available in every model, so all cells compare like with like
def common(ws): return [w for w in ws if all(w in v for v in vecs.values())]
calib = common(calib_all); broad = common(broad_all)
yc = nouns.loc[calib, "gender"].values
omf = a.opaque_minfreq or a.minfreq
astem = [w for w in broad if nouns.loc[w, "freq"] >= omf and nouns.loc[w, "stem_class"] == a.opaque_class
         and nouns.loc[w, "gender"] in a.opaque_genders and nouns.loc[w, "supersense"] not in a.exclude_ss]
print(f"calibration set {len(calib)}  (opaque {a.opaque_class} {a.opaque_genders}, freq>={omf}: "
      f"{pd.Series(nouns.loc[astem,'gender']).value_counts().to_dict()})  broad set {len(broad)}")

# form-only baseline: how well does stem class alone predict gender?
Xform = OneHotEncoder(handle_unknown="ignore").fit_transform(nouns.loc[calib, ["stem_class"]]).toarray()
form_base = cv_acc(Xform, yc)
print(f"stem-class-only baseline (balanced acc): {form_base:.3f}   chance: 0.333")

# ---------------------------------------------------------------- per-model stats
rows, aff_by, cos_by = [], {}, {}
for key in sorted(vecs):
    V = vecs[key]
    X = np.stack([V[w] for w in calib])
    Xa = np.stack([V[w] for w in astem]); ya = nouns.loc[astem, "gender"].values
    S = X @ X.T
    aff = centroid_affinity(X, yc); aff_by[key] = pd.Series(aff, index=calib)
    sil, sil0, _, sil_p = perm_test(S, yc, silhouette_cos, min(a.perms, 200))
    r = dict(config=key[0], seed=key[1], n=len(calib),
             gender_acc=cv_acc(X, yc), astem_MN_acc=cv_acc(Xa, ya),
             silhouette=sil, silhouette_null=sil0, silhouette_p=sil_p,
             within_minus_between=within_minus_between(S, yc))
    for g in G: r[f"affinity_{g}"] = aff[yc == g].mean()
    rows.append(r)
    # cos of every broad-set word to each calibration gender centroid (this model)
    cents = {g: unit(X[yc == g].mean(0)) for g in G}
    B = np.stack([V[w] for w in broad])
    cos_by[key] = pd.DataFrame({g: B @ cents[g] for g in G}, index=broad)
    print(f"{key}: acc {r['gender_acc']:.3f}  a-stem {r['astem_MN_acc']:.3f}  sil {sil:.3f}")

summ = pd.DataFrame(rows); summ.to_csv(os.path.join(a.out_dir, "summary.tsv"), sep="\t", index=False)
agg = summ.drop(columns="seed").groupby("config").agg(["mean", "std"])
agg.columns = [f"{c}_{s}" for c, s in agg.columns]
agg.insert(0, "stem_class_only_baseline", form_base)
agg.to_csv(os.path.join(a.out_dir, "summary_by_config.tsv"), sep="\t")

# ---------------------------------------------------------------- the "poll weights"
def shift_frame(on, off):
    """Per word: change in cos to F/M/N centroids when subwords switch on,
    averaged over seeds; plus seed-to-seed noise floor from the 'on' config."""
    seeds = sorted({s for c, s in vecs if c == on} & {s for c, s in vecs if c == off})
    d = sum(cos_by[(on, s)] - cos_by[(off, s)] for s in seeds) / len(seeds)
    d.columns = [f"pull_{g}" for g in G]
    d["pull_own"] = [d.loc[w, f"pull_{nouns.loc[w,'gender']}"] for w in d.index]
    d["pull_own_rel"] = d["pull_own"] - d[[f"pull_{g}" for g in G]].mean(1)  # net of global drift
    on_seeds = sorted(s for c, s in vecs if c == on)
    if len(on_seeds) > 1:
        n = cos_by[(on, on_seeds[0])] - cos_by[(on, on_seeds[1])]
        d["seed_noise_abs"] = n.abs().mean(1)
    return d.join(nouns[["gender", "stem_class", "freq"]])

for on, off, tag in [("lemma_sw", "lemma_nosw", "lemma"), ("surface_sw", "surface_nosw", "surface")]:
    if on not in configs or off not in configs: continue
    d = shift_frame(on, off)
    d.to_csv(os.path.join(a.out_dir, f"per_word_shift_{tag}.tsv"), sep="\t")
    cols = ["pull_F", "pull_M", "pull_N", "pull_own_rel"]
    by_stem = d.groupby(["stem_class", "gender"])[cols].agg(["mean", "count"])
    by_stem = by_stem[by_stem[("pull_F", "count")] >= 5]
    by_stem.to_csv(os.path.join(a.out_dir, f"shift_by_stem_{tag}.tsv"), sep="\t")
    d["freq_band"] = pd.cut(d.freq, [20, 50, 100, 200, 500, 1000, 5000, 10**7], right=False)
    by_freq = d.groupby(["freq_band", "gender"], observed=True)[["pull_own_rel"] + (["seed_noise_abs"] if "seed_noise_abs" in d else [])].agg(["mean", "count"])
    by_freq.to_csv(os.path.join(a.out_dir, f"shift_by_freq_{tag}.tsv"), sep="\t")

# ---------------------------------------------------------------- semantic domains
# The knife test generalised: within each WordNet supersense, does gender cluster?
dom_words = nouns[(nouns.freq >= a.domain_minfreq) & (nouns.supersense != "")
                  & ~nouns.supersense.isin(a.exclude_ss)]
dom_rows = []
for ss, grp in dom_words.groupby("supersense"):
    ws = [w for w in grp.index if w in broad]
    y = nouns.loc[ws, "gender"].values
    vc = pd.Series(y).value_counts()
    if (vc >= 5).sum() < 2: continue          # need >= 2 genders with >= 5 words
    ws = [w for w, g in zip(ws, y) if vc[g] >= 5]; y = nouns.loc[ws, "gender"].values
    for key in sorted(vecs):
        X = np.stack([vecs[key][w] for w in ws]); S = X @ X.T
        sil, sil0, _, p = perm_test(S, y, silhouette_cos, min(a.perms, 500))
        dom_rows.append(dict(domain=ss, config=key[0], seed=key[1], n=len(ws),
                             **{f"n_{g}": int((y == g).sum()) for g in G},
                             silhouette=sil, sil_null=sil0, p=p))
dom = pd.DataFrame(dom_rows)
dom.to_csv(os.path.join(a.out_dir, "domain_results.tsv"), sep="\t", index=False)
if len(dom):
    wide = dom.groupby(["domain", "n", "config"]).agg(sil=("silhouette", "mean"), p=("p", "median")).unstack("config")
    wide.to_csv(os.path.join(a.out_dir, "domain_results_by_config.tsv"), sep="\t")
    print(wide.round(3).to_string())

# ---------------------------------------------------------------- target word list
if wl is not None:
    out = []
    for key in sorted(vecs):
        ws = [w for w in wl.index if w in vecs[key]]
        y = wl.loc[ws].values
        X = np.stack([vecs[key][w] for w in ws]); S = X @ X.T
        sil, sil0, sils, p = perm_test(S, y, silhouette_cos, a.perms)
        wb, wb0, _, wbp = perm_test(S, y, within_minus_between, a.perms)
        out.append(dict(config=key[0], seed=key[1], n=len(ws),
                        **{f"n_{g}": int((y == g).sum()) for g in G},
                        silhouette=sil, sil_null_mean=sil0, sil_p=p,
                        within_minus_between=wb, wmb_p=wbp))
    pd.DataFrame(out).to_csv(os.path.join(a.out_dir, "wordlist_results.tsv"), sep="\t", index=False)
print("done")
