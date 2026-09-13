"""
04 — Build the semantic axis, the grammatical axis, align the two spaces with
orthogonal Procrustes, and project the grammatical component out.

Importable: 05_evaluate.py calls build_all().

Note on orthography: GreLa uses classical Latin spelling, which does not
distinguish u from v (uir, seruus, uia). Modern spellings are absent from the
vocabulary, and fastText silently returns a subword-composed vector rather than
raising — so every lookup here checks key_to_index explicitly and falls back to
a v -> u conversion.
"""

import numpy as np
import pandas as pd
from gensim.models import FastText, Word2Vec
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.model_selection import train_test_split

W2V_PATH = "latin_w2v_400.model"
FT_PATH = "latin_ft_400.model"
MASC_CSV = "data/masc.csv"
FEM_CSV = "data/fem.csv"

N_ANCHORS = 8000     # shared words used to fit the Procrustes rotation
MIN_PAIR_FREQ = 200  # pairs below this contribute near-random difference vectors

# Definitional pairs (female, male), classical u-spelling.
# Pruned to those attested above MIN_PAIR_FREQ; see README on pair quality.
DEFINITIONAL_PAIRS = [
    ("femina", "uir"),
    ("puella", "puer"),
    ("mater", "pater"),
    ("filia", "filius"),
    ("soror", "frater"),
    ("uxor", "maritus"),
    ("dea", "deus"),
    ("neptis", "nepos"),
    ("regina", "rex"),
    ("domina", "dominus"),
]


def to_vocab(word, vocab):
    """Resolve a word to its in-vocabulary spelling, or None."""
    w = word.lower()
    if w in vocab:
        return w
    u = w.replace("v", "u")
    return u if u in vocab else None


def build_semantic_axis(wv, pairs=None, verbose=True):
    """PCA over within-pair-centred definitional pairs (Bolukbasi 2016).

    Each pair is centred on its own midpoint before PCA. This matters: PCA
    mean-centres its input, and since all raw difference vectors point the same
    way, that mean is precisely the direction being sought. Centring within
    pairs makes the stacked rows symmetric about the origin, so the centring
    step becomes a no-op and PC1 lands on the shared direction.
    """
    pairs = pairs or DEFINITIONAL_PAIRS
    usable = [(f, m) for f, m in pairs
              if f in wv.key_to_index and m in wv.key_to_index]

    rows = []
    for f, m in usable:
        mid = (wv[f] + wv[m]) / 2
        rows += [wv[f] - mid, wv[m] - mid]

    pca = PCA(n_components=min(10, len(rows))).fit(np.array(rows))
    axis = pca.components_[0]
    axis /= np.linalg.norm(axis)

    # orient so that positive = masculine
    if np.mean([wv[m] @ axis - wv[f] @ axis for f, m in usable]) < 0:
        axis = -axis

    if verbose:
        print(f"semantic axis: {len(usable)}/{len(pairs)} pairs in vocab")
        print(f"  PC1 variance explained: {pca.explained_variance_ratio_[0]:.3f}")
        print(f"  top-5: {np.round(pca.explained_variance_ratio_[:5], 3)}")

    return axis, pca.explained_variance_ratio_[0], usable


def fit_procrustes(wv_target, wv_source, n_anchors=N_ANCHORS, verbose=True):
    """Orthogonal Procrustes (Schonemann 1966): rotate source onto target.

    Closed form via SVD:  M = Bt A ;  U S Vt = SVD(M) ;  R = U Vt

    The orthogonality constraint means R preserves all within-space distances
    and angles, so it makes two independently-trained spaces comparable without
    distorting the internal geometry of either.
    """
    shared = [w for w in wv_target.index_to_key[:n_anchors]
              if w in wv_source.key_to_index]

    A = np.array([wv_target[w] for w in shared])
    B = np.array([wv_source[w] for w in shared])
    A_mu, B_mu = A.mean(0), B.mean(0)
    Ac, Bc = A - A_mu, B - B_mu

    U, S, Vt = np.linalg.svd(Bc.T @ Ac)
    R = U @ Vt

    if verbose:
        residual = np.linalg.norm(Bc @ R - Ac) / np.linalg.norm(Ac)
        orth_err = np.abs(R @ R.T - np.eye(R.shape[0])).max()
        print(f"procrustes: {len(shared)} anchors")
        print(f"  residual: {residual:.3f}  (lower = better aligned)")
        print(f"  orthogonality error: {orth_err:.2e}  (should be ~0)")
        print(f"  determinant: {np.linalg.det(R):+.4f}  (+1 = pure rotation)")

    def transform(vec):
        return (vec - B_mu) @ R + A_mu

    return transform


def build_grammatical_axis(wv_ft, transform, verbose=True):
    """LDA over balanced masculine/feminine LiLa noun sets.

    LDA rather than PCA because grammatical nouns have no matched pairs to
    subtract (aqua has no masculine counterpart). Vectors are rotated into the
    word2vec space first so the resulting axis is comparable to the semantic one.

    Uses lda.scalings_ (the discriminant direction), not lda.coef_.
    Neuter is excluded; see README limitations.
    """
    masc_raw = pd.read_csv(MASC_CSV)["written"].tolist()
    fem_raw = pd.read_csv(FEM_CSV)["written"].tolist()

    vocab = wv_ft.key_to_index
    masc = list(dict.fromkeys(x for x in (to_vocab(w, vocab) for w in masc_raw) if x))
    fem = list(dict.fromkeys(x for x in (to_vocab(w, vocab) for w in fem_raw) if x))

    n = min(len(masc), len(fem))
    rng = np.random.default_rng(0)
    masc = list(rng.choice(masc, n, replace=False))
    fem = list(rng.choice(fem, n, replace=False))

    X = np.array([transform(wv_ft[w]) for w in masc + fem])
    y = np.array([0] * n + [1] * n)

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=0, stratify=y
    )
    lda = LDA(solver="svd").fit(X_tr, y_tr)
    acc = lda.score(X_te, y_te)

    axis = lda.scalings_[:, 0]
    axis /= np.linalg.norm(axis)

    if verbose:
        print(f"grammatical axis: {n} masc / {n} fem (balanced, in vocab)")
        print(f"  held-out accuracy: {acc:.3f}")

    return axis, acc


def orthogonalise(sem_axis, gram_axis, verbose=True):
    """Project the grammatical component out of the semantic axis.

    One Gram-Schmidt step. The result is guaranteed orthogonal to gram_axis:
    (s - (s.g)g) . g  =  s.g - (s.g)(g.g)  =  s.g - s.g  =  0   for unit g.
    """
    overlap = float(sem_axis @ gram_axis)
    clean = sem_axis - overlap * gram_axis
    clean /= np.linalg.norm(clean)

    if verbose:
        print(f"orthogonalisation:")
        print(f"  cos(semantic, grammatical): {overlap:+.3f}")
        print(f"  cos(clean, grammatical):    {clean @ gram_axis:+.4f}")

    return clean


def build_all(verbose=True):
    """Run the full pipeline. Returns everything downstream code needs."""
    w2v = Word2Vec.load(W2V_PATH)
    ft = FastText.load(FT_PATH)
    wv, wv_ft = w2v.wv, ft.wv

    if verbose:
        print(f"word2vec vocab {len(wv):,} | fastText vocab {len(wv_ft):,}\n")

    sem_axis, pc1, pairs_used = build_semantic_axis(wv, verbose=verbose)
    if verbose:
        print()
    transform = fit_procrustes(wv, wv_ft, verbose=verbose)
    if verbose:
        print()
    gram_axis, gram_acc = build_grammatical_axis(wv_ft, transform, verbose=verbose)
    if verbose:
        print()
    clean_axis = orthogonalise(sem_axis, gram_axis, verbose=verbose)

    return {
        "wv": wv,
        "wv_ft": wv_ft,
        "sem_axis": sem_axis,
        "gram_axis": gram_axis,
        "clean_axis": clean_axis,
        "pc1": pc1,
        "gram_acc": gram_acc,
        "pairs_used": pairs_used,
        "transform": transform,
    }


if __name__ == "__main__":
    build_all()
