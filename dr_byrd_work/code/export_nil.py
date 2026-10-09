r"""Export the NIL (Nomina im Indogermanischen Lexikon) data from a local DERBi PIE MySQL database
into UTF-8 TSV files, for the inherited-word gender study.

Writes to dr_byrd_work/private/nil/ (git-ignored: NIL is a published reference work, so the
export stays local and is not pushed):
  nil_formations.tsv   rt_ref_link rows with ref_id = 'nil'  (one row per NIL entry: reconstructed shape, gloss)
  nil_reflexes.tsv     lex_ref_link rows with ref_id = 'nil'  (every reflex, all languages)
  nil_linked_lemmas.tsv  lex_master rows for reflexes that are linked to a DERBi lemma (gender, pos, stem)
and prints a short check (row counts per language, any '?' damage in the formation column).

Usage (PowerShell, from the dr_byrd_work folder):
  python code/export_nil.py --list                      # show the databases, to find DERBi's name
  python code/export_nil.py --db <database_name>        # export; asks for the MySQL password
  python code/export_nil.py --js ..\..\DERBi_PIE\DERBi-PIE-web\core\db.js   # read the login from the app's db.js
  python code/export_nil.py --env ..\..\DERBi_PIE\.env   # or: take host/user/password/database from
                                                        # the DERBi web app's .env (nothing is printed)
Options: --user (default root), --host (default localhost), --port (default 3306).
Needs:   python -m pip install mysql-connector-python
"""
import argparse, csv, getpass, os, sys
from collections import Counter

ap = argparse.ArgumentParser()
ap.add_argument("--db"); ap.add_argument("--user", default="root")
ap.add_argument("--host", default="localhost"); ap.add_argument("--port", type=int, default=3306)
ap.add_argument("--list", action="store_true", help="list databases and exit")
ap.add_argument("--js", help="read host/user/password/database from the web app's db.js (e.g. DERBi-PIE-web/core/db.js)")
ap.add_argument("--env", help="read DB host/user/password/name from a .env file (e.g. DERBi_PIE/.env)")
ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "private", "nil"))
a = ap.parse_args()

try:
    import mysql.connector
except ImportError:
    sys.exit("mysql.connector is missing. Run:  python -m pip install mysql-connector-python")

pw = None
if a.env:
    env = {}
    for line in open(a.env, encoding="utf-8-sig"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); env[k.strip().upper()] = v.strip().strip('"').strip("'")
    pick = lambda *keys: next((env[k] for k in keys if env.get(k)), None)
    a.host = pick("DB_HOST", "MYSQL_HOST", "DATABASE_HOST") or a.host
    a.port = int(pick("DB_PORT", "MYSQL_PORT") or a.port)
    a.user = pick("DB_USER", "DB_USERNAME", "MYSQL_USER", "DATABASE_USER") or a.user
    pw = pick("DB_PASSWORD", "DB_PASS", "MYSQL_PASSWORD", "MYSQL_PWD", "DATABASE_PASSWORD")
    a.db = a.db or pick("DB_NAME", "DB_DATABASE", "MYSQL_DATABASE", "DATABASE_NAME", "DB_SCHEMA")
    found = [k for k in env if any(t in k for t in ("DB", "MYSQL", "DATABASE"))]
    print(f"read {a.env}: user={a.user} host={a.host} database={a.db or '?'} "
          f"password={'found' if pw else 'NOT found'}   (DB-related keys present: {', '.join(found) or 'none'})")
if a.js:
    import re
    src = open(a.js, encoding="utf-8-sig").read()
    vals = dict(re.findall(r"""\b(host|user|password|database|port)\s*:\s*['"`]([^'"`]*)['"`]""", src))
    envref = re.findall(r"\b(host|user|password|database)\s*:\s*process\.env\.(\w+)", src)
    a.host = vals.get("host", a.host); a.user = vals.get("user", a.user)
    a.db = a.db or vals.get("database"); a.port = int(vals.get("port", a.port))
    if "password" in vals: pw = vals["password"]
    print(f"read {a.js}: user={a.user} host={a.host} database={a.db or '?'} "
          f"password={'found' if 'password' in vals else 'NOT found'}"
          + (f"   (uses environment variables: {', '.join(k + '=' + v for k, v in envref)})" if envref else ""))
if pw is None:
    pw = getpass.getpass(f"MySQL password for {a.user}@{a.host}: ")
con = mysql.connector.connect(host=a.host, port=a.port, user=a.user, password=pw,
                              database=a.db, charset="utf8mb4", collation="utf8mb4_unicode_ci")
cur = con.cursor()

if a.list or not a.db:
    cur.execute("SHOW DATABASES")
    print("Databases:", ", ".join(r[0] for r in cur.fetchall()))
    print("Re-run with --db <name> (the one that has rt_ref_link and lex_ref_link).")
    sys.exit(0)

os.makedirs(a.out, exist_ok=True)
def dump(sql, fname, params=()):
    cur.execute(sql, params)
    cols = [d[0] for d in cur.description]; rows = cur.fetchall()
    path = os.path.join(a.out, fname)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow(["" if v is None else (v.decode("utf-8") if isinstance(v, (bytes, bytearray)) else v) for v in r])
    print(f"wrote {len(rows):>6,} rows -> {os.path.normpath(path)}")
    return cols, rows

dump("SELECT * FROM rt_ref_link WHERE ref_id = 'nil' ORDER BY rt_ref_link_id", "nil_formations.tsv")
cols, rows = dump("SELECT * FROM lex_ref_link WHERE ref_id = 'nil' ORDER BY lex_ref_link_id", "nil_reflexes.tsv")

# lemmas the NIL reflexes are linked to (gender, pos, stem live in lex_master)
wi, wl = cols.index("word_id"), cols.index("word_lang")
ids = sorted({int(r[wi]) for r in rows if r[wi] not in (None, "", 0)})
if ids:
    cur.execute("SHOW COLUMNS FROM lex_master")
    have = [c[0] for c in cur.fetchall()]
    want = [c for c in ["lemma_id", "lang", "lemma", "lemma_translit", "pos", "gender", "stem", "gloss"] if c in have]
    marks = ",".join(["%s"] * len(ids))
    dump(f"SELECT {', '.join(want)} FROM lex_master WHERE lemma_id IN ({marks})", "nil_linked_lemmas.tsv", ids)

# quick checks
li = cols.index("lang"); ci = cols.index("category") if "category" in cols else None
print("\nNIL reflexes per language (top 12):", dict(Counter(r[li] for r in rows).most_common(12)))
tgt = [r for r in rows if r[li] in ("Gk.", "Lat.", "Skt.", "Ved.")]
print(f"Greek/Latin/Sanskrit/Vedic reflexes: {len(tgt):,}")
if ci is not None:
    bad = sum(1 for r in tgt if r[ci] and "??" in str(r[ci]))
    print(f"formation ('category') values containing '??': {bad} of {len(tgt)}"
          + ("  <- damaged in the database itself" if bad else "  (clean)"))
con.close()
