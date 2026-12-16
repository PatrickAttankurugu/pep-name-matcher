"""Score the AfricaPEP baseline and train LR and LightGBM on similarity features.

Thresholds for every method (baseline included) are tuned for F1 on the
validation split, then frozen and applied once to the test split. The baseline
is also reported at its production screening threshold (0.75).

Outputs
  data/features.parquet       cached feature matrix
  models/lr.joblib            scaler + logistic regression
  models/gbt.txt              LightGBM booster
  models/thresholds.json      frozen thresholds
  reports/metrics.json        sections: baseline_*, logreg, lightgbm
  reports/calibration.png     reliability curves on test
  reports/errors_*.md         worst false positives and false negatives on test

Run: python scripts/train_classic.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from joblib import Parallel, delayed  # noqa: E402
from sklearn.calibration import calibration_curve  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pepmatch.baseline import SCREENING_THRESHOLD, baseline_score  # noqa: E402
from pepmatch.features import FEATURE_NAMES, compute_features  # noqa: E402
from pepmatch.metrics import at_threshold, best_f1_threshold, per_kind, update_metrics  # noqa: E402

SEED = 20261216
METRICS = ROOT / "reports" / "metrics.json"


def _chunk_features(pairs: list[tuple[str, str]]) -> list[list[float]]:
    return [[compute_features(a, b)[k] for k in FEATURE_NAMES] for a, b in pairs]


def load_with_features() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "pairs.csv.gz", keep_default_na=False)
    cache = ROOT / "data" / "features.parquet"
    if cache.exists():
        cached = pd.read_parquet(cache)
        if len(cached) == len(df) and list(cached.columns) == FEATURE_NAMES + ["baseline"]:
            return pd.concat([df, cached], axis=1)
    t0 = time.time()
    pairs = list(zip(df.a, df.b))
    chunks = [pairs[i:i + 2000] for i in range(0, len(pairs), 2000)]
    parts = Parallel(n_jobs=4)(delayed(_chunk_features)(c) for c in chunks)
    feats = pd.DataFrame([row for part in parts for row in part], columns=FEATURE_NAMES, dtype="float32")
    feats["baseline"] = [baseline_score(a, b) for a, b in pairs]
    feats.to_parquet(cache)
    print(f"features for {len(df)} pairs in {time.time() - t0:.0f}s")
    return pd.concat([df, feats], axis=1)


def evaluate(name: str, val: pd.DataFrame, test: pd.DataFrame, s_val, s_test, fixed=None) -> dict:
    thr = fixed if fixed is not None else best_f1_threshold(val.label.values, s_val)
    res = at_threshold(test.label.values, s_test, thr)
    res["threshold_source"] = "fixed (production)" if fixed is not None else "max F1 on validation"
    res["per_kind"] = per_kind(test.kind.values, test.label.values, s_test, thr)
    update_metrics(METRICS, name, res)
    print(f"{name:28} P={res['precision']:.3f} R={res['recall']:.3f} F1={res['f1']:.3f} "
          f"PR-AUC={res['pr_auc']:.3f} thr={thr:.3f} n={res['n']}")
    return res


def write_errors(name: str, test: pd.DataFrame, scores: np.ndarray, thr: float, k: int = 25) -> None:
    t = test.assign(score=scores)
    fp = t[(t.label == 0) & (t.score >= thr)].sort_values("score", ascending=False).head(k)
    fn = t[(t.label == 1) & (t.score < thr)].sort_values("score").head(k)
    n_fp = int(((t.label == 0) & (t.score >= thr)).sum())
    n_fn = int(((t.label == 1) & (t.score < thr)).sum())
    lines = [f"# Errors on the test split: {name}", "",
             f"Threshold {thr:.3f}. False positives: {n_fp}. False negatives: {n_fn}.",
             "Names are public Wikidata labels and aliases of office holders. QIDs link to the source.", "",
             f"## Highest-scoring false positives (top {len(fp)})", "",
             "| score | name a | name b | kind | QIDs |", "|---|---|---|---|---|"]
    for r in fp.itertuples():
        lines.append(f"| {r.score:.3f} | {r.a} | {r.b} | {r.kind} | {r.qid_a} / {r.qid_b} |")
    lines += ["", f"## Lowest-scoring false negatives (top {len(fn)})", "",
              "| score | name a | name b | kind | QID |", "|---|---|---|---|---|"]
    for r in fn.itertuples():
        lines.append(f"| {r.score:.3f} | {r.a} | {r.b} | {r.kind} | {r.qid_a} |")
    fp_kinds = t[(t.label == 0) & (t.score >= thr)].kind.value_counts().to_dict()
    fn_kinds = t[(t.label == 1) & (t.score < thr)].kind.value_counts().to_dict()
    lines += ["", "## Error counts by pair kind", "", f"False positives: {fp_kinds}", "",
              f"False negatives: {fn_kinds}", ""]
    (ROOT / "reports" / f"errors_{name}.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "reports").mkdir(exist_ok=True)
    df = load_with_features()
    train, val, test = (df[df.split == s].reset_index(drop=True) for s in ("train", "val", "test"))
    print(f"train={len(train)} val={len(val)} test={len(test)}")
    X = {k: d[FEATURE_NAMES].values for k, d in (("train", train), ("val", val), ("test", test))}

    # Baseline: AfricaPEP max(orthographic, phonetic).
    base = evaluate("baseline_africapep_prod", val, test, val.baseline.values, test.baseline.values,
                    fixed=SCREENING_THRESHOLD)
    base_t = evaluate("baseline_africapep_tuned", val, test, val.baseline.values, test.baseline.values)
    ortho = evaluate("baseline_orthographic_tuned", val, test,
                     val.baseline_orthographic.values, test.baseline_orthographic.values)

    lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000))
    lr.fit(X["train"], train.label.values)
    lr_val, lr_test = lr.predict_proba(X["val"])[:, 1], lr.predict_proba(X["test"])[:, 1]
    lr_res = evaluate("logreg", val, test, lr_val, lr_test)
    coefs = dict(zip(FEATURE_NAMES, lr[-1].coef_[0].round(3).tolist()))

    gbt = lgb.LGBMClassifier(n_estimators=2000, learning_rate=0.05, num_leaves=31,
                             min_child_samples=40, subsample=0.8, subsample_freq=1,
                             colsample_bytree=0.8, random_state=SEED, verbose=-1)
    gbt.fit(X["train"], train.label.values, eval_set=[(X["val"], val.label.values)],
            callbacks=[lgb.early_stopping(100, verbose=False)])
    g_val, g_test = gbt.predict_proba(X["val"])[:, 1], gbt.predict_proba(X["test"])[:, 1]
    g_res = evaluate("lightgbm", val, test, g_val, g_test)
    importance = dict(sorted(zip(FEATURE_NAMES, gbt.booster_.feature_importance("gain").round(1).tolist()),
                             key=lambda kv: -kv[1]))

    joblib.dump(lr, ROOT / "models" / "lr.joblib")
    gbt.booster_.save_model(str(ROOT / "models" / "gbt.txt"))
    thresholds = {"baseline_production": SCREENING_THRESHOLD,
                  "baseline_tuned": base_t["threshold"], "logreg": lr_res["threshold"],
                  "lightgbm": g_res["threshold"], "feature_names": FEATURE_NAMES,
                  "lightgbm_best_iteration": int(gbt.best_iteration_ or gbt.n_estimators)}
    tpath = ROOT / "models" / "thresholds.json"
    old = json.loads(tpath.read_text()) if tpath.exists() else {}
    old.update(thresholds)
    tpath.write_text(json.dumps(old, indent=2), encoding="utf-8")
    update_metrics(METRICS, "model_details", {"logreg_coefficients_standardised": coefs,
                                              "lightgbm_gain_importance": importance,
                                              "lightgbm_best_iteration": thresholds["lightgbm_best_iteration"]})

    write_errors("lightgbm", test, g_test, g_res["threshold"])
    write_errors("baseline_africapep_prod", test, test.baseline.values, SCREENING_THRESHOLD)

    # Calibration on test. The baseline score is a similarity, not a probability;
    # it is plotted to show how far it is from one.
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot([0, 1], [0, 1], linestyle=":", color="#888", label="perfectly calibrated")
    for label, s in (("AfricaPEP baseline score", test.baseline.values),
                     ("logistic regression", lr_test), ("LightGBM", g_test)):
        frac, mean = calibration_curve(test.label.values, np.clip(s, 0, 1), n_bins=15, strategy="quantile")
        ax.plot(mean, frac, marker="o", markersize=3, label=label)
    ax.set_xlabel("predicted score (mean in bin)")
    ax.set_ylabel("fraction of pairs that are the same person")
    ax.set_title(f"Reliability on held-out test pairs (n={len(test)})")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(ROOT / "reports" / "calibration.png", dpi=120)
    print(json.dumps({"baseline": base["f1"], "lr": lr_res["f1"], "gbt": g_res["f1"],
                      "ortho": ortho["f1"]}, indent=1))


if __name__ == "__main__":
    main()
