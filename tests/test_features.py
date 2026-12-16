import random

import pytest

from pepmatch.augment import RULES, random_variant
from pepmatch.baseline import baseline_score, phonetic_similarity
from pepmatch.features import FEATURE_NAMES, compute_features, feature_matrix, initials_compat
from pepmatch.normalize import core_tokens, fold, has_honorific, is_latin_name

PAIRS = [
    ("John Dramani Mahama", "Mahama, John Dramani"),
    ("Hon. Ama Mensah", "Ama Mensah"),
    ("J. D. Mahama", "John Dramani Mahama"),
    ("Mohammed Ould Abdel Aziz", "Mohamed Ould Abdelaziz"),
    ("Faure Gnassingbé", "Faure Gnassingbe"),
    ("Paul Biya", "Franck Biya"),
    ("A", "Nelson Mandela"),
    ("", ""),
]


def test_fold_strips_diacritics_case_and_punctuation():
    assert fold("Faure Gnassingbé") == "faure gnassingbe"
    assert fold("MAHAMA, John-Dramani") == "mahama john dramani"
    assert fold("  H.E.  Nana   Akufo-Addo ") == "h e nana akufo addo"


def test_core_tokens_drop_leading_titles_only():
    assert core_tokens("Hon. Dr. Ama Mensah") == ["ama", "mensah"]
    # "nana" is part of many registered names and must survive.
    assert core_tokens("Nana Akufo-Addo") == ["nana", "akufo", "addo"]
    # A lone token is never stripped to nothing.
    assert core_tokens("Chief") == ["chief"]


def test_has_honorific():
    assert has_honorific("Alhaji Aliko Dangote")
    assert not has_honorific("Aliko Dangote")


def test_is_latin_name():
    assert is_latin_name("Abdel Fattah el-Sisi")
    assert is_latin_name("José María Neves")
    assert not is_latin_name("عبد الفتاح السيسي")
    assert not is_latin_name("X")


@pytest.mark.parametrize("a,b", PAIRS)
def test_features_are_symmetric_and_bounded(a, b):
    fa, fb = compute_features(a, b), compute_features(b, a)
    assert list(fa) == FEATURE_NAMES
    for k in FEATURE_NAMES:
        assert fa[k] == pytest.approx(fb[k]), k
        if not k.startswith("n_tokens"):
            assert 0.0 <= fa[k] <= 1.0, k


def test_identical_names_score_high():
    f = compute_features("Ellen Johnson Sirleaf", "Ellen Johnson Sirleaf")
    assert f["jw_folded"] == 1.0
    assert f["token_jaccard"] == 1.0
    assert f["token_subset"] == 1.0


def test_reordered_name_gets_cross_order_signal():
    f = compute_features("John Dramani Mahama", "Mahama John Dramani")
    assert f["token_set_ratio"] == 1.0
    assert f["cross_order_jw"] < 1.0
    assert f["token_align_mean"] == 1.0


def test_initials_compat():
    assert initials_compat(["j", "d", "mahama"], ["john", "dramani", "mahama"]) == 1.0
    assert initials_compat(["k", "mahama"], ["john", "dramani", "mahama"]) == 0.5
    assert initials_compat([], ["x"]) == 0.0


def test_feature_matrix_shape():
    X = feature_matrix(PAIRS[:3])
    assert X.shape == (3, len(FEATURE_NAMES))


def test_baseline_matches_africapep_fixture_cases():
    # Cases taken from AfricaPEP tests/fixtures/name_match_pairs.json.
    assert phonetic_similarity("Ahmed Mohammed", "Ahmad Muhammad") == 1.0
    assert baseline_score("Faure Gnassingbe", "Faure Gnassingbé") >= 0.95
    assert baseline_score("Nelson Mandela", "Robert Mugabe") < 0.75


@pytest.mark.parametrize("kind", sorted(RULES))
def test_augment_rules_change_the_name_or_decline(kind):
    rng = random.Random(1)
    out = RULES[kind]("John Dramani Mahama", rng)
    assert out is None or out != "John Dramani Mahama"


def test_random_variant_declines_on_single_short_token():
    assert random_variant("Ali", random.Random(0)) is None
