"""Abstractness axis by gender, all nouns vs. nouns without a productive abstract-forming suffix.
usage: abstract_deriv.py <proj.tsv> <nouns.tsv> [la|sa|de|grc]"""
import sys, re, unicodedata, pandas as pd, numpy as np
strip = lambda w: "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).lower()
rng = np.random.default_rng(0)
SUF = {"la": r"(?:tas|tio|sio|tudo|tia|ties|itia|ia|ium|mentum|men|tus|sus|tura|sura|ura|or|ela|imonia|imonium|ntia)$",
       "sa": r"(?:tva|tā|ana|ti|iman|man|as|ya|tra)$",
       "grc": r"(?:σις|ξις|ψις|μα|ια|εια|της|συνη|μος|σμος|ευμα)$",
       "de": r"(?:ung|heit|keit|schaft|ion|tät|ität|nis|tum|ismus|ei|ur|ment)$"}[sys.argv[3] if len(sys.argv) > 3 else "la"]
ABS = {'attribute','state','feeling','cognition','act','process'}; CON = {'artifact','object','substance','food','plant','body'}
def dd(x, y):
    s = np.sqrt(((len(x)-1)*x.var(ddof=1)+(len(y)-1)*y.var(ddof=1))/(len(x)+len(y)-2)); return (x.mean()-y.mean())/s
def perm(x, y, n=5000):
    o = x.mean()-y.mean(); a = np.r_[x, y]; c = 0
    for _ in range(n):
        q = rng.permutation(a); c += abs(q[:len(x)].mean()-q[len(x):].mean()) >= abs(o)
    return (c+1)/(n+1)
p = pd.read_csv(sys.argv[1], sep="\t", keep_default_na=False, quoting=3); p = p[p.config == "lemma_nosw"]
p["der"] = p.lemma.str.split("~").str[0].map(strip if (sys.argv[3:4] == ["grc"]) else str).str.contains(SUF)
for lab, q in [("all", p), ("derived", p[p.der]), ("underived", p[~p.der])]:
    t = q.assign(t=np.where(q.supersense.isin(ABS), 1., np.where(q.supersense.isin(CON), 0., np.nan)))
    r = [f"{lab:10s} n={len(q):3d} {dict(sorted(q.gender.value_counts().to_dict().items()))}"]
    for g in "FMN":
        x = q[q.gender == g].abstract.values; y = q[q.gender != g].abstract.values
        if len(x) > 5 and len(y) > 5: r.append(f"{g} vs rest d={dd(x,y):+.2f} p={perm(x,y):.3f}")
    r.append("WN abstract share " + str(t.groupby('gender').t.mean().round(2).to_dict()))
    print(" | ".join(r))
print("derived share by gender:", p.groupby("gender").der.mean().round(2).to_dict())
