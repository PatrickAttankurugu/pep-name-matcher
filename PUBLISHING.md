# Publishing to Hugging Face (later, at deploy time)

Nothing in this repository has been published. Do these steps when the
repository goes public. Replace `PatrickAttankurugu` if a different Hub
account is used.

## 0. Prerequisites

```bash
pip install -U "huggingface_hub[cli]"
hf auth login            # a write token from https://huggingface.co/settings/tokens
```

## 1. Dataset

```bash
hf repo create PatrickAttankurugu/african-pep-name-pairs --repo-type dataset
hf upload PatrickAttankurugu/african-pep-name-pairs DATASET_CARD.md README.md --repo-type dataset
hf upload PatrickAttankurugu/african-pep-name-pairs data/pairs.csv.gz data/pairs.csv.gz --repo-type dataset
hf upload PatrickAttankurugu/african-pep-name-pairs data/build_stats.json data/build_stats.json --repo-type dataset
```

## 2. Models

Classic models (LightGBM, logistic regression):

```bash
hf repo create PatrickAttankurugu/pep-name-matcher
hf upload PatrickAttankurugu/pep-name-matcher MODEL_CARD.md README.md
hf upload PatrickAttankurugu/pep-name-matcher models/gbt.txt gbt.txt
hf upload PatrickAttankurugu/pep-name-matcher models/lr.joblib lr.joblib
hf upload PatrickAttankurugu/pep-name-matcher models/thresholds.json thresholds.json
hf upload PatrickAttankurugu/pep-name-matcher reports reports
```

Fine-tuned embedding (the folder is git-ignored; regenerate it with
`python scripts/train_embedding.py --max-train-pairs 20000` if it is missing):

```bash
hf repo create PatrickAttankurugu/minilm-pep-names
hf upload PatrickAttankurugu/minilm-pep-names models/minilm-pep-names .
```

The folder already contains a sentence-transformers model card; add a line
pointing to this repository and the test metrics before uploading.

## 3. Space

```bash
hf repo create PatrickAttankurugu/pep-name-matcher-demo --repo-type space --space_sdk gradio
hf upload PatrickAttankurugu/pep-name-matcher-demo space/README.md README.md --repo-type space
hf upload PatrickAttankurugu/pep-name-matcher-demo app.py app.py --repo-type space
hf upload PatrickAttankurugu/pep-name-matcher-demo pepmatch pepmatch --repo-type space
hf upload PatrickAttankurugu/pep-name-matcher-demo requirements.txt requirements.txt --repo-type space
hf upload PatrickAttankurugu/pep-name-matcher-demo models/gbt.txt models/gbt.txt --repo-type space
hf upload PatrickAttankurugu/pep-name-matcher-demo models/lr.joblib models/lr.joblib --repo-type space
hf upload PatrickAttankurugu/pep-name-matcher-demo models/thresholds.json models/thresholds.json --repo-type space
```

Then in the Space settings add the variable
`EMBEDDING_MODEL=PatrickAttankurugu/minilm-pep-names` so the app loads the
fine-tuned embedding from the Hub. Without it the app shows the baseline, LR
and LightGBM only. The free CPU tier is enough.

## 4. After publishing

- Make the GitHub repository public and check that CI passes.
- Replace the `datasets:` id in `MODEL_CARD.md` if the dataset name changed.
- Add the Space link to the README and to the portfolio site.
