#!/usr/bin/env bash
# Latin (LASLA + LiLa Latin WordNet), full corpus and prose-only genre check.  ~1 h.
. "$(dirname "$0")/_common.sh"
need $C/LASLA/conllup $C/LASLA/lemma_LiLaRef.tsv.gz $C/LatinWordnet-revision/lwn31.ttl
: > "$R/logs/twoway_la.log"; : > "$R/logs/sweep_la.log"
SRC="$C/LASLA/conllup $C/LASLA/lemma_LiLaRef.tsv.gz $C/LatinWordnet-revision/lwn31.ttl"
FIX="--overrides $A/latin/animacy_overrides.tsv --gender_fix $A/latin/gender_fixes.tsv"
run "$PY" code/prep_lasla.py $SRC $W/data_la $FIX
run "$PY" code/prep_lasla.py $SRC $W/data_la_prose --only prose $FIX
run "$PY" code/clean_lexicon.py $W/data_la $W/data_la_clean
run "$PY" code/clean_lexicon.py $W/data_la_prose $W/data_la_prose_clean
run "$PY" code/train.py $W/data_la $W/models_la --seeds 1 2 3
run "$PY" code/train.py $W/data_la_prose $W/models_la_prose --seeds 1 2 3 --only lemma_nosw
run "$PY" code/analyze.py $W/data_la_clean $W/models_la $R/out_la --minfreq 175 --labeled_only --opaque_class=O-us --opaque_genders MF --opaque_minfreq 10 --domain_minfreq 50 --perms 1000 > $R/logs/an_la.log
run "$PY" code/axes.py $W/data_la_clean $W/models_la $A/pairs/la.tsv $R/out_axes/la.tsv --minfreq 175 --labeled_only --perms 2000 --save_proj $R/out_axes/la_proj.tsv --configs lemma_nosw lemma_sw > $R/logs/ax_la.log
run "$PY" code/axes.py $W/data_la_prose_clean $W/models_la_prose $A/pairs/la.tsv $R/out_axes/la_prose.tsv --minfreq 123 --labeled_only --perms 2000 --save_proj $R/out_axes/la_prose_proj.tsv --configs lemma_nosw > $R/logs/ax_la_prose.log
run "$PY" code/axis_null.py $W/data_la_clean $W/models_la $A/pairs/la.tsv --minfreq 175 --labeled_only --n_null 500 > $R/logs/nl_la.log
run "$PY" code/offsets.py $A/pairs/la.tsv $W/models_la > $R/logs/offsets_la.log
run "$PY" code/sexscore.py $A/pairs/la.tsv $W/models_la $W/data_la_clean $R/out_sexscore/latin.tsv 30
run "$PY" code/sexscore.py $A/pairs/la.tsv $W/models_la_prose $W/data_la_prose_clean $R/out_sexscore/latin_prose.tsv 25
for v in "data_la_clean models_la 175 50 30" "data_la_prose_clean models_la_prose 123 35 22"; do
  set -- $v
  tw twoway_la.log $W/$1 $W/$2 $3 1 M F
  tw twoway_la.log $W/$1 $W/$2 $3 1 N MF
  tw twoway_la.log $W/$1 $W/$2 $4 1 M N --stem O-us,O-um          # 2nd declension -us vs -um
  tw twoway_la.log $W/$1 $W/$2 $5 1 N M --groups $A/latin/old_class_latin.tsv --lang la   # Romance old-neuter etymons
done
run "$PY" code/abstract_deriv.py $R/out_axes/la_proj.tsv $W/data_la_clean/nouns.tsv la > $R/logs/deriv_la.log
run "$PY" code/abstract_deriv.py $R/out_axes/la_prose_proj.tsv $W/data_la_prose_clean/nouns.tsv la > $R/logs/deriv_la_prose.log
sweep sweep_la.log $W/data_la_clean $W/models_la 1 100 130 175 250 350
# gender cross-check against Whitaker's Words (how latin/gender_fixes.tsv was found)
if [ -e $C/whitakers-words/DICTLINE.GEN ]; then
  run "$PY" code/whitaker_gender.py $C/whitakers-words/DICTLINE.GEN $W/data_la_clean/nouns.tsv $R/logs/latin_gender_check.tsv
fi
echo "Latin done."
