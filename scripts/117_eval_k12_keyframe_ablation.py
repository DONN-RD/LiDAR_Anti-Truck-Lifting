"""Aggregate K12 keyframe-ablation LOAO predictions."""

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
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate K12 keyframe ablation summary.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--manifest", default="processed/ablation_indices/k12_keyframe_ablation_manifest.csv")
    parser.add_argument("--run-prefix", default="k12_keyframe_ablation")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--out", default="reports/k12_keyframe_ablation_report.md")
    return parser.parse_args()


def fmt(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.6f}"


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


def parse_run_identity(run_dir: Path, prefix: str) -> Tuple[str, str, int, str]:
    pattern = rf"^{re.escape(prefix)}_(?P<variant>.+)_(?P<model>cnn|tcn|transformer)_seed(?P<seed>\d+)_fold(?P<fold>\d+)$"
    match = re.match(pattern, run_dir.name)
    if match:
        return match.group("variant"), match.group("model"), int(match.group("seed")), match.group("fold")
    config = read_json(run_dir / "config.json")
    return "", str(config.get("model", "")), int(config.get("seed", 0)), ""


def model_decision(summary_rows: List[Dict[str, object]]) -> str:
    full_rows = [row for row in summary_rows if int(row.get("folds", 0)) >= 13]
    if not summary_rows:
        return "No K12 runs were available for decision."
    if not full_rows:
        return "Only smoke rows are available; no K12 variant is eligible for a research-performance decision yet."
    candidates = full_rows
    best = sorted(
        candidates,
        key=lambda row: (
            0 if row.get("p0_detected") == "yes" else 1,
            -fnum(str(row.get("alarm_recall", "")), 0.0),
            fnum(str(row.get("safe_false_alarm_rate", "")), 1.0),
        ),
    )[0]
    if best.get("p0_detected") == "yes" and fnum(str(best.get("alarm_recall", "")), 0.0) >= 1.0:
        false_alarm_count = int(str(best.get("false_alarms", "0/0")).split("/")[0])
        qualifier = "near the K5 false-alarm baseline" if false_alarm_count <= 9 else "with elevated false alarms requiring K14 policy control"
        return (
            f"Best current K12 candidate is {best.get('variant')} {best.get('model')} seed {best.get('seed')}: "
            f"13/13 alarms and P0 detected, false alarms {best.get('false_alarms')} {qualifier}."
        )
    if best.get("p0_detected") == "yes":
        return (
            f"Best current K12 low-FAR candidate is {best.get('variant')} {best.get('model')} seed {best.get('seed')}: "
            f"P0 detected but alarm recall is {best.get('alarm_detected')}; continue K14/K13 diagnostics."
        )
    return "No current K12 candidate recovers P0 at threshold 0.5; continue with K13/K14 diagnostics."


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    runs_dir = Path(str(paths.get("runs_dir", "runs")))
    hard_alarm = str(paths.get("hard_alarm_event_id", "alarm:portatl_alarm_0001"))
    manifest = {row["variant"]: row for row in read_csv(args.manifest) if row.get("variant")}

    run_dirs = sorted([path for path in runs_dir.glob(f"{args.run_prefix}_*_seed*_fold*") if (path / "test_predictions.csv").exists()])
    if not run_dirs:
        raise RuntimeError(f"No K12 run dirs found under {runs_dir}")

    detail_rows: List[Dict[str, object]] = []
    p0_rows: List[Dict[str, object]] = []
    grouped: Dict[Tuple[str, str, int], List[Dict[str, str]]] = defaultdict(list)
    for run_dir in run_dirs:
        variant, model, seed, fold = parse_run_identity(run_dir, args.run_prefix)
        test_rows = read_csv(run_dir / "test_predictions.csv")
        metrics = confusion(test_rows, args.threshold)
        grouped[(variant, model, seed)].extend(test_rows)
        heldout = next((row for row in test_rows if inum(row.get("label_id")) == 1), {})
        detail_rows.append(
            {
                "variant": variant,
                "keyframes": manifest.get(variant, {}).get("keyframes", ""),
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
                "run_dir": str(run_dir),
            }
        )
        p0 = next((row for row in test_rows if row.get("event_id") == hard_alarm), None)
        if p0 is not None:
            p0_rows.append(
                {
                    "variant": variant,
                    "keyframes": manifest.get(variant, {}).get("keyframes", ""),
                    "model": model,
                    "seed": seed,
                    "fold": fold,
                    "p0_score": fmt(fnum(p0.get("score"))),
                    "p0_detected": "yes" if fnum(p0.get("score")) >= args.threshold else "no",
                    "false_alarms": metrics["fp"],
                    "test_safe": metrics["n_safe"],
                    "run_dir": str(run_dir),
                }
            )

    summary_rows: List[Dict[str, object]] = []
    threshold_rows: List[Dict[str, object]] = []
    for (variant, model, seed), rows in sorted(grouped.items()):
        metrics = confusion(rows, args.threshold)
        p0 = next((row for row in rows if row.get("event_id") == hard_alarm), None)
        missed = sorted([row.get("event_id", "") for row in rows if inum(row.get("label_id")) == 1 and fnum(row.get("score")) < args.threshold])
        miss_upper = exact_upper_bound(int(metrics["fn"]), int(metrics["n_alarm"]), args.confidence)
        far_upper = exact_upper_bound(int(metrics["fp"]), int(metrics["n_safe"]), args.confidence)
        summary_rows.append(
            {
                "variant": variant,
                "keyframes": manifest.get(variant, {}).get("keyframes", ""),
                "model": model,
                "seed": seed,
                "folds": len([row for row in detail_rows if row["variant"] == variant and row["model"] == model and row["seed"] == seed]),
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
                    "variant": variant,
                    "keyframes": manifest.get(variant, {}).get("keyframes", ""),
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
        tables_dir / "table_k12_keyframe_ablation_detail.csv",
        detail_rows,
        [
            "variant",
            "keyframes",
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
            "run_dir",
        ],
    )
    write_csv(
        tables_dir / "table_k12_keyframe_ablation_summary.csv",
        summary_rows,
        [
            "variant",
            "keyframes",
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
        tables_dir / "table_k12_p0_scores.csv",
        p0_rows,
        ["variant", "keyframes", "model", "seed", "fold", "p0_score", "p0_detected", "false_alarms", "test_safe", "run_dir"],
    )
    write_csv(
        tables_dir / "table_k12_threshold_curve.csv",
        threshold_rows,
        ["variant", "keyframes", "model", "seed", "threshold", "alarm_detected", "false_alarms", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy"],
    )

    k11_rows = read_csv(tables_dir / "table_k11_saliency_loao_summary.csv")
    k11_text = "K11 summary table not found."
    if k11_rows:
        k11_text = markdown_table(
            ["model", "seed", "alarm detected", "false alarms", "P0 detected", "missed alarms"],
            [
                [
                    row.get("model", ""),
                    row.get("seed", ""),
                    row.get("alarm_detected", ""),
                    row.get("false_alarms", ""),
                    row.get("p0_detected", ""),
                    row.get("missed_alarm_events", ""),
                ]
                for row in k11_rows
            ],
        )

    report = "\n".join(
        [
            "# K12 Keyframe Representation Ablation",
            "",
            "## Summary",
            "",
            markdown_table(
                ["variant", "k", "model", "seed", "folds", "alarm detected", "false alarms", "BA", "P0 detected"],
                [
                    [
                        row["variant"],
                        row["keyframes"],
                        row["model"],
                        row["seed"],
                        row["folds"],
                        row["alarm_detected"],
                        row["false_alarms"],
                        row["balanced_accuracy"],
                        row["p0_detected"],
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## K11 Reference",
            "",
            k11_text,
            "",
            "## Current Decision",
            "",
            f"- {model_decision(summary_rows)}",
            "- Treat rows with fewer than 13 LOAO folds as smoke evidence only.",
            "",
            "## Boundary",
            "",
            "- K12 isolates keyframe representation while keeping labels and LOAO splits fixed.",
            "- Extra k8/k12 frames have event supervision; beam semantic labels remain the human-confirmed subset.",
            "- A K12 improvement is not a field-safety claim unless later K14/K15/K17 checks close policy, robustness, and replay/live gaps.",
            "",
            "## Outputs",
            "",
            "- `reports/tables/table_k12_keyframe_ablation_summary.csv`",
            "- `reports/tables/table_k12_p0_scores.csv`",
            "- `reports/tables/table_k12_threshold_curve.csv`",
            "",
        ]
    )
    write_text(args.out, report)
    append_status(f"K12 keyframe ablation summary generated from {len(run_dirs)} run dirs")
    print(f"Wrote {args.out}")
    print(f"Wrote {tables_dir / 'table_k12_keyframe_ablation_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
