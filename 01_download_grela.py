"""
01 — Download the GreLa v0.6 corpus from Zenodo.

GreLa is distributed as 80 chunks of a DuckDB database (~8 GB total).
This script is resumable: rerun it and it skips parts already downloaded.

Zenodo record: https://zenodo.org/records/17866143
"""

import os
import requests

RECORD = "17866143"
OUT_DIR = "grela_data"
MIN_PART_SIZE = 100_000_000   # a complete part is ~105 MB (last one is smaller)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    meta = requests.get(f"https://zenodo.org/api/records/{RECORD}").json()
    parts = sorted(
        (f["key"], f["links"]["self"])
        for f in meta["files"]
        if ".duckdb.part" in f["key"]
    )
    print(f"{len(parts)} parts listed in the Zenodo record")

    for i, (key, url) in enumerate(parts):
        dest = os.path.join(OUT_DIR, os.path.basename(key))
        is_last = (i == len(parts) - 1)

        if os.path.exists(dest) and (is_last or os.path.getsize(dest) >= MIN_PART_SIZE):
            print(f"  have {key}")
            continue

        print(f"  downloading {key}")
        with requests.get(url, stream=True) as r:
            r.raise_for_status()
            with open(dest, "wb") as fh:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    fh.write(chunk)

    total = sum(
        os.path.getsize(os.path.join(OUT_DIR, f))
        for f in os.listdir(OUT_DIR)
    )
    print(f"done — {total / 1e9:.2f} GB in {OUT_DIR}/")


if __name__ == "__main__":
    main()
