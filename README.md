# pep-name-matcher

[![CI](https://github.com/PatrickAttankurugu/pep-name-matcher/actions/workflows/ci.yml/badge.svg)](https://github.com/PatrickAttankurugu/pep-name-matcher/actions/workflows/ci.yml)

Trained name matching for politically exposed person (PEP) screening, measured
against the rapidfuzz and phonetic matcher that
[AfricaPEP](https://github.com/PatrickAttankurugu/AfricaPEP) runs in production.

The question: given two spellings of a name, is it the same person? Screening
systems answer it with hand-set string-similarity rules. This project builds a
labelled pair dataset from Wikidata, splits it by person, and tests whether
learned models beat those rules on people they have never seen.

## Results

Held-out test split: **n = 14,128 pairs** (6,437 same person, 7,691 different),
drawn from 6,350 people who appear in no training or validation pair.
Thresholds were tuned for F1 on the validation split (14,559 pairs) and frozen
before the test was scored. The baseline is also shown at its production
screening threshold of 0.75.

| method | threshold | precision | recall | F1 | PR-AUC |
|---|---:|---:|---:|---:|---:|
| AfricaPEP baseline (production, 0.75) | 0.750 | 0.879 | 0.775 | 0.824 | 0.918 |
| AfricaPEP baseline (tuned threshold) | 0.662 | 0.842 | 0.869 | 0.855 | 0.918 |
| Orthographic score only (tuned) | 0.662 | 0.841 | 0.860 | 0.850 | 0.910 |
| Logistic regression, 26 features | 0.353 | 0.963 | 0.919 | 0.941 | 0.977 |
| LightGBM, 26 features | 0.385 | **0.972** | **0.939** | **0.955** | **0.988** |
| MiniLM-L6-v2, zero-shot cosine | 0.548 | 0.864 | 0.912 | 0.887 | 0.951 |
| MiniLM-L6-v2, fine-tuned cosine | 0.728 | 0.925 | 0.912 | 0.919 | 0.973 |
| LightGBM, 26 features + fine-tuned cosine (fitted on validation) | 0.508 | 0.967 | 0.943 | 0.955 | 0.987 |

The fine-tuned embedding was trained on CPU on 20,000 of the 74,468 training
pairs for one epoch (OnlineContrastiveLoss, batch 64, 11.4 minutes). A full run
on a GPU is set up in `notebooks/train_embedding_colab.ipynb` and was not done.

Source of every number: `reports/metrics.json`. Errors: `reports/errors_*.md`.
Calibration: `reports/calibration.png`.

### Where the baseline loses

At its production threshold the baseline passes 94.5% of `hard_given` negatives
(different people who share a first name and look alike) and misses 47% of
"initials" variants (`J. D. Mahama`) and 33% of reordered names. The trained
models cut the false-positive rate on hard negatives to 7-14% (LightGBM) and
recover all reordered and initialised forms in this test set.

| pair kind (test) | n | baseline (0.75) | LightGBM |
|---|---:|---:|---:|
| Wikidata aliases, recall | 4,784 | 0.764 | 0.918 |
| initials variants, recall | 388 | 0.534 | 1.000 |
| reordered names, recall | 397 | 0.668 | 1.000 |
| hard negatives, shared first name, false-positive rate | 418 | 0.945 | 0.074 |
| hard negatives, shared surname, false-positive rate | 418 | 0.474 | 0.127 |
| hard negatives, AfricaPEP block, false-positive rate | 418 | 0.208 | 0.136 |
| random negatives, false-positive rate | 6,437 | 0.002 | 0.005 |

The variant rows use the same augmentation rules in training and test, so a
recall of 1.000 there says the model learned the rules, not that it handles all
real-world initials and orderings.

## What failed

- **Wikidata aliases are not all names.** All 25 lowest-scoring false
  negatives for LightGBM are aliases that are not spelling variants:
  descriptions ("Sudan justice minister", "Political figure"), nicknames ("The
  Bengal Tiger"), and other people's names entered as aliases. The dataset
  builder keeps them, so part of the recall gap on `wd_alias` is label noise.
  A filter for description-like aliases was not built.
- **Duplicate Wikidata items count as different people.** Several of the
  highest-scoring false positives look like one person under two QIDs (for
  example "Josiah D. Hungwe" and "Josiah Hungwe", "Ralco Mouanda Kitsinga" and
  "Ralcoh Mouanda Kitsinga"). The model is probably right on some of its
  "false positives". They were not relabelled, because relabelling by looking
  at test errors would bias the test.
- **LightGBM learned a non-monotone artefact.** "Joseph Gibson" against "Joseph
  Mbazumutima" scores 0.948 (a match) although the surnames share nothing; it
  appears in the test errors as a random negative. The pair has
  `cross_order_jw = 0.0`, a region with few training examples, and the trees
  extrapolate badly there. Logistic regression scores it 0.239. Monotone
  constraints on the similarity features would likely fix it; that change was
  found on test data, so it is listed under "what I would change" and was not
  applied to these numbers.
- **Calibration is off in the middle.** Both trained models understate the
  match rate for scores between about 0.1 and 0.6 (`reports/calibration.png`).
  The baseline score is not a probability at all: a baseline score of 0.6
  corresponds to about a 15% match rate.
- **Class balance flatters precision.** 46% of test pairs are matches. Real
  screening traffic has far fewer, so every precision figure here is an upper
  bound for production at the same threshold.
- **The fine-tuned embedding lost to the feature models.** Fine-tuning lifted
  MiniLM from F1 0.887 to 0.919, still below logistic regression (0.941) and
  LightGBM (0.955). It stays weak on shared-surname negatives: it passes 54% of
  them, against 13% for LightGBM. A sub-word model trained on general sentences
  reads "Amadou Diallo" and "Ousmane Diallo" as close, and one CPU epoch on a
  quarter of the training pairs did not undo that.
- **Stacking the embedding added nothing measurable.** LightGBM on the 26
  features plus the fine-tuned cosine scored F1 0.955 and PR-AUC 0.987, the
  same as LightGBM alone (0.955, 0.988). The stacker had to be fitted on the
  validation split (14,559 pairs), because the embedding had seen the training
  pairs, so it trained on a fifth of the data the plain LightGBM used.

## Dataset

43,036 Wikidata people (citizens of the 54 AU member states holding any P39
position), 103,155 labelled pairs, split 70/15/15 by person. Positives: Wikidata
labels and aliases of one QID, plus five rule-based variant types. Negatives:
hard negatives mined by shared surname, shared first name and AfricaPEP's
blocking key, plus random pairs. Pairs identical after folding are dropped,
which removes namesakes that no name-only model can separate. Details, licence
(CC0) and known biases: [DATASET_CARD.md](DATASET_CARD.md). The exact pair set
is committed as `data/pairs.csv.gz` (3.4 MB).

## Architecture

```
Wikidata SPARQL ──> scripts/fetch_wikidata.py ──> data/raw/entities.jsonl (not committed)
                                                   │
                     scripts/build_pairs.py <──────┘
                     entity split (salted hash of QID), positives, hard and random negatives
                                                   │
                                     data/pairs.csv.gz (committed)
                                                   │
            ┌──────────────────────────────────────┼──────────────────────────────┐
            │                                      │                              │
 pepmatch/baseline.py                   pepmatch/features.py              scripts/train_embedding.py
 AfricaPEP matcher, vendored            26 symmetric features             MiniLM + OnlineContrastiveLoss
 unchanged (MIT)                        (Jaro-Winkler, token set,         cosine score
            │                           phonetic codes, initials, ...)            │
            │                                      │                              │
            └──────────── scripts/train_classic.py: LR, LightGBM ─────────────────┘
                          thresholds tuned on validation, frozen
                                                   │
                     reports/metrics.json, calibration.png, errors_*.md
                                                   │
                     app.py (Gradio Space) loads models/ and compares all matchers
```

- `pepmatch/baseline.py` is AfricaPEP's `phonetic.py`, `scoring.py` and
  transliteration map, copied unchanged so the baseline is what AfricaPEP runs:
  `max(orthographic, phonetic)` where orthographic is the best of rapidfuzz
  token-sort and Jaro-Winkler, and phonetic aligns Metaphone and Soundex codes
  token by token.
- `pepmatch/features.py` computes 26 features. All are symmetric in the two
  names, which the tests check.
- `pepmatch/split.py` assigns each QID to one split from a salted SHA-1 hash.
  `tests/test_split.py` checks the built dataset for leakage.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt sentence-transformers datasets accelerate gradio

python scripts/fetch_wikidata.py     # optional: data/pairs.csv.gz is committed
python scripts/build_pairs.py        # optional, rebuilds data/pairs.csv.gz
python scripts/train_classic.py      # baseline, LR, LightGBM (feature extraction about 15 min on CPU)
python scripts/train_embedding.py --max-train-pairs 20000   # CPU fine-tune
python -m pytest -q
python app.py
```

`notebooks/train_embedding_colab.ipynb` runs the same pipeline on a Kaggle or
Colab GPU with the full training set and more epochs.

## What I would change

- Filter aliases that are descriptions, titles or nicknames before building
  positives, and relabel duplicate Wikidata items with an explicit
  owl:sameAs and "said to be the same as" (P460) pass, then rebuild the test set.
- Add monotone constraints to LightGBM so a higher similarity never lowers the
  score, then re-tune on validation.
- Evaluate at realistic prevalence: score each test name against the whole
  test population (a retrieval setting) and report precision at the review
  queue size a compliance team can handle.
- Add Arabic-script and Ge'ez-script names with transliteration pairs; North
  and Horn of Africa screening needs cross-script matching, which this set
  excludes.
- Use date of birth and position as features in a second-stage model, since
  name alone cannot separate namesakes.
- Calibrate the final scores with isotonic regression on validation.

## Licence

Code: MIT (see `LICENSE`; `pepmatch/baseline.py` contains AfricaPEP code, MIT).
Dataset: CC0, derived from Wikidata. Base embedding model all-MiniLM-L6-v2:
Apache 2.0.

## Publishing to Hugging Face

See [PUBLISHING.md](PUBLISHING.md).
