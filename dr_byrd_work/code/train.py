"""
Step 2: Train the 2x2 grid of models: {lemma, surface} x {subwords on, off},
optionally over several random seeds.

Usage: python train.py <data_dir> <model_dir> [--seeds 1 2 3] [--dim 100] [--epochs 5]

Notes
- "subwords off" = gensim FastText with max_n=0, i.e. a plain skip-gram
  word2vec model trained with identical hyperparameters.
- workers=1 is needed for fully reproducible runs; with more workers the seed
  controls initialisation but thread scheduling still adds noise. That noise
  is part of the instability Reviewer 1 is asking about, so the default is
  to use all cores and run several seeds.
"""
import argparse, os, time, logging
from gensim.models import FastText

ap = argparse.ArgumentParser()
ap.add_argument("data_dir"); ap.add_argument("model_dir")
ap.add_argument("--seeds", type=int, nargs="+", default=[1])
ap.add_argument("--dim", type=int, default=100)
ap.add_argument("--epochs", type=int, default=5)
ap.add_argument("--window", type=int, default=5)
ap.add_argument("--min_count", type=int, default=5)
ap.add_argument("--workers", type=int, default=os.cpu_count())
ap.add_argument("--only", nargs="*", help="subset of configs, e.g. lemma_sw lemma_nosw")
a = ap.parse_args()
os.makedirs(a.model_dir, exist_ok=True)
logging.basicConfig(format="%(asctime)s %(message)s", level=logging.WARNING)

CONFIGS = {
    "lemma_sw":     ("corpus_lemma.txt",   True),
    "lemma_nosw":   ("corpus_lemma.txt",   False),
    "surface_sw":   ("corpus_surface.txt", True),
    "surface_nosw": ("corpus_surface.txt", False),
}

for name, (corpus, subwords) in CONFIGS.items():
    if a.only and name not in a.only:
        continue
    for seed in a.seeds:
        out = os.path.join(a.model_dir, f"{name}_s{seed}.model")
        if os.path.exists(out):
            print("exists, skipping", out); continue
        t = time.time()
        m = FastText(
            corpus_file=os.path.join(a.data_dir, corpus),
            vector_size=a.dim, window=a.window, min_count=a.min_count,
            sg=1, epochs=a.epochs, seed=seed, workers=a.workers,
            min_n=3, max_n=6 if subwords else 0,
        )
        m.save(out)
        print(f"{name} seed={seed}: vocab {len(m.wv):,}  {time.time()-t:.0f}s")
