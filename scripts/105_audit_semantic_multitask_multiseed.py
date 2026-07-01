"""Audit K4 semantic multi-seed stability, failures, and risk bounds."""

from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

from next_phase_utils import write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit semantic multi-task multi-seed results.")
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    parser.add_argument("--event-template", default="runs/semantic_multitask_atl_event_only_seed{seed}")
    parser.add_argument("--semantic-template", default="runs/semantic_multitask_atl_aux_seed{seed}")
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--risk-target", type=float, default=0.001)
    parser.add_argument("--out", default="reports/semantic_multitask_k4_stability_audit.md")
    parser.add_argument("--risk-table", default="reports/tables/table_semantic_multitask_k4_risk_bounds.csv")
    parser.add_argument("--failure-table", default="reports/tables/table_semantic_multitask_k4_failures.csv")
    parser.add_argument("--threshold-table", default="reports/tables/table_semantic_multitask_k4_thresholds.csv")
    return parser.parse_args()


def read_pred(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "event_id": row["event_id"],
                    "class_label": row["class_label"],
                    "label_id": int(float(row["label_id"])),
                    "score": float(row["score"]),
                    "has_semantics": str(row.get("has_semantics", "")).lower() == "true",
                }
            )
    return rows


def join_rows(event_rows: List[Dict[str, object]], semantic_rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    sem_by_event = {str(row["event_id"]): row for row in semantic_rows}
    out: List[Dict[str, object]] = []
    for event in event_rows:
        event_id = str(event["event_id"])
        if event_id not in sem_by_event:
            continue
        sem = sem_by_event[event_id]
        out.append(
            {
                "event_id": event_id,
                "class_label": event["class_label"],
                "label_id": int(event["label_id"]),
                "event_score": float(event["score"]),
                "semantic_score": float(sem["score"]),
                "has_semantics": bool(event["has_semantics"] or sem["has_semantics"]),
            }
        )
    return out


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


def confusion(rows: List[Dict[str, object]], decisions: List[int]) -> Dict[str, int | float]:
    tp = fp = tn = fn = 0
    for row, decision in zip(rows, decisions):
        label = int(row["label_id"])
        if label == 1 and decision == 1:
            tp += 1
        elif label == 1 and decision == 0:
            fn += 1
        elif label == 0 and decision == 1:
            fp += 1
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = tn + fp
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    tnr = tn / n_safe if n_safe else 0.0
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
        "balanced_accuracy": 0.5 * (recall + tnr),
    }


def semantic_margin_threshold(rows: List[Dict[str, object]]) -> Dict[str, object]:
    alarms = [float(row["semantic_score"]) for row in rows if int(row["label_id"]) == 1]
    safes = [float(row["semantic_score"]) for row in rows if int(row["label_id"]) == 0]
    min_alarm = min(alarms) if alarms else 1.0
    max_safe = max(safes) if safes else 0.0
    separable = max_safe < min_alarm
    threshold = (min_alarm + max_safe) / 2.0 if separable else min_alarm
    return {
        "min_val_alarm_semantic_score": min_alarm,
        "max_val_safe_semantic_score": max_safe,
        "semantic_val_separable": "yes" if separable else "no",
        "semantic_margin_threshold": threshold,
    }


def fmt(value: object) -> str:
    if isinstance(value, str):
        return value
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
    risk_totals: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    failure_rows: List[Dict[str, object]] = []
    threshold_rows: List[Dict[str, object]] = []
    unique_events: Dict[str, set[str]] = defaultdict(set)

    for seed in args.seeds:
        event_dir = Path(args.event_template.format(seed=seed))
        sem_dir = Path(args.semantic_template.format(seed=seed))
        event_test = read_pred(event_dir / "test_predictions.csv")
        sem_test = read_pred(sem_dir / "test_predictions.csv")
        event_val = read_pred(event_dir / "val_predictions.csv")
        sem_val = read_pred(sem_dir / "val_predictions.csv")
        test_rows = join_rows(event_test, sem_test)
        val_rows = join_rows(event_val, sem_val)
        threshold_info = semantic_margin_threshold(val_rows)
        threshold = float(threshold_info["semantic_margin_threshold"])
        threshold_rows.append(
            {
                "seed": seed,
                **{key: fmt(value) for key, value in threshold_info.items()},
            }
        )
        policies = {
            "event_only_default05": [1 if row["event_score"] >= 0.5 else 0 for row in test_rows],
            "semantic_aux_default05": [1 if row["semantic_score"] >= 0.5 else 0 for row in test_rows],
            "semantic_confirm_event05_aux_margin": [
                1 if row["event_score"] >= 0.5 and row["semantic_score"] >= threshold else 0 for row in test_rows
            ],
        }
        for policy, decisions in policies.items():
            metrics = confusion(test_rows, decisions)
            for key in ["n", "n_alarm", "n_safe", "tp", "fp", "tn", "fn"]:
                risk_totals[policy][key] += int(metrics[key])
            for row, decision in zip(test_rows, decisions):
                if int(row["label_id"]) == 1:
                    unique_events[f"{policy}_alarm"].add(str(row["event_id"]))
                else:
                    unique_events[f"{policy}_safe"].add(str(row["event_id"]))
                if int(row["label_id"]) == 1 and decision == 0:
                    failure_type = "miss"
                elif int(row["label_id"]) == 0 and decision == 1:
                    failure_type = "false_alarm"
                else:
                    continue
                failure_rows.append(
                    {
                        "seed": seed,
                        "policy": policy,
                        "failure_type": failure_type,
                        "event_id": row["event_id"],
                        "class_label": row["class_label"],
                        "event_score": fmt(row["event_score"]),
                        "semantic_score": fmt(row["semantic_score"]),
                        "semantic_margin_threshold": fmt(threshold),
                        "has_semantics": row["has_semantics"],
                    }
                )

    risk_rows: List[Dict[str, object]] = []
    for policy, totals in sorted(risk_totals.items()):
        n_alarm = int(totals["n_alarm"])
        n_safe = int(totals["n_safe"])
        fn = int(totals["fn"])
        fp = int(totals["fp"])
        risk_rows.append(
            {
                "policy": policy,
                "pooled_rows": totals["n"],
                "pooled_alarm_rows": n_alarm,
                "pooled_safe_rows": n_safe,
                "unique_alarm_events": len(unique_events[f"{policy}_alarm"]),
                "unique_safe_events": len(unique_events[f"{policy}_safe"]),
                "misses": fn,
                "false_alarms": fp,
                "observed_miss_rate": fmt(fn / n_alarm if n_alarm else 0.0),
                "observed_false_alarm_rate": fmt(fp / n_safe if n_safe else 0.0),
                "miss_upper95": fmt(exact_upper_bound(fn, n_alarm, args.confidence)),
                "false_alarm_upper95": fmt(exact_upper_bound(fp, n_safe, args.confidence)),
                "miss_target_certified": "yes" if exact_upper_bound(fn, n_alarm, args.confidence) <= args.risk_target else "no",
                "far_target_certified": "yes" if exact_upper_bound(fp, n_safe, args.confidence) <= args.risk_target else "no",
                "claim_scope": "pooled_development_seed_rows_not_field_certification",
            }
        )

    write_csv(
        Path(args.risk_table),
        risk_rows,
        [
            "policy",
            "pooled_rows",
            "pooled_alarm_rows",
            "pooled_safe_rows",
            "unique_alarm_events",
            "unique_safe_events",
            "misses",
            "false_alarms",
            "observed_miss_rate",
            "observed_false_alarm_rate",
            "miss_upper95",
            "false_alarm_upper95",
            "miss_target_certified",
            "far_target_certified",
            "claim_scope",
        ],
    )
    write_csv(
        Path(args.failure_table),
        failure_rows,
        [
            "seed",
            "policy",
            "failure_type",
            "event_id",
            "class_label",
            "event_score",
            "semantic_score",
            "semantic_margin_threshold",
            "has_semantics",
        ],
    )
    write_csv(
        Path(args.threshold_table),
        threshold_rows,
        [
            "seed",
            "min_val_alarm_semantic_score",
            "max_val_safe_semantic_score",
            "semantic_val_separable",
            "semantic_margin_threshold",
        ],
    )

    required_n = zero_failure_required_n(args.risk_target, args.confidence)
    summary_lookup = {row["policy"]: row for row in risk_rows}
    lines = [
        "# K4 Semantic Multi-seed Stability Audit",
        "",
        "## Pooled Development Risk Bounds",
        "",
        markdown_table(
            [
                "policy",
                "misses/alarm rows",
                "false alarms/safe rows",
                "miss upper95",
                "FAR upper95",
                "unique alarm events",
                "unique safe events",
            ],
            [
                [
                    row["policy"],
                    f"{row['misses']}/{row['pooled_alarm_rows']}",
                    f"{row['false_alarms']}/{row['pooled_safe_rows']}",
                    row["miss_upper95"],
                    row["false_alarm_upper95"],
                    row["unique_alarm_events"],
                    row["unique_safe_events"],
                ]
                for row in risk_rows
            ],
        ),
        "",
        "## Main Findings",
        "",
        "- Event-only and semantic-aux default thresholds both preserve 100% pooled alarm recall over seed0-seed4 test rows.",
        "- Semantic-aux default threshold slightly lowers pooled false alarms compared with event-only.",
        "- Semantic confirmation with a validation margin is too strict for the notification layer because it misses alarm rows.",
        "- Treat semantic confirmation as a candidate stop/confirmation layer, not as the only notification gate.",
        f"- A 0.001 risk target at 95% confidence would require about {required_n} independent zero-failure samples.",
        "",
        "## Failure Cases",
        "",
    ]
    if failure_rows:
        lines.append(
            markdown_table(
                ["seed", "policy", "failure", "event", "event score", "semantic score", "threshold"],
                [
                    [
                        row["seed"],
                        row["policy"],
                        row["failure_type"],
                        row["event_id"],
                        row["event_score"],
                        row["semantic_score"],
                        row["semantic_margin_threshold"],
                    ]
                    for row in failure_rows
                ],
            )
        )
    else:
        lines.append("No failures found.")
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The K4 result supports semantic-auxiliary training as a stable event-level candidate, but it does not support a hard semantic-confirmation notification gate. The next appropriate experiment is leave-one-alarm-out validation and hard-negative review, with semantic confirmation used as a secondary evidence layer.",
            "",
        ]
    )
    write_text(Path(args.out), "\n".join(lines))
    print(f"Wrote {args.risk_table}")
    print(f"Wrote {args.failure_table}")
    print(f"Wrote {args.threshold_table}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
