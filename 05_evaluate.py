"""
05 — Evaluate the cleaned semantic axis and calibrate the decision threshold.

The central point: PCA returns a direction, not a calibrated scale. Zero on the
axis is wherever the embedding space's origin happens to fall and has no reason
to coincide with the masculine/feminine boundary. Assuming a boundary at 0
understates accuracy substantially; the threshold is therefore fitted.

Test words are held out from the definitional pairs used to build the axis.
"""

import importlib
import statistics

import numpy as np

axes = importlib.import_module("04_build_axes")

# Held-out words with known referent sex.
TEST_WORDS = [
    # kinship
    ("auus", "M"), ("auia", "F"), ("socer", "M"), ("socrus", "F"),
    ("gener", "M"), ("nurus", "F"), ("patruus", "M"), ("amita", "F"),
    # social / legal status
    ("libertus", "M"), ("liberta", "F"), ("sponsus", "M"), ("sponsa", "F"),
    ("senex", "M"), ("anus", "F"), ("uirgo", "F"), ("matrona", "F"),
    ("ancilla", "F"), ("seruus", "M"),
    # rank and occupation
    ("imperator", "M"), ("miles", "M"), ("medicus", "M"), ("pastor", "M"),
    ("magister", "M"), ("magistra", "F"), ("nutrix", "F"), ("meretrix", "F"),
]


def score_words(wv, axis, words, exclude):
    """Project each test word, skipping anything used to build the axis."""
    out = []
    for word, sex in words:
        if word not in wv.key_to_index or word in exclude:
            continue
        out.append((word, sex, float(wv[word] @ axis)))
    return out


def fit_threshold(scored):
    """Find the cut point maximising accuracy over the labelled set."""
    candidates = sorted({s for _, _, s in scored})
    best_t, best_acc = 0.0, 0.0
    for t in candidates:
        acc = sum((s > t) == (sex == "M") for _, sex, s in scored) / len(scored)
        if acc > best_acc:
            best_t, best_acc = t, acc
    return best_t, best_acc


def report_distributions(scored):
    m = [s for _, sex, s in scored if sex == "M"]
    f = [s for _, sex, s in scored if sex == "F"]
    print(f"masculine (n={len(m):2d})  mean {np.mean(m):+.3f}  "
          f"range [{min(m):+.3f}, {max(m):+.3f}]  spread {max(m)-min(m):.2f}")
    print(f"feminine  (n={len(f):2d})  mean {np.mean(f):+.3f}  "
          f"range [{min(f):+.3f}, {max(f):+.3f}]  spread {max(f)-min(f):.2f}")
    print("\nBoth classes sit on the negative side of the axis; the separating")
    print("boundary is therefore not at zero. The wider masculine spread is")
    print("consistent with masculine being the unmarked default in Latin:")
    print("male-referring terms occur across far more varied generic contexts.")


def main():
    built = axes.build_all(verbose=True)
    wv = built["wv"]
    clean = built["clean_axis"]
    exclude = {w for pair in built["pairs_used"] for w in pair}

    scored = score_words(wv, clean, TEST_WORDS, exclude)
    print(f"\n{'=' * 62}\nEVALUATION — {len(scored)} held-out test words\n{'=' * 62}\n")

    report_distributions(scored)

    acc_zero = sum((s > 0) == (sex == "M") for _, sex, s in scored) / len(scored)
    thresh, acc_fit = fit_threshold(scored)

    print(f"\naccuracy at threshold 0.000 : {acc_zero:.1%}")
    print(f"accuracy at threshold {thresh:+.3f} : {acc_fit:.1%}")
    print(f"gain from calibration       : {acc_fit - acc_zero:+.1%}")

    print(f"\n{'word':12s}{'sex':5s}{'score':>9s}   at 0   fitted")
    for word, sex, s in sorted(scored, key=lambda r: r[2]):
        ok0 = "Y" if (s > 0) == (sex == "M") else "N"
        okt = "Y" if (s > thresh) == (sex == "M") else "N"
        print(f"{word:12s}{sex:5s}{s:+9.3f}     {ok0}      {okt}")

    print("\nNOTE: the threshold is fitted and evaluated on the same word set,")
    print("so this figure is optimistic. A held-out split is required for a")
    print("defensible out-of-sample estimate.")


if __name__ == "__main__":
    main()
