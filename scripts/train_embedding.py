"""Fine-tune a small sentence-embedding model on the training pairs (CPU).

Base model: sentence-transformers/all-MiniLM-L6-v2 (Apache 2.0, 22.7M params).
Loss: OnlineContrastiveLoss on labelled pairs, which focuses on the hard
positives and hard negatives in each batch. Score = cosine similarity.

Also evaluates:
  embedding_zero_shot     the base model with no fine-tuning
  embedding_finetuned     the fine-tuned model
  stacked_lgbm_embedding  LightGBM on the 26 string features plus the
                          fine-tuned cosine, fitted on the validation split
                          (the embedding saw the training split, so its train
                          scores are optimistic); threshold from 5-fold
                          out-of-fold predictions on validation

Runs in about 10-25 minutes on a 12-core CPU. For a GPU, run the same file on
Kaggle or Colab (see notebooks/train_embedding_colab.ipynb).

Run: python scripts/train_embedding.py [--epochs 1] [--batch-size 64]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pepmatch.features import FEATURE_NAMES  # noqa: E402
from pepmatch.metrics import at_threshold, best_f1_threshold, per_kind, update_metrics  # noqa: E402

BASE_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
OUT_DIR = ROOT / "models" / "minilm-pep-names"
METRICS = ROOT / "reports" / "metrics.json"
SEED = 20261216


def cosine_scores(model, a: list[str], b: list[str], batch_size: int = 256) -> np.ndarray:
    ea = model.encode(a, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
    eb = model.encode(b, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
    return np.sum(ea * eb, axis=1)


def report(name: str, val: pd.DataFrame, test: pd.DataFrame, s_val, s_test, extra=None) -> dict:
    thr = best_f1_threshold(val.label.values, s_val)
    res = at_threshold(test.label.values, s_test, thr)
    res["threshold_source"] = "max F1 on validation"
    res["per_kind"] = per_kind(test.kind.values, test.label.values, s_test, thr)
    if extra:
        res.update(extra)
    update_metrics(METRICS, name, res)
    print(f"{name:28} P={res['precision']:.3f} R={res['recall']:.3f} F1={res['f1']:.3f} "
          f"PR-AUC={res['pr_auc']:.3f} thr={thr:.3f} n={res['n']}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=1)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--max-train-pairs", type=int, default=0, help="0 = all")
    args = ap.parse_args()

    import torch
    from sentence_transformers import InputExample, SentenceTransformer, losses
    from torch.utils.data import DataLoader

    torch.manual_seed(SEED)
    df = pd.read_csv(ROOT / "data" / "pairs.csv.gz", keep_default_na=False)
    train, val, test = (df[df.split == s].reset_index(drop=True) for s in ("train", "val", "test"))
    if args.max_train_pairs:
        train = train.sample(n=min(args.max_train_pairs, len(train)), random_state=SEED)

    model = SentenceTransformer(BASE_MODEL, device="cpu")
    model.max_seq_length = 32

    zs_val = cosine_scores(model, val.a.tolist(), val.b.tolist())
    zs_test = cosine_scores(model, test.a.tolist(), test.b.tolist())
    report("embedding_zero_shot", val, test, zs_val, zs_test, {"base_model": BASE_MODEL})

    examples = [InputExample(texts=[r.a, r.b], label=float(r.label)) for r in train.itertuples()]
    loader = DataLoader(examples, shuffle=True, batch_size=args.batch_size)
    loss = losses.OnlineContrastiveLoss(model, margin=0.5)
    t0 = time.time()
    model.fit(train_objectives=[(loader, loss)], epochs=args.epochs,
              warmup_steps=int(0.1 * len(loader)), show_progress_bar=True)
    minutes = (time.time() - t0) / 60
    print(f"fine-tuned on {len(train)} pairs in {minutes:.1f} min")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model.save(str(OUT_DIR))

    ft_val = cosine_scores(model, val.a.tolist(), val.b.tolist())
    ft_test = cosine_scores(model, test.a.tolist(), test.b.tolist())
    ft = report("embedding_finetuned", val, test, ft_val, ft_test,
                {"base_model": BASE_MODEL, "loss": "OnlineContrastiveLoss(margin=0.5)",
                 "epochs": args.epochs, "batch_size": args.batch_size,
                 "train_pairs": len(train), "train_minutes_cpu": round(minutes, 1)})

    # Stacker: string features plus fine-tuned cosine, fitted on validation only.
    feats = pd.read_parquet(ROOT / "data" / "features.parquet")
    fval = feats[df.split.values == "val"][FEATURE_NAMES].values
    ftest = feats[df.split.values == "test"][FEATURE_NAMES].values
    Xv = np.column_stack([fval, ft_val])
    Xt = np.column_stack([ftest, ft_test])
    yv = val.label.values
    params = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=40,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)
    oof = np.zeros(len(yv))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(Xv, yv):
        m = lgb.LGBMClassifier(**params).fit(Xv[tr], yv[tr])
        oof[te] = m.predict_proba(Xv[te])[:, 1]
    stacker = lgb.LGBMClassifier(**params).fit(Xv, yv)
    st_test = stacker.predict_proba(Xt)[:, 1]
    thr = best_f1_threshold(yv, oof)
    res = at_threshold(test.label.values, st_test, thr)
    res["threshold_source"] = "max F1 on 5-fold out-of-fold validation predictions"
    res["per_kind"] = per_kind(test.kind.values, test.label.values, st_test, thr)
    res["note"] = "fitted on the validation split only"
    update_metrics(METRICS, "stacked_lgbm_embedding", res)
    stacker.booster_.save_model(str(ROOT / "models" / "stacked_gbt.txt"))
    print(f"stacked_lgbm_embedding        P={res['precision']:.3f} R={res['recall']:.3f} "
          f"F1={res['f1']:.3f} PR-AUC={res['pr_auc']:.3f} thr={thr:.3f}")

    tpath = ROOT / "models" / "thresholds.json"
    th = json.loads(tpath.read_text()) if tpath.exists() else {}
    th.update({"embedding_finetuned": ft["threshold"], "stacked_lgbm_embedding": res["threshold"]})
    tpath.write_text(json.dumps(th, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
