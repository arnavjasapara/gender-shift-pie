#!/usr/bin/env bash
# Ancient Greek (GLAUx, texts before 300 BC), with prose-only and no-Aristotle/Hippocrates checks.  ~1-2 h.
. "$(dirname "$0")/_common.sh"
G=$C/glaux; need $G/metadata.txt $G/xml
: > "$R/logs/twoway_grc.log"; : > "$R/logs/sweep_grc.log"
run "$PY" code/prep_glaux.py $G $W/data_grc --before -300
run "$PY" code/prep_glaux.py $G $W/data_grc_prose --before -300 --prose_only
run "$PY" code/prep_glaux.py $G $W/data_grc_noAH --before -300 --exclude_author "Aristoteles et Corpus Aristotelicum" "Hippocrates et Corpus Hippocraticum"
for v in grc grc_prose grc_noAH; do
  run "$PY" code/clean_lexicon.py $W/data_$v $W/data_${v}_clean
  run "$PY" code/greek_decl2.py $W/data_${v}_clean      # 2nd-declension groups for the -os tests
done
run "$PY" code/train.py $W/data_grc $W/models_grc --seeds 1 2 3
run "$PY" code/train.py $W/data_grc_prose $W/models_grc_prose --seeds 1 2 3 --only lemma_nosw
run "$PY" code/train.py $W/data_grc_noAH $W/models_grc_noAH --seeds 1 2 3 --only lemma_nosw
run "$PY" code/analyze.py $W/data_grc_clean $W/models_grc $R/out_grc --minfreq 300 --labeled_only --opaque_class=-ος --opaque_genders MF --opaque_minfreq 50 --domain_minfreq 100 --perms 1000 > $R/logs/an_grc.log
run "$PY" code/axes.py $W/data_grc_clean $W/models_grc $A/pairs/grc.tsv $R/out_axes/grc.tsv --minfreq 300 --labeled_only --perms 2000 --save_proj $R/out_axes/grc_proj.tsv --configs lemma_nosw lemma_sw > $R/logs/ax_grc.log
run "$PY" code/axes.py $W/data_grc_prose_clean $W/models_grc_prose $A/pairs/grc.tsv $R/out_axes/grc_prose.tsv --minfreq 250 --labeled_only --perms 2000 --save_proj $R/out_axes/grc_prose_proj.tsv --configs lemma_nosw > $R/logs/ax_grc_prose.log
run "$PY" code/axes.py $W/data_grc_noAH_clean $W/models_grc_noAH $A/pairs/grc.tsv $R/out_axes/grc_noAH.tsv --minfreq 200 --labeled_only --perms 2000 --save_proj $R/out_axes/grc_noAH_proj.tsv --configs lemma_nosw > $R/logs/ax_grc_noAH.log
for v in "grc 300" "grc_prose 250" "grc_noAH 200"; do
  set -- $v; D=$W/data_$1_clean; M=$W/models_$1
  tw twoway_grc.log $D $M $2 1 M F
  tw twoway_grc.log $D $M $2 1 N MF
  tw twoway_grc.log $D $M 50 1 M2 N2 --groups $D/decl2.tsv --lang grc          # -os masc vs -on neut
  tw twoway_grc.log $D $M 30 1 M2 F2 --groups $D/decl2.tsv --lang grc          # -os masc vs -os fem
  tw twoway_grc.log $D $M 30 1 M2 F2 --groups $D/decl2_noodos.tsv --lang grc   # same, compounds of hodos removed
  run "$PY" code/abstract_deriv.py $R/out_axes/$1_proj.tsv $D/nouns.tsv grc > $R/logs/deriv_$1.log
done
run "$PY" code/sexscore.py $A/pairs/grc.tsv $W/models_grc $W/data_grc_clean $R/out_sexscore/greek.tsv 50
run "$PY" code/sexscore.py $A/pairs/grc.tsv $W/models_grc_noAH $W/data_grc_noAH_clean $R/out_sexscore/greek_noAH.tsv 40
run "$PY" code/axis_null.py $W/data_grc_clean $W/models_grc $A/pairs/grc.tsv --minfreq 300 --labeled_only --n_null 500 > $R/logs/nl_grc.log
run "$PY" code/offsets.py $A/pairs/grc.tsv $W/models_grc > $R/logs/offsets_grc.log
sweep sweep_grc.log $W/data_grc_clean $W/models_grc 1 100 150 200 300 450
echo "Greek done."
