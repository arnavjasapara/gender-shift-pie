Subject: verbs, neuter/3-class LDA, need some files

Arnav,

Add the verbs back, but know why it matters: 03_train_models.py filters to NOUN/PROPN/ADJ only, so word2vec/fastText have been trained on sentences with every verb, pronoun, and preposition stripped out. With window=8 over that stripped stream, "context" has meant nouns that may be many real words apart with all the connective tissue deleted. That's not a minor gap — it changes what the models learned for every word, not just the missing verbs. Worth a clean retrain.

While you're retraining, build in a few checks so we're not doing this twice:
- Spread over the FULL labeled noun population, not just the held-out test words in 05_evaluate.py — and use variance or IQR, not max-min range. Range on two dozen words is just your two most extreme scorers.
- Frequency-check whatever words are driving the spread. MIN_COUNT=5 is low; a couple of barely-attested outliers could be the whole effect.
- Fit a quick classifier on clean_axis scores for masc/fem. If it still predicts gender well, orthogonalizing against gram_axis didn't actually remove grammatical signal — it only zeroed out correlation with that one direction.

Neuter: your read on the geometry is right. 3-class LDA maxes out at c-1 = 2 discriminant directions, that's just the rank of the between-class scatter matrix — so yes, plane not line.

Catch: the two raw LDA directions aren't automatically orthogonal to each other (LDA orthogonalizes w.r.t. within-class covariance, not the plain dot product). So two separate single-vector subtractions off the original semantic axis won't fully remove the 2D grammatical subspace — Gram-Schmidt them into an orthonormal pair first, or project onto their span directly and subtract that.

Once you have the plane: check what each direction actually tracks. PIE gender split animate/inanimate first, masc/fem only later out of animate — so the clean prediction is one direction ≈ neuter-vs-rest, the other ≈ your existing masc/fem axis, roughly orthogonal to each other. If that's what you get, that's a real result. If it's a blended mess, good to know now.

Also: balance all three classes to the smallest (neuter, ~24k), same as the current masc/fem code does. And which paper is "neuter sits in its own region" from? If it has a specific method, match it so the results are comparable.

Do the 3-class version on the new (verbs-included) corpus from the start — no point building it twice.

Separately, send me what I need to actually run this myself:
- latin_w2v_400.model and latin_ft_400.model (+ whatever .npy sidecar files gensim wrote next to them) — the new versions once you've retrained
- data/neut.csv, same format as masc.csv/fem.csv
- grela.duckdb + latin_400.parquet, or if those are too big to move, exact notes on the GreLa version and the dump_tokens() query so I can rebuild them
- pinned versions for gensim/sklearn/numpy/pandas in requirements.txt — gensim especially breaks across versions on model loading

Shared drive or git-lfs, whatever's easier for the model files.

Andrew
