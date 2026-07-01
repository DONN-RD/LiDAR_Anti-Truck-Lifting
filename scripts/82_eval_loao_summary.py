"""Aggregate K11 saliency-keyframe LOAO predictions."""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import (
    append_status,
    exact_upper_bound,
    fnum,
    inum,
    markdown_table,
    read_csv,
    read_json,
    read_yaml,
    write_csv,
    write_text,
    zero_failure_required_n,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate K11 saliency LOAO summary.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--run-prefix", default="k11_saliency_loao")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--risk-target", type=float, default=0.001)
    parser.add_argument("--out", default="reports/k11_saliency_loao_report.md")
    return parser.parse_args()


def run_identity(path: Path, prefix: str) -> Tuple[str, int, str]:
    pattern = rf"^{re.escape(prefix)}_(?P<model>[^_]+)_seed(?P<seed>\d+)_fold(?P<fold>\d+)$"
    match = re.match(pattern, path.name)
    if not match:
        config = read_json(path / "config.json")
        return str(config.get("model", "")), int(config.get("seed", 0)), ""
    return match.group("model"), int(match.group("seed")), match.group("fold")


def confusion(rows: Iterable[Dict[str, str]], threshold: float) -> Dict[str, object]:
    tp = fp = tn = fn = 0
    for row in rows:
        label = inum(row.get("label_id"))
        pred = 1 if fnum(row.get("score")) >= threshold else 0
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1:
            fn += 1
        elif pred == 1:
            fp += 1
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = fp + tn
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    specificity = tn / n_safe if n_safe else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + specificity),
        "precision": precision,
        "f1": f1,
    }


def fmt(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.6f}"


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    runs_dir = Path(str(paths.get("runs_dir", "runs")))
    hard_alarm = str(paths.get("hard_alarm_event_id", "alarm:portatl_alarm_0001"))
    run_dirs = sorted([path for path in runs_dir.glob(f"{args.run_prefix}_*_seed*_fold*") if (path / "test_predictions.csv").exists()])
    if not run_dirs:
        raise RuntimeError(f"No K11 run dirs found under {runs_dir}")

    detail_rows: List[Dict[str, object]] = []
    alarm_rows: List[Dict[str, object]] = []
    grouped_predictions: Dict[Tuple[str, int], List[Dict[str, str]]] = defaultdict(list)
    for run_dir in run_dirs:
        model, seed, fold = run_identity(run_dir, args.run_prefix)
        test_rows = read_csv(run_dir / "test_predictions.csv")
        val_rows = read_csv(run_dir / "val_predictions.csv")
        metrics_json = read_json(run_dir / "test_metrics.json")
        metrics = confusion(test_rows, args.threshold)
        grouped_predictions[(model, seed)].extend(test_rows)
        heldout = next((row for row in test_rows if inum(row.get("label_id")) == 1), {})
        semantic = metrics_json.get("semantic_metrics", {}) if isinstance(metrics_json, dict) else {}
        detail_rows.append(
            {
                "run_name": run_dir.name,
                "model": model,
                "seed": seed,
                "fold": fold,
                "heldout_alarm": heldout.get("event_id", ""),
                "heldout_score": fmt(fnum(heldout.get("score"))),
                "heldout_detected": "yes" if fnum(heldout.get("score")) >= args.threshold else "no",
                "false_alarms": metrics["fp"],
                "test_safe": metrics["n_safe"],
                "test_alarm": metrics["n_alarm"],
                "val_rows": len(val_rows),
                "semantic_macro_f1": fmt(semantic.get("macro_f1", "")),
                "semantic_mean_iou": fmt(semantic.get("mean_iou", "")),
                "run_dir": str(run_dir),
            }
        )
        alarm_rows.append(
            {
                "model": model,
                "seed": seed,
                "fold": fold,
                "heldout_alarm": heldout.get("event_id", ""),
                "score": fmt(fnum(heldout.get("score"))),
                "detected": "yes" if fnum(heldout.get("score")) >= args.threshold else "no",
                "is_p0": "yes" if heldout.get("event_id") == hard_alarm else "no",
                "false_alarms": metrics["fp"],
                "test_safe": metrics["n_safe"],
            }
        )

    summary_rows: List[Dict[str, object]] = []
    threshold_rows: List[Dict[str, object]] = []
    for (model, seed), rows in sorted(grouped_predictions.items()):
        metrics = confusion(rows, args.threshold)
        p0 = next((row for row in rows if row.get("event_id") == hard_alarm), None)
        missed = sorted([row.get("event_id", "") for row in rows if inum(row.get("label_id")) == 1 and fnum(row.get("score")) < args.threshold])
        miss_upper = exact_upper_bound(int(metrics["fn"]), int(metrics["n_alarm"]), args.confidence)
        far_upper = exact_upper_bound(int(metrics["fp"]), int(metrics["n_safe"]), args.confidence)
        summary_rows.append(
            {
                "model": model,
                "seed": seed,
                "folds": len([row for row in alarm_rows if row["model"] == model and row["seed"] == seed]),
                "alarm_detected": f"{metrics['tp']}/{metrics['n_alarm']}",
                "false_alarms": f"{metrics['fp']}/{metrics['n_safe']}",
                "alarm_recall": fmt(metrics["alarm_recall"]),
                "safe_false_alarm_rate": fmt(metrics["safe_false_alarm_rate"]),
                "balanced_accuracy": fmt(metrics["balanced_accuracy"]),
                "f1": fmt(metrics["f1"]),
                "miss_upper95": fmt(miss_upper),
                "false_alarm_upper95": fmt(far_upper),
                "p0_score": "" if p0 is None else fmt(fnum(p0.get("score"))),
                "p0_detected": "" if p0 is None else ("yes" if fnum(p0.get("score")) >= args.threshold else "no"),
                "missed_alarm_events": ";".join(missed),
            }
        )
        for threshold in sorted(set([i / 100 for i in range(0, 101)] + [fnum(row.get("score")) for row in rows])):
            cur = confusion(rows, threshold)
            threshold_rows.append(
                {
                    "model": model,
                    "seed": seed,
                    "threshold": fmt(threshold),
                    "alarm_detected": f"{cur['tp']}/{cur['n_alarm']}",
                    "false_alarms": f"{cur['fp']}/{cur['n_safe']}",
                    "alarm_recall": fmt(cur["alarm_recall"]),
                    "safe_false_alarm_rate": fmt(cur["safe_false_alarm_rate"]),
                    "balanced_accuracy": fmt(cur["balanced_accuracy"]),
                }
            )

    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    write_csv(
        tables_dir / "table_k11_saliency_loao_detail.csv",
        detail_rows,
        [
            "run_name",
            "model",
            "seed",
            "fold",
            "heldout_alarm",
            "heldout_score",
            "heldout_detected",
            "false_alarms",
            "test_safe",
            "test_alarm",
            "val_rows",
            "semantic_macro_f1",
            "semantic_mean_iou",
            "run_dir",
        ],
    )
    write_csv(
        tables_dir / "table_k11_saliency_loao_summary.csv",
        summary_rows,
        [
            "model",
            "seed",
            "folds",
            "alarm_detected",
            "false_alarms",
            "alarm_recall",
            "safe_false_alarm_rate",
            "balanced_accuracy",
            "f1",
            "miss_upper95",
            "false_alarm_upper95",
            "p0_score",
            "p0_detected",
            "missed_alarm_events",
        ],
    )
    write_csv(
        tables_dir / "table_k11_alarm_by_alarm.csv",
        alarm_rows,
        ["model", "seed", "fold", "heldout_alarm", "score", "detected", "is_p0", "false_alarms", "test_safe"],
    )
    write_csv(
        tables_dir / "table_k11_threshold_curve.csv",
        threshold_rows,
        ["model", "seed", "threshold", "alarm_detected", "false_alarms", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy"],
    )

    baseline_rows = read_csv(tables_dir / "table_semantic_multitask_loao_summary.csv")
    baseline_text = "K5 baseline table not found."
    if baseline_rows:
        baseline_text = markdown_table(
            ["policy", "alarm detected", "false alarms", "recall", "FAR", "BA"],
            [
                [
                    row.get("policy", ""),
                    row.get("alarm_detected", ""),
                    row.get("false_alarms", ""),
                    row.get("alarm_recall", ""),
                    row.get("safe_false_alarm_rate", ""),
                    row.get("balanced_accuracy", ""),
                ]
                for row in baseline_rows
            ],
        )
    required_n = zero_failure_required_n(args.risk_target, args.confidence)
    report = "\n".join(
        [
            "# K11 Saliency-Keyframe LOAO Report",
            "",
            "## K11 Summary",
            "",
            markdown_table(
                ["model", "seed", "folds", "alarm detected", "false alarms", "recall", "FAR", "BA", "P0 detected"],
                [
                    [
                        row["model"],
                        row["seed"],
                        row["folds"],
                        row["alarm_detected"],
                        row["false_alarms"],
                        row["alarm_recall"],
                        row["safe_false_alarm_rate"],
                        row["balanced_accuracy"],
                        row["p0_detected"],
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## K5 Fixed-Keyframe Baseline",
            "",
            baseline_text,
            "",
            "## Boundary",
            "",
            "- K11 evaluates offline processed saliency-keyframe tensors and real held-out event splits.",
            "- Replay/live domain-gap evidence from the companion ATL project means offline replay results must not be presented as online field-log equivalence.",
            f"- Zero-failure samples required for risk target {args.risk_target} at {args.confidence:.2f} confidence: {required_n}.",
            "- Current K11 outputs remain development evidence unless validated against matched online point-cloud/log pairs.",
            "",
            "## Outputs",
            "",
            "- `reports/tables/table_k11_saliency_loao_summary.csv`",
            "- `reports/tables/table_k11_alarm_by_alarm.csv`",
            "- `reports/tables/table_k11_threshold_curve.csv`",
            "",
        ]
    )
    write_text(args.out, report)
    append_status(f"K11 saliency LOAO summary generated from {len(run_dirs)} run dirs")
    print(f"Wrote {args.out}")
    print(f"Wrote {tables_dir / 'table_k11_saliency_loao_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
