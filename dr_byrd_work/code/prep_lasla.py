"""
Step 1 (Latin): build lemma + surface corpora and the noun lexicon from the LASLA
corpus (CIRCSE/LASLA conllup: hand-verified lemma, gender, declension per token),
with semantic domains from the LiLa Latin WordNet (CIRCSE/LatinWordnet-revision,
lwn31.ttl), mapped to English WordNet lexicographer files via oewn:2024.

Output files match prep.py / prep_ud.py, so train.py, analyze.py, axes.py and
twoway.py run unchanged. Extra columns: decl (LASLA InflClass), wn_n_synsets.

Homographs: LASLA distinguishes true homographs by lemma index (OS 1 'mouth',
OS 2 'bone'); declension variants of one word (DOMVS 2nd/4th) share a lemma string
without index. Per lemma string, the most frequent LiLa ID keeps the plain lemma;
another ID is merged into it unless it has a different nonempty LASLA index or a
different dominant UPOS, in which case it becomes lemma~index (os~2) or lemma~POS.

Latin lemmas already carry no agreement gender (is, hic, ille, ipse, suus; adjectives
under the masculine citation form; participles under the verb), so no pronoun
collapsing is needed.

Usage: python prep_lasla.py <conllup_dir> <lemma_LiLaRef.tsv.gz> <lwn31.ttl> <out_dir>
          [--only prose|verse] [--exclude_author Cicero ...] [--overrides latin/animacy_overrides.tsv]
"""
import argparse, gzip, os, re
from collections import Counter, defaultdict

ap = argparse.ArgumentParser()
ap.add_argument("conllup"); ap.add_argument("liLaRef"); ap.add_argument("lwn"); ap.add_argument("out")
ap.add_argument("--only", choices=["prose", "verse"])
ap.add_argument("--exclude_author", nargs="*", default=[])
ap.add_argument("--gender_fix", help="lemma<TAB>gender: manual corrections of LASLA gender")
ap.add_argument("--overrides", help="lemma<TAB>person|animal|inanimate (manual animacy fixes)")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

VERSE_AUTH = {"Catullus", "Horatius", "Juvenalis", "Lucretius", "Ovidius", "Persius", "Plautus",
              "Propertius", "Tibullus", "Vergilius"}
SEN_TRAG = {"Agamemnon", "HerculesFurens", "HerculesOetaeus", "Medea", "Oedipus", "Phaedra",
            "Phoenissae", "Thyestes", "Troades"}
def is_verse(fn):
    auth, work = fn.split("_")[:2]
    return auth in VERSE_AUTH or (auth == "Seneca" and work in SEN_TRAG)

files = []
for fn in sorted(os.listdir(a.conllup)):
    if not fn.endswith(".conllup"): continue
    if fn.split("_")[0] in a.exclude_author: continue
    if a.only == "prose" and is_verse(fn): continue
    if a.only == "verse" and not is_verse(fn): continue
    files.append(fn)

GEN = {"Masc": "M", "Fem": "F", "Neut": "N"}
ID_RE = re.compile(r"^(lila(?:Ipo)?Lemma:\d+|null)$")

def tokens(fn):
    sent = []
    for line in open(os.path.join(a.conllup, fn), encoding="utf-8"):
        if line.startswith("#"): continue
        line = line.rstrip("\n")
        if not line:
            if sent: yield sent
            sent = []; continue
        c = line.split("\t")
        if not c[0].isdigit(): continue
        lid = next((x for x in c[10:] if ID_RE.match(x)), "null")
        sent.append((c[1].lower(), c[2].lower(), c[3], c[5], lid))
    if sent: yield sent

# ---- pass 1: lemma string -> LiLa IDs, with UPOS, for homograph resolution
id_tok = defaultdict(Counter); id_pos = defaultdict(Counter)
for fn in files:
    for sent in tokens(fn):
        for form, lemma, upos, feats, lid in sent:
            id_tok[lemma][lid] += 1; id_pos[(lemma, lid)][upos] += 1

lasla_index = defaultdict(set)
with gzip.open(a.liLaRef, "rt", encoding="utf-8") as f:
    next(f)
    for row in f:
        r = row.rstrip("\n").split("\t")
        if len(r) >= 7 and r[6].startswith("lemma/"):
            lasla_index["lilaLemma:" + r[6][6:]].add(r[2])

name = {}
for lemma, ids in id_tok.items():
    main, _ = ids.most_common(1)[0]
    mpos = id_pos[(lemma, main)].most_common(1)[0][0]
    midx = {i for i in lasla_index.get(main, set()) if i}
    for lid in ids:
        if lid == main or lid == "null": name[(lemma, lid)] = lemma; continue
        pos = id_pos[(lemma, lid)].most_common(1)[0][0]
        idx = {i for i in lasla_index.get(lid, set()) if i}
        if idx and idx != midx and not (idx & midx):
            name[(lemma, lid)] = f"{lemma}~{sorted(idx)[0]}"
        elif pos != mpos and not ({pos, mpos} <= {"NOUN", "PROPN"}) and not ({pos, mpos} <= {"NOUN", "ADJ"}):
            name[(lemma, lid)] = f"{lemma}~{pos.lower()}"
        else:
            name[(lemma, lid)] = lemma
split_log = sorted({v for v in name.values() if "~" in v})

# ---- pass 2: corpora + counts
lemma_freq = Counter(); noun_gender = defaultdict(Counter); decl = defaultdict(Counter)
form2lemma = Counter(); lid_of = defaultdict(Counter); ntok = 0
with open(os.path.join(a.out, "corpus_lemma.txt"), "w", encoding="utf-8") as fl, \
     open(os.path.join(a.out, "corpus_surface.txt"), "w", encoding="utf-8") as fs:
    for fn in files:
        for sent in tokens(fn):
            lem, sur = [], []
            for form, lemma, upos, feats, lid in sent:
                if upos in ("PUNCT", "SYM", "NUM", "X") or lemma in ("", "_"): continue
                L = name.get((lemma, lid), lemma)
                lem.append(L); sur.append(form); lemma_freq[L] += 1; ntok += 1
                if upos == "NOUN":
                    g = re.search(r"Gender=([^|]+)", feats)
                    gv = g.group(1) if g else ""
                    noun_gender[L][GEN.get(gv, "amb" if gv else "none")] += 1
                    d = re.search(r"InflClass=([^|]+)", feats)
                    if d: decl[L][d.group(1).replace("IndEur", "")] += 1
                    form2lemma[(form, L)] += 1; lid_of[L][lid] += 1
            if lem:
                fl.write(" ".join(lem) + "\n"); fs.write(" ".join(sur) + "\n")

# ---- stem class: declension + nominative ending
SUF = sorted(["tio", "sio", "io", "tas", "tudo", "tus", "do", "go", "or", "os", "us", "men", "mentum",
              "um", "en", "er", "ex", "ix", "x", "s", "al", "ar", "e", "o", "is", "es", "ns", "rs", "a",
              "ura", "ia", "ies", "u", "ma", "ns", "l", "r", "t", "c", "n"], key=len, reverse=True)
def stem_class(L, d):
    w = L.split("~")[0]
    end = next((s for s in SUF if w.endswith(s) and len(w) > len(s) + 1), "C")
    return f"{d}-{end}"

# ---- Latin WordNet -> lexicographer files
import wn
en = wn.Wordnet("oewn:2024")
txt = open(a.lwn, encoding="utf-8").read()
lwn = defaultdict(set)
for block in txt.split("\n\n"):
    if not block.startswith("wordnetLexicalEntry:"): continue
    cf = re.search(r"ontolex:canonicalForm\s+(lila(?:Ipo)?Lemma:\d+)", block)
    ev = re.search(r"ontolex:evokes\s+(.*?)[;.]\s*(?:\n|$)", block, flags=re.S)
    if cf and ev:
        for s in re.findall(r"wordnetSynset:(\d{8}-n)", ev.group(1)): lwn[cf.group(1)].add(s)
lexcache = {}
def lexfile(s):
    if s not in lexcache:
        try: lexcache[s] = en.synset("oewn-" + s).lexfile().replace("noun.", "")
        except Exception: lexcache[s] = ""
    return lexcache[s]
GFIX = {}
if a.gender_fix:
    for row in open(a.gender_fix, encoding="utf-8").read().splitlines()[1:]:
        if row.strip(): r = row.split("\t"); GFIX[r[0]] = r[1]
OVR = {}
if a.overrides:
    for row in open(a.overrides, encoding="utf-8").read().splitlines()[1:]:
        if row.strip(): k, v = row.split("\t"); OVR[k] = v
def supersense(L):
    """'Tops' synsets are ignored. Animate (person/animal) if those senses make up >= half of
    the remaining synsets; otherwise the most common inanimate lexfile. Then manual overrides."""
    lf = Counter()
    for lid in lid_of[L]:
        for s in sorted(lwn.get(lid, ())):   # sorted: deterministic tie-breaking between domains
            x = lexfile(s)
            if x: lf[x] += 1
    top = lf.most_common()
    desc = ",".join(f"{k}:{c}" for k, c in top[:5])
    real = Counter({k: c for k, c in lf.items() if k != "Tops"})
    tot = sum(real.values())
    anim = real["person"] + real["animal"]
    inan = [k for k, _ in real.most_common() if k not in ("person", "animal")]
    if tot and anim / tot >= 0.5:
        r = "person" if real["person"] >= real["animal"] else "animal"
    else:
        r = inan[0] if inan else ""
    o = OVR.get(L)
    if o == "inanimate" and r in ("person", "animal", ""):
        r = inan[0] if inan else "body"
    elif o in ("person", "animal"):
        r = o
    return r, tot, desc

with open(os.path.join(a.out, "nouns.tsv"), "w", encoding="utf-8") as f:
    f.write("lemma\tgender\tgender_purity\tfreq\tinfl_tokens\tstem_class\tdict_gender\tsupersense\tss_tokens\tdecl\tamb_share\tlexfiles\n")
    for L, gc in noun_gender.items():
        tot = sum(gc.values())
        single = {k: v for k, v in gc.items() if k in ("M", "F", "N")}
        if not single: continue
        g, n = max(single.items(), key=lambda kv: kv[1])
        if L in GFIX: g, n = GFIX[L], tot
        d = decl[L].most_common(1)[0][0] if decl[L] else "-"
        ss, nss, lfs = supersense(L)
        f.write(f"{L}\t{g}\t{n/tot:.3f}\t{lemma_freq[L]}\t{tot}\t{stem_class(L, d)}\t\t{ss}\t{nss}\t{d}\t{gc['amb']/tot:.3f}\t{lfs}\n")

with open(os.path.join(a.out, "form2lemma.tsv"), "w", encoding="utf-8") as f:
    f.write("form\tlemma\tcount\n")
    for (form, L), c in form2lemma.items(): f.write(f"{form}\t{L}\t{c}\n")
with open(os.path.join(a.out, "homograph_splits.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(split_log) + "\n")
print(f"files {len(files)}  tokens {ntok:,}  noun lemmas {len(noun_gender):,}  split homographs {len(split_log)}  "
      f"LWN-linked lemmas {len(lwn):,}")
