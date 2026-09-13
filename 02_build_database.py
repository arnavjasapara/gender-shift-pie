"""
02 — Reassemble the 80 GreLa parts into a single DuckDB database.

Parts are concatenated in order. With --cleanup each part is deleted immediately
after being written, which keeps peak disk usage near 8 GB instead of 16 GB.
"""

import argparse
import glob
import os

IN_DIR = "grela_data"
DB_PATH = "grela.duckdb"


def main(cleanup: bool):
    parts = sorted(glob.glob(f"{IN_DIR}/grela_v0.6.duckdb.part*"))
    if not parts:
        raise SystemExit(f"no parts found in {IN_DIR}/ — run 01_download_grela.py first")

    print(f"joining {len(parts)} parts"
          f"{' (deleting each as merged)' if cleanup else ''}...")

    with open(DB_PATH, "wb") as out:
        for p in parts:
            with open(p, "rb") as f:
                out.write(f.read())
            if cleanup:
                os.remove(p)

    size = os.path.getsize(DB_PATH) / 1e9
    print(f"rebuilt {DB_PATH} — {size:.2f} GB")

    # sanity check: can DuckDB open it?
    import duckdb
    con = duckdb.connect(DB_PATH, read_only=True)
    tables = con.execute("SHOW TABLES").fetchdf()["name"].tolist()
    print("tables:", tables)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cleanup", action="store_true",
                    help="delete each part after merging (saves ~8 GB peak disk)")
    main(ap.parse_args().cleanup)
