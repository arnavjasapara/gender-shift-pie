"""Set the semantic domain (supersense) of listed nouns by hand, in place.
Used for Spanish and Italian, where the most-common-WordNet-sense rule misses some animates
(persona -> 'communication', miembro -> 'body', obispo -> 'food' ...), so they would otherwise
slip into the inanimate calibration set.
usage: apply_overrides.py <data_dir> <overrides.tsv: lemma<TAB>supersense[<TAB>note]>"""
import sys, os, pandas as pd
D, F = sys.argv[1:3]
p = os.path.join(D, "nouns.tsv")
n = pd.read_csv(p, sep="\t", keep_default_na=False, quoting=3)
o = pd.read_csv(F, sep="\t", keep_default_na=False, quoting=3).set_index("lemma").supersense
hit = n.lemma.isin(o.index)
n.loc[hit, "supersense"] = n.loc[hit, "lemma"].map(o)
n.to_csv(p, sep="\t", index=False, quoting=3)
print(f"{D}: set supersense for {hit.sum()} of {len(o)} listed nouns")
