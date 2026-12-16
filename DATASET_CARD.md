---
license: cc0-1.0
language:
- en
- fr
- pt
task_categories:
- text-classification
tags:
- entity-resolution
- name-matching
- aml
- kyc
- wikidata
- africa
size_categories:
- 100K<n<1M
pretty_name: African PEP name pairs (Wikidata)
---

# African PEP name pairs

Labelled pairs of personal names for training and evaluating name matchers used
in politically exposed person (PEP) screening. Each pair says whether two name
strings refer to the same Wikidata person. Built for the
[pep-name-matcher](https://github.com/PatrickAttankurugu/pep-name-matcher) project.

## Source

- Wikidata, fetched on 16 December 2026 through the public SPARQL endpoint
  (`scripts/fetch_wikidata.py`).
- Catchment: people who are citizens (P27) of one of the 54 African Union
  member states and hold or held any position (P39). This mirrors the
  citizenship branch of [AfricaPEP](https://github.com/PatrickAttankurugu/AfricaPEP),
  which is grounded on the same source. It is broader than a strict PEP list:
  P39 also covers some non-political positions.
- Names: the item label and every alias (`skos:altLabel`) in en, fr, pt, es,
  de, it, nl, sw, ha, yo, ig, wo, so, af and mul.

## Licence

Wikidata content is CC0 1.0. This derived dataset is released under CC0 1.0.
The names are public labels of public office holders. The dataset holds names,
QIDs and a country code only: no dates of birth, positions, addresses or other
personal attributes.

## Size

| | entities | pairs | positive pairs |
|---|---:|---:|---:|
| train | 30,192 | 74,468 | 30,946 |
| validation | 6,494 | 14,559 | 6,597 |
| test | 6,350 | 14,128 | 6,437 |
| total | 43,036 | 103,155 | 43,980 |

43,059 people were fetched with 78,740 name strings; 458 strings were removed by
the filters below and 4,796 were duplicates after folding. 17,132 people have
two or more distinct names.

Pair kinds (all splits):

| kind | label | count | construction |
|---|---|---:|---|
| `wd_alias` | same | 33,118 | two names Wikidata records for one QID, up to 4 pairs per QID |
| `aug_title` | same | 2,588 | label with a title prefixed (Hon., Dr., H.E., Alhaji, ...) |
| `aug_initials` | same | 2,562 | given names reduced to initials (J. D. Mahama) |
| `aug_reorder` | same | 2,418 | surname first, sometimes as `SURNAME, Given` |
| `aug_typo` | same | 2,306 | one deletion, doubled letter or adjacent swap |
| `aug_drop_middle` | same | 988 | one middle name removed |
| `hard_surname` | different | 5,065 | shares the last name token, highest token-sort similarity among up to 400 candidates |
| `hard_given` | different | 5,065 | shares the first name token, same selection |
| `hard_block` | different | 5,065 | AfricaPEP blocking key (country + surname initial), highest WRatio |
| `random` | different | 43,980 | two random people from the same split |

The `aug_*` rows are rule-based transformations of real public names. They are
labelled as synthetic by their `kind` and never describe a new person.

## Columns

`a`, `b` (names), `label` (1 same person, 0 different), `kind`, `qid_a`,
`qid_b`, `country_a`, `country_b`, `split`.

## Construction details

- Filters: Latin-script names only, at most 60 characters, no digits.
- Folding (used for de-duplication): NFC, transliteration of French and Arabic
  diacritics with AfricaPEP's map, lowercase, punctuation removed.
- Pairs whose two names are identical after folding are dropped. For negatives
  these are namesakes (237 dropped while mining hard negatives): two different
  people with the same name cannot be separated by any name-only model, and
  screening relies on date of birth or position for them.
- Split by entity: a salted SHA-1 hash of the QID puts each person in exactly
  one of train (70%), validation (15%) or test (15%). Negatives pair people
  from the same split only. `tests/test_split.py` checks that no QID appears in
  two splits.
- Hard-negative mining yields at most one negative per person and only when a
  candidate scores at least 60, so there are fewer hard negatives (15,195) than
  positives (43,980). Random negatives fill the balance.

## Known biases and limits

- Class balance is about 43% positive. Real screening sees far fewer true
  matches, so precision in production will be lower than on this set at the
  same threshold. PR-AUC numbers are specific to this prevalence.
- Label noise. Wikidata holds duplicate items for some people (one person,
  two QIDs): such pairs are labelled "different" here. Spot checks of the
  highest-scoring false positives show several pairs of this type, for example
  a name with and without a middle initial under two QIDs. Some aliases are
  wrong or are a different person's name entered as an alias.
- Coverage follows Wikidata editing activity: countries and roles with more
  editors contribute many more people. Nigeria has 4,653 people, DR Congo
  2,698, Cameroon 2,469 and Ghana 2,058; Seychelles has 40 and Eritrea 63.
  Country is assigned from the first citizenship query that returned the
  person.
- Aliases skew toward English, French and Portuguese spellings. Arabic,
  Amharic, Tigrinya and other non-Latin scripts are excluded, so cross-script
  matching is not measured.
- The hard negatives are mined with rapidfuzz scorers, which may favour
  confusions that string-similarity features handle and under-represent
  phonetic confusions.
- The augmentation rules are simple and the same rules generate train and test
  rows, so scores on `aug_*` kinds are optimistic for trained models.

## Rebuild

```bash
python scripts/fetch_wikidata.py   # about 10 minutes, cached per country
python scripts/build_pairs.py      # writes data/pairs.csv.gz and data/build_stats.json
```

Results drift when Wikidata changes. The committed `data/pairs.csv.gz` is the
exact set behind the published numbers.
