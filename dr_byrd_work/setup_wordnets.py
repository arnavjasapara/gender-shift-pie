"""One-time download of the WordNets used for animacy and semantic domains (~150 MB).
Run once after `pip install -r requirements.txt`:   python setup_wordnets.py

  wn package: oewn:2024 (English), odenet (German), omw-es / omw-it / omw-iwn (Spanish, Italian)
  nltk:       Princeton WordNet 3.0 (Greek: GLAUx sense labels are WordNet 3.0 names)
Sanskrit uses the DCS's own semantic tags; Latin uses the Latin WordNet in corpora/;
Russian uses the treebank's Animacy feature. Already-installed items are skipped.
"""
import wn, nltk

have = {f"{l.id}:{l.version}" for l in wn.lexicons()}
for spec in ["oewn:2024", "odenet:1.4", "omw-es:1.4", "omw-it:1.4", "omw-iwn:1.4"]:
    if spec in have:
        print("have", spec)
    else:
        print("downloading", spec); wn.download(spec)
nltk.download("wordnet")
print("WordNets ready.")
