from pathlib import Path

import pandas as pd
import pytest

from pepmatch.split import SPLITS, assign, leaked_entities, split_of

PAIRS = Path(__file__).resolve().parent.parent / "data" / "pairs.csv.gz"


def test_split_is_deterministic_and_valid():
    qids = [f"Q{i}" for i in range(5000)]
    a, b = assign(qids), assign(qids)
    assert a == b
    assert set(a.values()) <= set(SPLITS)


def test_split_fractions_roughly_70_15_15():
    qids = [f"Q{i}" for i in range(20000)]
    counts = pd.Series(assign(qids)).value_counts(normalize=True)
    assert abs(counts["train"] - 0.70) < 0.02
    assert abs(counts["val"] - 0.15) < 0.02
    assert abs(counts["test"] - 0.15) < 0.02


def test_leaked_entities_detects_cross_split_qid():
    rows = [
        {"qid_a": "Q1", "qid_b": "Q1", "split": "train"},
        {"qid_a": "Q1", "qid_b": "Q2", "split": "test"},
    ]
    assert leaked_entities(rows) == {"Q1", "Q2"} or "Q1" in leaked_entities(rows)


def test_leaked_entities_clean():
    rows = [
        {"qid_a": "Q1", "qid_b": "Q1", "split": split_of("Q1")},
        {"qid_a": "Q2", "qid_b": "Q2", "split": split_of("Q2")},
    ]
    assert leaked_entities(rows) == set()


@pytest.mark.skipif(not PAIRS.exists(), reason="dataset not built")
def test_built_dataset_has_no_entity_leakage():
    df = pd.read_csv(PAIRS, keep_default_na=False)
    assert leaked_entities(df.to_dict("records")) == set()
    # Every row sits in the split its QIDs hash to.
    assert (df.qid_a.map(split_of) == df.split).all()
    assert (df.qid_b.map(split_of) == df.split).all()
    # Positives share a QID, negatives never do.
    assert (df[df.label == 1].qid_a == df[df.label == 1].qid_b).all()
    assert (df[df.label == 0].qid_a != df[df.label == 0].qid_b).all()
