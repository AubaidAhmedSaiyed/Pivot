import json
import logging
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from ml.feature_extractor import FEATURE_COLUMNS, extract_features
from services.schema_parser import parse_schema

logger = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().with_name("complexity_model.pkl")
EFFORT_MODEL_PATH = Path(__file__).resolve().with_name("effort_model.pkl")
METRICS_PATH = Path(__file__).resolve().with_name("model_metrics.json")

_MODEL_CACHE: dict[str, Any] = {
    "path": None,
    "mtime_ns": None,
    "model": None,
}
_EFFORT_CACHE: dict[str, Any] = {
    "path": None,
    "mtime_ns": None,
    "model": None,
}


class ComplexityModelError(RuntimeError):
    """Raised when the trained complexity model cannot be loaded."""


def _load_model():
    model_path = Path(MODEL_PATH)
    try:
        stat = model_path.stat()
    except OSError as exc:
        logger.error("Could not locate complexity model artifact (%s)", type(exc).__name__)
        raise ComplexityModelError(
            "The complexity prediction model is unavailable."
        ) from exc

    if (
        _MODEL_CACHE["model"] is not None
        and _MODEL_CACHE["path"] == str(model_path)
        and _MODEL_CACHE["mtime_ns"] == stat.st_mtime_ns
    ):
        return _MODEL_CACHE["model"]

    try:
        model = joblib.load(model_path)
    except Exception as exc:
        logger.error(
            "Could not load complexity model artifact (%s)",
            type(exc).__name__,
        )
        raise ComplexityModelError(
            "The complexity prediction model is unavailable."
        ) from exc

    _MODEL_CACHE["path"] = str(model_path)
    _MODEL_CACHE["mtime_ns"] = stat.st_mtime_ns
    _MODEL_CACHE["model"] = model
    return model


def _load_effort_model():
    effort_path = Path(EFFORT_MODEL_PATH)
    if not effort_path.is_file():
        return None
    try:
        stat = effort_path.stat()
        if (
            _EFFORT_CACHE["model"] is not None
            and _EFFORT_CACHE["path"] == str(effort_path)
            and _EFFORT_CACHE["mtime_ns"] == stat.st_mtime_ns
        ):
            return _EFFORT_CACHE["model"]
        model = joblib.load(effort_path)
        _EFFORT_CACHE["path"] = str(effort_path)
        _EFFORT_CACHE["mtime_ns"] = stat.st_mtime_ns
        _EFFORT_CACHE["model"] = model
        return model
    except Exception:
        return None


def predict_complexity_details(sql_script: str) -> dict[str, Any]:
    """
    Predict migration complexity, risk level, estimated effort,
    success probability, and class probabilities.
    """
    schema = parse_schema(sql_script)
    features = extract_features(schema)

    model_input = pd.DataFrame(
        [[features[column] for column in FEATURE_COLUMNS]],
        columns=FEATURE_COLUMNS,
    )

    model = _load_model()
    prediction = str(model.predict(model_input)[0])

    probabilities: dict[str, float] = {}
    confidence = 1.0
    if hasattr(model, "predict_proba"):
        proba_values = model.predict_proba(model_input)[0]
        probabilities = {
            str(cls): round(float(prob), 4)
            for cls, prob in zip(model.classes_, proba_values)
        }
        confidence = round(float(max(proba_values)), 4)

    effort_model = _load_effort_model()
    if effort_model is not None:
        est_minutes = max(2.0, float(effort_model.predict(model_input)[0]))
    else:
        est_minutes = max(
            2.0,
            features["table_count"] * 8.0 + features["column_count"] * 1.5,
        )
    est_minutes = round(est_minutes, 2)
    est_hours = round(est_minutes / 60.0, 2)

    # Success probability combines class probabilities with unsupported/trigger risk
    p_low = probabilities.get("LOW", 0.0)
    p_med = probabilities.get("MEDIUM", 0.0)
    unsupported_penalty = min(
        0.25,
        features["unsupported_feature_count"] * 0.06
        + features["trigger_count"] * 0.04,
    )
    success_prob = round(
        max(0.45, min(0.99, 0.72 + 0.25 * p_low + 0.12 * p_med - unsupported_penalty)),
        4,
    )

    return {
        "complexity": prediction,
        "risk_level": prediction,
        "confidence": confidence,
        "probabilities": probabilities,
        "estimated_effort_minutes": est_minutes,
        "estimated_effort_hours": est_hours,
        "success_probability": success_prob,
        "features": features,
    }


def predict_complexity(sql_script: str) -> str:
    """
    Predict migration complexity label ('LOW', 'MEDIUM', or 'HIGH') for a MySQL schema.
    """
    return predict_complexity_details(sql_script)["complexity"]


def get_model_metrics() -> dict[str, Any]:
    """
    Return persisted training and cross-validation metrics for the active model.
    """
    if not METRICS_PATH.is_file():
        return {"status": "unavailable"}

    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
