"""Noun gender from Whitaker's Words DICTLINE.GEN, keyed by nominative (u for v, i for j).
usage: whitaker_gender.py DICTLINE.GEN nouns.tsv out.tsv"""
import sys, re, collections, pandas as pd
D, N, O = sys.argv[1:4]
norm = lambda s: s.lower().replace("v", "u").replace("j", "i")
END = {"1": ["a", "e", "es", "as"], "2": ["us", "um", "os", "on", "ius", "ium", ""], "3": [""],
       "4": ["us", "u"], "5": ["es"], "9": [""]}
cand = collections.defaultdict(set)
for line in open(D, encoding="latin-1"):
    t = line[76:].split()
    if len(t) < 4 or t[0] != "N": continue
    decl, gen = t[1], t[3]
    s1 = norm(line[:19].strip())
    if decl == "2" and t[2] == "3": ends = [""]
    else: ends = END.get(decl, [""])
    for e in ends: cand[s1 + e].add(gen)
n = pd.read_csv(N, sep="\t", keep_default_na=False, quoting=3)
G = {"M": "M", "F": "F", "N": "N", "C": "MF"}
rows = []
for l in n.lemma:
    g = cand.get(l.split("~")[0], set())
    rows.append("".join(sorted({c for x in g for c in G.get(x, "")})))
n["wh_gender"] = rows
n[["lemma", "gender", "freq", "decl", "supersense", "wh_gender"]].to_csv(O, sep="\t", index=False)
