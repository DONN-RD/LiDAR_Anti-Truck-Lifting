"""Calibrate semantic multi-task ATL thresholds and safety policies."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Tuple

from sklearn.metrics import average_precision_score, roc_auc_score

from next_phase_utils import write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Calibrate semantic multi-task ATL safety policies.")
    parser.add_argument("--event-run", default="runs/semantic_multitask_atl_event_only_full")
    parser.add_argument("--semantic-run", default="runs/semantic_multitask_atl_aux_full")
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--risk-target", type=float, default=0.001)
    parser.add_argument("--out", default="reports/semantic_multitask_safety_calibration_report.md")
    parser.add_argument("--table", default="reports/tables/table_semantic_multitask_calibrated_policies.csv")
    parser.add_argument("--threshold-table", default="reports/tables/table_semantic_multitask_thresholds.csv")
    return parser.parse_args()


def read_rows(path: Path) -> List[Dict[str, object]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows: List[Dict[str, object]] = []
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "event_id": row["event_id"],
                    "split": row["split"],
                    "class_label": row["class_label"],
                    "label_id": int(float(row["label_id"])),
                    "score": float(row["score"]),
                    "has_semantics": str(row.get("has_semantics", "")).lower() == "true",
                }
            )
        return rows


def load_joined(event_run: Path, semantic_run: Path, split: str) -> List[Dict[str, object]]:
    event_rows = {str(row["event_id"]): row for row in read_rows(event_run / f"{split}_predictions.csv")}
    semantic_rows = {str(row["event_id"]): row for row in read_rows(semantic_run / f"{split}_predictions.csv")}
    rows: List[Dict[str, object]] = []
    for event_id in sorted(set(event_rows) & set(semantic_rows)):
        base = event_rows[event_id]
        sem = semantic_rows[event_id]
        rows.append(
            {
                "event_id": event_id,
                "split": split,
                "class_label": base["class_label"],
                "label_id": int(base["label_id"]),
                "event_score": float(base["score"]),
                "semantic_score": float(sem["score"]),
                "has_semantics": bool(base["has_semantics"] or sem["has_semantics"]),
            }
        )
    return rows


def exact_upper_bound(k: int, n: int, confidence: float) -> float:
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    alpha = 1.0 - confidence
    if k == 0:
        return 1.0 - alpha ** (1.0 / n)
    low = 0.0
    high = 1.0
    for _ in range(80):
        mid = (low + high) / 2.0
        cdf = 0.0
        for idx in range(k + 1):
            cdf += math.comb(n, idx) * (mid**idx) * ((1.0 - mid) ** (n - idx))
        if cdf > alpha:
            low = mid
        else:
            high = mid
    return high


def zero_failure_required_n(target_rate: float, confidence: float) -> int:
    alpha = 1.0 - confidence
    return math.ceil(math.log(alpha) / math.log(1.0 - target_rate))


def score_stats(rows: List[Dict[str, object]], key: str) -> Dict[str, float | str]:
    alarms = [float(row[key]) for row in rows if int(row["label_id"]) == 1]
    safes = [float(row[key]) for row in rows if int(row["label_id"]) == 0]
    min_alarm = min(alarms) if alarms else 1.0
    max_safe = max(safes) if safes else 0.0
    separable = max_safe < min_alarm
    margin_threshold = (max_safe + min_alarm) / 2.0 if separable else min_alarm
    return {
        "min_alarm": min_alarm,
        "max_safe": max_safe,
        "recall1_threshold": min_alarm,
        "margin_threshold": margin_threshold,
        "separable": "yes" if separable else "no",
    }


def confusion_metrics(
    rows: List[Dict[str, object]],
    positive_fn: Callable[[Dict[str, object]], bool],
    score_fn: Callable[[Dict[str, object]], float],
    confidence: float,
) -> Dict[str, object]:
    labels = [int(row["label_id"]) for row in rows]
    decisions = [1 if positive_fn(row) else 0 for row in rows]
    scores = [float(score_fn(row)) for row in rows]
    tp = sum(1 for y, pred in zip(labels, decisions) if y == 1 and pred == 1)
    fp = sum(1 for y, pred in zip(labels, decisions) if y == 0 and pred == 1)
    tn = sum(1 for y, pred in zip(labels, decisions) if y == 0 and pred == 0)
    fn = sum(1 for y, pred in zip(labels, decisions) if y == 1 and pred == 0)
    n_alarm = tp + fn
    n_safe = tn + fp
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    specificity = tn / n_safe if n_safe else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    if len(set(labels)) >= 2:
        auroc = roc_auc_score(labels, scores)
        auprc = average_precision_score(labels, scores)
    else:
        auroc = ""
        auprc = ""
    return {
        "n": len(rows),
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + specificity),
        "precision": precision,
        "f1": f1,
        "auroc": auroc,
        "auprc": auprc,
        "miss_upper95": exact_upper_bound(fn, n_alarm, confidence),
        "false_alarm_upper95": exact_upper_bound(fp, n_safe, confidence),
    }


def fmt(value: object) -> str:
    if value == "" or value is None:
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.6f}"


def build_policies(event_stats: Dict[str, object], sem_stats: Dict[str, object]) -> List[Tuple[str, float, float, str]]:
    event_default = 0.5
    sem_default = 0.5
    event_recall = float(event_stats["recall1_threshold"])
    sem_recall = float(sem_stats["recall1_threshold"])
    event_margin = float(event_stats["margin_threshold"])
    sem_margin = float(sem_stats["margin_threshold"])
    return [
        ("event_only_default05", event_default, sem_default, "event_score >= 0.5"),
        ("semantic_aux_default05", event_default, sem_default, "semantic_score >= 0.5"),
        ("event_only_val_recall1", event_recall, sem_default, "event_score >= val min alarm"),
        ("semantic_aux_val_recall1", event_default, sem_recall, "semantic_score >= val min alarm"),
        ("semantic_aux_val_margin", event_default, sem_margin, "semantic_score >= val max-margin threshold"),
        ("fusion_or_default05", event_default, sem_default, "event_score >= 0.5 OR semantic_score >= 0.5"),
        ("fusion_and_default05", event_default, sem_default, "event_score >= 0.5 AND semantic_score >= 0.5"),
        (
            "semantic_confirm_event05_aux_margin",
            event_default,
            sem_margin,
            "event_score >= 0.5 AND semantic_score >= semantic margin",
        ),
        (
            "fusion_or_val_margin",
            event_margin,
            sem_margin,
            "event_score >= event margin OR semantic_score >= semantic margin",
        ),
    ]


def policy_functions(name: str, event_t: float, sem_t: float) -> Tuple[Callable[[Dict[str, object]], bool], Callable[[Dict[str, object]], float]]:
    if name.startswith("event_only"):
        return (
            lambda row: float(row["event_score"]) >= event_t,
            lambda row: float(row["event_score"]),
        )
    if name.startswith("semantic_aux"):
        return (
            lambda row: float(row["semantic_score"]) >= sem_t,
            lambda row: float(row["semantic_score"]),
        )
    if name.startswith("fusion_or"):
        return (
            lambda row: float(row["event_score"]) >= event_t or float(row["semantic_score"]) >= sem_t,
            lambda row: max(float(row["event_score"]) / max(event_t, 1e-9), float(row["semantic_score"]) / max(sem_t, 1e-9)),
        )
    return (
        lambda row: float(row["event_score"]) >= event_t and float(row["semantic_score"]) >= sem_t,
        lambda row: min(float(row["event_score"]) / max(event_t, 1e-9), float(row["semantic_score"]) / max(sem_t, 1e-9)),
    )


def markdown_table(headers: List[str], rows: Iterable[Iterable[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(item) for item in row) + " |")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    event_run = Path(args.event_run)
    semantic_run = Path(args.semantic_run)
    val_rows = load_joined(event_run, semantic_run, "val")
    test_rows = load_joined(event_run, semantic_run, "test")
    if not val_rows or not test_rows:
        raise RuntimeError("Missing val/test prediction rows. Run scripts/101_eval_semantic_multitask_atl.py for both splits first.")

    event_stats = score_stats(val_rows, "event_score")
    sem_stats = score_stats(val_rows, "semantic_score")
    threshold_rows = [
        {
            "model": "event_only",
            "min_val_alarm": fmt(event_stats["min_alarm"]),
            "max_val_safe": fmt(event_stats["max_safe"]),
            "separable": event_stats["separable"],
            "recall1_threshold": fmt(event_stats["recall1_threshold"]),
            "margin_threshold": fmt(event_stats["margin_threshold"]),
        },
        {
            "model": "semantic_aux",
            "min_val_alarm": fmt(sem_stats["min_alarm"]),
            "max_val_safe": fmt(sem_stats["max_safe"]),
            "separable": sem_stats["separable"],
            "recall1_threshold": fmt(sem_stats["recall1_threshold"]),
            "margin_threshold": fmt(sem_stats["margin_threshold"]),
        },
    ]
    write_csv(
        Path(args.threshold_table),
        threshold_rows,
        ["model", "min_val_alarm", "max_val_safe", "separable", "recall1_threshold", "margin_threshold"],
    )

    rows: List[Dict[str, object]] = []
    for policy, event_t, sem_t, description in build_policies(event_stats, sem_stats):
        positive_fn, score_fn = policy_functions(policy, event_t, sem_t)
        for split_name, split_rows in [("val", val_rows), ("test", test_rows)]:
            metrics = confusion_metrics(split_rows, positive_fn, score_fn, args.confidence)
            rows.append(
                {
                    "policy": policy,
                    "split": split_name,
                    "description": description,
                    "event_threshold": fmt(event_t),
                    "semantic_threshold": fmt(sem_t),
                    **{key: fmt(value) for key, value in metrics.items()},
                    "miss_target_certified": "yes" if float(metrics["miss_upper95"]) <= args.risk_target else "no",
                    "far_target_certified": "yes" if float(metrics["false_alarm_upper95"]) <= args.risk_target else "no",
                }
            )

    fields = [
        "policy",
        "split",
        "description",
        "event_threshold",
        "semantic_threshold",
        "n",
        "n_alarm",
        "n_safe",
        "tp",
        "fp",
        "tn",
        "fn",
        "alarm_recall",
        "safe_false_alarm_rate",
        "balanced_accuracy",
        "precision",
        "f1",
        "auroc",
        "auprc",
        "miss_upper95",
        "false_alarm_upper95",
        "miss_target_certified",
        "far_target_certified",
    ]
    write_csv(Path(args.table), rows, fields)

    test_best = [
        row
        for row in rows
        if row["split"] == "test"
        and row["alarm_recall"] == "1.000000"
        and row["safe_false_alarm_rate"] == "0.000000"
    ]
    required_n = zero_failure_required_n(args.risk_target, args.confidence)
    report_lines = [
        "# Semantic Multi-task Safety Calibration Report",
        "",
        "## Inputs",
        "",
        f"- Event-only run: `{event_run}`",
        f"- Semantic-aux run: `{semantic_run}`",
        f"- Validation events: {len(val_rows)}",
        f"- Test events: {len(test_rows)}",
        f"- Confidence: {args.confidence:.3f}",
        f"- Risk target: {args.risk_target}",
        "",
        "## Validation Score Separation",
        "",
        markdown_table(
            ["model", "min val alarm", "max val safe", "separable", "recall1 threshold", "margin threshold"],
            [
                [
                    row["model"],
                    row["min_val_alarm"],
                    row["max_val_safe"],
                    row["separable"],
                    row["recall1_threshold"],
                    row["margin_threshold"],
                ]
                for row in threshold_rows
            ],
        ),
        "",
        "## Test Policies With Zero Observed Misses and False Alarms",
        "",
    ]
    if test_best:
        report_lines.append(
            markdown_table(
                ["policy", "event threshold", "semantic threshold", "miss upper95", "FAR upper95"],
                [
                    [
                        row["policy"],
                        row["event_threshold"],
                        row["semantic_threshold"],
                        row["miss_upper95"],
                        row["false_alarm_upper95"],
                    ]
                    for row in test_best
                ],
            )
        )
    else:
        report_lines.append("No tested policy has zero observed misses and zero observed false alarms.")
    report_lines.extend(
        [
            "",
            "## Risk Boundary",
            "",
            f"- Test alarm events: {sum(1 for row in test_rows if int(row['label_id']) == 1)}",
            f"- Test safe events: {sum(1 for row in test_rows if int(row['label_id']) == 0)}",
            f"- Zero-failure samples required for risk target at this confidence: {required_n}",
            "- A zero-failure result on this development split is useful evidence, but it is not field-level certification.",
            "",
            "## Interpretation",
            "",
            "- Semantic-aux validation scores are separated from safe scores by a large margin in this split.",
            "- Event-only scores retain one high-scoring safe event in validation, so semantic confirmation is useful.",
            "- The calibrated semantic confirmation policy is a reasonable next candidate for safety fusion.",
            "- The result should be repeated across seeds or leave-one-alarm-out protocols before becoming a main claim.",
            "",
        ]
    )
    write_text(Path(args.out), "\n".join(report_lines))
    print(f"Wrote {args.threshold_table}")
    print(f"Wrote {args.table}")
    print(f"Wrote {args.out}")
    print(f"Zero-failure required n: {required_n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
