#!/usr/bin/env bash
# German (UD German-HDT; case kept so Unternehmen != unternehmen).  ~1-2 h.
. "$(dirname "$0")/_common.sh"
need $C/UD_German-HDT
: > "$R/logs/twoway_de.log"; : > "$R/logs/sweep_de.log"
run "$PY" code/prep_ud.py de $W/data_de_cs $C/UD_German-HDT/*.conllu
run "$PY" code/clean_lexicon.py $W/data_de_cs $W/data_de_cs_clean
run "$PY" code/train.py $W/data_de_cs $W/models_de_cs --seeds 1 2 3
run "$PY" code/analyze.py $W/data_de_cs_clean $W/models_de_cs $R/out_de_cs --minfreq 300 --opaque_class=-C --opaque_genders MFN --domain_minfreq 50 --perms 1000 > $R/logs/an_de_cs.log
run "$PY" code/axes.py $W/data_de_cs_clean $W/models_de_cs $A/pairs/de_cs.tsv $R/out_axes/de_cs.tsv --minfreq 300 --labeled_only --perms 2000 --save_proj $R/out_axes/de_cs_proj.tsv > $R/logs/ax_de_cs.log
run "$PY" code/sexscore.py $A/pairs/de_cs.tsv $W/models_de_cs $W/data_de_cs_clean $R/out_sexscore/german.tsv 30
tw twoway_de.log $W/data_de_cs_clean $W/models_de_cs 300 1 M F
tw twoway_de.log $W/data_de_cs_clean $W/models_de_cs 300 1 N MF
run "$PY" code/abstract_deriv.py $R/out_axes/de_cs_proj.tsv $W/data_de_cs_clean/nouns.tsv de > $R/logs/deriv_de.log
sweep sweep_de.log $W/data_de_cs_clean $W/models_de_cs 1 150 200 300 450 600
# size checks: cut to Russian size (1.2M) and to Spanish size (0.85M); then calibrations
run "$PY" code/subsample.py $W/data_de_cs_clean $W/data_de_cs_1m2 --tokens 1212186
run "$PY" code/train.py $W/data_de_cs_1m2 $W/models_de_cs_1m2 --seeds 1 2 3 --only lemma_sw lemma_nosw
run "$PY" code/analyze.py $W/data_de_cs_1m2 $W/models_de_cs_1m2 $R/out_de_cs_1m2 --minfreq 130 --opaque_class=-C --opaque_genders MFN --opaque_minfreq 130 --perms 300 > $R/logs/an_de_cs_1m2.log
run "$PY" code/subsample.py $W/data_de_cs_clean $W/data_de_085 --tokens 854000
run "$PY" code/train.py $W/data_de_085 $W/models_de_085 --seeds 1 2 3 --only lemma_nosw
tw twoway_de.log $W/data_de_085 $W/models_de_085 88 1 M F
tw twoway_de.log $W/data_de_085 $W/models_de_085 88 1 N MF
run "$PY" code/plant_suffix.py $W/data_de_cs_clean $R/plant_de_cs --minfreq 300 > $R/logs/plant_de.log
run "$PY" code/power_curve.py $W/data_de_cs_clean $W/models_de_cs/lemma_nosw_s1.model $R/out_power/power_de_cs.tsv --minfreq 300 --domains artifact communication > $R/logs/power_de.log
echo "German done."
