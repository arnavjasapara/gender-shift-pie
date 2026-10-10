r"""Automatic checks for the Celtic neuter review sheet (private/celtic/celtic_neuter_review.xlsx).

Looks every row up in open dictionary data on your own computer and fills '*_auto' columns:

  nir_gender_auto    Modern Irish gender from BuNaMo, the Irish National Morphology Database
                     (Měchura 2014; ~30,000 nouns, the morphology behind teanglann.ie), for the form in
                     'nir_form' (pre-filled from annotations/celtic/draft_fill.tsv; type it for new rows).
  oir_gender_wikt    Old Irish gender from English Wiktionary (via kaikki.org), for the 'oir' form.
  mir_gender_wikt    Middle Irish gender from Wiktionary, for 'oir' and its variants (coverage is thin).
  brit_gender_auto   Welsh / Breton / Cornish gender from Wiktionary for the Brittonic reflexes NIL lists.
  auto_check         per row: what the automatic sources say against the draft values.

Rows where every drafted value is confirmed by a source get fill_status = 'auto-checked'; rows where a
source disagrees get 'CONFLICT' and a note. Nothing you have marked 'checked' is changed.
Middle Irish gender is the one thing no open source covers well: eDIL (dil.ie) is still a manual step.

usage (from dr_byrd_work/):
  python code/celtic_lookup.py fetch        # one-time download, ~60 MB, into corpora/celtic/ (git-ignored)
  python code/celtic_lookup.py check        # fills the *_auto columns in the review sheet (a backup is kept)
  python code/celtic_lookup.py wide         # every Old Irish neuter in Wiktionary (~400) with its declension, NIL stem,
                                            # and the genders of its Middle Irish / Irish / Scottish Gaelic / Manx descendants
  python code/celtic_lookup.py widestats    # the tables again, after you edit the wide sheet (exclude, sem_class)
If a download fails, fetch prints the URL; download the file in a browser and put it in corpora/celtic/.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, unicodedata, urllib.request, zipfile
from collections import defaultdict
import pandas as pd

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(here, "corpora", "celtic")
SHEET = os.path.join(here, "private", "celtic", "celtic_neuter_review.xlsx")
BUNAMO_GIT = "https://github.com/michmech/BuNaMo.git"
BUNAMO_ZIP = "https://github.com/michmech/BuNaMo/archive/refs/heads/master.zip"
WIKT = {"Old Irish": "OldIrish", "Middle Irish": "MiddleIrish", "Welsh": "Welsh", "Breton": "Breton", "Cornish": "Cornish",
        "Scottish Gaelic": "ScottishGaelic", "Manx": "Manx"}
def kaikki_urls(lang):
    d = lang.replace(" ", "%20"); f = WIKT[lang]
    return [f"https://kaikki.org/dictionary/{d}/kaikki.org-dictionary-{f}.jsonl",
            f"https://kaikki.org/dictionary/{d}/kaikki.org-dictionary-{f}.json"]
BRIT_LANG = {"mkymr.": "Welsh", "mykmr.": "Welsh", "mkmyr.": "Welsh", "kymr.": "Welsh", "akymr.": "Welsh", "nkymr.": "Welsh",
             "bret.": "Breton", "abret.": "Breton", "mbret.": "Breton", "nbret.": "Breton",
             "korn.": "Cornish", "akorn.": "Cornish", "mkorn.": "Cornish"}

def norm(w):
    w = unicodedata.normalize("NFC", str(w).strip().lower())
    return re.sub(r"[\s*?()\[\]0-9]", "", w)

def strip_marks(w):   # Old Irish editions vary in length marks and diaeresis
    return "".join(c for c in unicodedata.normalize("NFD", norm(w)) if not unicodedata.combining(c))

# ---------------------------------------------------------------- fetch
def fetch(a):
    os.makedirs(DATA, exist_ok=True)
    bdir = os.path.join(DATA, "BuNaMo")
    if not os.path.isdir(os.path.join(bdir, "noun")):
        print("BuNaMo ...")
        ok = False
        if shutil.which("git"):
            ok = subprocess.run(["git", "clone", "--depth", "1", BUNAMO_GIT, bdir]).returncode == 0
        if not ok:
            z = os.path.join(DATA, "bunamo.zip")
            try:
                urllib.request.urlretrieve(BUNAMO_ZIP, z)
                with zipfile.ZipFile(z) as f: f.extractall(DATA)
                os.replace(glob.glob(os.path.join(DATA, "BuNaMo-*"))[0], bdir); os.remove(z); ok = True
            except Exception as e:
                print(f"  failed ({e}). Download {BUNAMO_ZIP}, unzip it into {DATA} and rename the folder to BuNaMo.")
        if ok: print(f"  {len(os.listdir(os.path.join(bdir, 'noun'))):,} noun files")
    for lang in WIKT:
        dest = os.path.join(DATA, f"wiktionary_{WIKT[lang]}.jsonl")
        if os.path.exists(dest): continue
        print(f"Wiktionary {lang} ...")
        for url in kaikki_urls(lang):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "gender-shift-pie research script"})
                with urllib.request.urlopen(req, timeout=120) as r, open(dest + ".part", "wb") as f: shutil.copyfileobj(r, f)
                os.replace(dest + ".part", dest); print(f"  {os.path.getsize(dest) / 1e6:.1f} MB"); break
            except Exception as e:
                last = e
        else:
            print(f"  failed ({last}). Download it in a browser from https://kaikki.org/dictionary/{lang.replace(' ', '%20')}/ "
                  f"(the 'JSONL' / 'all word senses' file) and save it as {dest}")

# ---------------------------------------------------------------- dictionaries
def load_bunamo():
    d = defaultdict(set)
    nd = os.path.join(DATA, "BuNaMo", "noun")
    if not os.path.isdir(nd): return d
    for fn in os.listdir(nd):                       # e.g. tír_fem2.xml, déad_masc1.xml, fotha_masc.xml
        m = re.match(r"(.+)_(masc|fem)\d*\.xml$", fn)
        if m: d[norm(m.group(1))].add("M" if m.group(2) == "masc" else "F")
    return d

GTAG = {"masculine": "M", "feminine": "F", "neuter": "N"}
def entry_genders(e):
    g = set()
    for t in e.get("tags", []): g |= {GTAG[t]} if t in GTAG else set()
    for s in e.get("senses", []):
        for t in s.get("tags", []):
            if t in GTAG: g.add(GTAG[t])
    for h in e.get("head_templates", []):          # e.g. "tír n (genitive tíre)", "tŷ m (plural tai)"
        exp = h.get("expansion", "")
        head = exp.split("(")[0]
        for tok in re.findall(r"(?<![\w-])([mfn])(?![\w-])", head):
            g.add(tok.upper())
    return g

def load_wikt(lang):
    path = os.path.join(DATA, f"wiktionary_{WIKT[lang]}.jsonl")
    d, d_loose = defaultdict(set), defaultdict(set)
    if not os.path.exists(path): return None
    with open(path, encoding="utf-8") as f:
        for line in f:
            try: e = json.loads(line)
            except ValueError: continue
            if e.get("pos") != "noun": continue
            g = entry_genders(e)
            if not g: continue
            w = e.get("word", "")
            d[norm(w)] |= g; d_loose[strip_marks(w)] |= g
    return d, d_loose

def look(dic, forms):
    if dic is None: return "n/a"
    exact, loose = dic
    for w in forms:
        if norm(w) in exact: return "".join(sorted(exact[norm(w)]))
    for w in forms:
        if strip_marks(w) in loose: return "".join(sorted(loose[strip_marks(w)])) + "~"   # ~ = matched without length marks
    return ""

# ---------------------------------------------------------------- check
def check(a):
    if not os.path.exists(a.sheet): sys.exit(f"no sheet at {a.sheet}: run  python code/celtic_neuter.py candidates  first")
    xl = pd.read_excel(a.sheet, sheet_name=None, dtype=str)
    df = xl["Old Irish neuters"].fillna("")
    for c in ("nir_form", "fill_status", "notes"):
        if c not in df: df[c] = ""
    bun = load_bunamo()
    if not bun: print("BuNaMo not found: run  python code/celtic_lookup.py fetch")
    W = {lang: load_wikt(lang) for lang in WIKT}
    for lang, w in W.items():
        if w is None: print(f"Wiktionary {lang} not found (column will say n/a)")
    for i, r in df.iterrows():
        forms_oir = [r.oir] + [v.strip() for v in str(r.get("oir_variants", "")).split(",") if v.strip()]
        nir = "".join(sorted(bun.get(norm(r.nir_form), set()))) if r.nir_form else ""
        oir_w = look(W["Old Irish"], forms_oir); mir_w = look(W["Middle Irish"], forms_oir)
        brit = []
        for part in str(r.brit_reflexes).split(";"):
            toks = part.split()
            if len(toks) >= 2 and toks[0] in BRIT_LANG:
                g = look(W[BRIT_LANG[toks[0]]], [toks[1]])
                if g and g != "n/a": brit.append(g.rstrip("~"))
        brit_auto = "".join(sorted(set("".join(brit)))) if brit else ""
        df.at[i, "nir_gender_auto"] = nir
        df.at[i, "oir_gender_wikt"] = oir_w
        df.at[i, "mir_gender_wikt"] = mir_w
        df.at[i, "brit_gender_auto"] = brit_auto
        # compare with what the sheet says
        msgs, conflict, confirmed, drafted = [], False, 0, 0
        def cmp(label, sheet_val, auto):
            nonlocal conflict, confirmed, drafted
            sv = str(sheet_val).replace("?", "").strip().upper()
            if not sv: return
            drafted += 1
            if not auto or auto == "n/a": msgs.append(f"{label}: no source"); return
            if sv in auto.rstrip("~") and len(auto.rstrip("~")) == 1: confirmed += 1; msgs.append(f"{label} {sv} ok")
            elif sv in auto: msgs.append(f"{label} {sv}: source has {auto}")
            else: conflict = True; msgs.append(f"{label} {sv} vs source {auto}")
        cmp("ModIr", r.nir_gender, nir)
        if str(r.brit_gender_checked).strip():           # a drafted / hand-entered Brittonic gender
            cmp("Brit", r.brit_gender_checked, brit_auto)
        elif r.brit_gender in ("M", "F") and brit_auto:  # NIL's own Brittonic gender: report, flag a clash
            if r.brit_gender in brit_auto: msgs.append(f"Brit (NIL) {r.brit_gender} ok")
            else: conflict = True; msgs.append(f"Brit (NIL) {r.brit_gender} vs source {brit_auto}")
        elif r.brit_gender == "split" and brit_auto:
            msgs.append(f"Brit split; source {brit_auto}")
        if oir_w and oir_w not in ("n/a",) and "N" not in oir_w: msgs.append(f"Wiktionary OIr {oir_w}: not neuter?")
        df.at[i, "auto_check"] = "; ".join(msgs)
        if r.fill_status.strip() == "checked": continue
        if conflict: df.at[i, "fill_status"] = "CONFLICT"
        elif drafted and confirmed == drafted: df.at[i, "fill_status"] = "auto-checked"
        # fill empty Modern Irish gender from BuNaMo when unambiguous
        if not str(r.nir_gender).strip() and nir in ("M", "F"):
            df.at[i, "nir_gender"] = nir
            if r.fill_status.strip() in ("", "draft") and not conflict and confirmed == drafted:
                df.at[i, "fill_status"] = "auto-checked"     # only if no other drafted value is still unconfirmed
    shutil.copy(a.sheet, a.sheet.replace(".xlsx", ".before_lookup.xlsx"))
    xl["Old Irish neuters"] = df
    with pd.ExcelWriter(a.sheet) as w:
        for name, sheet in xl.items(): sheet.to_excel(w, sheet_name=name, index=False)
    st = df.fill_status.str.strip().value_counts().to_dict()
    print(f"fill_status now: {st}")
    print(f"Modern Irish gender found in BuNaMo: {sum(df.nir_gender_auto != '')} of {sum(df.nir_form != '')} rows with a nir_form")
    for c in ("oir_gender_wikt", "mir_gender_wikt", "brit_gender_auto"):
        print(f"{c}: {sum(~df[c].isin(['', 'n/a']))} rows found")
    conf = df[df.fill_status == "CONFLICT"]
    if len(conf):
        print("\nCONFLICTS (check these by hand):")
        print(conf[["oir", "nir_form", "nir_gender", "nir_gender_auto", "brit_gender", "brit_gender_auto", "auto_check"]].to_string(index=False))
    print(f"\nupdated {a.sheet} (previous version kept as *.before_lookup.xlsx)")


# ---------------------------------------------------------------- wide: every Old Irish neuter in Wiktionary
WIDE = os.path.join(here, "private", "celtic", "celtic_wide.xlsx")
DESC_LANGS = ["Middle Irish", "Irish", "Scottish Gaelic", "Manx"]

def wikt_entries(lang):
    path = os.path.join(DATA, f"wiktionary_{WIKT[lang]}.jsonl")
    if not os.path.exists(path): return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try: e = json.loads(line)
            except ValueError: continue
            if e.get("pos") == "noun": out.append(e)
    return out

def first_gloss(e):
    for se in e.get("senses", []):
        for g in se.get("glosses", []): return g
    return ""

def nil_oir_stems(nil_source):
    """Old Irish reflex -> (PIE stem, NIL stem type) from the NIL source file, when it is there"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import celtic_neuter as cn
    if not os.path.exists(nil_source): return {}
    r = pd.read_csv(nil_source, dtype=str, keep_default_na=False)
    out = {}
    for x in r.itertuples():
        lang, _ = cn.norm_lang(x.reflex_lang)
        if lang != "air.": continue
        st = cn.fixsub(x.stem).strip()
        out.setdefault(norm(cn.fixsub(x.reflex)), (st, cn.stem_type(st)))   # exact form: ár and ar are different words
    return out

DECL_GROUP = {"o-neut": "o", "o-masc": "o", "io-neut": "io", "io-masc": "io", "u": "u", "n-n": "n", "n-mf": "n",
              "s-neut": "s", "nt-neut": "nt", "i": "i", "a-fem": "a", "ia-fem": "a", "indecl": "indecl"}
NIL_GROUP = {"o-stem": "o", "o/eh2": "o", "io-stem": "io", "io/ieh2": "io", "u-stem": "u", "men": "n", "n-stem": "n",
             "s-stem": "s", "nt-stem": "nt", "i-stem": "i", "eh2": "a"}

def wide(a):
    oir = wikt_entries("Old Irish")
    if not oir: sys.exit("Old Irish Wiktionary file missing: run  python code/celtic_lookup.py fetch")
    bun = load_bunamo()
    W = {lang: load_wikt(lang) for lang in ("Middle Irish", "Scottish Gaelic", "Manx")}
    nil = nil_oir_stems(a.nil_source)
    rows, seen = [], set()
    for e in oir:
        g = entry_genders(e)
        if "N" not in g: continue
        decl = [t["name"].replace("sga-decl-", "") for t in e.get("inflection_templates", [])
                if t.get("name", "").startswith("sga-decl-") and t["name"] != "sga-decl-noun"]
        decl = decl[0] if decl else ""
        key = (e["word"], decl, first_gloss(e))
        if key in seen: continue
        seen.add(key)
        desc = defaultdict(list)
        for d in e.get("descendants", []):
            if d.get("lang") in DESC_LANGS and d.get("word"): desc[d["lang"]].append(d["word"])
        ir = desc["Irish"]
        ir_g = "".join(sorted(set().union(*[bun.get(norm(w), set()) for w in ir]))) if ir else ""
        nil_stem, nil_type = nil.get(norm(e["word"]), ("", ""))
        row = {"oir": e["word"], "oir_gender": "".join(sorted(g)), "gloss": first_gloss(e),
               "decl_oir": decl, "decl_group": DECL_GROUP.get(decl, decl or "?"),
               "pie_stem": nil_stem, "pie_stem_type": nil_type, "pie_group": NIL_GROUP.get(nil_type, nil_type),
               "mir_form": ", ".join(desc["Middle Irish"]),
               "mir_gender": look(W["Middle Irish"], desc["Middle Irish"]) if desc["Middle Irish"] else "",
               "ir_form": ", ".join(ir), "ir_gender": ir_g,
               "gd_form": ", ".join(desc["Scottish Gaelic"]),
               "gd_gender": look(W["Scottish Gaelic"], desc["Scottish Gaelic"]) if desc["Scottish Gaelic"] else "",
               "gv_form": ", ".join(desc["Manx"]),
               "gv_gender": look(W["Manx"], desc["Manx"]) if desc["Manx"] else "",
               "sem_class": "", "exclude": "", "notes": ""}
        rows.append(row)
    df = pd.DataFrame(rows)
    for c in ("mir_gender", "gd_gender", "gv_gender"):
        df[c] = df[c].replace("n/a", "").str.rstrip("~")
    df["class_mismatch"] = [("yes" if p and d not in ("?", "") and p != d else "") for p, d in zip(df.pie_group, df.decl_group)]
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    readme = pd.DataFrame({"README": [
        "Every Old Irish noun that English Wiktionary marks neuter (kaikki.org extract), from code/celtic_lookup.py wide.",
        "decl_oir = Old Irish declension as Wiktionary gives it (the synchronic class: sga-decl-o-neut -> o-neut). "
        "pie_stem / pie_stem_type = NIL's reconstructed stem (the etymological class), where the word is in NIL. "
        "class_mismatch = yes when the two disagree (e.g. leth: o-stem in Old Irish, s-stem in NIL).",
        "Genders of the descendants: mir_gender from Wiktionary (Middle Irish), ir_gender from BuNaMo (Modern Irish), "
        "gd_gender / gv_gender from Wiktionary (Scottish Gaelic / Manx). Forms come from the Old Irish entry's "
        "Descendants list, so words without one are blank.",
        "Optional: sem_class (meaning label), exclude = x to drop a row (compound, loanword, wrong sense), notes.",
        "Then: python code/celtic_lookup.py widestats"]})
    with pd.ExcelWriter(a.out) as w:
        readme.to_excel(w, sheet_name="README", index=False)
        df.to_excel(w, sheet_name="Old Irish neuters (wide)", index=False)
    df.to_csv(a.out.replace(".xlsx", ".tsv"), sep="\t", index=False)
    print(f"Old Irish neuters in Wiktionary: {len(df)}; with a declension: {sum(df.decl_oir != '')}; in NIL: {sum(df.pie_stem != '')}")
    for c in ("mir_gender", "ir_gender", "gd_gender", "gv_gender"):
        print(f"  {c}: {sum(df[c] != '')}")
    print(f"wrote {a.out}")
    widestats(argparse.Namespace(sheet=a.out))

def widestats(a):
    from scipy.stats import fisher_exact
    df = pd.read_excel(a.sheet, sheet_name="Old Irish neuters (wide)", dtype=str).fillna("")
    df = df[df.exclude.str.strip() == ""]
    def table(col, outcome, label):
        x = df[df[outcome].isin(["M", "F"]) & (df[col] != "") & (df[col] != "?")]
        if x.empty: return
        t = pd.crosstab(x[col], x[outcome]).reindex(columns=["F", "M"], fill_value=0)
        t["share F"] = (t.F / (t.F + t.M)).round(2)
        print(f"\n{label}: {outcome} by {col} (n = {len(x)})")
        print(t.sort_values("share F", ascending=False).to_string())
        cons = x[x[col].isin(["s", "n"])]; them = x[x[col].isin(["o"])]
        if len(cons) and len(them):
            tab = [[sum(cons[outcome] == "F"), sum(cons[outcome] == "M")], [sum(them[outcome] == "F"), sum(them[outcome] == "M")]]
            print(f"  s/n-stems vs o-stems, F vs M: {tab}  Fisher p = {fisher_exact(tab)[1]:.2g}")
    for outcome, label in (("ir_gender", "Modern Irish"), ("gd_gender", "Scottish Gaelic"), ("mir_gender", "Middle Irish")):
        table("decl_group", outcome, label + ", synchronic Old Irish class")
        table("pie_group", outcome, label + ", etymological (NIL) class")
    mm = df[(df.class_mismatch == "yes")]
    if len(mm):
        print("\nclasses disagree (synchronic vs etymological): which one did the outcome follow?")
        print(mm[["oir", "gloss", "decl_oir", "pie_stem", "pie_stem_type", "ir_form", "ir_gender", "gd_gender"]].to_string(index=False))
    both = df[df.ir_gender.isin(["M", "F"]) & df.gd_gender.isin(["M", "F"])]
    if len(both):
        agree = (both.ir_gender == both.gd_gender).mean()
        print(f"\nIrish vs Scottish Gaelic, same gender: {agree:.2f} of {len(both)} "
              "(not independent: both continue Middle Irish)")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = ap.add_subparsers(dest="cmd", required=True)
sp.add_parser("fetch")
c = sp.add_parser("check"); c.add_argument("--sheet", default=SHEET)
w = sp.add_parser("wide", help="all Old Irish neuters in Wiktionary, with descendants' genders")
w.add_argument("--nil_source", default=os.path.join(here, "..", "..", "DERBi_PIE", "data", "etymological_dictionaries", "NIL", "nil_reflexes.csv"))
w.add_argument("--out", default=WIDE)
ws = sp.add_parser("widestats", help="re-run the tables on the (edited) wide sheet"); ws.add_argument("--sheet", default=WIDE)
a = ap.parse_args()
{"fetch": fetch, "check": check, "wide": wide, "widestats": widestats}[a.cmd](a)
