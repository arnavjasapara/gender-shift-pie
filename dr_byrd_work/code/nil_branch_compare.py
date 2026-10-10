"""Latin, Greek and Sanskrit nouns whose gender differs from the same NIL formation in the OTHER
branches, using NIL's own gender labels (DERBi PIE's NIL source file nil_reflexes.csv).

For every NIL formation (NIL root index + reconstructed stem):
  target    simplex Latin / Greek / Vedic-Sanskrit reflexes with a single NIL gender (m./f./n.)
  witnesses simplex reflexes with a single NIL gender in every other branch. Each branch casts one
            vote (the majority gender of its reflexes; a tie = no vote). Anatolian 'c.' (common
            gender) only counts as 'not neuter'. Descendants of Latin (Romance) and later stages of
            Greek and Indic are not witnesses for their ancestor.
  inherited the majority of the branch votes (other big-three branches included), with support
            = number of branches voting for it and against = number voting otherwise.
A target is flagged 'differs' when its gender is not the inherited gender. The target's corpus
form-vs-meaning scores (results/scores) are attached where the corpus has the word.

Outputs (git-ignored private/nil/):
  nil_branch_compare.tsv     one row per target reflex
  nil_branch_review.xlsx     README, 'Differs' (with review columns), 'Same', 'All targets'
usage: nil_branch_compare.py [--nil_source <DERBi_PIE>/data/etymological_dictionaries/NIL/nil_reflexes.csv]
                             [--scores results/scores] [--lexicon la=... grc=... sa=...] [--out private/nil]
"""
import argparse, os, re, unicodedata
from collections import Counter
import pandas as pd

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ap = argparse.ArgumentParser()
ap.add_argument("--nil_source", default=os.path.join(here, "..", "..", "DERBi_PIE", "data", "etymological_dictionaries", "NIL", "nil_reflexes.csv"))
ap.add_argument("--scores", default=os.path.join(here, "results", "scores"))
ap.add_argument("--lexicon", nargs="*", default=[])
ap.add_argument("--out", default=os.path.join(here, "private", "nil"))
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

# ---------------------------------------------------------------- languages -> branches
BRANCH = {}
def put(branch, names):
    for n in names.split(): BRANCH[n.replace("_", " ")] = branch
put("Indo-Iranian", "ved. ai. ai._klass. jungved. altind. altskr. buddh. hindi jav. aav. av. apers. mpers. npers. parth. "
                    "osset. iron. chwaresm. baloči baluči sogd. khot. altiran. iran. ashkun waigali prasun waṇeci "
                    "manūǰānī dard._dial. kati kafir. pashto paṣto")
put("Greek", "gr. myk. hom. att. ion. dor. aiol. boiot. arkad. el. ep. tarent. lesb. kret. kypr. thess. ngr.")
put("Italic", "lat. alat. osk. umbr. falisk. pälign. südpik. südpiken. venet. hernikisch")
put("Celtic", "air. mir. ir. nir. gall. kelt. mkymr. mykmr. kymr. akymr. nkymr. bret. abret. mbret. nbret. korn. akorn. "
              "mkorn. keltib. hispano-kelt. hispanokelt. galat. lep. brit. abrit. gäl.")
put("Germanic", "got. krimgot. an. ae. ahd. as. afr. mhd. mnd. nhd. frühnhd. engl. nisl. norw. schwed. aschwed. dän. adän. "
                "altndl. andd. bair. germ. mndl. nndl. ndl. isl. fär. ofries. awn. aisl.")
put("Baltic", "lit. alit. lett. alett. apr. aukštait. žemait. ostlit.")
put("Slavic", "aksl. ksl. serb.ksl. russ. aruss. poln. apoln. atschech. ačech. tschech. čech. bulg. skr. slov. sloven. "
              "ukr. wruss. osorb. nsorb. slk. slowak. kasch. polab. mak. abulg.")
put("Armenian", "arm.")
put("Baltic", "žem. lit._dial. lett._dial."); put("Celtic", "ogam"); put("Indo-Iranian", "pašto mitanni")
put("Slavic", "russ.-ksl. russ.ksl. serb. russ._dial. skr.-ksl. serb.-ksl."); put("Germanic", "mnl. norw._dial. urnord. me. langobard.")
put("Celtic", "mkmyr."); put("Italic", "volsk. mars."); put("Indo-Iranian", "waxi nuristani"); put("Tocharian", "toch._AB")
put("Albanian", "alb. aalb. geg. tosk. ageg. alb._dial. alb.ital.")
put("Anatolian", "heth. aheth. luv. kluv. hluv. pal. lyk. lyd.")
put("Tocharian", "toch. toch._A toch._B")
put("Phrygian", "phryg. aphryg. nphryg."); put("Thracian", "thrak."); put("Messapic", "messap.")
put("Illyrian", "illyr."); put("Macedonian", "maked.")
# languages that have lost the neuter: their M/F label says nothing against an inherited neuter
NO_NEUTER = {"lit.", "alit.", "lett.", "alett.", "žem.", "aukštait.", "mkymr.", "mykmr.", "kymr.", "akymr.", "nkymr.",
             "bret.", "abret.", "mbret.", "nbret.", "korn.", "akorn.", "mkorn.", "alb.", "aalb.", "geg.", "tosk.", "ageg.",
             "nir.", "mir."}   # Modern Irish has no neuter; Middle Irish is losing it (Old Irish air. keeps its vote)
ROMANCE = {"frz.", "frz. dial.", "ital.", "italien.", "span.", "port.", "rum.", "prov.", "kat.", "afrz."}
TARGET = {"Italic": "Lat.", "Greek": "Gk.", "Indo-Iranian": "Ved./Skt."}
TARGET_LANGS = {"lat.": "Lat.", "alat.": "Lat.", "gr.": "Gk.", "hom.": "Gk.", "att.": "Gk.", "ion.": "Gk.", "ep.": "Gk.",
                "ved.": "Ved./Skt.", "ai.": "Ved./Skt.", "ai. klass.": "Ved./Skt.", "jungved.": "Ved./Skt.", "altind.": "Ved./Skt."}
CORPUS_LANG = {"Lat.": "la", "Gk.": "grc", "Ved./Skt.": "sa"}

def norm_lang(s):
    s = s.strip().rstrip(",").strip()
    uncertain = s.startswith("?") or s.startswith("a?")
    s = re.sub(r"^(a?\?\s*)", "", s).strip()
    s = s.replace("(a)", "a").replace("(pseudo-)", "").strip()
    if s in ("ae", "air", "ai", "jav", "an,"): s = s.rstrip(",") + "."
    if s.endswith(" dial.") and s[:-6] in BRANCH: s = s[:-6]      # lit. dial. -> lit.
    return s, uncertain

def parse_gender(s):
    """NIL label -> set of genders: 'm. [2]' -> {M}; 'm. f.' -> {M,F}; 'NSg. n.' -> {N}; 'c.' -> {C}"""
    g = set(re.findall(r"(?<![A-Za-z])([mfnc])\.", s))
    return {x.upper() for x in g}

# ---------------------------------------------------------------- read NIL
r = pd.read_csv(a.nil_source, dtype=str, keep_default_na=False)
r[["lang", "uncertain"]] = r.reflex_lang.apply(lambda s: pd.Series(norm_lang(s)))
r["branch"] = r.lang.map(BRANCH).fillna("")
r.loc[r.lang.isin(ROMANCE), "branch"] = "Romance"
r["genders"] = r.reflex_gender_case.map(parse_gender)
r["g1"] = r.genders.map(lambda g: next(iter(g)) if len(g) == 1 else "")
r["gset"] = r.genders.map(lambda g: "".join(sorted(x for x in g if x in "MFNC")))   # 'MN' for 'm. n.' 
def simplex(x):
    b = re.sub(r"\(.*?\)", "", x).strip()
    return bool(b) and not b.startswith("-") and "-" not in b.strip("-") and " " not in b.strip()
r["simplex"] = r.reflex.map(simplex)
# NIL glosses in German: a noun is glossed with a capitalised German noun ('Gestirn', 'Tür'), an adjective or
# participle with a lower-case word ('groß', 'seiend'). Names (PN, GN, ON ...) are left out.
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
fixsub = lambda s: re.sub(r"↓↓(\w)↓↓", lambda m: m.group(1).translate(SUB), s)
for c in ("root", "stem", "reflex"): r[c] = r[c].map(fixsub)
def nounish(gl):
    g = re.sub(r"\[.*?\]|['‘’\"]", " ", gl).replace("(", "").replace(")", "").strip()   # (Vogel)nest -> Vogelnest
    if re.search(r"\b(PN|GN|ON|FlN|VN|Personenname|Name)\b", gl): return False
    w = re.findall(r"[^\W\d_][\w-]*", g)
    if not w: return True                          # no gloss: keep (gender label alone decides)
    first = w[0]
    if first in ("der", "die", "das", "ein", "eine", "einer", "zum", "zur", "sich"): return False
    return first[0].isupper()
r["nounish"] = r.reflex_gloss.map(nounish)
r["formation_key"] = r.nil_index + " | " + r.stem.str.strip()
unknown = Counter(r[(r.branch == "") & (r.lang != "")].lang)

# ---------------------------------------------------------------- corpus scores for targets
NFD = lambda s: unicodedata.normalize("NFD", s)
strip_all = lambda s: "".join(c for c in NFD(s) if not unicodedata.combining(c))
def strip_accent(s):
    s = NFD(s).replace("̥", "̣")
    return unicodedata.normalize("NFC", "".join(c for c in s if c not in "́̀́̀̋̂"))
def keys(L, rf):
    b = re.sub(r"\(.*?\)", "", rf).strip(); b = re.sub(r"[ᵢ²³¹?*†\[\]]", "", b)
    b = (b.split() or [""])[0].replace("-", "")
    if not b: return []
    if L == "la": return [strip_all(b).lower().replace("v", "u").replace("j", "i")]
    if L == "grc": return [strip_all(b).lower()]
    s = strip_accent(b).lower(); out = [s]
    for old, new in [("ar", "ṛ"), ("ant", "at"), ("vant", "vat"), ("mant", "mat")]:
        if s.endswith(old): out.append(s[: -len(old)] + new)
    return out
SCOREFILE = {"sa": "sanskrit", "grc": "greek", "la": "latin"}
corpus, index = {}, {}
for L, name in SCOREFILE.items():
    p = os.path.join(a.scores, f"{name}_gender_scores.tsv")
    corpus[L] = pd.read_csv(p, sep="\t", keep_default_na=False, quoting=3) if os.path.exists(p) else pd.DataFrame()
extra = {s.split("=", 1)[0]: pd.read_csv(s.split("=", 1)[1], sep="\t", keep_default_na=False, quoting=3) for s in a.lexicon}
ck = lambda L, lem: strip_all(lem.split("~")[0]).lower() if L == "grc" else (lem.split("~")[0] if L == "sa" else lem.split("~")[0].lower())
for L in SCOREFILE:
    idx = {}
    for d in [extra.get(L, pd.DataFrame()), corpus[L]]:
        if len(d):
            for row in d.sort_values("freq").itertuples(index=False):
                if row.gender in ("M", "F", "N"): idx[ck(L, row.lemma)] = (row.lemma, row.gender, row.freq)
    index[L] = idx
SC = ["supersense", "p_morph_actual", "p_sem_actual", "sem_surplus", "morph_pred", "sem_pred",
      "p_morph_M", "p_morph_F", "p_morph_N", "p_sem_M", "p_sem_F", "p_sem_N", "nb_M", "nb_F", "nb_N", "sex_score"]

# ---------------------------------------------------------------- compare
rows = []
for fk, g in r.groupby("formation_key"):
    w = g[g.simplex & g.nounish & (g.branch != "") & (g.branch != "Romance")]
    votes, blind = {}, set()   # vote = string of compatible genders ('M', or 'MN' for a double-gender noun)
    for br, gb in w.groupby("branch"):
        keepN = gb[~gb.lang.isin(NO_NEUTER)]
        use = keepN if any(x for x in keepN.gset) else gb
        sets = [x for x in use.gset if x]
        if not sets: continue
        weight = Counter()
        for st in sets:
            for x in st: weight[x] += 1 / len(st)
        top = weight.most_common()
        best = [k for k, v in top if abs(v - top[0][1]) < 1e-9]
        votes[br] = "".join(sorted(best))       # a tie inside a branch keeps both genders
        if use is gb and gb.lang.isin(NO_NEUTER).all(): blind.add(br)
    for t in g[g.simplex & g.nounish & g.lang.isin(TARGET_LANGS) & (g.g1.isin(["M", "F", "N"]))].itertuples(index=False):
        tb = BRANCH[t.lang]
        others = {b: v for b, v in votes.items() if b != tb}
        if t.g1 == "N":   # a neuter-less branch cannot testify against a neuter
            others = {b: v for b, v in others.items() if b not in blind}
        mf = Counter()
        for v in others.values():
            st = [x for x in v if x in "MFN"]
            for x in st: mf[x] += 1 / len(st)
        if mf:
            top = mf.most_common()
            inherited = top[0][0] if len(top) == 1 or top[0][1] > top[1][1] + 1e-9 else ""
        else:
            inherited = ""
        anat_c = [b for b, v in others.items() if v == "C"]
        support = sum(1 for v in others.values() if inherited and inherited in v) if inherited else 0
        against = sum(1 for v in others.values() if inherited and any(x in "MFN" for x in v) and inherited not in v) if inherited else 0
        if not others:
            status = "no witness"
        elif inherited == "":
            status = "witnesses split" if mf else ("anatolian only" if anat_c else "no witness")
        else:
            status = "same" if t.g1 == inherited else "differs"
        # *-o/ah2- formations yield o-stems (M/N) and ah2-stems (F) by design: M/N vs F is expected there
        if status == "differs" and re.search(r"[oó]/[aá]h₂|[oó]/[eé]h₂", t.stem) and ("F" in (t.g1 + inherited)):
            status = "expected (o/ah₂)"
        if status in ("same", "differs") and anat_c and t.g1 == "N" and inherited == "N":
            pass
        L = CORPUS_LANG[TARGET_LANGS[t.lang]]
        hit = next((index[L][k] for k in keys(L, t.reflex) if k in index[L]), None)
        info = {}
        if hit:
            d = corpus[L]; row = d[d.lemma == hit[0]] if len(d) else d
            info = row.iloc[0].to_dict() if len(row) else {}
        if info.get("supersense") == "person" and status in ("differs", "same", "expected (o/ah₂)"):
            status = "person"          # kin terms, agent nouns: gender follows sex
        wit = "; ".join(f"{b}: " + ", ".join(f"{x.lang} {x.reflex} {'/'.join(x.gset) or '?'}"
                                            for x in w[w.branch == b].itertuples(index=False))
                        for b in sorted(set(w.branch)) if b != tb)
        rows.append({"formation_key": fk, "root": t.root, "root_gloss": getattr(t, "gloss_cite", "") or g.iloc[0, 5],
                     "stem": t.stem, "lang": TARGET_LANGS[t.lang], "nil_lang": t.lang, "reflex": t.reflex,
                     "gender": t.g1, "gloss": t.reflex_gloss, "uncertain": t.uncertain or t.questionable == "TRUE",
                     "inherited": inherited, "support": support, "against": against,
                     "votes": "; ".join(f"{b} {v}{'*' if b in blind else ''}" for b, v in sorted(others.items())), "status": status,
                     "witnesses": wit, "corpus_lemma": hit[0] if hit else "", "corpus_gender": hit[1] if hit else "",
                     "freq": hit[2] if hit else "", **{c: info.get(c, "") for c in SC}})
T = pd.DataFrame(rows)
order = {"differs": 0, "same": 1, "expected (o/ah₂)": 2, "witnesses split": 3, "person": 4, "anatolian only": 5, "no witness": 6}
T = T.sort_values(["status", "support", "formation_key"], key=lambda s: s.map(order) if s.name == "status" else (-s if s.name == "support" else s))
T.to_csv(os.path.join(a.out, "nil_branch_compare.tsv"), sep="\t", index=False)

# ---------------------------------------------------------------- workbook
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
cols = ["formation_key", "root", "stem", "lang", "reflex", "gender", "inherited", "support", "against", "votes",
        "gloss", "uncertain", "witnesses", "corpus_lemma", "corpus_gender", "freq", "supersense",
        "morph_pred", "sem_pred", "p_morph_actual", "p_sem_actual", "sem_surplus"]
review = ["real shift? (Y/N/?)", "notes"]
wb = Workbook(); ws = wb.active; ws.title = "README"
vc = T.status.value_counts()
for line in [
    "Latin, Greek and Vedic/Sanskrit nouns vs. the same NIL formation in the other branches (code/nil_branch_compare.py)",
    f"Source: NIL gender labels in DERBi_PIE/data/etymological_dictionaries/NIL/nil_reflexes.csv",
    "",
    f"Target nouns (simplex, one NIL gender): {len(T)}.  " + ", ".join(f"{k}: {v}" for k, v in vc.items()),
    "",
    "inherited = majority gender of the other branches, one vote per branch. A branch's vote is the majority gender",
    "  of its simplex nouns; a double-gender noun (NIL 'm. n.') counts half for each, and a tie inside a branch keeps",
    "  both genders (shown as e.g. 'MN'). support / against = branches compatible / incompatible with the inherited",
    "  gender. Anatolian 'c.' (common gender) is listed but only rules out neuter.",
    "differs = the target's gender is not the inherited gender. Rows are sorted by support: the strongest cases first.",
    "Romance is never a witness for Latin; other Greek dialects and Indic/Iranian are the same branch as their target.",
    "expected (o/ah₂) = the formation is reconstructed as *-o/ah₂- (o-stem M/N beside ah₂-stem F), and the",
    "  difference is M/N vs F: the formation's own alternation, not a shift. M vs N differences there stay 'differs'.",
    "Branches whose only witnesses have lost the neuter (Lithuanian, Latvian, Brittonic, Albanian) are marked * in",
    "  'votes': they count for M vs F but never against a neuter target.",
    "person = the corpus tags the target as a person noun (kin terms, agent nouns): gender follows sex.",
    "uncertain = NIL marks the reflex or its language with '?', or the row as questionable.",
    "Nouns only: NIL's German gloss must start with a capitalised word (nouns: 'Gestirn', 'Tür'); adjectives and",
    "  participles ('groß', 'seiend') and names (PN, GN ...) are left out, for targets and witnesses alike.",
    "corpus_* and the score columns: the target noun in LASLA / GLAUx / DCS, where found. sem_surplus > 0 = meaning",
    "  accounts for the actual gender better than form does.",
    "",
    "Unmapped language labels (not used as witnesses): " + ", ".join(f"{k} ({v})" for k, v in unknown.most_common(25)),
]: ws.append([line])
ws.column_dimensions["A"].width = 125
def sheet(name, df):
    w = wb.create_sheet(name); w.append(cols + review)
    for c in w[1]: c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="DDDDDD")
    for c in w[1][len(cols):]: c.fill = PatternFill("solid", fgColor="FFF2B3")
    for row in df[cols].itertuples(index=False):
        w.append([("" if (isinstance(v, float) and pd.isna(v)) else v) for v in row] + ["", ""])
    w.freeze_panes = "F2"; w.auto_filter.ref = w.dimensions
    widths = {"formation_key": 30, "root": 12, "stem": 16, "reflex": 16, "votes": 30, "gloss": 26, "witnesses": 60}
    for i, c in enumerate(cols + review, 1): w.column_dimensions[get_column_letter(i)].width = widths.get(c, 11 if i <= len(cols) else 22)
sheet("Differs", T[T.status == "differs"]); sheet("Same", T[T.status == "same"]); sheet("All targets", T)
wb.save(os.path.join(a.out, "nil_branch_review.xlsx"))

print(f"target nouns: {len(T)}   " + str(vc.to_dict()))
print("differs by language:", T[T.status == "differs"].lang.value_counts().to_dict(),
      "  with >=2 supporting branches:", int(((T.status == "differs") & (T.support >= 2)).sum()))
print("unmapped language labels:", dict(unknown.most_common(12)))
