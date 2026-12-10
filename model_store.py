"""Trusted repository-local M01 artifact only. No training at import/runtime."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "models/intent-v1.joblib"
MANIFEST = ROOT / "models/intent-v1.json"
LABELS = frozenset({"COMPARISON", "CONTRIBUTION", "CORRELATION", "DEPT_LIST",
                    "EMP_COUNT", "EMP_LIST", "LABOR_COST", "PERFORMANCE", "SALARY_AVG", "TREND"})


class ModelError(RuntimeError):
    pass


def load_model():
    """Only locally generated/reviewed repository artifacts are trusted.

    The digest detects corruption, not authenticity of an untrusted replacement.
    Never replace this pair with files from an untrusted source.
    """
    try:
        for path in (MODEL, MANIFEST):
            if path.resolve() != ROOT / "models" / path.name or not path.is_file():
                raise ModelError("Approved local model files are missing or redirected")
        meta = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if meta["model_version"] != "intent-v1" or set(meta["labels"]) != LABELS:
            raise ModelError("Model manifest version/labels mismatch")
        if hashlib.sha256(MODEL.read_bytes()).hexdigest() != meta["artifact_sha256"]:
            raise ModelError("Model integrity check failed")
        import sklearn
        if meta["python"] != sys.version.split()[0] or meta["scikit_learn"] != sklearn.__version__:
            raise ModelError("Model dependency versions mismatch")
        import joblib
        from sklearn.pipeline import Pipeline
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.svm import LinearSVC
        model = joblib.load(MODEL)
        if (type(model) is not Pipeline or list(model.named_steps) != ["tfidf", "classifier"]
                or type(model.named_steps["tfidf"]) is not TfidfVectorizer
                or type(model.named_steps["classifier"]) is not LinearSVC
                or model.named_steps["tfidf"].analyzer != "char"
                or model.named_steps["tfidf"].ngram_range != (2, 4)
                or model.named_steps["classifier"].random_state != 42
                or set(model.classes_) != LABELS):
            raise ModelError("Unexpected model structure/settings/labels")
        return model
    except ModelError:
        raise
    except Exception as exc:
        raise ModelError("Approved local model could not be loaded") from exc
