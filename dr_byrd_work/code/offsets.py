import sys, numpy as np, pandas as pd, itertools
from gensim.models import FastText
P, M = sys.argv[1], sys.argv[2]
pr = pd.read_csv(P, sep="\t", header=None, comment="#").iloc[:, :2].values
for s in (1, 2, 3):
    kv = FastText.load(f"{M}/lemma_nosw_s{s}.model").wv
    u = lambda w: kv[w] / np.linalg.norm(kv[w])
    pp = [(m, f) for m, f in pr if m in kv.key_to_index and f in kv.key_to_index]
    off = [u(f) - u(m) for m, f in pp]; off = [o / np.linalg.norm(o) for o in off]
    c = [o1 @ o2 for o1, o2 in itertools.combinations(off, 2)]
    # random offsets between same-gender animate words drawn from the pair list
    rng = np.random.default_rng(s); ws = sorted({w for p_ in pp for w in p_}); rc = []
    for _ in range(2000):
        a, b, c2, d = rng.choice(len(ws), 4, replace=False)
        o1 = u(ws[b]) - u(ws[a]); o2 = u(ws[d]) - u(ws[c2])
        rc.append(o1 @ o2 / np.linalg.norm(o1) / np.linalg.norm(o2))
    # analogy: f2 nearest to f1 - m1 + m2 (excluding inputs) for all ordered pairs
    hit = tot = 0
    for (m1, f1), (m2, f2) in itertools.permutations(pp, 2):
        r = kv.most_similar(positive=[f1, m2], negative=[m1], topn=10)
        top = [w for w, _ in r if w not in (f1, m2, m1)][:1]; hit += top == [f2]; tot += 1
    if s == 1: ex = [(m, f) for m, f in pp[:6]]
    sc=np.mean(c)/np.std(c)*0; print(f"seed {s}: {len(pp)} pairs  mean cos between pair offsets {np.mean(c):.2f}  random-offset baseline {np.mean(rc):.2f}  analogy top-1 {hit/tot:.2f}")
