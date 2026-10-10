r"""Celtic neuter-loss study: where did inherited neuters go when the neuter was lost,
once in Brittonic (before the records) and once in Irish (Middle Irish period)?

Old Irish keeps the PIE neuter; Middle Welsh, Breton and Cornish have only masculine and feminine;
Middle Irish loses the neuter and Modern Irish has two genders. For cognate nouns that were neuter
in Old Irish we can therefore compare two independent reassignments of the same words.

Two steps, both run locally (no corpora, no embeddings needed):

  1. candidates  read DERBi PIE's NIL source file and list every NIL formation with a simplex Old Irish
                 noun reflex marked neuter, with its Brittonic reflexes and their genders, any Middle /
                 Modern Irish reflex gender NIL gives, the genders in the other branches, and the PIE stem
                 type. Writes a review workbook with empty columns to fill in from eDIL (Middle Irish
                 gender) and a Modern Irish dictionary (Ó Dónaill / Dinneen / focloir.ie).

        python code/celtic_neuter.py candidates
            [--nil_source ..\..\DERBi_PIE\data\etymological_dictionaries\NIL\nil_reflexes.csv]
            [--out private/celtic]

  2. stats       read the filled workbook and test whether Irish and Brittonic sent the same neuters to the
                 same gender more often than chance (2x2 table, chance agreement from the margins, Cohen's
                 kappa, Fisher exact test, permutation test), overall and by PIE stem type and by meaning
                 class (if you fill the 'sem_class' column).

        python code/celtic_neuter.py stats [--sheet private/celtic/celtic_neuter_review.xlsx]

Outputs go to the git-ignored private/celtic/ folder (NIL is a published work).
"""
import argparse, os, re, sys, unicodedata
from collections import Counter
import pandas as pd

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DEFAULT_NIL = os.path.join(here, "..", "..", "DERBi_PIE", "data", "etymological_dictionaries", "NIL", "nil_reflexes.csv")
OUT = os.path.join(here, "private", "celtic")

OIR = {"air."}                                    # Old Irish: has a neuter
MIR = {"mir."}                                    # Middle Irish: neuter being lost
NIR = {"nir.", "ir.", "gäl."}                     # Modern Irish / Gaelic: M and F only
BRIT = {"mkymr.", "mykmr.", "mkmyr.", "kymr.", "akymr.", "nkymr.", "bret.", "abret.", "mbret.", "nbret.",
        "korn.", "akorn.", "mkorn.", "brit.", "abrit."}
BRANCH = {}
def put(b, names):
    for n in names.split(): BRANCH[n.replace("_", " ")] = b
put("Indo-Iranian", "ved. ai. ai._klass. jungved. altind. aav. av. jav. apers. mpers. npers. osset.")
put("Greek", "gr. myk. hom. att. ion. dor. aiol. ep."); put("Italic", "lat. alat. osk. umbr.")
put("Germanic", "got. an. ae. ahd. as. afr. mhd. aisl. awn."); put("Baltic", "lit. alit. lett. apr.")
put("Slavic", "aksl. ksl. aruss. russ. ačech. atschech."); put("Armenian", "arm."); put("Albanian", "alb.")
put("Anatolian", "heth. luv. kluv. hluv. lyk."); put("Tocharian", "toch. toch._A toch._B")

SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
fixsub = lambda s: re.sub(r"↓↓(\w)↓↓", lambda m: m.group(1).translate(SUB), s)

def norm_lang(s):
    s = s.strip().rstrip(",").strip()
    unc = s.startswith("?") or s.startswith("a?")
    s = re.sub(r"^(a?\?\s*)", "", s).strip()
    if s in ("air", "ae", "ai", "jav"): s += "."
    return s, unc

def genders(s):
    return "".join(sorted({x.upper() for x in re.findall(r"(?<![A-Za-z])([mfnc])\.", s)}))

def simplex(x):
    b = re.sub(r"\(.*?\)", "", x).strip()
    return bool(b) and not b.startswith("-") and "-" not in b.strip("-") and " " not in b.strip()

def nounish(gl):
    if re.search(r"\b(PN|GN|ON|FlN|VN|Personenname|Name)\b", gl): return False
    g = re.sub(r"\[.*?\]|['‘’\"]", " ", gl).replace("(", "").replace(")", "")
    w = re.findall(r"[^\W\d_][\w-]*", g)
    if not w: return True
    return w[0] not in ("der", "die", "das", "ein", "eine", "sich") and w[0][0].isupper()

def stem_type(stem):
    """rough PIE stem class from NIL's reconstructed stem"""
    s = re.sub(r"[\s*()?]", "", stem).rstrip("-").lower()
    s = unicodedata.normalize("NFC", "".join(ch for ch in unicodedata.normalize("NFD", s) if ch not in "\u0301\u0300"))
    s = s.replace("ₒ", "o").replace("ₑ", "e")
    rules = [(r"(m[eo]n|mn̥|mn)$", "men"), (r"n̥t$", "nt-stem"), (r"n̥to$", "nt-o"), (r"(i̯o|ii̯o)$", "io-stem"),
             (r"(n̥|[eo]n)$", "n-stem"), (r"(r̥|r)/(n̥|n)$|r/n$", "r/n"), (r"(e|o)s$", "s-stem"),
             (r"(tlo|tro|dʰlo|dʰro|tlom|trom)$", "tro/tlo"), (r"to$", "to"), (r"[^aeiouāēīōū]o$|o$", "o-stem"),
             (r"u$", "u-stem"), (r"i$", "i-stem"), (r"(eh₂|ah₂|h₂)$", "eh2")]
    if re.search(r"i̯o/(e|a)h₂$", s): return "io/ieh2"
    if re.search(r"/(e|a)h₂$", s): return "o/eh2"          # NIL lists o- and eh2-forms together
    for pat, name in rules:
        if re.search(pat, s): return name
    return "root/other"

def candidates(a):
    r = pd.read_csv(a.nil_source, dtype=str, keep_default_na=False)
    r[["lang", "unc"]] = r.reflex_lang.apply(lambda s: pd.Series(norm_lang(s)))
    for c in ("root", "stem", "reflex"): r[c] = r[c].map(fixsub)
    r["g"] = r.reflex_gender_case.map(genders)
    r["key"] = r.nil_index + " | " + r.stem.str.strip()
    r["ok"] = r.reflex.map(simplex) & r.reflex_gloss.map(nounish)
    rows = []
    for key, grp in r.groupby("key", sort=False):
        oir = grp[grp.lang.isin(OIR) & grp.ok & grp.g.str.contains("N")]
        if oir.empty: continue
        def fmt(sub): return "; ".join(f"{x.lang} {x.reflex} {x.g or '?'}" for x in sub.itertuples())
        brit = grp[grp.lang.isin(BRIT) & grp.ok]
        brit_g = Counter(c for g in brit.g for c in g if c in "MF")
        mir = grp[grp.lang.isin(MIR)]; nir = grp[grp.lang.isin(NIR)]
        other = grp[grp.lang.map(BRANCH).fillna("") != ""]
        votes = Counter()
        for b, gb in other.groupby(other.lang.map(BRANCH)):
            gs = [c for g in gb.g for c in g if c in "MFNC"]
            if gs: votes[b] = Counter(gs).most_common(1)[0][0]
        for gloss, same in oir.groupby("reflex_gloss", sort=False):   # spelling variants (áu/ó, teg/tech) = one noun
            x = next(same.itertuples())
            rows.append({
                "formation": key, "root": x.root, "pie_stem": x.stem.strip(), "stem_type": stem_type(x.stem),
                "oir": x.reflex, "oir_variants": ", ".join(same.reflex.iloc[1:]), "oir_gender_nil": "/".join(dict.fromkeys(same.g)),
                "oir_gloss": gloss, "oir_uncertain": x.unc,
                "brit_reflexes": fmt(brit),
                "brit_gender": (brit_g.most_common(1)[0][0] if len(brit_g) == 1 or
                                (brit_g and brit_g.most_common(2)[0][1] > brit_g.most_common(2)[-1][1]) else
                                ("split" if brit_g else "")),
                "mir_nil": fmt(mir), "nir_nil": fmt(nir),
                "other_branches": "; ".join(f"{b} {g}" for b, g in sorted(votes.items())),
                # to fill in by hand
                "mir_gender": "", "nir_form": "", "nir_gender": "", "brit_gender_checked": "", "sem_class": "", "fill_status": "",
                "notes": ""})
    df = pd.DataFrame(rows)
    # draft values (Claude, from memory, NOT checked against dictionaries): annotations/celtic/draft_fill.tsv
    if os.path.exists(a.drafts):
        dr = pd.read_csv(a.drafts, sep="\t", dtype=str, keep_default_na=False, comment="#").set_index("oir")
        for i, row in df.iterrows():
            if row.oir not in dr.index: continue
            d = dr.loc[row.oir]
            for col in ("nir_form", "nir_gender", "brit_gender_checked", "sem_class"):
                if d[col]: df.at[i, col] = d[col]
            if d.nir_gender or d.brit_gender_checked:
                df.at[i, "fill_status"] = "draft"
            if d.note: df.at[i, "notes"] = "draft: " + d.note
    os.makedirs(a.out, exist_ok=True)
    df.to_csv(os.path.join(a.out, "celtic_neuter_candidates.tsv"), sep="\t", index=False)
    readme = pd.DataFrame({"README": [
        "One row per Old Irish noun that NIL marks neuter (simplex, noun gloss), from code/celtic_neuter.py.",
        "Filled automatically: PIE stem and rough stem type, the Old Irish form and gloss, Brittonic reflexes "
        "(Middle Welsh mkymr., Breton bret., Cornish korn. ...) with NIL genders, any Middle / Modern Irish "
        "reflex NIL lists, and one gender vote per other branch.",
        "Fill in: mir_gender = M or F (or N if still neuter, MF if variable) for the Middle Irish word, from eDIL "
        "(dil.ie). nir_gender = M or F in Modern Irish (focloir.ie / Ó Dónaill / Dinneen); leave blank if the "
        "word did not survive.",
        "brit_gender_checked = M or F if you confirm or correct NIL's Brittonic gender (leave blank to use NIL's).",
        "sem_class = optional free label (e.g. body, place, substance, abstract, artifact) for a breakdown by meaning.",
        "Values marked fill_status = 'draft' were pre-filled by Claude from memory (annotations/celtic/draft_fill.tsv) "
        "and are UNVERIFIED: check each against the dictionary, correct it, and change fill_status to 'checked'. "
        "'stats --checked_only' ignores rows that are still drafts. A '?' after a gender marks a low-confidence draft.",
        "sem_class drafts: VN = verbal/action noun; the others are rough meaning classes.",
        "Spelling variants of one Old Irish noun (same formation and gloss) share one row; see oir_variants.",
        "Then run: python code/celtic_neuter.py stats",
        "Rows with brit_gender 'split' have Brittonic reflexes of both genders; check by hand."]})
    xl = os.path.join(a.out, "celtic_neuter_review.xlsx")
    with pd.ExcelWriter(xl) as w:
        readme.to_excel(w, sheet_name="README", index=False)
        df.to_excel(w, sheet_name="Old Irish neuters", index=False)
    both = df[df.brit_gender.isin(["M", "F"])]
    print(f"Old Irish neuter nouns in NIL: {len(df)}  (formations: {df.formation.nunique()})")
    print(f"  with a Brittonic reflex of known gender: {len(both)}  "
          f"(M {sum(both.brit_gender == 'M')}, F {sum(both.brit_gender == 'F')}); split: {sum(df.brit_gender == 'split')}")
    print(f"  with a Middle/Modern Irish reflex in NIL: {sum((df.mir_nil != '') | (df.nir_nil != ''))}")
    print("  stem types:", dict(Counter(df.stem_type).most_common()))
    print(f"wrote {xl}")

def stats(a):
    import numpy as np
    from scipy.stats import fisher_exact
    df = pd.read_excel(a.sheet, sheet_name="Old Irish neuters", dtype=str).fillna("")
    if "fill_status" in df:
        n_draft = sum(df.fill_status.str.strip() == "draft")   # 'auto-checked' (celtic_lookup.py) and 'checked' count as verified
        if a.checked_only: df = df[df.fill_status.str.strip() != "draft"]
        print(f"rows still marked draft (unverified): {n_draft}" + ("  -> excluded" if a.checked_only else "  -> included; use --checked_only to drop them"))
    for col in ("brit_gender_checked", "mir_gender", "nir_gender"): df[col] = df[col].str.replace("?", "", regex=False)
    df["brit"] = df.brit_gender_checked.where(df.brit_gender_checked.str.strip() != "", df.brit_gender).str.strip().str.upper()
    # Irish outcome: Middle Irish if it has already chosen M or F, else Modern Irish
    mir = df.mir_gender.str.strip().str.upper(); nir = df.nir_gender.str.strip().str.upper()
    df["irish"] = np.where(mir.isin(["M", "F"]), mir, np.where(nir.isin(["M", "F"]), nir, ""))
    d = df[df.brit.isin(["M", "F"]) & df.irish.isin(["M", "F"])].copy()
    print(f"usable pairs (Irish and Brittonic both M/F): {len(d)} of {len(df)} rows")
    if len(d) < 5: sys.exit("too few filled rows yet: fill mir_gender / nir_gender in the review sheet")
    def report(sub, label):
        t = pd.crosstab(sub.irish, sub.brit).reindex(index=["M", "F"], columns=["M", "F"], fill_value=0)
        n = t.values.sum(); agree = (t.loc["M", "M"] + t.loc["F", "F"]) / n
        pi, pb = t.sum(axis=1) / n, t.sum(axis=0) / n
        chance = pi["M"] * pb["M"] + pi["F"] * pb["F"]
        kappa = (agree - chance) / (1 - chance) if chance < 1 else float("nan")
        p_f = fisher_exact(t.values, alternative="greater")[1] if (t.values.sum(0) > 0).all() and (t.values.sum(1) > 0).all() else float("nan")
        rng = np.random.default_rng(0); ir = sub.irish.values; br = sub.brit.values
        perm = np.mean([np.mean(rng.permutation(ir) == br) >= agree for _ in range(10000)])
        print(f"\n{label}: n = {n}   agreement {agree:.2f}  chance {chance:.2f}  kappa {kappa:+.2f}  "
              f"Fisher p (one-sided) {p_f:.3f}  permutation p {perm:.3f}")
        print(t.rename_axis(index="Irish \\ Brittonic").to_string())
    report(d, "All Old Irish neuters")
    for col in ("stem_type", "sem_class"):
        for v, sub in d.groupby(col):
            if v and len(sub) >= 8: report(sub, f"{col} = {v}")
    out = os.path.join(os.path.dirname(a.sheet), "celtic_neuter_pairs.tsv")
    d.to_csv(out, sep="\t", index=False); print(f"\nwrote {out}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("candidates"); c.add_argument("--nil_source", default=DEFAULT_NIL); c.add_argument("--out", default=OUT)
    c.add_argument("--drafts", default=os.path.join(here, "annotations", "celtic", "draft_fill.tsv"))
    s = sp.add_parser("stats"); s.add_argument("--sheet", default=os.path.join(OUT, "celtic_neuter_review.xlsx"))
    s.add_argument("--checked_only", action="store_true", help="ignore rows whose fill_status is still 'draft'")
    a = ap.parse_args()
    candidates(a) if a.cmd == "candidates" else stats(a)
