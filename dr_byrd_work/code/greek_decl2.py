"""Second-declension groups for the Greek -ος tests (used by twoway.py --groups).
Writes <data_dir>/decl2.tsv and decl2_noodos.tsv with columns lang, lemma, latin_class:
  M2 = masculine -ος/-μος, F2 = feminine -ος/-μος (νόσος, νῆσος, ὁδός ...),
  N2 = neuter -ον/-ιον/-ειον/-τηριον/-τρον.
decl2_noodos.tsv drops the compounds of ὁδός (ἔξοδος, μέθοδος, περίοδος ...), which inherit
both gender and meaning from ὁδός. (Neuter -ος are 3rd-declension s-stems and are not included.)
usage: greek_decl2.py <data_dir>"""
import sys, os, pandas as pd

D = sys.argv[1]
n = pd.read_csv(os.path.join(D, "nouns.tsv"), sep="\t", keep_default_na=False, quoting=3)
rows = []
for l, g, s in zip(n.lemma, n.gender, n.stem_class):
    if g == "M" and s in ("-ος", "-μος"): c = "M2"
    elif g == "F" and s in ("-ος", "-μος"): c = "F2"
    elif g == "N" and s in ("-ον", "-ιον", "-ειον", "-τηριον", "-τρον"): c = "N2"
    else: continue
    rows.append(("grc", l, c))
r = pd.DataFrame(rows, columns=["lang", "lemma", "latin_class"])
r.to_csv(os.path.join(D, "decl2.tsv"), sep="\t", index=False)
r2 = r[~((r.latin_class == "F2") & r.lemma.str.contains("οδος$") & (r.lemma != "ὁδός"))]
r2.to_csv(os.path.join(D, "decl2_noodos.tsv"), sep="\t", index=False)
print(D, r.latin_class.value_counts().to_dict(), "ὁδός compounds dropped:", len(r) - len(r2))
