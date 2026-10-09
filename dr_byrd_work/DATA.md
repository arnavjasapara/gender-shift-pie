# Getting the data

The corpora are **not in git** (about 5.5 GB together). One script downloads all of them, at
the exact versions the analyses used, into `dr_byrd_work/corpora/`. Git ignores that folder.
Everything the code builds from them (`work/`: prepared corpora and trained models, another
~15 GB if every language is run) is ignored too.

## Step by step (Windows)

You need **Git** (https://git-scm.com/download/win) and **Python 3.10 or newer**
(https://www.python.org/downloads/, tick "Add python.exe to PATH" when installing).

1. Get the repository, or update it if you already have it:
   ```
   git clone https://github.com/arnavjasapara/gender-shift-pie
   cd gender-shift-pie\dr_byrd_work
   ```
   (Already cloned? `git pull`, then `cd dr_byrd_work`.)
2. Install the Python packages:
   ```
   python -m pip install -r requirements.txt
   ```
3. Download the corpora. All of them:
   ```
   powershell -ExecutionPolicy Bypass -File .\get_corpora.ps1
   ```
   or only the languages you need, e.g. Sanskrit and Latin:
   ```
   powershell -ExecutionPolicy Bypass -File .\get_corpora.ps1 sanskrit latin
   ```
   Languages: `sanskrit german russian spanish italian latin greek`.
   Greek is 3.6 GB and can take 10–20 minutes. If a download stops partway (network hiccup),
   just run the same command again: finished corpora are skipped, the broken one is retried.
4. Download the WordNets (once, ~150 MB):
   ```
   python setup_wordnets.py
   ```
5. Run the analysis for a language. The pipeline scripts are Bash scripts; on Windows run them
   from **Git Bash** (installed with Git: right-click the `dr_byrd_work` folder → "Open Git Bash here"):
   ```
   bash reproduce/latin.sh
   ```
   Results are written into `results/` (tracked in git, so `git diff` shows whether a rerun changed
   anything). See `README.md` for what each script does and how long it takes.

## Step by step (Mac / Linux)

```
git clone https://github.com/arnavjasapara/gender-shift-pie
cd gender-shift-pie/dr_byrd_work
python3 -m pip install -r requirements.txt
bash get_corpora.sh                 # or: bash get_corpora.sh sanskrit latin
python3 setup_wordnets.py
PY=python3 bash reproduce/latin.sh
```

## What gets downloaded

| Folder in `corpora/` | Language | What it is | Size | License |
|---|---|---|---|---|
| `dcs` (only `dcs/data/conllu`) | Sanskrit | Digital Corpus of Sanskrit (O. Hellwig), github.com/OliverHellwig/sanskrit | ~1 GB | CC BY 4.0 |
| `UD_German-HDT` | German | Universal Dependencies, Hamburg Dependency Treebank (heise.de IT news) | 290 MB | CC BY-SA 4.0 |
| `UD_Russian-SynTagRus` | Russian | UD SynTagRus | 190 MB | CC BY-NC-SA 4.0 |
| `UD_Spanish-AnCora`, `UD_Spanish-GSD` | Spanish | UD treebanks (news, Wikipedia) | 90 MB | CC BY 4.0 / CC BY-SA 4.0 |
| `UD_Italian-ISDT`, `-VIT`, `-ParTUT`, `-MarkIT` | Italian | UD treebanks | 55 MB | CC BY-NC-SA / CC BY-SA |
| `LASLA` | Latin | LASLA corpus linked to the LiLa Lemma Bank (CIRCSE), hand-verified | 890 MB | CC BY-NC-SA 4.0 |
| `LatinWordnet-revision` | Latin | LiLa Latin WordNet, revised (CIRCSE) | 50 MB | CC BY-NC-SA 4.0 |
| `whitakers-words` | Latin | Whitaker's Words dictionary; only used to cross-check LASLA genders | 11 MB | public domain-style |
| `glaux` | Greek | GLAUx corpus (A. Keersmaekers): 20M tokens, automatic morphology, animacy, WordNet senses | 3.6 GB | mostly CC BY-SA; per text in `metadata.txt` |

Exact commits are pinned in `get_corpora.sh` / `get_corpora.ps1`. Each corpus folder gets a
`.download-complete` file holding the commit it was checked out at.

WordNets (`setup_wordnets.py`): Open English WordNet 2024, OdeNet (German), OMW Spanish and
Italian (via the `wn` package), and Princeton WordNet 3.0 (via `nltk`).

**Not downloaded:** Andrew's PIE novella lexicon (`lexicon.js`) is not public. Ask him for it if
you want to run `code/pie_lexicon_gender.py`.

## Troubleshooting

- *"git is not recognized"*: install Git and open a new terminal.
- *"running scripts is disabled on this system"*: use the full
  `powershell -ExecutionPolicy Bypass -File .\get_corpora.ps1` form above.
- *`python` opens the Microsoft Store*: install Python from python.org, or use `py` instead of
  `python` (and for the Bash scripts: `PY=py bash reproduce/latin.sh`).
- *"Missing corpora/..." when running a reproduce script*: download that language first (step 3).
- *Garbled Sanskrit/Greek in the console*: harmless; the scripts write UTF-8 files regardless.
