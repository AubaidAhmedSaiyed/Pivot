from datetime import datetime, timezone
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.feature_extractor import FEATURE_COLUMNS
from ml.synthetic_dataset import get_combined_dataset

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "complexity_model.pkl"
EFFORT_MODEL_PATH = BASE_DIR / "effort_model.pkl"
METRICS_PATH = BASE_DIR / "model_metrics.json"


def _compute_effort_minutes(df: pd.DataFrame) -> pd.Series:
    return (
        df["table_count"] * 8.0
        + df["column_count"] * 1.5
        + df["foreign_key_count"] * 4.0
        + df["index_count"] * 2.0
        + df["constraint_count"] * 1.5
        + df["trigger_count"] * 15.0
        + df["unsupported_feature_count"] * 20.0
        + df["unsigned_type_count"] * 1.5
        + df["on_update_count"] * 5.0
    ).round(2)


def _build_candidates() -> dict:
    return {
        "GradientBoostingClassifier": GradientBoostingClassifier(
            n_estimators=180,
            learning_rate=0.06,
            max_depth=3,
            subsample=0.85,
            random_state=42,
        ),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=300,
            max_depth=12,
            min_samples_split=4,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
        ),
        "ExtraTreesClassifier": ExtraTreesClassifier(
            n_estimators=300,
            max_depth=14,
            min_samples_split=4,
            class_weight="balanced",
            random_state=42,
        ),
        "LogisticRegression": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=2000,
                        class_weight="balanced",
                        C=1.5,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }


def _extract_feature_importance(model, feature_columns: list[str]) -> dict[str, float]:
    estimator = model.named_steps["clf"] if isinstance(model, Pipeline) else model

    if hasattr(estimator, "feature_importances_"):
        series = pd.Series(estimator.feature_importances_, index=feature_columns)
    elif hasattr(estimator, "coef_"):
        importances = abs(estimator.coef_).mean(axis=0)
        total = importances.sum() or 1.0
        series = pd.Series(importances / total, index=feature_columns)
    else:
        return {}

    return {
        k: round(float(v), 4)
        for k, v in series.sort_values(ascending=False).items()
    }


def train_model():
    dataset = get_combined_dataset()
    x = dataset[FEATURE_COLUMNS]
    y = dataset["complexity"]

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    candidates = _build_candidates()
    benchmarks = []

    best_name = None
    best_model = None
    best_cv_mean = -1.0
    best_cv_std = 0.0

    for name, candidate in candidates.items():
        scores = cross_val_score(candidate, x_train, y_train, cv=cv, scoring="accuracy")
        cv_mean = float(scores.mean())
        cv_std = float(scores.std())
        benchmarks.append(
            {
                "model": name,
                "cv_accuracy_mean": round(cv_mean, 4),
                "cv_accuracy_std": round(cv_std, 4),
            }
        )
        if cv_mean > best_cv_mean:
            best_cv_mean = cv_mean
            best_cv_std = cv_std
            best_name = name
            best_model = candidate

    best_model.fit(x_train, y_train)
    y_pred = best_model.predict(x_test)
    y_proba = best_model.predict_proba(x_test)

    accuracy = float(accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    roc_auc = float(
        roc_auc_score(
            y_test,
            y_proba,
            multi_class="ovr",
            average="weighted",
            labels=list(best_model.classes_),
        )
    )

    report_dict = classification_report(
        y_test,
        y_pred,
        output_dict=True,
        zero_division=0,
    )
    cm_labels = list(best_model.classes_)
    cm = confusion_matrix(y_test, y_pred, labels=cm_labels).tolist()
    feature_importance = _extract_feature_importance(best_model, FEATURE_COLUMNS)

    joblib.dump(best_model, MODEL_PATH)

    # Train effort estimation regressor on the same train/test split
    y_effort = _compute_effort_minutes(dataset)
    y_effort_train = y_effort.loc[x_train.index]
    y_effort_test = y_effort.loc[x_test.index]

    effort_model = ExtraTreesRegressor(
        n_estimators=250,
        max_depth=14,
        random_state=42,
    )
    effort_model.fit(x_train, y_effort_train)
    y_effort_pred = effort_model.predict(x_test)
    effort_mae = float(mean_absolute_error(y_effort_test, y_effort_pred))
    effort_r2 = float(r2_score(y_effort_test, y_effort_pred))
    joblib.dump(effort_model, EFFORT_MODEL_PATH)

    metrics = {
        "model_name": best_name,
        "effort_model_name": "ExtraTreesRegressor",
        "effort_mae_minutes": round(effort_mae, 2),
        "effort_r2": round(effort_r2, 4),
        "dataset_size": int(len(dataset)),
        "train_size": int(len(x_train)),
        "test_size": int(len(x_test)),
        "feature_count": len(FEATURE_COLUMNS),
        "class_distribution": {str(k): int(v) for k, v in y.value_counts().items()},
        "cv_folds": 5,
        "cv_accuracy_mean": round(best_cv_mean, 4),
        "cv_accuracy_std": round(best_cv_std, 4),
        "test_accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "roc_auc_ovr": round(roc_auc, 4),
        "classes": cm_labels,
        "confusion_matrix": cm,
        "classification_report": report_dict,
        "feature_importance": feature_importance,
        "candidate_benchmarks": sorted(
            benchmarks, key=lambda b: b["cv_accuracy_mean"], reverse=True
        ),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print("\nCANDIDATE BENCHMARKS (5-Fold Stratified CV)")
    for b in metrics["candidate_benchmarks"]:
        print(
            f"  - {b['model']}: {b['cv_accuracy_mean'] * 100:.2f}% "
            f"(+/- {b['cv_accuracy_std'] * 100:.2f}%)"
        )

    print(f"\nSELECTED MODEL: {best_name}")
    print(f"MODEL SAVED: {MODEL_PATH}")
    print(f"METRICS SAVED: {METRICS_PATH}")
    print(f"Dataset samples : {len(dataset)} (train={len(x_train)}, test={len(x_test)})")
    print(f"5-Fold CV Accuracy : {best_cv_mean * 100:.2f}%")
    print(f"Test Accuracy      : {accuracy * 100:.2f}%")
    print(f"Macro F1           : {macro_f1 * 100:.2f}%")
    print(f"Weighted ROC-AUC   : {roc_auc:.4f}")
    print(f"Effort MAE         : {effort_mae:.2f} min (R2={effort_r2:.4f})")
    print("\nCLASSIFICATION REPORT")
    print(classification_report(y_test, y_pred, zero_division=0))

    return best_model


if __name__ == "__main__":
    train_model()
