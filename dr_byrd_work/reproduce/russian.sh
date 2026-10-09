#!/usr/bin/env bash
# Russian (UD Russian-SynTagRus; animacy from the treebank, no WordNet domains).  ~1 h.
. "$(dirname "$0")/_common.sh"
need $C/UD_Russian-SynTagRus
: > "$R/logs/twoway_ru.log"; : > "$R/logs/sweep_ru.log"
run "$PY" code/prep_ud.py ru $W/data_ru $C/UD_Russian-SynTagRus/*.conllu
run "$PY" code/clean_lexicon.py $W/data_ru $W/data_ru_clean
run "$PY" code/train.py $W/data_ru $W/models_ru --seeds 1 2 3
run "$PY" code/analyze.py $W/data_ru_clean $W/models_ru $R/out_ru_clean --minfreq 130 --opaque_class=-ь --opaque_genders MF --opaque_minfreq 30 --domain_minfreq 30 --perms 1000 > $R/logs/an_ru_clean.log
run "$PY" code/axes.py $W/data_ru_clean $W/models_ru $A/pairs/ru.tsv $R/out_axes/ru_clean.tsv --minfreq 130 --no_abstract --perms 2000 > $R/logs/ax_ru_clean.log
run "$PY" code/sexscore.py $A/pairs/ru.tsv $W/models_ru $W/data_ru_clean $R/out_sexscore/russian.tsv 20
tw twoway_ru.log $W/data_ru_clean $W/models_ru 130 0 M F
tw twoway_ru.log $W/data_ru_clean $W/models_ru 130 0 N MF
sweep sweep_ru.log $W/data_ru_clean $W/models_ru 0 65 90 130 200 260
run "$PY" code/plant_suffix.py $W/data_ru_clean $R/plant_ru_clean --minfreq 130 > $R/logs/plant_ru.log
echo "Russian done."
