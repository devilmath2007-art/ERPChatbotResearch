"""Explicit one-time offline reproduction; runtime never calls this module.

Run only with authorization: python -B prepare_model.py
Refuses to overwrite a saved artifact or manifest. Never tunes or retries fit.
"""
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from model_store import ROOT, MODEL, MANIFEST, LABELS, load_model

EXPECTED = {
    "training.csv": "6c98b3ffcc043ddf0c683b128156e70e4b0aabac438c5b31c022e01a7dc2dc40",
    "validation.csv": "1e96b55ac196894fee167cfd7c30a639ee69a617afb9caee3136ab809c649eb2",
    "testing.csv": "f2d093cf38008aac5489b367dfb1d7296dc04ed1ca079ebcb7d0882df7eabd65",
}


def main():
    if MODEL.exists() or MANIFEST.exists():
        raise SystemExit("Existing artifact/manifest: no retraining or overwrite permitted")
    rows = {}
    for name, digest in EXPECTED.items():
        path = ROOT / "data" / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit("Frozen data mismatch: " + name)
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows[name] = list(csv.DictReader(stream))
        if len(rows[name]) != (300 if name == "training.csv" else 100):
            raise SystemExit("Unexpected data size")
        if any(not r["question"] or r["intent"] not in LABELS for r in rows[name]):
            raise SystemExit("Invalid question/label")
    names = list(rows)
    for i, name in enumerate(names):
        for other in names[i + 1:]:
            if {r["question"].strip() for r in rows[name]} & {r["question"].strip() for r in rows[other]}:
                raise SystemExit("Train/evaluation question overlap")
    import joblib
    import sklearn
    from sklearn.pipeline import Pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.svm import LinearSVC
    from nlu import second_stage
    model = Pipeline([("tfidf", TfidfVectorizer(analyzer="char", ngram_range=(2, 4))),
                      ("classifier", LinearSVC(random_state=42))])
    train = rows["training.csv"]
    model.fit([r["question"] for r in train], [r["intent"] for r in train])
    MODEL.parent.mkdir(exist_ok=True)
    with MODEL.open("xb") as stream:
        joblib.dump(model, stream, compress=3)
    meta = {
        "model_version": "intent-v1", "created_at": datetime.now(timezone(timedelta(hours=9))).isoformat(),
        "source": "experiments/02_15_3_entity_operation.py:27-35",
        "training_source": "data/training.csv", "training_rows": len(train),
        "data_sha256": EXPECTED, "labels": sorted(LABELS),
        "python": sys.version.split()[0], "scikit_learn": sklearn.__version__,
        "settings": {"tfidf": model.named_steps["tfidf"].get_params(),
                     "classifier": model.named_steps["classifier"].get_params()},
        "preprocessing": "raw question strings; unchanged sklearn defaults; no normalization added",
        "artifact_sha256": hashlib.sha256(MODEL.read_bytes()).hexdigest(),
        "fit_calls": 1, "split_exact_overlap": 0,
    }
    # Default parameter types are diagnostic strings; no executable settings are loaded from JSON.
    MANIFEST.write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    restored = load_model()
    evaluation = {}
    for name in ("validation.csv", "testing.csv"):
        qs = [r["question"] for r in rows[name]]
        before = model.predict(qs).tolist()
        after = restored.predict(qs).tolist()
        if before != after:
            raise SystemExit("Saved predictions differ; do not retrain")
        final = [second_stage(q, first)[0] for q, first in zip(qs, after)]
        evaluation[name] = {"count": len(qs), "baseline_correct": sum(r["intent"] == p for r, p in zip(rows[name], after)),
                            "second_stage_correct": sum(r["intent"] == p for r, p in zip(rows[name], final)),
                            "roundtrip_equal": True}
    meta["evaluation"] = evaluation
    meta["evaluation_note"] = "One authorized reproduction, no tuning; intent accuracy, not chatbot success rate"
    MANIFEST.write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"artifact_bytes": MODEL.stat().st_size, "evaluation": evaluation}, ensure_ascii=False))
    if evaluation["testing.csv"]["baseline_correct"] != 73 or evaluation["testing.csv"]["second_stage_correct"] != 86:
        raise SystemExit("Historical result not reproduced; report without retraining/tuning")


if __name__ == "__main__":
    main()
