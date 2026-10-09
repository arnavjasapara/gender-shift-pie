"""Per-word gender scores: how well FORM and how well MEANING each predict a noun's gender.

For every noun with freq >= --minfreq it writes, all out-of-sample (no word helps score itself):
  p_morph_M/F/N   gender predicted from form alone: final 1-5 letters of the lemma (accents stripped)
                  plus stem class -> logistic regression. Captures inflection class AND derivational
                  suffixes (-ti, -tas, -σις ...), i.e. mechanism (a).
  p_sem_M/F/N     gender predicted from meaning alone: lemma vectors with subwords off (no form, no
                  agreement), 3 seeds averaged -> logistic regression trained on inanimate nouns.
  nb_M/F/N        gender shares among the word's 10 nearest nouns in meaning space (itself excluded):
                  the local "neighbour pull", mechanism (c).
  sex_score       man->woman axis score from results/out_sexscore (if present): cultural/sex association.
  sem_surplus     p_sem(actual gender) - p_morph(actual gender): how much better meaning than form
                  accounts for the gender the word actually has.
  in_training     whether the noun was in the semantic training set (inanimate, tagged, >=90 % pure,
                  freq >= --train_minfreq). Training nouns get 5-fold out-of-fold scores; all other
                  nouns (animates, rarer, untagged) are scored by the model trained on all of them.
Semantic scores are noisy for rare words: use freq >= ~50 for interpretation.

usage: score_table.py <data_clean_dir> <model_dir> <lang: sa|la|grc|de|ru|es|it> <out.tsv>
           [--minfreq 20] [--train_minfreq 50] [--sexscore results/out_sexscore/latin.tsv]
"""
import argparse, unicodedata, numpy as np, pandas as pd
from gensim.models import FastText
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedKFold
from sklearn.feature_extraction.text import CountVectorizer
from scipy.sparse import hstack, csr_matrix

ap = argparse.ArgumentParser()
ap.add_argument("data"); ap.add_argument("models"); ap.add_argument("lang"); ap.add_argument("out")
ap.add_argument("--minfreq", type=int, default=20)
ap.add_argument("--train_minfreq", type=int, default=50)
ap.add_argument("--sexscore")
ap.add_argument("--k", type=int, default=10)
a = ap.parse_args()
G = ["M", "F", "N"]
strip = lambda w: "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).lower()

n = pd.read_csv(f"{a.data}/nouns.tsv", sep="\t", keep_default_na=False, quoting=3)
n = n[(n.freq >= a.minfreq) & n.gender.isin(G)].reset_index(drop=True)
kvs = [FastText.load(f"{a.models}/lemma_nosw_s{s}.model").wv for s in (1, 2, 3)]
n = n[n.lemma.isin(kvs[0].key_to_index)].reset_index(drop=True)
genders = [g for g in G if (n.gender == g).sum() >= 10]          # Romance: M/F only
animate = n.supersense.isin(["person", "animal"])

def oof(fit_pred, X, y, train_mask, seeds=(0, 1, 2)):
    """out-of-fold probabilities for train rows; full-model probabilities for the rest"""
    P = np.zeros((len(y), len(genders)))
    tr = np.where(train_mask)[0]; te = np.where(~train_mask)[0]
    for sd in seeds:
        for f_tr, f_te in StratifiedKFold(5, shuffle=True, random_state=sd).split(tr, y[tr]):
            P[tr[f_te]] += fit_pred(X, y, tr[f_tr], tr[f_te]) / len(seeds)
    if len(te): P[te] = fit_pred(X, y, tr, te)
    return P

def logreg(C, scale):
    def f(X, y, i_tr, i_te):
        m = LogisticRegression(max_iter=5000, class_weight="balanced", C=C)
        m = make_pipeline(StandardScaler(), m) if scale else m
        m.fit(X[i_tr], y[i_tr]); pr = m.predict_proba(X[i_te])
        cls = list(m.classes_); return np.stack([pr[:, cls.index(g)] if g in cls else np.zeros(len(i_te)) for g in genders], 1)
    return f

y = n.gender.values
pure = n.gender_purity >= 0.9
keep = n.gender.isin(genders).values

# ---- morphology: lemma endings + stem class (trained on all pure nouns, animates included)
ends = [" ".join("^" + strip(w.split("~")[0])[-k:] for k in range(1, 6)) for w in n.lemma]
Xm = hstack([CountVectorizer(token_pattern=r"\S+", binary=True).fit_transform(ends),
             CountVectorizer(token_pattern=r"\S+", binary=True).fit_transform(n.stem_class.astype(str))]).tocsr()
Pm = oof(logreg(1.0, False), Xm, y, (pure & keep).values)

# ---- meaning: lemma vectors, subwords off, trained on inanimate tagged nouns
train = (pure & keep & ~animate & (n.supersense != "") & (n.freq >= a.train_minfreq)).values
Ps = np.zeros((len(n), len(genders))); NB = np.zeros((len(n), len(G)))
for kv in kvs:
    X = np.stack([kv[w] / np.linalg.norm(kv[w]) for w in n.lemma])
    Ps += oof(logreg(0.1, True), X, y, train, seeds=(0,)) / len(kvs)
    # neighbour vote among inanimate pure nouns (excluding the word itself)
    pool = np.where((pure & ~animate & keep).values)[0]
    S = X @ X[pool].T
    for i in range(len(n)):
        s = S[i].copy(); s[pool == i] = -9
        top = pool[np.argsort(-s)[:a.k]]
        for g_i, g in enumerate(G): NB[i, g_i] += (y[top] == g).mean() / len(kvs)

out = n[["lemma", "gender", "gender_purity", "freq", "stem_class", "supersense"]].copy()
out["animate"] = animate.values; out["in_training"] = train
for j, g in enumerate(genders):
    out[f"p_morph_{g}"] = Pm[:, j].round(3); out[f"p_sem_{g}"] = Ps[:, j].round(3)
for j, g in enumerate(G):
    if g in genders: out[f"nb_{g}"] = NB[:, j].round(2)
gi = {g: j for j, g in enumerate(genders)}
idx = np.array([gi.get(g, -1) for g in y])
ok = idx >= 0
out["p_morph_actual"] = np.where(ok, Pm[np.arange(len(n)), np.maximum(idx, 0)], np.nan).round(3)
out["p_sem_actual"] = np.where(ok, Ps[np.arange(len(n)), np.maximum(idx, 0)], np.nan).round(3)
out["sem_surplus"] = (out.p_sem_actual - out.p_morph_actual).round(3)
out["morph_pred"] = [genders[j] for j in Pm.argmax(1)]; out["sem_pred"] = [genders[j] for j in Ps.argmax(1)]
if a.sexscore:
    ss = pd.read_csv(a.sexscore, sep="\t", keep_default_na=False, quoting=3, index_col=0)
    out["sex_score"] = out.lemma.map(ss.sex_score).round(2)
out.sort_values("freq", ascending=False).to_csv(a.out, sep="\t", index=False)

# ---- summary
from sklearn.metrics import balanced_accuracy_score
t = out[out.in_training]
print(f"{a.lang}: {len(out)} nouns scored (freq >= {a.minfreq}); semantic training set {len(t)}")
print(f"  out-of-fold balanced accuracy on the training set: form {balanced_accuracy_score(t.gender, t.morph_pred):.3f}"
      f"   meaning {balanced_accuracy_score(t.gender, t.sem_pred):.3f}   (chance {1/len(genders):.3f})")
