"""Audit event-length and metadata leakage for ATL splits."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.eval_metrics import compute_binary_metrics


FEATURE_SETS = {
    "frames_only": ["frames"],
    "length_metadata": ["frames", "log_frames", "file_size_bytes", "log_file_size_bytes", "duration_sec"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit ATL event-length leakage.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640", help="Run prefix for report context.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: List[Dict[str, object]], fields: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


def duration_by_event(height_path: Path) -> Dict[str, float]:
    if not height_path.exists():
        return {}
    rows = read_csv(height_path)
    grouped: Dict[str, List[str]] = {}
    for row in rows:
        event_id = row.get("event_id", "")
        timestamp = row.get("timestamp", "")
        if event_id and timestamp:
            grouped.setdefault(event_id, []).append(timestamp)
    out: Dict[str, float] = {}
    for event_id, timestamps in grouped.items():
        parsed = []
        for value in timestamps:
            try:
                parsed.append(dt.datetime.fromisoformat(value))
            except ValueError:
                pass
        if len(parsed) >= 2:
            out[event_id] = max(0.0, (max(parsed) - min(parsed)).total_seconds())
    return out


def build_feature_lookup(paths: Dict[str, str]) -> Dict[str, Dict[str, float]]:
    index_rows = read_csv(Path(paths["processed_dir"]) / "atl_index.csv")
    durations = duration_by_event(Path(paths["processed_dir"]) / "atl_heights.csv")
    lookup: Dict[str, Dict[str, float]] = {}
    for row in index_rows:
        event_id = row["event_id"]
        frames = float(row.get("frames", 0) or 0)
        source_path = Path(row.get("source_path", ""))
        file_size = float(source_path.stat().st_size) if source_path.exists() else 0.0
        duration = float(durations.get(event_id, 0.0))
        lookup[event_id] = {
            "frames": frames,
            "log_frames": float(np.log1p(frames)),
            "file_size_bytes": file_size,
            "log_file_size_bytes": float(np.log1p(file_size)),
            "duration_sec": duration,
        }
    return lookup


def matrix(rows: List[Dict[str, str]], lookup: Dict[str, Dict[str, float]], features: List[str]) -> np.ndarray:
    return np.asarray(
        [[float(lookup[row["event_id"]].get(feature, 0.0)) for feature in features] for row in rows],
        dtype=np.float32,
    )


def choose_threshold(y_val: List[int], scores: List[float]) -> float:
    if not y_val:
        return 0.5
    candidates = sorted(set(scores + [0.0, 0.5, 1.0]))
    best = None
    for threshold in candidates:
        metrics = compute_binary_metrics(y_val, scores, threshold)
        key = (
            float(metrics["balanced_accuracy"] or 0.0),
            float(metrics["alarm_recall"] or 0.0),
            -float(metrics["safe_false_alarm_rate"] or 0.0),
            threshold,
        )
        if best is None or key > best[0]:
            best = (key, threshold)
    return float(best[1]) if best else 0.5


def evaluate_seed(seed_path: Path, lookup: Dict[str, Dict[str, float]]) -> List[Dict[str, object]]:
    split_rows = read_csv(seed_path)
    train_rows = [row for row in split_rows if row["split"] == "train" and row["event_id"] in lookup]
    val_rows = [row for row in split_rows if row["split"] == "val" and row["event_id"] in lookup]
    test_rows = [row for row in split_rows if row["split"] == "test" and row["event_id"] in lookup]
    seed = seed_path.stem.replace("seed", "").replace("_split", "")
    output: List[Dict[str, object]] = []
    for model_name, features in FEATURE_SETS.items():
        x_train = matrix(train_rows, lookup, features)
        y_train = np.asarray([int(row["label_id"]) for row in train_rows], dtype=np.int32)
        x_val = matrix(val_rows, lookup, features)
        y_val = [int(row["label_id"]) for row in val_rows]
        x_test = matrix(test_rows, lookup, features)
        y_test = [int(row["label_id"]) for row in test_rows]
        model = make_pipeline(
            StandardScaler(),
            LogisticRegression(class_weight="balanced", solver="liblinear", random_state=17),
        )
        model.fit(x_train, y_train)
        val_scores = model.predict_proba(x_val)[:, list(model.classes_).index(1)].tolist()
        threshold = choose_threshold(y_val, val_scores)
        test_scores = model.predict_proba(x_test)[:, list(model.classes_).index(1)].tolist()
        metrics = compute_binary_metrics(y_test, test_scores, threshold)
        output.append(
            {
                "seed": seed,
                "model": model_name,
                "features": ";".join(features),
                "threshold": f"{threshold:.6f}",
                "n_train": len(train_rows),
                "n_val": len(val_rows),
                "n_test": len(test_rows),
                "alarm_recall": metrics["alarm_recall"],
                "safe_false_alarm_rate": metrics["safe_false_alarm_rate"],
                "balanced_accuracy": metrics["balanced_accuracy"],
                "f1": metrics["f1"],
                "auroc": metrics["auroc"],
                "auprc": metrics["auprc"],
                "tp": metrics["tp"],
                "fp": metrics["fp"],
                "tn": metrics["tn"],
                "fn": metrics["fn"],
            }
        )
    return output


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(value: object) -> str:
        return str(value).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def build_report(run_prefix: str, rows: List[Dict[str, object]]) -> str:
    grouped: Dict[str, List[Dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["model"]), []).append(row)
    summary_rows = []
    for model, group in sorted(grouped.items()):
        summary_rows.append(
            (
                model,
                len(group),
                f"{sum(float(row['alarm_recall'] or 0.0) for row in group) / len(group):.3f}",
                f"{sum(float(row['safe_false_alarm_rate'] or 0.0) for row in group) / len(group):.3f}",
                f"{sum(float(row['balanced_accuracy'] or 0.0) for row in group) / len(group):.3f}",
                f"{sum(float(row['auprc'] or 0.0) for row in group) / len(group):.3f}",
            )
        )
    return "\n".join(
        [
            "# Event Length Leakage Audit",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Run prefix: `{run_prefix}`",
            "",
            "## Summary",
            "",
            table(
                ["Leak model", "Rows", "Mean recall", "Mean FAR", "Mean BA", "Mean AUPRC"],
                summary_rows,
            ),
            "",
            "## Interpretation",
            "",
            "- This audit intentionally uses only event length and metadata features.",
            "- High performance here means downstream models may exploit event duration or file-size artifacts.",
            "- The fixed-keyframe dataset from scripts/63_resample_keyframes.py is intended to reduce this leakage path.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    processed_dir = Path(paths["processed_dir"])
    reports_dir = Path(paths["reports_dir"])
    lookup = build_feature_lookup(paths)
    rows: List[Dict[str, object]] = []
    for seed_path in sorted((processed_dir / "splits").glob("seed*_split.csv")):
        rows.extend(evaluate_seed(seed_path, lookup))
    table_path = reports_dir / "tables" / "table_event_length_leakage.csv"
    fields = [
        "seed",
        "model",
        "features",
        "threshold",
        "n_train",
        "n_val",
        "n_test",
        "alarm_recall",
        "safe_false_alarm_rate",
        "balanced_accuracy",
        "f1",
        "auroc",
        "auprc",
        "tp",
        "fp",
        "tn",
        "fn",
    ]
    write_csv(table_path, rows, fields)
    report_path = reports_dir / "event_length_leakage_audit.md"
    report_path.write_text(build_report(args.run_prefix, rows), encoding="utf-8")
    print(f"Wrote {table_path}")
    print(f"Wrote {report_path}")
    print(f"Leakage rows: {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
