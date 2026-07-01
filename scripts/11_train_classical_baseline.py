"""Train and evaluate an interpretable classical ATL baseline."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np
from sklearn.ensemble import RandomForestClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.eval_metrics import compute_binary_metrics, metrics_table_row
from atl_lidar.features import FEATURE_NAMES, extract_event_features, load_event_tensor, load_split_rows


TABLE_COLUMNS = [
    "method",
    "threshold",
    "alarm_recall",
    "safe_false_alarm_rate",
    "balanced_accuracy",
    "f1",
    "auroc",
    "auprc",
    "detection_height_latency_mm",
    "tp",
    "fp",
    "tn",
    "fn",
]

PRED_COLUMNS = [
    "event_id",
    "split",
    "class_label",
    "label_id",
    "score",
    "prediction",
    "threshold",
    "tensor_path",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a classical ATL baseline on interpretable features.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--split", required=True, help="Split CSV or JSON file.")
    parser.add_argument("--seed", type=int, default=0, help="Random seed.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid config line {line_no}: {raw_line}")
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def write_csv(path: Path, rows: List[Dict[str, str]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def build_feature_rows(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    output: List[Dict[str, object]] = []
    for row in rows:
        x, heights = load_event_tensor(row["tensor_path"])
        features = extract_event_features(x, heights)
        output.append({"row": row, "features": features})
    return output


def feature_matrix(feature_rows: List[Dict[str, object]]) -> np.ndarray:
    return np.asarray(
        [[float(item["features"][name]) for name in FEATURE_NAMES] for item in feature_rows],
        dtype=np.float32,
    )


def probability_for_alarm(model: RandomForestClassifier, x: np.ndarray) -> np.ndarray:
    probabilities = model.predict_proba(x)
    classes = list(model.classes_)
    if 1 not in classes:
        return np.zeros(x.shape[0], dtype=np.float32)
    return probabilities[:, classes.index(1)].astype(np.float32)


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    split_rows = load_split_rows(Path(args.split))
    feature_rows = build_feature_rows(split_rows)
    train_rows = [item for item in feature_rows if item["row"]["split"] == "train"]
    if not train_rows:
        raise ValueError("No train rows found in split.")

    x_train = feature_matrix(train_rows)
    y_train = np.asarray([int(item["row"]["label_id"]) for item in train_rows], dtype=np.int32)
    x_all = feature_matrix(feature_rows)

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=4,
        min_samples_leaf=1,
        class_weight="balanced",
        random_state=args.seed,
    )
    model.fit(x_train, y_train)
    scores = probability_for_alarm(model, x_all)
    threshold = 0.5
    preds = (scores >= threshold).astype(np.int32)

    prediction_rows: List[Dict[str, str]] = []
    feature_output_rows: List[Dict[str, str]] = []
    for item, score, pred in zip(feature_rows, scores, preds):
        row = item["row"]
        prediction_rows.append(
            {
                "event_id": row["event_id"],
                "split": row["split"],
                "class_label": row["class_label"],
                "label_id": row["label_id"],
                "score": f"{float(score):.6f}",
                "prediction": str(int(pred)),
                "threshold": f"{threshold:.6f}",
                "tensor_path": row["tensor_path"],
            }
        )
        feature_output = {
            "event_id": row["event_id"],
            "split": row["split"],
            "class_label": row["class_label"],
            "label_id": row["label_id"],
        }
        feature_output.update({name: f"{float(item['features'][name]):.6f}" for name in FEATURE_NAMES})
        feature_output_rows.append(feature_output)

    eval_rows = [row for row in prediction_rows if row["split"] == "test"] or prediction_rows
    metrics = compute_binary_metrics(
        [int(row["label_id"]) for row in eval_rows],
        [float(row["score"]) for row in eval_rows],
        threshold,
    )
    table_row = metrics_table_row("Classical RF", metrics, [])

    run_dir = Path(paths["runs_dir"]) / "baseline_classical"
    run_dir.mkdir(parents=True, exist_ok=True)
    pred_path = run_dir / "predictions.csv"
    features_path = run_dir / "features.csv"
    importance_path = run_dir / "feature_importance.csv"
    write_csv(pred_path, prediction_rows, PRED_COLUMNS)
    write_csv(features_path, feature_output_rows, ["event_id", "split", "class_label", "label_id", *FEATURE_NAMES])
    write_csv(
        importance_path,
        [
            {"feature": name, "importance": f"{float(value):.8f}"}
            for name, value in sorted(
                zip(FEATURE_NAMES, model.feature_importances_), key=lambda item: item[1], reverse=True
            )
        ],
        ["feature", "importance"],
    )
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    table_path = Path(paths["reports_dir"]) / "tables" / "table_classical_baseline.csv"
    write_csv(table_path, [table_row], TABLE_COLUMNS)
    report_path = Path(paths["reports_dir"]) / "11_classical_baseline.md"
    report_path.write_text(
        "\n".join(
            [
                "# Classical Baseline",
                "",
                f"- Split: `{args.split}`",
                f"- Predictions: `{pred_path}`",
                f"- Features: `{features_path}`",
                f"- Feature importance: `{importance_path}`",
                f"- Table: `{table_path}`",
                "",
                "## Feature Families",
                "",
                "- gap statistics",
                "- side distance change",
                "- side slope change",
                "- height trajectory features",
                "- scan discontinuity features",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"Wrote predictions: {pred_path}")
    print(f"Wrote table: {table_path}")
    print(f"Wrote report: {report_path}")
    print(f"Test alarm_recall={table_row['alarm_recall']} safe_false_alarm_rate={table_row['safe_false_alarm_rate']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
