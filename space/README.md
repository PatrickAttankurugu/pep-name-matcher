---
title: PEP Name Matcher
colorFrom: indigo
colorTo: gray
sdk: gradio
sdk_version: 6.33.1
app_file: app.py
pinned: false
license: mit
short_description: Trained name matching vs a rapidfuzz baseline for PEP screening
---

# PEP name matcher

Compares two spellings of a name with four matchers: AfricaPEP's rapidfuzz and
phonetic baseline, logistic regression, LightGBM, and a fine-tuned MiniLM
embedding. Trained and tested on Wikidata name variants of African office
holders, split by person.

Code, dataset card, model card and full results:
https://github.com/PatrickAttankurugu/pep-name-matcher

A score measures name similarity only. It is not evidence that anyone is or is
not a politically exposed person, and every screening decision needs a person
to review it with other identifiers.
