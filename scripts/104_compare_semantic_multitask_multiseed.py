"""Aggregate semantic multi-task ATL multi-seed results."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

from next_phase_utils import write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate semantic multi-task ATL multi-seed runs.")
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument("--event-template", default="runs/semantic_multitask_atl_event_only_seed{seed}")
    parser.add_argument("--semantic-template", default="runs/semantic_multitask_atl_aux_seed{seed}")
    parser.add_argument("--out", default="reports/semantic_multitask_atl_multiseed_summary.md")
    parser.add_argument("--table", default="reports/tables/table_semantic_multitask_atl_multiseed.csv")
    parser.add_argument("--summary-table", default="reports/tables/table_semantic_multitask_atl_multiseed_summary.csv")
    return parser.parse_args()


def read_json(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def read_pred(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "event_id": row["event_id"],
                    "label_id": int(float(row["label_id"])),
                    "event_score": float(row.get("event_score", row.get("score", 0.0))),
                    "score": float(row.get("score", 0.0)),
                }
            )
    return rows


def joined_rows(event_dir: Path, semantic_dir: Path, split: str) -> List[Dict[str, object]]:
    event_rows = {row["event_id"]: row for row in read_pred(event_dir / f"{split}_predictions.csv")}
    sem_rows = {row["event_id"]: row for row in read_pred(semantic_dir / f"{split}_predictions.csv")}
    out: List[Dict[str, object]] = []
    for event_id in sorted(set(event_rows) & set(sem_rows)):
        event = event_rows[event_id]
        sem = sem_rows[event_id]
        out.append(
            {
                "event_id": event_id,
                "label_id": int(event["label_id"]),
                "event_score": float(event["score"]),
                "semantic_score": float(sem["score"]),
            }
        )
    return out


def score_stats(rows: List[Dict[str, object]], key: str) -> Dict[str, float | str]:
    alarms = [float(row[key]) for row in rows if int(row["label_id"]) == 1]
    safes = [float(row[key]) for row in rows if int(row["label_id"]) == 0]
    if not alarms or not safes:
        return {"separable": "no", "margin_threshold": 0.5}
    min_alarm = min(alarms)
    max_safe = max(safes)
    return {
        "separable": "yes" if max_safe < min_alarm else "no",
        "margin_threshold": (max_safe + min_alarm) / 2.0 if max_safe < min_alarm else min_alarm,
    }


def metrics_from_decision(rows: List[Dict[str, object]], decisions: List[int]) -> Dict[str, float | int]:
    tp = fp = tn = fn = 0
    for row, pred in zip(rows, decisions):
        label = int(row["label_id"])
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1 and pred == 0:
            fn += 1
        elif label == 0 and pred == 1:
            fp += 1
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = tn + fp
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    tnr = tn / n_safe if n_safe else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "events": len(rows),
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + tnr),
        "f1": f1,
    }


def metric_row(seed: int, policy: str, source: str, metrics: Dict[str, object], status: str = "ok") -> Dict[str, object]:
    event_metrics = metrics.get("event_metrics_all", metrics)
    sem = metrics.get("semantic_metrics", {}) if isinstance(metrics.get("semantic_metrics", {}), dict) else {}
    return {
        "seed": seed,
        "policy": policy,
        "source": source,
        "status": status,
        "events": event_metrics.get("events", metrics.get("events", "")),
        "n_alarm": event_metrics.get("n_alarm", ""),
        "n_safe": event_metrics.get("n_safe", ""),
        "tp": event_metrics.get("tp", ""),
        "fp": event_metrics.get("fp", ""),
        "tn": event_metrics.get("tn", ""),
        "fn": event_metrics.get("fn", ""),
        "alarm_recall": event_metrics.get("alarm_recall", ""),
        "safe_false_alarm_rate": event_metrics.get("safe_false_alarm_rate", ""),
        "balanced_accuracy": event_metrics.get("balanced_accuracy", ""),
        "f1": event_metrics.get("f1", ""),
        "auroc": event_metrics.get("auroc", ""),
        "auprc": event_metrics.get("auprc", ""),
        "semantic_accuracy": sem.get("accuracy", ""),
        "semantic_macro_f1": sem.get("macro_f1", ""),
        "semantic_mean_iou": sem.get("mean_iou", ""),
    }


def mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def std(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    mu = mean(values)
    return math.sqrt(sum((value - mu) ** 2 for value in values) / (len(values) - 1))


def fnum(value: object) -> str:
    if value == "" or value is None:
        return ""
    return f"{float(value):.6f}"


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
    rows: List[Dict[str, object]] = []
    for seed in args.seeds:
        event_dir = Path(args.event_template.format(seed=seed))
        semantic_dir = Path(args.semantic_template.format(seed=seed))
        event_metrics = read_json(event_dir / "test_metrics.json")
        sem_metrics = read_json(semantic_dir / "test_metrics.json")
        if event_metrics:
            rows.append(metric_row(seed, "event_only_default05", str(event_dir), event_metrics))
        else:
            rows.append(metric_row(seed, "event_only_default05", str(event_dir), {}, "missing"))
        if sem_metrics:
            rows.append(metric_row(seed, "semantic_aux_default05", str(semantic_dir), sem_metrics))
        else:
            rows.append(metric_row(seed, "semantic_aux_default05", str(semantic_dir), {}, "missing"))

        val = joined_rows(event_dir, semantic_dir, "val")
        test = joined_rows(event_dir, semantic_dir, "test")
        if val and test:
            threshold = float(score_stats(val, "semantic_score")["margin_threshold"])
            decisions = [1 if row["event_score"] >= 0.5 and row["semantic_score"] >= threshold else 0 for row in test]
            rows.append(
                metric_row(
                    seed,
                    "semantic_confirm_event05_aux_margin",
                    f"{event_dir};{semantic_dir}",
                    metrics_from_decision(test, decisions),
                )
            )
        else:
            rows.append(metric_row(seed, "semantic_confirm_event05_aux_margin", f"{event_dir};{semantic_dir}", {}, "missing"))

    fields = [
        "seed",
        "policy",
        "source",
        "status",
        "events",
        "n_alarm",
        "n_safe",
        "tp",
        "fp",
        "tn",
        "fn",
        "alarm_recall",
        "safe_false_alarm_rate",
        "balanced_accuracy",
        "f1",
        "auroc",
        "auprc",
        "semantic_accuracy",
        "semantic_macro_f1",
        "semantic_mean_iou",
    ]
    write_csv(Path(args.table), rows, fields)

    groups: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for row in rows:
        if row["status"] == "ok":
            groups[str(row["policy"])].append(row)
    summary_rows: List[Dict[str, object]] = []
    for policy, group in sorted(groups.items()):
        summary: Dict[str, object] = {"policy": policy, "runs": len(group)}
        for metric in ["alarm_recall", "safe_false_alarm_rate", "balanced_accuracy", "f1", "auprc", "semantic_macro_f1"]:
            vals = [float(row[metric]) for row in group if row.get(metric) not in ("", None)]
            summary[f"{metric}_mean"] = fnum(mean(vals)) if vals else ""
            summary[f"{metric}_std"] = fnum(std(vals)) if vals else ""
        summary_rows.append(summary)
    summary_fields = [
        "policy",
        "runs",
        "alarm_recall_mean",
        "alarm_recall_std",
        "safe_false_alarm_rate_mean",
        "safe_false_alarm_rate_std",
        "balanced_accuracy_mean",
        "balanced_accuracy_std",
        "f1_mean",
        "f1_std",
        "auprc_mean",
        "auprc_std",
        "semantic_macro_f1_mean",
        "semantic_macro_f1_std",
    ]
    write_csv(Path(args.summary_table), summary_rows, summary_fields)
    report = "\n".join(
        [
            "# Semantic Multi-task ATL Multi-seed Summary",
            "",
            "## Aggregated Policies",
            "",
            markdown_table(
                ["policy", "runs", "recall mean", "FAR mean", "BA mean", "AUPRC mean", "semantic macro F1 mean"],
                [
                    [
                        row.get("policy", ""),
                        row.get("runs", ""),
                        row.get("alarm_recall_mean", ""),
                        row.get("safe_false_alarm_rate_mean", ""),
                        row.get("balanced_accuracy_mean", ""),
                        row.get("auprc_mean", ""),
                        row.get("semantic_macro_f1_mean", ""),
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## Boundary",
            "",
            "- This aggregation is only valid after all listed seed runs have completed.",
            "- The semantic confirmation policy uses validation semantic-margin thresholds per seed.",
            "- Treat missing rows as incomplete work, not negative model evidence.",
            "",
        ]
    )
    write_text(Path(args.out), report)
    print(f"Wrote {args.table}")
    print(f"Wrote {args.summary_table}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
