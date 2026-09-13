"""
03 — Extract the Latin subcorpus and train both embedding models.

Filters:
  grela_source = 'cc'   Corpus Corporum (the Latin half of GreLa)
  not_before  <= 400    classical through earlier late antiquity
  pos in NOUN/PROPN/ADJ

Two models are trained on the identical sentence set:
  word2vec  — no subword information; used for the SEMANTIC axis
  fastText  — character n-grams; used for the GRAMMATICAL axis

Rationale: Latin marks grammatical gender largely through endings, which
character n-grams capture well. For the semantic axis that same sensitivity
is a confound, so a model blind to orthography is preferred.
"""

import time

import duckdb
import pyarrow.parquet as pq
from gensim.models import FastText, Word2Vec

DB_PATH = "grela.duckdb"
PARQUET = "latin_400.parquet"
DATE_CAP = 400

VECTOR_SIZE = 100
WINDOW = 8
MIN_COUNT = 5      # see README: raising this starves the LiLa noun match rate
EPOCHS = 5
WORKERS = 4


def dump_tokens():
    con = duckdb.connect(DB_PATH, read_only=True)
    con.execute("SET memory_limit='9GB'")
    con.execute("SET threads=2")
    con.execute("SET preserve_insertion_order=false")

    print(f"dumping tokens (Latin, <= {DATE_CAP} CE)...")
    con.execute(f"""
      COPY (
        SELECT t.sentence_id, lower(t.lemma) AS lemma
        FROM tokens t
        JOIN works w USING (grela_id)
        WHERE w.grela_source = 'cc'
          AND w.not_before <= {DATE_CAP}
          AND t.pos IN ('NOUN','PROPN','ADJ')
          AND t.lemma IS NOT NULL
        ORDER BY t.sentence_id, t.token_id
      ) TO '{PARQUET}' (FORMAT parquet)
    """)
    print("dump complete")


def load_sentences():
    """Regroup the flat token stream into sentences.

    The query returns rows ordered by sentence, so a sentence boundary is
    simply a change of sentence_id. Grouping in Python rather than SQL keeps
    memory flat; a GROUP BY with list() over ~15M rows exhausts RAM.
    """
    pf = pq.ParquetFile(PARQUET)
    sentences, cur_id, cur = [], None, []
    for batch in pf.iter_batches(batch_size=200_000):
        ids = batch.column("sentence_id").to_pylist()
        lemmas = batch.column("lemma").to_pylist()
        for sid, lem in zip(ids, lemmas):
            if sid != cur_id:
                if cur:
                    sentences.append(cur)
                cur, cur_id = [], sid
            cur.append(lem)
    if cur:
        sentences.append(cur)

    n_tok = sum(len(s) for s in sentences)
    print(f"{len(sentences):,} sentences, {n_tok:,} tokens")
    return sentences


def train(model_cls, sentences, out_path, label):
    print(f"training {label}...")
    t0 = time.time()
    model = model_cls(
        sentences,
        vector_size=VECTOR_SIZE,
        window=WINDOW,
        min_count=MIN_COUNT,
        sg=1,
        epochs=EPOCHS,
        workers=WORKERS,
    )
    print(f"  {label}: {(time.time() - t0) / 60:.1f} min, vocab {len(model.wv):,}")
    model.save(out_path)
    print(f"  saved {out_path}")


if __name__ == "__main__":
    dump_tokens()
    sents = load_sentences()
    train(Word2Vec, sents, "latin_w2v_400.model", "word2vec (semantic)")
    train(FastText, sents, "latin_ft_400.model", "fastText (grammatical)")
