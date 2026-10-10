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
WIKT = {"Old Irish": "OldIrish", "Middle Irish": "MiddleIrish", "Welsh": "Welsh", "Breton": "Breton", "Cornish": "Cornish"}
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
            if r.fill_status.strip() in ("", "draft") and not conflict: df.at[i, "fill_status"] = "auto-checked"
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

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = ap.add_subparsers(dest="cmd", required=True)
sp.add_parser("fetch")
c = sp.add_parser("check"); c.add_argument("--sheet", default=SHEET)
a = ap.parse_args()
fetch(a) if a.cmd == "fetch" else check(a)
