"""Evaluation helpers shared by the training scripts."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score


def best_f1_threshold(y: np.ndarray, scores: np.ndarray) -> float:
    """Threshold that maximises F1 on the given (validation) data."""
    p, r, t = precision_recall_curve(y, scores)
    f1 = np.where((p + r) > 0, 2 * p * r / np.maximum(p + r, 1e-12), 0.0)
    i = int(np.argmax(f1[:-1]))  # last point has no threshold
    return float(t[i])


def at_threshold(y: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    pred = scores >= threshold
    tp = int(np.sum(pred & (y == 1)))
    fp = int(np.sum(pred & (y == 0)))
    fn = int(np.sum(~pred & (y == 1)))
    tn = int(np.sum(~pred & (y == 0)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "threshold": round(float(threshold), 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "pr_auc": round(float(average_precision_score(y, scores)), 4),
        "roc_auc": round(float(roc_auc_score(y, scores)), 4),
        "n": int(len(y)),
        "n_positive": int(np.sum(y == 1)),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
    }


def per_kind(kinds: np.ndarray, y: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    """Recall for positive kinds, false-positive rate for negative kinds."""
    out = {}
    pred = scores >= threshold
    for k in sorted(set(kinds)):
        m = kinds == k
        if y[m].mean() == 1:
            out[k] = {"n": int(m.sum()), "recall": round(float(pred[m].mean()), 4)}
        else:
            out[k] = {"n": int(m.sum()), "false_positive_rate": round(float(pred[m].mean()), 4)}
    return out


def update_metrics(path: Path, section: str, payload: dict) -> None:
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data[section] = payload
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
