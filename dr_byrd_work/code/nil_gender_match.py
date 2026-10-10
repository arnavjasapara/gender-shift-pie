"""Find NIL formations whose Latin, Greek and Sanskrit/Vedic reflexes differ in gender, and attach
each reflex's form-vs-meaning gender scores.

Inputs (private/nil/, from code/export_nil.py) and results/scores/*_gender_scores.tsv.
Gender of each reflex, in order of preference:
  1. dict    DERBi dictionary gender of the lemma the reflex is linked to (lex_master: m./f./n.;
             adjectives 'mfn.', 'comm.', 'mn.' etc. do not count as a noun gender)
  2. corpus  gender of the matching noun in our corpus lexicon (LASLA / GLAUx / DCS), via the
             score tables (nouns >= 20 tokens) and, if given, fuller noun lists (--lexicon)
Matching: Latin lowercased, macrons dropped, v>u, j>i; Greek accents dropped; Vedic accents and
the stem hyphen dropped, r̥ l̥ > ṛ ḷ, and stem variants tried (-ar/-ṛ, -ant/-at, -vant/-vat ...).
A reflex is a 'compound' if NIL writes it with an internal hyphen (ví-tata-, κᾱσι-γνήτη) or as a
second member (-hiti-); compounds are kept but not used to decide whether a formation disagrees.

Outputs (private/nil/, git-ignored: they contain NIL content):
  nil_gender_reflexes.tsv   one row per Gk/Lat/Skt reflex: NIL entry, formation, gender + source,
                            match, compound flag, and the score-table columns where matched
  nil_gender_review.xlsx    README sheet, 'Disagree' (formations whose simplex noun reflexes differ
                            in gender, one row per reflex, with blank review columns), 'Agree', 'All'
usage: nil_gender_match.py [--nil private/nil] [--scores results/scores]
                           [--lexicon la=work/data_la_clean/nouns.tsv grc=... sa=...]
"""
import argparse, csv, os, re, unicodedata
from collections import Counter, defaultdict
import pandas as pd

ap = argparse.ArgumentParser()
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ap.add_argument("--nil", default=os.path.join(here, "private", "nil"))
ap.add_argument("--scores", default=os.path.join(here, "results", "scores"))
ap.add_argument("--lexicon", nargs="*", default=[], help="extra noun lists, e.g. la=work/data_la_clean/nouns.tsv")
a = ap.parse_args()

LANG = {"Gk.": "grc", "Lat.": "la", "Ved.": "sa", "Skt.": "sa"}
read = lambda f: pd.read_csv(os.path.join(a.nil, f), sep="\t", dtype=str, keep_default_na=False, quoting=3)
refl = read("nil_reflexes.tsv"); forms = read("nil_formations.tsv"); linked = read("nil_linked_lemmas.tsv")
refl = refl[refl.lang.isin(LANG)].copy()
refl["L"] = refl.lang.map(LANG)

# ---------------------------------------------------------------- normalisation
NFD = lambda s: unicodedata.normalize("NFD", s)
NFC = lambda s: unicodedata.normalize("NFC", s)
def strip_all(s):  # drop every diacritic
    return "".join(c for c in NFD(s) if not unicodedata.combining(c))
def strip_accent(s):  # Sanskrit: drop accents only, keep length / retroflex marks
    s = NFD(s).replace("̥", "̣")            # r̥ l̥ (ring below) -> ṛ ḷ (dot below)
    s = "".join(c for c in s if c not in "́̀́̀̋̂")
    return NFC(s)
def base(r):
    r = r.strip()
    r = re.sub(r"\(.*?\)", "", r)                       # δί(ς)-φρος -> δί-φρος
    r = re.sub(r"[ᵢ²³¹?*†\[\]]", "", r)
    return r.split()[0] if r.split() else ""
def is_compound(r):
    b = base(r)
    return b.startswith("-") or "-" in b.strip("-")
def keys(L, r):
    b = base(r).replace("-", "")
    if not b: return []
    if L == "la":
        k = strip_all(b).lower().replace("v", "u").replace("j", "i"); return [k]
    if L == "grc":
        return [strip_all(b).lower()]
    s = strip_accent(b).lower(); out = [s]
    for old, new in [("ar", "ṛ"), ("ant", "at"), ("vant", "vat"), ("mant", "mat"), ("in", "in"),
                     ("an", "an"), ("as", "as"), ("is", "is"), ("us", "us")]:
        if s.endswith(old) and old != new: out.append(s[: -len(old)] + new)
    return out

# ---------------------------------------------------------------- corpus nouns + scores
SCOREFILE = {"sa": "sanskrit", "grc": "greek", "la": "latin"}
corpus = {}
for L, name in SCOREFILE.items():
    p = os.path.join(a.scores, f"{name}_gender_scores.tsv")
    d = pd.read_csv(p, sep="\t", keep_default_na=False, quoting=3) if os.path.exists(p) else pd.DataFrame()
    corpus[L] = {"scores": d}
for spec in a.lexicon:
    L, p = spec.split("=", 1)
    corpus[L]["lex"] = pd.read_csv(p, sep="\t", keep_default_na=False, quoting=3)
def corpus_key(L, lemma):
    lemma = lemma.split("~")[0]
    return strip_all(lemma).lower() if L == "grc" else (lemma if L == "sa" else lemma.lower())
index = {}
for L, c in corpus.items():
    idx = {}
    frames = [c.get("lex", pd.DataFrame()), c["scores"]]          # scores last: they win on ties
    for d in frames:
        if not len(d): continue
        for row in d.sort_values("freq").itertuples(index=False):  # most frequent lemma wins
            if getattr(row, "gender", "") in ("M", "F", "N"):
                idx[corpus_key(L, row.lemma)] = row.lemma
    index[L] = idx
sc_cols = ["freq", "supersense", "stem_class", "p_morph_actual", "p_sem_actual", "sem_surplus",
           "morph_pred", "sem_pred", "p_sem_M", "p_sem_F", "p_sem_N", "nb_M", "nb_F", "nb_N", "sex_score"]
def corpus_info(L, lemma):
    d = corpus[L]["scores"]; row = d[d.lemma == lemma] if len(d) else d
    if len(row): return row.iloc[0].to_dict()
    lx = corpus[L].get("lex")
    if lx is not None:
        r2 = lx[lx.lemma == lemma]
        if len(r2): return {"gender": r2.iloc[0].gender, "freq": r2.iloc[0].freq}
    return {}

# ---------------------------------------------------------------- dictionary gender via DERBi links
GMAP = {"m.": "M", "f.": "F", "n.": "N"}
lk = {(r.lemma_id, r.lang.lower().rstrip(".")): r for r in linked.itertuples(index=False)}
def dict_gender(row, L):
    """gender of the linked DERBi lemma, accepted only if that lemma IS the reflex (many NIL links
    point to a derivative or another word: θυγάτηρ -> θυγάτριον, ventus -> venio)"""
    if not row.word_id or row.word_id == "NULL": return "", "", ""
    r = lk.get((row.word_id.split(".")[0], row.word_lang.lower().rstrip(".")))
    if r is None: return "", "", ""
    lem = r.lemma_translit if L == "sa" and r.lemma_translit else r.lemma
    same = bool(set(keys(L, lem)) & set(keys(L, row.reflex)))
    return (GMAP.get(r.gender.strip(), "") if same else ""), lem, ("same" if same else "other lemma")

# ---------------------------------------------------------------- per-reflex table
fshape = dict(zip(forms.rt_ref_link_id, forms.rt_shape)); fgloss = dict(zip(forms.rt_ref_link_id, forms.rt_gloss_eng))
rows = []
for r in refl.itertuples(index=False):
    L = r.L
    dg, dlemma, dlink = dict_gender(r, L)
    clemma = next((index[L][k] for k in keys(L, r.reflex) if k in index[L]), "")
    info = corpus_info(L, clemma) if clemma else {}
    cg = info.get("gender", "")
    # attested corpus gender wins when it rests on >= 20 tokens; otherwise the dictionary
    try: cfreq = int(float(info.get("freq", 0) or 0))
    except ValueError: cfreq = 0
    gender = cg if (cg and (cfreq >= 20 or not dg)) else dg
    animate = info.get("supersense", "") == "person"   # people only: animal names are mostly epicene
    rows.append({"nil_entry": r.rt_ref_link_id, "nil_shape": fshape.get(r.rt_ref_link_id, ""),
                 "nil_gloss": fgloss.get(r.rt_ref_link_id, ""), "formation": r.category.strip(),
                 "lang": r.lang, "reflex": r.reflex, "gloss": r.gloss_eng, "compound": is_compound(r.reflex),
                 "gender": gender, "gender_source": ("corpus" if gender and gender == cg and (cfreq >= 20 or not dg)
                                                     else "dict" if gender else ""),
                 "animate": animate, "dict_gender": dg, "dict_lemma": dlemma, "dict_link": dlink, "corpus_gender": cg, "corpus_lemma": clemma,
                 "dict_corpus_conflict": bool(dg and cg and dg != cg),
                 **{c: info.get(c, "") for c in sc_cols}})
T = pd.DataFrame(rows)
T["formation_key"] = T.nil_entry + " | " + T.formation.str.replace(r"^\s*\d+\.\s*", "", regex=True)

# ---------------------------------------------------------------- which formations disagree
def summarise(g):
    s = g[(g.gender != "") & ~g.compound & ~g.animate]
    by_lang = s.groupby("lang").gender.agg(lambda x: "/".join(sorted(set(x))))
    langs = set(s.lang.map(LANG))
    genders = set(s.gender)
    return pd.Series({"langs": len(langs), "genders": "".join(sorted(genders)),
                      "per_lang": "; ".join(f"{k} {v}" for k, v in by_lang.items()),
                      "status": ("disagree" if len(langs) >= 2 and len(genders) >= 2 else
                                 "agree" if len(langs) >= 2 else "single-language")})
S = T.groupby("formation_key")[[c for c in T.columns if c != "formation_key"]].apply(summarise)
T = T.join(S, on="formation_key")
T = T.sort_values(["status", "formation_key", "lang", "compound"])
T.to_csv(os.path.join(a.nil, "nil_gender_reflexes.tsv"), sep="\t", index=False)

# ---------------------------------------------------------------- review workbook
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
cols = ["formation_key", "nil_shape", "nil_gloss", "lang", "reflex", "gloss", "compound", "animate", "gender",
        "gender_source", "dict_lemma", "dict_link", "corpus_lemma", "dict_corpus_conflict", "freq", "supersense",
        "morph_pred", "sem_pred", "p_morph_actual", "p_sem_actual", "sem_surplus", "per_lang"]
review = ["confirm_gender", "true_shift (Y/N/?)", "direction / innovating language", "notes"]
wb = Workbook(); ws = wb.active; ws.title = "README"
nd = (S.status == "disagree").sum(); na = (S.status == "agree").sum()
readme = [
    "NIL gender comparison: Latin, Greek, Sanskrit/Vedic (made by code/nil_gender_match.py)",
    "",
    f"Formations with gendered simplex noun reflexes in >= 2 of the 3 languages: {nd + na}  (disagree {nd}, agree {na})",
    "One row per reflex. Formations are NIL entry + NIL formation (column 'formation_key').",
    "",
    "gender / gender_source: 'corpus' = gender of the matching noun in LASLA / GLAUx / DCS (used when it rests",
    "  on >= 20 tokens); 'dict' = DERBi dictionary gender of the linked lemma, used only when that lemma is the",
    "  reflex itself (dict_link = 'same'). Many NIL links point to another lemma (θυγάτηρ -> θυγάτριον,",
    "  ventus -> venio): those are marked 'other lemma' and ignored. dict_corpus_conflict: check these first.",
    "animate = person noun in the corpus tagging (kin terms etc.); shown but excluded from the agree/disagree",
    "  decision, since their gender follows sex. Animal names count (mostly epicene: ἄρκτος, ṛ́kṣa-).",
    "compound = NIL writes the reflex as a compound or second member; compounds are shown but do not decide",
    "  whether a formation disagrees.",
    "freq ... sem_surplus: from results/scores (corpus nouns >= 20 tokens). morph_pred / sem_pred = gender",
    "  predicted from form / from meaning; sem_surplus > 0 = meaning fits the actual gender better than form.",
    "",
    "Review columns (yellow): confirm the gender, say whether this is a real gender shift (not a matching",
    "  error, a different word, or a substantivized adjective), and which language innovated, if known.",
    "Matching is automatic and will contain errors: the corpus match uses the lemma form only.",
]
for line in readme: ws.append([line])
ws.column_dimensions["A"].width = 120
hdr_fill = PatternFill("solid", fgColor="DDDDDD"); rev_fill = PatternFill("solid", fgColor="FFF2B3")
def sheet(name, df):
    w = wb.create_sheet(name); w.append(cols + review)
    for c in w[1]: c.font = Font(bold=True); c.fill = hdr_fill
    for c in w[1][len(cols):]: c.fill = rev_fill
    last = None; shade = False
    for r in df[cols].itertuples(index=False):
        if r.formation_key != last: shade = not shade; last = r.formation_key
        w.append([("" if (isinstance(v, float) and pd.isna(v)) else v) for v in r] + [""] * len(review))
        if shade:
            for c in w[w.max_row][: len(cols)]: c.fill = PatternFill("solid", fgColor="F3F6FA")
    w.freeze_panes = "E2"; w.auto_filter.ref = w.dimensions
    widths = {"formation_key": 34, "nil_shape": 18, "nil_gloss": 24, "reflex": 18, "gloss": 28, "per_lang": 26}
    for i, c in enumerate(cols + review, 1):
        w.column_dimensions[get_column_letter(i)].width = widths.get(c, 13 if i <= len(cols) else 22)
sheet("Disagree", T[T.status == "disagree"])
sheet("Agree", T[T.status == "agree"])
sheet("All", T)
wb.save(os.path.join(a.nil, "nil_gender_review.xlsx"))

# ---------------------------------------------------------------- summary
g = T[T.gender != ""]
print(f"reflexes: {len(T):,}   with a noun gender: {len(g):,}  "
      + str(g.groupby(['lang', 'gender_source']).size().to_dict()))
print(f"dictionary vs corpus conflicts: {int(T.dict_corpus_conflict.sum())}")
print(f"formations with gendered simplex nouns in >=2 languages: {nd + na}   disagree: {nd}   agree: {na}")
print(f"wrote {os.path.join(a.nil, 'nil_gender_reflexes.tsv')} and nil_gender_review.xlsx")
