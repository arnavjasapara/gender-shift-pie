"""
Is the feminine the "marked" gender?  Tests for a word-embedding space (Sanskrit first, then Latin).

THE IDEA
Maybe gender is not "more feminine vs more masculine" but "feminine vs not feminine": the feminine
would be the marked gender with real semantic content, and the masculine the unmarked default.
This would fit IE history: the feminine is the younger gender (Anatolian has none; it was built
from *-eh2 / *-ih2 formations: abstracts, collectives, female counterparts like deva- -> devī).

The question is WHERE this holds: only for beings with natural sex (maiden, mother), or also for
things and abstractions? So every test runs twice, on PEOPLE and on INANIMATES, and we compare.

WHAT YOU NEED (two inputs)
1. Your word vectors, as a gensim model or KeyedVectors file (the "lemma" space, no subwords).
2. A tab-separated file of nouns with these columns:
      lemma     the noun, spelled exactly as in your space
      gender    m, f or n
      group     person, animal or inanimate
      derived   1 if the noun is derived, else 0. Count as derived: a productive suffix
                (-tva, -tā, -ana, -ti, -man, -as, -ya, -tra) AND the vṛddhi action nouns of the
                type bhāva-, pāta-, saṃtāpa- (ghañ: root + -a with strengthened vowel), which are
                mostly masculine and easy to miss with a suffix list.
   Leave out rare nouns (fewer than ~50 occurrences) and proper names: their vectors are noisy.

HOW TO RUN
   python markedness_tests.py  my_vectors.model  my_nouns.tsv
(Needs: pip install numpy pandas scikit-learn gensim)

THE THREE TESTS (run for people and for inanimates separately)
 1. Tightness: mean cosine of each gender's nouns to that gender's centroid, with the SAME number
    of nouns drawn from each gender (group size changes the number), averaged over 1,000 draws.
    Permutation p-value: how often shuffled labels give an F-minus-M difference as large as the real one.
 2. One-vs-rest: logistic regression, 5-fold CV, balanced accuracy (chance 0.50) for
    "feminine vs not", "masculine vs not", "neuter vs not". If the feminine is marked,
    "feminine vs not" should be clearly easier.
 3. The same on UNDERIVED inanimates only (is the coherence meaning, or just shared suffixes?).
 Plus: the 10 nouns nearest each gender's centroid, to see what each group is "about".

WHAT TO SEND BACK
 The printed output, and a few sentences on what you think the results mean.
"""
import sys
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, StratifiedKFold

DRAWS, PERMS = 1000, 1000
rng = np.random.default_rng(0)


def load_vectors(path):
    from gensim.models import KeyedVectors
    from gensim.utils import SaveLoad
    try:
        obj = SaveLoad.load(path)               # gensim Word2Vec / FastText model or KeyedVectors
    except Exception:
        try:
            obj = KeyedVectors.load_word2vec_format(path, binary=path.endswith(".bin"))
        except Exception:
            sys.exit(f"could not load vectors from {path}")
    return obj.wv if hasattr(obj, "wv") else obj


def tightness(Xg):
    c = Xg.mean(axis=0)
    c /= np.linalg.norm(c)
    return (Xg @ c).mean()


def run(label, sub, kv, use="fmn"):
    sub = sub[sub.lemma.isin(kv.key_to_index)]
    y = sub.gender.values
    genders = [g for g in use if (y == g).sum() >= 10]
    print(f"\n=== {label}: {len(sub)} nouns  " + "  ".join(f"{g}={int((y == g).sum())}" for g in "fmn"))
    if len(genders) < 2:
        print("   too few nouns per gender (need >= 10)")
        return
    X = np.stack([kv[w] / np.linalg.norm(kv[w]) for w in sub.lemma])
    k = min((y == g).sum() for g in genders)

    # Test 1: tightness with equal group sizes
    T = {}
    for g in genders:
        idx = np.where(y == g)[0]
        T[g] = np.mean([tightness(X[rng.choice(idx, k, replace=False)]) for _ in range(DRAWS)])
    print(f"   Test 1, tightness (n = {k} per gender): " + "  ".join(f"{g} {T[g]:.3f}" for g in genders))
    if "f" in genders and "m" in genders:
        fm = np.where(np.isin(y, ["f", "m"]))[0]
        obs = T["f"] - T["m"]
        null = []
        for _ in range(PERMS):
            p = rng.permutation(y[fm])
            f, m = fm[p == "f"], fm[p == "m"]
            null.append(tightness(X[rng.choice(f, k, replace=False)]) - tightness(X[rng.choice(m, k, replace=False)]))
        print(f"   F minus M = {obs:+.3f}; permutation p (F tighter than M) = {np.mean(np.array(null) >= obs):.3f}")

    # Test 2: one-vs-rest
    cv = StratifiedKFold(5, shuffle=True, random_state=0)
    accs = []
    for g in genders:
        clf = LogisticRegression(max_iter=3000, class_weight="balanced")
        accs.append(f"{g} vs rest {cross_val_score(clf, X, y == g, cv=cv, scoring='balanced_accuracy').mean():.3f}")
    print("   Test 2, balanced accuracy: " + "  ".join(accs))

    # What each gender is "about"
    for g in genders:
        idx = np.where(y == g)[0]
        c = X[idx].mean(axis=0)
        c /= np.linalg.norm(c)
        top = idx[np.argsort(-(X[idx] @ c))[:10]]
        print(f"   nearest the {g} centroid: " + ", ".join(sub.lemma.values[top]))


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python markedness_tests.py <vectors> <nouns.tsv>")
    kv = load_vectors(sys.argv[1])
    nouns = pd.read_csv(sys.argv[2], sep="\t", dtype=str, keep_default_na=False)
    nouns["gender"] = nouns.gender.str.strip().str.lower().str[0]
    nouns["group"] = nouns.group.str.strip().str.lower()
    nouns["derived"] = nouns.derived.str.strip().isin(["1", "yes", "true", "y"])
    run("PEOPLE (f vs m)", nouns[nouns.group == "person"], kv, use="fm")
    run("ANIMALS (f vs m)", nouns[nouns.group == "animal"], kv, use="fm")
    run("INANIMATES, all", nouns[nouns.group == "inanimate"], kv)
    run("INANIMATES, underived only (Test 3)", nouns[(nouns.group == "inanimate") & ~nouns.derived], kv)


if __name__ == "__main__":
    main()
