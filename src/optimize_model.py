
import json
import joblib
import numpy as np

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
    confusion_matrix,
)

from train_model import (
    load_data,
    split_data,
    FEATURES,
    TARGET,
    MODEL_DIR,
)


def main():

    print("AEROIQ - THRESHOLD OPTIMIZATION")

    model = joblib.load(
        MODEL_DIR / "delay_model.joblib"
    )

    df = load_data()
    _, validation, test = split_data(df)

    # Choose threshold using validation data only
    y_val = validation[TARGET]

    val_probs = model.predict_proba(
        validation[FEATURES]
    )[:, 1]

    best_threshold = 0.5
    best_f1 = -1

    print("\nVALIDATION THRESHOLD COMPARISON")
    print("-" * 60)

    print(
        f"{'Threshold':>10}"
        f"{'Precision':>12}"
        f"{'Recall':>12}"
        f"{'F1':>12}"
    )

    for threshold in np.arange(0.10, 0.51, 0.025):

        predictions = (
            val_probs >= threshold
        ).astype(int)

        precision = precision_score(
            y_val, predictions, zero_division=0
        )

        recall = recall_score(
            y_val, predictions, zero_division=0
        )

        f1 = f1_score(
            y_val, predictions, zero_division=0
        )

        print(
            f"{threshold:>10.3f}"
            f"{precision:>12.4f}"
            f"{recall:>12.4f}"
            f"{f1:>12.4f}"
        )

        if f1 > best_f1:
            best_f1 = f1
            best_threshold = float(threshold)

    print(
        f"\nSelected threshold: "
        f"{best_threshold:.3f}"
    )

    # Evaluate selected threshold on test data
    y_test = test[TARGET]

    test_probs = model.predict_proba(
        test[FEATURES]
    )[:, 1]

    test_predictions = (
        test_probs >= best_threshold
    ).astype(int)

    results = {
        "threshold": best_threshold,
        "validation_f1": float(best_f1),
        "test_accuracy": float(
            accuracy_score(y_test, test_predictions)
        ),
        "test_precision": float(
            precision_score(
                y_test, test_predictions,
                zero_division=0
            )
        ),
        "test_recall": float(
            recall_score(
                y_test, test_predictions,
                zero_division=0
            )
        ),
        "test_f1": float(
            f1_score(
                y_test, test_predictions,
                zero_division=0
            )
        ),
        "test_alert_rate": float(
            test_predictions.mean()
        ),
        "confusion_matrix": confusion_matrix(
            y_test, test_predictions,
            labels=[0, 1]
        ).tolist(),
    }

    print("\nOPTIMIZED TEST RESULTS")
    print("-" * 60)

    for key, value in results.items():
        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")

    with open(
        MODEL_DIR / "optimized_metrics.json", "w"
    ) as file:
        json.dump(results, file, indent=4)

    print("\nOptimization results saved.")


if __name__ == "__main__":
    main()
