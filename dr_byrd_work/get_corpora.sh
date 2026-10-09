#!/usr/bin/env bash
# Download the corpora and lexical resources used in dr_byrd_work, pinned to the exact
# versions the analyses were run on. Everything goes into ./corpora/ (git-ignored).
#
# Usage (from the dr_byrd_work folder; on Windows use Git Bash, or get_corpora.ps1):
#   bash get_corpora.sh                 # everything (~5.5 GB on disk, mostly Greek)
#   bash get_corpora.sh sanskrit latin  # only some languages
# Languages: sanskrit german russian spanish italian latin greek
#
# Safe to re-run: a corpus that is already present is skipped.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p corpora

fetch() {  # fetch <folder> <github url> <commit> [sparse path]
  local name=$1 url=$2 sha=$3 sparse=${4:-}
  if [ -e "corpora/$name/.download-complete" ]; then echo "== $name: already there, skipping"; return; fi
  rm -rf "corpora/$name"   # clear any half-finished earlier attempt
  echo "== $name  ($url @ ${sha:0:7})"
  git init -q "corpora/$name"
  git -C "corpora/$name" remote add origin "$url"
  if [ -n "$sparse" ]; then
    git -C "corpora/$name" sparse-checkout set "$sparse"
    git -C "corpora/$name" fetch -q --depth 1 --filter=blob:none origin "$sha"
  else
    git -C "corpora/$name" fetch -q --depth 1 origin "$sha"
  fi
  git -C "corpora/$name" -c advice.detachedHead=false checkout -q FETCH_HEAD
  echo "$sha" > "corpora/$name/.download-complete"
}

want() { [ ${#LANGS[@]} -eq 0 ] || [[ " ${LANGS[*]} " == *" $1 "* ]]; }
LANGS=("$@")

UD=https://github.com/UniversalDependencies
if want sanskrit; then  # Digital Corpus of Sanskrit (Hellwig), CoNLL-U only: ~1 GB
  fetch dcs https://github.com/OliverHellwig/sanskrit 8aeed5a1343d0e48b64eb32af8c00e8c6eb29359 dcs/data/conllu
fi
if want german;  then fetch UD_German-HDT        $UD/UD_German-HDT        8359ac9bdf5e96fdc64c519d28d74882d8c01bad; fi
if want russian; then fetch UD_Russian-SynTagRus $UD/UD_Russian-SynTagRus c5266a6f6f4aaa94f4dfa9b6cc863b94a5358afa; fi
if want spanish; then
  fetch UD_Spanish-AnCora $UD/UD_Spanish-AnCora 20adddbfcdd773c6dc97ba48ea11ca9364e74185
  fetch UD_Spanish-GSD    $UD/UD_Spanish-GSD    267f3530d4f122ee85d1891800211a06dfb79347
fi
if want italian; then
  fetch UD_Italian-ISDT    $UD/UD_Italian-ISDT    ff2447f6b21e03adbbbed5eff306f79b8857286b
  fetch UD_Italian-VIT     $UD/UD_Italian-VIT     12fc5f682a677e87dac1923903ae954d8441f7b7
  fetch UD_Italian-ParTUT  $UD/UD_Italian-ParTUT  6ae975aeb16378d9aaf102ecccaf1a083e636b44
  fetch UD_Italian-MarkIT  $UD/UD_Italian-MarkIT  e210079df0aea331ec1dcaa90648d815ce94c3ce
fi
if want latin; then
  fetch LASLA                  https://github.com/CIRCSE/LASLA                  c2e2bb6500b5ef9c6f5f31df6774423e9bb9fddc
  fetch LatinWordnet-revision  https://github.com/CIRCSE/LatinWordnet-revision  4e91d7ffe8c5db74a61df98dbc29a9e4880ce066
  fetch whitakers-words        https://github.com/mk270/whitakers-words         1f2f0fb0867a896d7b9284a03d615ed635d6f992
fi
if want greek; then  # GLAUx: 3.6 GB, can take 10+ minutes
  fetch glaux https://github.com/alekkeersmaekers/glaux b077d8f6ff429a5c7245954bc16bb7d1d7948823
fi
echo "Done. Next: python setup_wordnets.py"
