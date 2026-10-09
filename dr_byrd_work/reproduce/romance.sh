#!/usr/bin/env bash
# Spanish (UD AnCora + GSD) and Italian (UD ISDT + VIT + ParTUT + MarkIT).  ~1 h.
. "$(dirname "$0")/_common.sh"
need $C/UD_Spanish-AnCora $C/UD_Spanish-GSD $C/UD_Italian-ISDT $C/UD_Italian-MarkIT $C/UD_Italian-ParTUT $C/UD_Italian-VIT
: > "$R/logs/twoway_rom.log"; : > "$R/logs/sweep_rom.log"
run "$PY" code/prep_ud.py es $W/data_es $C/UD_Spanish-AnCora/*.conllu $C/UD_Spanish-GSD/*.conllu
# treebank order matters for sentence order (hence model training); this order reproduces results/
run "$PY" code/prep_ud.py it $W/data_it $C/UD_Italian-ISDT/*.conllu $C/UD_Italian-VIT/*.conllu $C/UD_Italian-ParTUT/*.conllu $C/UD_Italian-MarkIT/*.conllu
for L in es it; do
  run "$PY" code/clean_lexicon.py $W/data_$L $W/data_${L}_clean
  run "$PY" code/apply_overrides.py $W/data_${L}_clean $A/romance/animacy_overrides_$L.tsv   # hand-marked animates
  run "$PY" code/train.py $W/data_$L $W/models_$L --seeds 1 2 3
done
for L in es it; do
  # frequency floor (~95 per million tokens) and the thresholds for the sweep
  if [ $L = es ]; then MF=80; SW="40 60 80 120 160"; else MF=55; SW="30 40 55 80 110"; fi
  run "$PY" code/analyze.py $W/data_${L}_clean $W/models_$L $R/out_$L --minfreq $MF --labeled_only --opaque_class=-e --opaque_genders MF --opaque_minfreq 30 --domain_minfreq 30 --perms 1000 > $R/logs/an_$L.log
  run "$PY" code/axes.py $W/data_${L}_clean $W/models_$L $A/pairs/$L.tsv $R/out_axes/$L.tsv --minfreq $MF --labeled_only --perms 2000 --save_proj $R/out_axes/${L}_proj.tsv > $R/logs/ax_$L.log
  run "$PY" code/axis_null.py $W/data_${L}_clean $W/models_$L $A/pairs/$L.tsv --minfreq $MF --labeled_only --n_null 500 > $R/logs/nl_$L.log
  tw twoway_rom.log $W/data_${L}_clean $W/models_$L $MF 1 M F
  # Latin-source groups: old neuters vs old masculines among today's masculines
  tw twoway_rom.log $W/data_${L}_clean $W/models_$L $MF 1 N M --groups $A/romance/latin_source.tsv --lang $L
  sweep sweep_rom.log $W/data_${L}_clean $W/models_$L 1 $SW
  run "$PY" code/offsets.py $A/pairs/$L.tsv $W/models_$L > $R/logs/offsets_$L.log
done
run "$PY" code/sexscore.py $A/pairs/es.tsv $W/models_es $W/data_es_clean $R/out_sexscore/spanish.tsv 20
run "$PY" code/sexscore.py $A/pairs/it.tsv $W/models_it $W/data_it_clean $R/out_sexscore/italian.tsv 15
echo "Spanish and Italian done."
