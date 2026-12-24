
from pathlib import Path
import json

import duckdb
import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    roc_auc_score,
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    brier_score_loss,
)

from xgboost import XGBClassifier


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "aeroiq.duckdb"
MODEL_DIR = ROOT / "models"

MODEL_DIR.mkdir(exist_ok=True)

CATEGORICAL = [
    "reporting_airline",
    "origin",
    "dest",
]

NUMERICAL = [
    "month",
    "dayofweek",
    "departure_hour",
    "distance",
    "crselapsedtime",
]

FEATURES = CATEGORICAL + NUMERICAL
TARGET = "is_delayed"


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    print("Loading flight data...")

    with duckdb.connect(
        str(DB_PATH), read_only=True
    ) as con:

        df = con.execute("""
            SELECT
                flightdate,
                reporting_airline,
                origin,
                dest,
                month,
                dayofweek,
                departure_hour,
                distance,
                crselapsedtime,
                is_delayed
            FROM flights
            WHERE is_delayed IN (0, 1)
              AND cancelled = 0
              AND diverted = 0
              AND flightdate >= '2025-01-01'
              AND flightdate < '2025-07-01'
        """).df()

    df = df.dropna(
        subset=FEATURES + [TARGET]
    ).copy()

    df[TARGET] = df[TARGET].astype(int)

    print(f"Eligible records: {len(df):,}")

    return df


# --------------------------------------------------
# TEMPORAL DATA SPLIT
# --------------------------------------------------

def split_data(df):

    train = df[df["flightdate"] < "2025-05-01"]

    validation = df[
        (df["flightdate"] >= "2025-05-01") &
        (df["flightdate"] < "2025-06-01")
    ]

    test = df[df["flightdate"] >= "2025-06-01"]

    print(f"Training records: {len(train):,}")
    print(f"Validation records: {len(validation):,}")
    print(f"Testing records: {len(test):,}")

    return train, validation, test


# --------------------------------------------------
# MODEL PIPELINE
# --------------------------------------------------

def build_model():

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore",
                    dtype="float32",
                ),
                CATEGORICAL,
            ),
            (
                "numerical",
                "passthrough",
                NUMERICAL,
            ),
        ]
    )

    classifier = XGBClassifier(
        n_estimators=150,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        tree_method="hist",
        eval_metric="logloss",
        random_state=42,
        n_jobs=4,
    )

    return Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier),
    ])


# --------------------------------------------------
# MODEL EVALUATION
# --------------------------------------------------

def evaluate(model, dataset, name):

    X = dataset[FEATURES]
    y = dataset[TARGET]

    probabilities = model.predict_proba(X)[:, 1]

    predictions = (probabilities >= 0.5).astype(int)

    metrics = {
        "records": len(dataset),
        "delay_prevalence": float(y.mean()),
        "baseline_accuracy": float(
            max(y.mean(), 1 - y.mean())
        ),
        "accuracy": float(
            accuracy_score(y, predictions)
        ),
        "roc_auc": float(
            roc_auc_score(y, probabilities)
        ),
        "average_precision": float(
            average_precision_score(y, probabilities)
        ),
        "precision": float(
            precision_score(
                y, predictions, zero_division=0
            )
        ),
        "recall": float(
            recall_score(
                y, predictions, zero_division=0
            )
        ),
        "f1_score": float(
            f1_score(
                y, predictions, zero_division=0
            )
        ),
        "brier_score": float(
            brier_score_loss(y, probabilities)
        ),
        "confusion_matrix": confusion_matrix(
            y, predictions, labels=[0, 1]
        ).tolist(),
    }

    print("\n" + "=" * 50)
    print(name.upper() + " RESULTS")
    print("=" * 50)

    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")

    return metrics


# --------------------------------------------------
# MAIN TRAINING PIPELINE
# --------------------------------------------------

def main():

    print("=" * 50)
    print("AEROIQ - FLIGHT DELAY RISK ENGINE")
    print("=" * 50)

    df = load_data()

    train, validation, test = split_data(df)

    model = build_model()

    print("\nTraining XGBoost model...")
    print("This may take several minutes.")

    model.fit(
        train[FEATURES],
        train[TARGET],
    )

    validation_metrics = evaluate(
        model, validation, "Validation"
    )

    test_metrics = evaluate(
        model, test, "Test"
    )

    joblib.dump(
        model,
        MODEL_DIR / "delay_model.joblib",
    )

    results = {
        "model": "XGBoost",
        "features": FEATURES,
        "training_records": len(train),
        "validation": validation_metrics,
        "test": test_metrics,
    }

    with open(
        MODEL_DIR / "metrics.json", "w"
    ) as file:
        json.dump(results, file, indent=4)

    print("\nModel saved successfully.")
    print("Metrics saved successfully.")
    print("AEROIQ ML PIPELINE COMPLETED.")


if __name__ == "__main__":
    main()
