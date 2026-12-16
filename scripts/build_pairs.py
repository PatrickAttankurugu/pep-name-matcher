"""Build the labelled name-pair dataset from data/raw/entities.jsonl.

Positives
  wd_alias      two names Wikidata records for the same QID (label or alias)
  aug_*         a rule-based variant of the QID's label (see pepmatch/augment.py)
Negatives (always two different QIDs in the same split)
  hard_surname  shares the last core token, highest token-sort similarity
  hard_given    shares the first core token, highest token-sort similarity
  hard_block    AfricaPEP blocking key (country + surname initial), highest WRatio
  random        two random people from the same split

Pairs whose two names are identical after folding are dropped: every system
scores them 1.0, and for negatives (namesakes) no name-only model can separate
them. Their counts are written to data/build_stats.json.

Run: python scripts/build_pairs.py
"""
from __future__ import annotations

import itertools
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pepmatch.augment import random_variant  # noqa: E402
from pepmatch.normalize import core_tokens, fold, is_latin_name  # noqa: E402
from pepmatch.split import SPLITS, assign, leaked_entities  # noqa: E402

SEED = 20261216
MAX_ALIAS_PAIRS_PER_ENTITY = 4
AUG_PROB = 0.25
MAX_NAME_LEN = 60
CANDIDATE_CAP = 400
HARD_MIN_SCORE = 60


def load_entities(path: Path) -> tuple[list[dict], dict]:
    stats = defaultdict(int)
    out = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            ent = json.loads(line)
            stats["entities_raw"] += 1
            names, keys = [], set()
            # Labels first so the primary name is a label when one survives.
            for n in sorted(ent["names"], key=lambda n: n["kind"] != "label"):
                name = " ".join(n["name"].split())
                stats["names_raw"] += 1
                if not is_latin_name(name) or len(name) > MAX_NAME_LEN or any(c.isdigit() for c in name):
                    stats["names_dropped_filter"] += 1
                    continue
                key = fold(name)
                if not key or key in keys:
                    stats["names_dropped_fold_duplicate"] += 1
                    continue
                keys.add(key)
                names.append(name)
            if names:
                out.append({"qid": ent["qid"], "country": ent["country"], "names": names})
    stats["entities_kept"] = len(out)
    return out, stats


def positives(ents: list[dict], rng: random.Random) -> list[dict]:
    rows = []
    for e in ents:
        if len(e["names"]) >= 2:
            combos = list(itertools.combinations(e["names"], 2))
            rng.shuffle(combos)
            for a, b in combos[:MAX_ALIAS_PAIRS_PER_ENTITY]:
                rows.append(_row(a, b, 1, "wd_alias", e, e))
        if rng.random() < AUG_PROB:
            v = random_variant(e["names"][0], rng)
            if v and fold(v[1]) != fold(e["names"][0]):
                rows.append(_row(e["names"][0], v[1], 1, v[0], e, e))
    return rows


def _row(a: str, b: str, label: int, kind: str, ea: dict, eb: dict) -> dict:
    return {
        "a": a, "b": b, "label": label, "kind": kind,
        "qid_a": ea["qid"], "qid_b": eb["qid"],
        "country_a": ea["country"], "country_b": eb["country"],
    }


def hard_negatives(ents: list[dict], n_target: int, rng: random.Random, stats: dict) -> list[dict]:
    by_last, by_first, by_block = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, e in enumerate(ents):
        toks = core_tokens(e["names"][0])
        if not toks:
            continue
        by_last[toks[-1]].append(i)
        by_first[toks[0]].append(i)
        by_block[(e["country"], toks[-1][0])].append(i)

    order = list(range(len(ents)))
    rng.shuffle(order)
    kinds = ["hard_surname", "hard_given", "hard_block"]
    rows, used = [], set()
    for idx in order:
        if len(rows) >= n_target:
            break
        e = ents[idx]
        name = e["names"][0]
        toks = core_tokens(name)
        if not toks:
            continue
        kind = kinds[len(rows) % 3]
        bucket = {"hard_surname": by_last[toks[-1]],
                  "hard_given": by_first[toks[0]],
                  "hard_block": by_block[(e["country"], toks[-1][0])]}[kind]
        cand = [j for j in bucket if j != idx]
        if not cand:
            continue
        if len(cand) > CANDIDATE_CAP:
            cand = rng.sample(cand, CANDIDATE_CAP)
        # Any name of a candidate may be the confusable one, not only its label.
        choices, owners = [], []
        for j in cand:
            for n in ents[j]["names"]:
                choices.append(fold(n))
                owners.append((j, n))
        scorer = fuzz.WRatio if kind == "hard_block" else fuzz.token_sort_ratio
        best = process.extract(fold(name), choices, scorer=scorer, limit=5)
        for _, score, k in best:
            j, other = owners[k]
            if fold(other) == fold(name):
                stats["namesake_negatives_dropped"] += 1
                continue
            if score < HARD_MIN_SCORE:
                break
            key = tuple(sorted((e["qid"], ents[j]["qid"])))
            if key in used:
                continue
            used.add(key)
            rows.append(_row(name, other, 0, kind, e, ents[j]))
            break
    return rows


def random_negatives(ents: list[dict], n_target: int, rng: random.Random) -> list[dict]:
    rows = []
    while len(rows) < n_target and len(ents) > 1:
        ea, eb = rng.sample(ents, 2)
        a, b = rng.choice(ea["names"]), rng.choice(eb["names"])
        if fold(a) != fold(b):
            rows.append(_row(a, b, 0, "random", ea, eb))
    return rows


def main() -> None:
    rng = random.Random(SEED)
    ents, stats = load_entities(ROOT / "data" / "raw" / "entities.jsonl")
    split_map = assign(e["qid"] for e in ents)
    all_rows = []
    for split in SPLITS:
        part = [e for e in ents if split_map[e["qid"]] == split]
        pos = positives(part, rng)
        hard = hard_negatives(part, len(pos), rng, stats)
        rand = random_negatives(part, len(pos), rng)
        for r in pos + hard + rand:
            r["split"] = split
        all_rows += pos + hard + rand
        stats[f"entities_{split}"] = len(part)

    leaked = leaked_entities(all_rows)
    if leaked:
        raise SystemExit(f"entity leakage across splits: {sorted(leaked)[:10]}")

    df = pd.DataFrame(all_rows).sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    out = ROOT / "data" / "pairs.csv.gz"
    df.to_csv(out, index=False, compression="gzip")
    stats["pairs_total"] = len(df)
    for split in SPLITS:
        s = df[df.split == split]
        stats[f"pairs_{split}"] = len(s)
        stats[f"pairs_{split}_positive"] = int(s.label.sum())
    stats["pairs_by_kind"] = df.kind.value_counts().to_dict()
    stats["entities_with_2plus_names"] = sum(1 for e in ents if len(e["names"]) >= 2)
    (ROOT / "data" / "build_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
