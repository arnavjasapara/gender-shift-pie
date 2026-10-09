# Download the corpora and lexical resources used in dr_byrd_work (Windows PowerShell),
# pinned to the exact versions the analyses were run on. Everything goes into .\corpora\
# (git-ignored). Same list as get_corpora.sh.
#
# Usage, from the dr_byrd_work folder:
#   powershell -ExecutionPolicy Bypass -File .\get_corpora.ps1                 # everything (~5.5 GB)
#   powershell -ExecutionPolicy Bypass -File .\get_corpora.ps1 sanskrit latin  # only some languages
# Languages: sanskrit german russian spanish italian latin greek
#
# Safe to re-run: a corpus that is already present is skipped.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force -Path corpora | Out-Null
$langs = $args

function Fetch($name, $url, $sha, $sparse = "") {
    $dir = "corpora\$name"
    if (Test-Path "$dir\.download-complete") { Write-Host "== ${name}: already there, skipping"; return }
    if (Test-Path $dir) { Remove-Item -Recurse -Force $dir }   # clear any half-finished earlier attempt
    Write-Host "== $name  ($url @ $($sha.Substring(0,7)))"
    git init -q $dir; if ($LASTEXITCODE -ne 0) { throw "git init failed for $name" }
    git -C $dir remote add origin $url
    if ($sparse) {
        git -C $dir sparse-checkout set $sparse
        git -C $dir fetch -q --depth 1 --filter=blob:none origin $sha
    } else {
        git -C $dir fetch -q --depth 1 origin $sha
    }
    if ($LASTEXITCODE -ne 0) { throw "download failed for $name - re-run the script to retry" }
    git -C $dir -c advice.detachedHead=false checkout -q FETCH_HEAD
    if ($LASTEXITCODE -ne 0) { throw "git failed for $name - re-run the script to retry" }
    Set-Content -Path "$dir\.download-complete" -Value $sha
}
function Want($l) { return ($langs.Count -eq 0) -or ($langs -contains $l) }

$UD = "https://github.com/UniversalDependencies"
if (Want "sanskrit") { Fetch "dcs" "https://github.com/OliverHellwig/sanskrit" "8aeed5a1343d0e48b64eb32af8c00e8c6eb29359" "dcs/data/conllu" }
if (Want "german")   { Fetch "UD_German-HDT"        "$UD/UD_German-HDT"        "8359ac9bdf5e96fdc64c519d28d74882d8c01bad" }
if (Want "russian")  { Fetch "UD_Russian-SynTagRus" "$UD/UD_Russian-SynTagRus" "c5266a6f6f4aaa94f4dfa9b6cc863b94a5358afa" }
if (Want "spanish")  {
    Fetch "UD_Spanish-AnCora" "$UD/UD_Spanish-AnCora" "20adddbfcdd773c6dc97ba48ea11ca9364e74185"
    Fetch "UD_Spanish-GSD"    "$UD/UD_Spanish-GSD"    "267f3530d4f122ee85d1891800211a06dfb79347"
}
if (Want "italian")  {
    Fetch "UD_Italian-ISDT"   "$UD/UD_Italian-ISDT"   "ff2447f6b21e03adbbbed5eff306f79b8857286b"
    Fetch "UD_Italian-VIT"    "$UD/UD_Italian-VIT"    "12fc5f682a677e87dac1923903ae954d8441f7b7"
    Fetch "UD_Italian-ParTUT" "$UD/UD_Italian-ParTUT" "6ae975aeb16378d9aaf102ecccaf1a083e636b44"
    Fetch "UD_Italian-MarkIT" "$UD/UD_Italian-MarkIT" "e210079df0aea331ec1dcaa90648d815ce94c3ce"
}
if (Want "latin")    {
    Fetch "LASLA"                 "https://github.com/CIRCSE/LASLA"                 "c2e2bb6500b5ef9c6f5f31df6774423e9bb9fddc"
    Fetch "LatinWordnet-revision" "https://github.com/CIRCSE/LatinWordnet-revision" "4e91d7ffe8c5db74a61df98dbc29a9e4880ce066"
    Fetch "whitakers-words"       "https://github.com/mk270/whitakers-words"        "1f2f0fb0867a896d7b9284a03d615ed635d6f992"
}
if (Want "greek")    { Fetch "glaux" "https://github.com/alekkeersmaekers/glaux" "b077d8f6ff429a5c7245954bc16bb7d1d7948823" }
Write-Host "Done. Next: python setup_wordnets.py"
