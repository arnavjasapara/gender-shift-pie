"""Gender vs. meaning in Andrew's PIE novella lexicon (type counts only: no corpus, so no embeddings).
usage: python code/pie_lexicon_gender.py path/to/lexicon.js [out_dir]      (default out_dir: pie_lexicon/)

1. reads the nouns (gender, stem class, English gloss) from lexicon.js (window.LEXICON = [...])
2. tags each gloss with the WordNet 3.0 lexicographer file of its first noun sense (nltk),
   then applies the hand corrections in FIX below (names/epithets/animates excluded, sense errors fixed)
3. prints abstract share by gender, overall and by noun-formation type
Writes pie_nouns_tagged.tsv to out_dir.
"""
import sys, os, json, re
from nltk.corpus import wordnet as wordnet3
LEX = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else "pie_lexicon"
os.makedirs(OUT, exist_ok=True)
s = open(LEX, encoding="utf-8").read(); s = s[s.index("["):s.rindex("]") + 1]
rows = []
for x in json.loads(s):
    if x.get("cat") != "Nouns": continue
    m = (x.get("meaning") or "").strip(); g = ((x.get("info") or {}).get("gender") or "")[:1].upper()
    first = re.sub(r"\(.*?\)", "", m).split(";")[0].split(",")[0].strip().lower()
    first = re.sub(r"^(the|a|an|to) ", "", first).strip(' “”"')
    lex = ""
    for cand in [first.replace(" ", "_"), first.split()[-1] if first else ""]:
        ss = wordnet3.synsets(cand, pos="n") if cand else []
        if ss: lex = ss[0].lexname().replace("noun.", ""); break
    rows.append({"head": x["head"], "gender": g, "stem": (x.get("info") or {}).get("stem", ""), "meaning": m, "lex": lex})
import numpy as np, pandas as pd
from scipy.stats import fisher_exact
d = pd.DataFrame(rows)
d = d[d.gender.isin(['M', 'F', 'N'])].copy()
ABS = {'act', 'attribute', 'cognition', 'communication', 'feeling', 'state', 'process'}
CON = {'artifact', 'body', 'food', 'object', 'plant', 'substance'}
cls = lambda lx: 'anim' if lx in ('person', 'animal') else 'ABS' if lx in ABS else 'CON' if lx in CON else 'other'
d['cls'] = d.lex.map(cls)
FIX = {
 # names, epithets, personified beings, hidden animates -> excluded
 **{h: 'anim' for h in ['H₁ogʷʰigʷʰéns', 'Méldʰnis', 'Bʰágos', 'Páh₂usō', 'Trigʰébʰōl', 'Tritós', 'H₂usezbʰórah₂',
    'Yemós', 'Mónus', 'K̂érberos', 'dʰəĝʰmṓ', 'pk̂uklṓps', 'nónnos', 'kóryonos', 'probʰértōr', 'pn̥təh₂dʰéh₁s',
    'bárbaros', 'h₂ah₂pís', 'wiktóm', 'h₁n̥gʷnís', 'bʰébʰrus', 'ĝʰwḗr', 'ḱnídah₂']},
 # animate tags on inanimates
 'médʰu': 'CON', 'pértus': 'other', 'h₂ōwyóm': 'CON', 'h₁ówHdʰr̥': 'CON', 'k̂oph₂ós': 'CON',
 # sense errors
 'h₁ísus': 'CON', 'k̂ḗr': 'CON', 'h₂yéwsos': 'ABS', 'bʰéydʰos': 'ABS', 'yéwktis': 'ABS', 'dáh₂itis': 'ABS',
 'wébʰos': 'CON', 'molh₂áh₂': 'CON', 'ĝénh₁tis': 'ABS', 'prógʷomos': 'ABS', 'gʷéyos': 'ABS', 'gʷʰónos': 'ABS',
 'h₁éytr̥': 'CON', 'péntoh₂s': 'CON', 'h₂óĝmos': 'CON', 'h₁étrom': 'CON', 'h₁étstis': 'CON', 'h₂ózdos': 'CON',
 'róth₂os': 'CON', 'dʰénwr̥': 'CON', 'tr̥sós': 'CON', 'púHos': 'CON', 'h₃oskyós': 'CON', 'syéwHmn̥': 'CON',
 'stérh₃mn̥': 'CON', 'h₁éh₁tmō': 'other', 'h₂ánh₁mos': 'other', 'n̥dʰérom': 'other', 'h₂áwsōs': 'other',
}
d['cls'] = [FIX.get(h, c) for h, c in zip(d['head'], d.cls)]
d = d[d.cls != 'anim'].copy()
# noun formation: abstract-forming suffix types vs eh2 (ah2/ih2) vs other
def form(r):
    s, h = r.stem.lower(), r['head']
    if re.search(r'(ti-stem|tu-stem|men-stem|-yo- abstract)', s) or re.search(r't(i|u)s$', h) and 'i-stem' in s \
       or (r.stem.startswith('s-stem') and r.gender == 'N'):
        return 'derived (-ti/-tu/-men/-es/-yo)'
    if re.search(r'(ah₂|ih₂|uh₂|h₂)-stem', s): return '*-eh₂ (ah₂/ih₂)'
    return 'other stems'
d['form'] = d.apply(form, axis=1)
d.to_csv(os.path.join(OUT, 'pie_nouns_tagged.tsv'), sep='\t', index=False)
print('inanimate nouns:', len(d), d.gender.value_counts().to_dict())
print('\nclass by gender:'); print(pd.crosstab(d.gender, d.cls))
def share(x): x = x[x.cls.isin(['ABS', 'CON'])]; return (x.cls == 'ABS').mean(), (x.cls == 'ABS').sum(), (x.cls == 'CON').sum()
def test(x, g):
    a = x[x.cls.isin(['ABS', 'CON'])]
    t = [[((a.gender == g) & (a.cls == 'ABS')).sum(), ((a.gender == g) & (a.cls == 'CON')).sum()],
         [((a.gender != g) & (a.cls == 'ABS')).sum(), ((a.gender != g) & (a.cls == 'CON')).sum()]]
    return fisher_exact(t)
for lab, x in [('all', d)] + [(f, d[d.form == f]) for f in sorted(d.form.unique())]:
    r = [f'{lab:32s} n={len(x):3d}']
    for g in 'FMN':
        s, na, nc = share(x[x.gender == g]); r.append(f'{g} abs {na}/{na+nc}={s:.2f}' if na + nc else f'{g} -')
    for g in 'FN':
        try: r.append(f'{g} vs rest p={test(x, g)[1]:.3f}')
        except Exception: pass
    print(' | '.join(r))
print('\nformation by gender:'); print(pd.crosstab(d.form, d.gender))
for f in sorted(d.form.unique()):
    for g in 'FMN':
        x = d[(d.form == f) & (d.gender == g) & d.cls.isin(['ABS', 'CON'])]
        if len(x): print(f'{f} {g}:', ', '.join(f"{h}={m.split(';')[0].split(',')[0][:18]}[{c}]" for h, m, c in zip(x['head'], x.meaning, x.cls)))
