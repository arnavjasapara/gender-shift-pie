#!/usr/bin/env bash
# Per-word form vs. meaning gender scores for Sanskrit, Greek and Latin (results/scores/).
# Needs the prepared data and models from reproduce/sanskrit.sh, greek.sh and latin.sh.  ~5 min.
. "$(dirname "$0")/_common.sh"
mkdir -p $R/scores
need $W/data_sa_clean $W/models_sa $W/data_grc_clean $W/models_grc $W/data_la_clean $W/models_la
run "$PY" code/score_table.py $W/data_sa_clean  $W/models_sa  sa  $R/scores/sanskrit_gender_scores.tsv --sexscore $R/out_sexscore/sanskrit.tsv
run "$PY" code/score_table.py $W/data_grc_clean $W/models_grc grc $R/scores/greek_gender_scores.tsv    --sexscore $R/out_sexscore/greek.tsv
run "$PY" code/score_table.py $W/data_la_clean  $W/models_la  la  $R/scores/latin_gender_scores.tsv    --sexscore $R/out_sexscore/latin.tsv
