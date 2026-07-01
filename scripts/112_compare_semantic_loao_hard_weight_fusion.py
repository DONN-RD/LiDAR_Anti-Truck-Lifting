"""Evaluate K5 semantic-aux and K7 hard-weight score fusion policies."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Dict, Iterable, List

from next_phase_utils import fnum, inum, markdown_table, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare LOAO hard-weight fusion policies.")
    parser.add_argument("--loao-index", default="processed/splits/semantic_loao/loao_index.csv")
    parser.add_argument("--event-template", default="runs/semantic_multitask_atl_event_only_loao_{loao_id}")
    parser.add_argument("--base-semantic-template", default="runs/semantic_multitask_atl_aux_loao_{loao_id}")
    parser.add_argument("--hard-semantic-template", default="runs/semantic_multitask_atl_aux_loao_hard_weight_{loao_id}")
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--risk-target", type=float, default=0.001)
    parser.add_argument("--out", default="reports/semantic_k8_hard_weight_fusion_analysis.md")
    parser.add_argument("--table", default="reports/tables/table_semantic_k8_hard_weight_fusion_detail.csv")
    parser.add_argument("--summary-table", default="reports/tables/table_semantic_k8_hard_weight_fusion_summary.csv")
    return parser.parse_args()


def read_pred(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "event_id": row.get("event_id", ""),
                    "class_label": row.get("class_label", ""),
                    "label_id": inum(row.get("label_id")),
                    "score": fnum(row.get("score")),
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


def metrics(rows: List[Dict[str, object]], policy: str) -> Dict[str, object]:
    tp = fp = tn = fn = 0
    missed: List[str] = []
    false_events: List[str] = []
    for row in rows:
        label = inum(row["label_id"])
        pred = bool(row[policy])
        if label == 1 and pred:
            tp += 1
        elif label == 1:
            fn += 1
            missed.append(str(row["event_id"]))
        elif pred:
            fp += 1
            false_events.append(str(row["event_id"]))
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = fp + tn
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    tnr = tn / n_safe if n_safe else 0.0
    return {
        "policy": policy,
        "alarm_detected": f"{tp}/{n_alarm}",
        "false_alarms": f"{fp}/{n_safe}",
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + tnr),
        "miss_upper95": exact_upper_bound(fn, n_alarm, 0.95),
        "false_alarm_upper95": exact_upper_bound(fp, n_safe, 0.95),
        "missed_alarm_events": ";".join(sorted(set(missed))),
        "false_alarm_unique_events": len(set(false_events)),
    }


def main() -> int:
    args = parse_args()
    rows: List[Dict[str, object]] = []
    for item in read_csv(Path(args.loao_index)):
        loao_id = str(item.get("loao_id", ""))
        event_rows = read_pred(Path(args.event_template.format(loao_id=loao_id)) / "test_predictions.csv")
        base_rows = {
            str(row["event_id"]): row
            for row in read_pred(Path(args.base_semantic_template.format(loao_id=loao_id)) / "test_predictions.csv")
        }
        hard_rows = {
            str(row["event_id"]): row
            for row in read_pred(Path(args.hard_semantic_template.format(loao_id=loao_id)) / "test_predictions.csv")
        }
        for row in event_rows:
            event_id = str(row["event_id"])
            if event_id not in base_rows or event_id not in hard_rows:
                continue
            item_row: Dict[str, object] = {
                "loao_id": loao_id,
                "event_id": event_id,
                "class_label": row["class_label"],
                "label_id": row["label_id"],
                "event_score": row["score"],
                "base_semantic_score": base_rows[event_id]["score"],
                "hard_weight_semantic_score": hard_rows[event_id]["score"],
            }
            rows.append(item_row)

    gate_thresholds = [0.0, 0.05, 0.078349, 0.1, 0.12, 0.15, 0.1559, 0.2, 0.3, 0.4, 0.5]
    for row in rows:
        event_score = fnum(row["event_score"])
        base_score = fnum(row["base_semantic_score"])
        hard_score = fnum(row["hard_weight_semantic_score"])
        row["event_only_default05"] = event_score >= 0.5
        row["base_semantic_default05"] = base_score >= 0.5
        row["hard_weight_semantic_default05"] = hard_score >= 0.5
        row["event_or_base_semantic05"] = event_score >= 0.5 or base_score >= 0.5
        row["event_or_hard_weight_semantic05"] = event_score >= 0.5 or hard_score >= 0.5
        for threshold in gate_thresholds:
            key = f"base_semantic05_and_hard_gate_{threshold:g}".replace(".", "p")
            row[key] = base_score >= 0.5 and hard_score >= threshold

    policy_names = [
        "event_only_default05",
        "base_semantic_default05",
        "hard_weight_semantic_default05",
        "event_or_base_semantic05",
        "event_or_hard_weight_semantic05",
    ]
    for threshold in gate_thresholds:
        policy_names.append(f"base_semantic05_and_hard_gate_{threshold:g}".replace(".", "p"))

    summary_rows = [metrics(rows, policy) for policy in policy_names]
    for row in summary_rows:
        row["miss_target_certified"] = "yes" if fnum(row["miss_upper95"]) <= args.risk_target else "no"
        row["far_target_certified"] = "yes" if fnum(row["false_alarm_upper95"]) <= args.risk_target else "no"

    detail_fields = [
        "loao_id",
        "event_id",
        "class_label",
        "label_id",
        "event_score",
        "base_semantic_score",
        "hard_weight_semantic_score",
        *policy_names,
    ]
    write_csv(Path(args.table), rows, detail_fields)
    summary_fields = [
        "policy",
        "alarm_detected",
        "false_alarms",
        "alarm_recall",
        "safe_false_alarm_rate",
        "balanced_accuracy",
        "miss_upper95",
        "false_alarm_upper95",
        "miss_target_certified",
        "far_target_certified",
        "missed_alarm_events",
        "false_alarm_unique_events",
    ]
    write_csv(Path(args.summary_table), summary_rows, summary_fields)

    candidate = next((row for row in summary_rows if row["policy"] == "base_semantic05_and_hard_gate_0p1"), None)
    required_n = zero_failure_required_n(args.risk_target, args.confidence)
    report = "\n".join(
        [
            "# K8 Hard-weight Fusion Analysis",
            "",
            "## Purpose",
            "",
            "K7 hard-weight semantic-aux failed as a standalone notification model. This analysis tests whether it can still serve as a low-threshold secondary veto for the K5 semantic-aux model.",
            "",
            "## Summary",
            "",
            markdown_table(
                [
                    "policy",
                    "alarm detected",
                    "false alarms",
                    "recall",
                    "FAR",
                    "BA",
                    "missed alarms",
                ],
                [
                    [
                        row["policy"],
                        row["alarm_detected"],
                        row["false_alarms"],
                        f"{fnum(row['alarm_recall']):.6f}",
                        f"{fnum(row['safe_false_alarm_rate']):.6f}",
                        f"{fnum(row['balanced_accuracy']):.6f}",
                        row["missed_alarm_events"],
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## Candidate Interpretation",
            "",
            (
                "- `base_semantic05_and_hard_gate_0p1` preserves the K5 semantic-aux alarm coverage "
                f"({candidate['alarm_detected'] if candidate else 'n/a'}) and changes false alarms to "
                f"{candidate['false_alarms'] if candidate else 'n/a'}."
            ),
            "- This is an exploratory two-model fusion result. It still does not recover P0.",
            "- Because the gate was selected after inspecting development LOAO outputs, it should be treated as a candidate for a future pre-registered validation, not as deployment evidence.",
            "",
            "## Boundary",
            "",
            f"- Zero-failure samples required for risk target {args.risk_target} at {args.confidence:.2f} confidence: {required_n}.",
            "- No policy here certifies field-level 0.001 risk.",
            "- Any notification policy must preserve high alarm recall; stricter semantic confirmation remains a secondary review signal.",
            "",
            "## Outputs",
            "",
            f"- `{args.table}`",
            f"- `{args.summary_table}`",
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
