"""Gradio app for a Hugging Face Space: compare two names with every matcher.

Loads models from ./models. The fine-tuned embedding model is optional: set
EMBEDDING_MODEL to a Hub id (for example a published copy of
models/minilm-pep-names) or leave the local folder in place.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import gradio as gr
import joblib
import lightgbm as lgb
import numpy as np

from pepmatch.baseline import SCREENING_THRESHOLD, baseline_score
from pepmatch.features import FEATURE_NAMES, compute_features

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
THRESHOLDS = json.loads((MODELS / "thresholds.json").read_text(encoding="utf-8"))
LR = joblib.load(MODELS / "lr.joblib")
GBT = lgb.Booster(model_file=str(MODELS / "gbt.txt"))

EMBEDDER = None
_emb_source = os.environ.get("EMBEDDING_MODEL") or (
    str(MODELS / "minilm-pep-names") if (MODELS / "minilm-pep-names").exists() else None)
if _emb_source:
    try:
        from sentence_transformers import SentenceTransformer

        EMBEDDER = SentenceTransformer(_emb_source, device="cpu")
    except Exception as exc:  # noqa: BLE001 - the app still works without it
        print(f"embedding model not loaded: {exc}")


def compare(name_a: str, name_b: str):
    name_a, name_b = (name_a or "").strip(), (name_b or "").strip()
    if not name_a or not name_b:
        return [], {}
    feats = compute_features(name_a, name_b)
    x = np.array([[feats[k] for k in FEATURE_NAMES]], dtype=np.float32)
    rows = []

    def add(method, score, thr):
        rows.append([method, round(float(score), 3), round(float(thr), 3),
                     "match" if score >= thr else "no match"])

    add("AfricaPEP baseline (production threshold)", baseline_score(name_a, name_b), SCREENING_THRESHOLD)
    add("Logistic regression", LR.predict_proba(x)[0, 1], THRESHOLDS["logreg"])
    add("LightGBM", GBT.predict(x)[0], THRESHOLDS["lightgbm"])
    if EMBEDDER is not None and "embedding_finetuned" in THRESHOLDS:
        e = EMBEDDER.encode([name_a, name_b], normalize_embeddings=True)
        add("Fine-tuned MiniLM (cosine)", float(np.dot(e[0], e[1])), THRESHOLDS["embedding_finetuned"])
    return rows, {k: round(v, 3) for k, v in feats.items()}


DESCRIPTION = """
Scores whether two spellings of a name refer to the same person, using models
trained on Wikidata name variants of African office holders. Thresholds were
tuned on a validation split and frozen before the held-out test.

This is a research demo of name similarity only. A score is not evidence that
anyone is or is not a politically exposed person, and every screening decision
needs a person to review it with other identifiers (date of birth, position,
nationality). Do not enter private individuals' data.
"""

with gr.Blocks(title="PEP name matcher") as demo:
    gr.Markdown("# PEP name matcher")
    gr.Markdown(DESCRIPTION)
    with gr.Row():
        a = gr.Textbox(label="Name A", value="John Dramani Mahama")
        b = gr.Textbox(label="Name B", value="MAHAMA, J. D.")
    btn = gr.Button("Compare")
    table = gr.Dataframe(headers=["method", "score", "threshold", "decision"], label="Scores")
    with gr.Accordion("Feature values", open=False):
        feat_json = gr.JSON()
    gr.Examples(
        examples=[
            ["Mohammed Ould Abdel Aziz", "Mohamed Ould Abdelaziz"],
            ["Hon. Ama Mensah", "Ama Mensah"],
            ["Paul Biya", "Franck Biya"],
            ["Abdoulaye Wade", "Abdoulaye Diallo"],
        ],
        inputs=[a, b],
    )
    btn.click(compare, inputs=[a, b], outputs=[table, feat_json])

if __name__ == "__main__":
    demo.launch()
