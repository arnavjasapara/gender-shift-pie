#!/usr/bin/env bash
# Sanskrit (DCS): main analysis, no-epics genre check, size checks, calibrations.  ~2-3 h on a laptop.
. "$(dirname "$0")/_common.sh"
DCS=$C/dcs/dcs/data/conllu; need "$DCS" "$DCS/lookup/dictionary.csv"
: > "$R/logs/twoway_sa.log"; : > "$R/logs/sweep_sa.log"

# --- main corpus
run "$PY" code/prep.py "$DCS" $W/data_sa
run "$PY" code/clean_lexicon.py $W/data_sa $W/data_sa_clean --dcs_dict "$DCS/lookup/dictionary.csv"
run "$PY" code/train.py $W/data_sa $W/models_sa --seeds 1 2 3
run "$PY" code/analyze.py $W/data_sa_clean $W/models_sa $R/out_sa_clean --minfreq 500 --labeled_only --wordlist $A/knife_dict.tsv --perms 1000 > $R/logs/an_sa_clean.log
run "$PY" code/axes.py $W/data_sa_clean $W/models_sa $A/pairs/sa.tsv $R/out_axes/sa_clean.tsv --minfreq 500 --labeled_only --perms 2000 --save_proj $R/out_axes/sa_clean_proj.tsv > $R/logs/ax_sa_clean.log
run "$PY" code/axis_null.py $W/data_sa_clean $W/models_sa $A/pairs/sa.tsv --minfreq 500 --labeled_only --n_null 500 > $R/logs/nl_sa_clean.log
run "$PY" code/sexscore.py $A/pairs/sa.tsv $W/models_sa $W/data_sa_clean $R/out_sexscore/sanskrit.tsv 50
tw twoway_sa.log $W/data_sa_clean $W/models_sa 500 1 M F
tw twoway_sa.log $W/data_sa_clean $W/models_sa 500 1 N MF
tw twoway_sa.log $W/data_sa_clean $W/models_sa 500 1 M N --stem=-a
run "$PY" code/abstract_deriv.py $R/out_axes/sa_clean_proj.tsv $W/data_sa_clean/nouns.tsv sa > $R/logs/deriv_sa.log
sweep sweep_sa.log $W/data_sa_clean $W/models_sa 1 250 350 500 750 1000

# --- genre check: without the epics (Mahabharata, its appendix the Harivamsa, Ramayana)
run "$PY" code/prep.py "$DCS" $W/data_sa_noepic "Mahābhārata,Rāmāyaṇa,Harivaṃśa"
run "$PY" code/clean_lexicon.py $W/data_sa_noepic $W/data_sa_noepic_clean --dcs_dict "$DCS/lookup/dictionary.csv"
run "$PY" code/train.py $W/data_sa_noepic $W/models_sa_noepic --seeds 1 2 3 --only lemma_nosw
run "$PY" code/analyze.py $W/data_sa_noepic_clean $W/models_sa_noepic $R/out_sa_noepic --minfreq 350 --labeled_only --perms 300 > $R/logs/an_sa_noepic.log
run "$PY" code/axes.py $W/data_sa_noepic_clean $W/models_sa_noepic $A/pairs/sa.tsv $R/out_axes/sa_noepic.tsv --minfreq 350 --labeled_only --perms 2000 --configs lemma_nosw --save_proj $R/out_axes/sa_noepic_proj.tsv > $R/logs/ax_sa_noepic.log
run "$PY" code/axis_null.py $W/data_sa_noepic_clean $W/models_sa_noepic $A/pairs/sa.tsv --minfreq 350 --labeled_only --n_null 500 > $R/logs/nl_sa_noepic.log
run "$PY" code/sexscore.py $A/pairs/sa.tsv $W/models_sa_noepic $W/data_sa_noepic_clean $R/out_sexscore/sanskrit_noepics.tsv 40
tw twoway_sa.log $W/data_sa_noepic_clean $W/models_sa_noepic 350 1 M F
tw twoway_sa.log $W/data_sa_noepic_clean $W/models_sa_noepic 350 1 N MF
tw twoway_sa.log $W/data_sa_noepic_clean $W/models_sa_noepic 350 1 M N --stem=-a
run "$PY" code/abstract_deriv.py $R/out_axes/sa_noepic_proj.tsv $W/data_sa_noepic_clean/nouns.tsv sa > $R/logs/deriv_sa_noepic.log

# --- size checks: cut to Russian size (1.2M) and to Spanish size (0.85M)
run "$PY" code/subsample.py $W/data_sa_clean $W/data_sa_1m2_clean --tokens 1212186
run "$PY" code/train.py $W/data_sa_1m2_clean $W/models_sa_1m2 --seeds 1 2 3 --only lemma_sw lemma_nosw
run "$PY" code/analyze.py $W/data_sa_1m2_clean $W/models_sa_1m2 $R/out_sa_1m2_clean --minfreq 130 --labeled_only --opaque_minfreq 130 --perms 300 > $R/logs/an_sa_1m2.log
run "$PY" code/subsample.py $W/data_sa_clean $W/data_sa_085 --tokens 854000
run "$PY" code/train.py $W/data_sa_085 $W/models_sa_085 --seeds 1 2 3 --only lemma_nosw
tw twoway_sa.log $W/data_sa_085 $W/models_sa_085 74 1 M F
tw twoway_sa.log $W/data_sa_085 $W/models_sa_085 74 1 N MF

# --- calibrations
run "$PY" code/plant_suffix.py $W/data_sa_clean $R/plant_sa_clean --minfreq 500 > $R/logs/plant_sa.log
run "$PY" code/power_curve.py $W/data_sa_clean $W/models_sa/lemma_nosw_s1.model $R/out_power/power_sa_clean.tsv --minfreq 500 --domains plant artifact substance food > $R/logs/power_sa.log
run "$PY" code/downsample.py $W/data_sa_clean $R/out_downsample_clean > $R/logs/downsample_sa.log
echo "Sanskrit done."
