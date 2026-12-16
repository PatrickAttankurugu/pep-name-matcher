---
license: mit
language:
- en
- fr
- pt
library_name: lightgbm
tags:
- entity-resolution
- name-matching
- aml
- kyc
- tabular-classification
datasets:
- PatrickAttankurugu/african-pep-name-pairs
metrics:
- f1
- precision
- recall
- average_precision
---

# PEP name matcher (LightGBM on string-similarity features)

A binary classifier that scores whether two name strings refer to the same
person. It is trained on Wikidata name variants of African office holders and
is meant as one component of politically exposed person (PEP) screening, where
a person reviews every candidate match.

Repository: https://github.com/PatrickAttankurugu/pep-name-matcher

## Files

| file | what it is |
|---|---|
| `gbt.txt` | LightGBM booster (primary model) |
| `lr.joblib` | scikit-learn pipeline: StandardScaler + LogisticRegression |
| `thresholds.json` | decision thresholds tuned for F1 on the validation split, plus the feature order |
| `minilm-pep-names/` | fine-tuned all-MiniLM-L6-v2 (published separately, see the README) |

The models take the 26 features produced by `pepmatch.features.compute_features`
in the order of `FEATURE_NAMES`. They do not read raw strings.

## Use

```python
import lightgbm as lgb, json, numpy as np
from pepmatch.features import FEATURE_NAMES, compute_features

booster = lgb.Booster(model_file="models/gbt.txt")
thr = json.load(open("models/thresholds.json"))["lightgbm"]
f = compute_features("John Dramani Mahama", "MAHAMA, J. D.")
p = booster.predict(np.array([[f[k] for k in FEATURE_NAMES]]))[0]
print(p, p >= thr)
```

## Training data

[African PEP name pairs](DATASET_CARD.md): 103,155 pairs built from 43,036
Wikidata people, split by entity into train (74,468 pairs), validation (14,559)
and test (14,128). Positives are Wikidata labels and aliases of one QID plus
rule-based variants; negatives are mined hard negatives and random pairs.

## Evaluation

Held-out test split, n = 14,128 pairs (6,437 same person). No person in the
test split appears in training or validation. Thresholds were tuned on
validation and frozen before the test was scored.

| method | threshold | precision | recall | F1 | PR-AUC |
|---|---:|---:|---:|---:|---:|
| AfricaPEP baseline, production threshold | 0.750 | 0.879 | 0.775 | 0.824 | 0.918 |
| AfricaPEP baseline, tuned threshold | 0.662 | 0.842 | 0.869 | 0.855 | 0.918 |
| Logistic regression | 0.353 | 0.963 | 0.919 | 0.941 | 0.977 |
| LightGBM | 0.385 | 0.972 | 0.939 | 0.955 | 0.988 |
| MiniLM-L6-v2 fine-tuned, cosine | 0.728 | 0.925 | 0.912 | 0.919 | 0.973 |

Full table, including the embedding models, and the per-kind breakdown are in
the repository README and `reports/metrics.json`.

## Limits

- Name similarity only. Two different people with the same name cannot be told
  apart, and the training data drops such pairs. Production screening must add
  date of birth, nationality and position.
- About 43% of test pairs are matches. Real screening traffic has far fewer, so
  precision will be lower at the same threshold.
- The scores are reasonably calibrated on this test set but tend to understate
  the match rate between 0.1 and 0.6 (see `reports/calibration.png`). Do not
  read them as probabilities on other traffic without recalibrating.
- Latin script only. Arabic, Ge'ez and other scripts were not trained or tested.
- The rule-based variants in training use the same rules as the test variants,
  so recall on those kinds (1.00) overstates real-world performance.
- Wikidata label noise (duplicate items for one person, aliases that are
  descriptions or other people's names) affects both training and test labels.

## Intended use

A research and portfolio model that shows how a trained matcher compares with
a rule-based one on the same held-out data. It is not a sanctions or PEP list,
and a score is not evidence about any person. Any operational use needs its own
validation on the deployer's traffic and a human reviewer for every decision.
