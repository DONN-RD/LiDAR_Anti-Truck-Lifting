"""Audit LOAO hard alarms and false alarms for semantic ATL."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from next_phase_utils import LABELS, inum, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit semantic LOAO hard cases.")
    parser.add_argument("--loao-index", default="processed/splits/semantic_loao/loao_index.csv")
    parser.add_argument("--event-template", default="runs/semantic_multitask_atl_event_only_loao_{loao_id}")
    parser.add_argument("--semantic-template", default="runs/semantic_multitask_atl_aux_loao_{loao_id}")
    parser.add_argument("--keyframe-index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--gold", default="labels/gold_label_tasks_human_confirmed.jsonl")
    parser.add_argument("--pseudo", default="labels/pseudo_labels.jsonl")
    parser.add_argument("--out", default="reports/semantic_loao_hard_case_audit.md")
    parser.add_argument("--event-table", default="reports/tables/table_semantic_loao_hard_events.csv")
    parser.add_argument("--failure-table", default="reports/tables/table_semantic_loao_hard_failures.csv")
    parser.add_argument("--semantic-table", default="reports/tables/table_semantic_loao_hard_semantics.csv")
    parser.add_argument("--review-table", default="labels/semantic_loao_hard_case_review_candidates.csv")
    parser.add_argument("--threshold-table", default="reports/tables/table_semantic_loao_aux_threshold_curve.csv")
    return parser.parse_args()


def read_pred(path: Path) -> List[Dict[str, object]]:
    rows = []
    for row in read_csv(path):
        rows.append(
            {
                "event_id": row["event_id"],
                "class_label": row["class_label"],
                "label_id": inum(row["label_id"]),
                "score": float(row["score"]),
                "has_semantics": str(row.get("has_semantics", "")).lower() == "true",
            }
        )
    return rows


def load_jsonl(path: Path) -> Iterable[Dict[str, object]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def span_counts(spans: Sequence[Dict[str, object]]) -> Counter:
    counts: Counter = Counter()
    for span in spans:
        start = max(0, inum(span.get("start_beam_idx", span.get("start", 0))))
        end = min(719, inum(span.get("end_beam_idx", span.get("end", start))))
        if end < start:
            start, end = end, start
        label = str(span.get("label", "unknown"))
        counts[label] += max(0, end - start + 1)
    return counts


def semantic_summary_from_counts(counts: Counter) -> Dict[str, object]:
    total = sum(counts.values())
    out: Dict[str, object] = {"semantic_beams": total}
    for label in LABELS:
        value = counts.get(label, 0)
        out[f"{label}_beams"] = value
        out[f"{label}_ratio"] = value / total if total else 0.0
    gap = counts.get("gap", 0)
    chassis = counts.get("chassis", 0)
    container = counts.get("container", 0)
    unknown = counts.get("unknown", 0)
    noise = counts.get("noise", 0)
    out["gap_chassis_ratio"] = gap / max(1, chassis)
    out["gap_container_ratio"] = gap / max(1, container)
    out["unknown_noise_ratio"] = (unknown + noise) / total if total else 0.0
    return out


def main() -> int:
    args = parse_args()
    loao_rows = read_csv(Path(args.loao_index))
    if not loao_rows:
        raise RuntimeError(f"No rows in {args.loao_index}")
    failure_rows: List[Dict[str, object]] = []
    pooled_aux_test_rows: List[Dict[str, object]] = []
    event_scores: Dict[str, Dict[str, object]] = {}
    for row in loao_rows:
        loao_id = str(row["loao_id"])
        event_rows = read_pred(Path(args.event_template.format(loao_id=loao_id)) / "test_predictions.csv")
        sem_rows = read_pred(Path(args.semantic_template.format(loao_id=loao_id)) / "test_predictions.csv")
        sem_by_event = {str(item["event_id"]): item for item in sem_rows}
        for event in event_rows:
            event_id = str(event["event_id"])
            sem = sem_by_event.get(event_id)
            if sem is None:
                continue
            pooled_aux_test_rows.append(
                {
                    "event_id": event_id,
                    "label_id": inum(event["label_id"]),
                    "semantic_aux_score": float(sem["score"]),
                }
            )
            policies = {
                "event_only_default05": float(event["score"]),
                "semantic_aux_default05": float(sem["score"]),
            }
            for policy, score in policies.items():
                pred = 1 if score >= 0.5 else 0
                label = inum(event["label_id"])
                failure = ""
                if label == 1 and pred == 0:
                    failure = "miss"
                elif label == 0 and pred == 1:
                    failure = "false_alarm"
                if not failure:
                    continue
                failure_rows.append(
                    {
                        "loao_id": loao_id,
                        "policy": policy,
                        "failure_type": failure,
                        "event_id": event_id,
                        "class_label": event["class_label"],
                        "event_only_score": float(event["score"]),
                        "semantic_aux_score": float(sem["score"]),
                        "has_semantics": bool(event["has_semantics"] or sem["has_semantics"]),
                    }
                )
                event_scores.setdefault(
                    event_id,
                    {
                        "event_id": event_id,
                        "class_label": event["class_label"],
                        "label_id": label,
                        "event_only_failures": 0,
                        "semantic_aux_failures": 0,
                        "event_only_max_score": 0.0,
                        "semantic_aux_max_score": 0.0,
                        "event_only_min_score": 1.0,
                        "semantic_aux_min_score": 1.0,
                        "has_semantics": bool(event["has_semantics"] or sem["has_semantics"]),
                    },
                )
                item = event_scores[event_id]
                if policy == "event_only_default05":
                    item["event_only_failures"] = int(item["event_only_failures"]) + 1
                else:
                    item["semantic_aux_failures"] = int(item["semantic_aux_failures"]) + 1
                item["event_only_max_score"] = max(float(item["event_only_max_score"]), float(event["score"]))
                item["semantic_aux_max_score"] = max(float(item["semantic_aux_max_score"]), float(sem["score"]))
                item["event_only_min_score"] = min(float(item["event_only_min_score"]), float(event["score"]))
                item["semantic_aux_min_score"] = min(float(item["semantic_aux_min_score"]), float(sem["score"]))

    index_rows = {row["event_id"]: row for row in read_csv(Path(args.keyframe_index))}
    for event_id, item in event_scores.items():
        idx = index_rows.get(event_id, {})
        item["source_frames"] = idx.get("source_frames", "")
        item["selection_mode"] = idx.get("selection_mode", "")
        item["height_valid_for_latency"] = idx.get("height_valid_for_latency", "")

    hard_events = set(event_scores)
    gold_counts: Dict[str, Counter] = defaultdict(Counter)
    for row in load_jsonl(Path(args.gold)):
        event_id = str(row.get("event_id", ""))
        if event_id in hard_events:
            gold_counts[event_id].update(span_counts(row.get("gold_labels", []) or []))
    pseudo_counts: Dict[str, Counter] = defaultdict(Counter)
    for row in load_jsonl(Path(args.pseudo)):
        event_id = str(row.get("event_id", ""))
        if event_id in hard_events:
            pseudo_counts[event_id][str(row.get("pseudo_label", "unknown"))] += 1

    semantic_rows: List[Dict[str, object]] = []
    semantic_by_event: Dict[str, Dict[str, object]] = {}
    for event_id in sorted(hard_events):
        source = "human_confirmed_gold" if gold_counts[event_id] else "pseudo_labels"
        counts = gold_counts[event_id] if gold_counts[event_id] else pseudo_counts[event_id]
        semantic_item = {
            "event_id": event_id,
            "semantic_source": source,
            **semantic_summary_from_counts(counts),
        }
        semantic_by_event[event_id] = semantic_item
        semantic_rows.append(semantic_item)

    event_table_rows = sorted(
        event_scores.values(),
        key=lambda row: (
            str(row["class_label"]),
            -int(row["event_only_failures"]) - int(row["semantic_aux_failures"]),
            str(row["event_id"]),
        ),
    )
    write_csv(
        Path(args.failure_table),
        failure_rows,
        [
            "loao_id",
            "policy",
            "failure_type",
            "event_id",
            "class_label",
            "event_only_score",
            "semantic_aux_score",
            "has_semantics",
        ],
    )
    write_csv(
        Path(args.event_table),
        event_table_rows,
        [
            "event_id",
            "class_label",
            "label_id",
            "event_only_failures",
            "semantic_aux_failures",
            "event_only_max_score",
            "semantic_aux_max_score",
            "event_only_min_score",
            "semantic_aux_min_score",
            "has_semantics",
            "source_frames",
            "selection_mode",
            "height_valid_for_latency",
        ],
    )
    semantic_fields = ["event_id", "semantic_source", "semantic_beams"]
    for label in LABELS:
        semantic_fields.extend([f"{label}_beams", f"{label}_ratio"])
    semantic_fields.extend(["gap_chassis_ratio", "gap_container_ratio", "unknown_noise_ratio"])
    write_csv(Path(args.semantic_table), semantic_rows, semantic_fields)
    review_rows: List[Dict[str, object]] = []
    for row in event_table_rows:
        event_id = str(row["event_id"])
        sem = semantic_by_event.get(event_id, {})
        if row["class_label"] == "alarm" and int(row["semantic_aux_failures"]) > 0:
            priority = "P0"
            reason = "missed_by_semantic_aux"
        elif row["class_label"] == "alarm" and int(row["event_only_failures"]) > 0:
            priority = "P1"
            reason = "missed_by_event_only_rescued_by_semantic_aux"
        elif row["class_label"] == "safe" and int(row["semantic_aux_failures"]) >= 2:
            priority = "P1"
            reason = "repeated_semantic_aux_false_alarm"
        elif row["class_label"] == "safe" and int(row["event_only_failures"]) >= 2:
            priority = "P2"
            reason = "repeated_event_only_false_alarm"
        else:
            priority = "P3"
            reason = "single_false_alarm_or_context"
        review_rows.append(
            {
                "priority": priority,
                "reason": reason,
                "event_id": event_id,
                "class_label": row["class_label"],
                "event_only_failures": row["event_only_failures"],
                "semantic_aux_failures": row["semantic_aux_failures"],
                "event_only_max_score": row["event_only_max_score"],
                "semantic_aux_max_score": row["semantic_aux_max_score"],
                "source_frames": row.get("source_frames", ""),
                "semantic_source": sem.get("semantic_source", ""),
                "container_ratio": sem.get("container_ratio", ""),
                "chassis_ratio": sem.get("chassis_ratio", ""),
                "gap_ratio": sem.get("gap_ratio", ""),
                "unknown_noise_ratio": sem.get("unknown_noise_ratio", ""),
            }
        )
    review_rows.sort(key=lambda item: (str(item["priority"]), str(item["class_label"]), str(item["event_id"])))
    write_csv(
        Path(args.review_table),
        review_rows,
        [
            "priority",
            "reason",
            "event_id",
            "class_label",
            "event_only_failures",
            "semantic_aux_failures",
            "event_only_max_score",
            "semantic_aux_max_score",
            "source_frames",
            "semantic_source",
            "container_ratio",
            "chassis_ratio",
            "gap_ratio",
            "unknown_noise_ratio",
        ],
    )
    alarm_scores = [row["semantic_aux_score"] for row in pooled_aux_test_rows if row["label_id"] == 1]
    thresholds = [0.5, 0.4, 0.3, 0.2, 0.1]
    if alarm_scores:
        thresholds.append(min(alarm_scores))
    threshold_rows = []
    n_alarm = sum(1 for row in pooled_aux_test_rows if row["label_id"] == 1)
    n_safe = sum(1 for row in pooled_aux_test_rows if row["label_id"] == 0)
    for threshold in sorted(set(float(value) for value in thresholds), reverse=True):
        tp = sum(1 for row in pooled_aux_test_rows if row["label_id"] == 1 and row["semantic_aux_score"] >= threshold)
        fp = sum(1 for row in pooled_aux_test_rows if row["label_id"] == 0 and row["semantic_aux_score"] >= threshold)
        threshold_rows.append(
            {
                "threshold": threshold,
                "alarm_detected": tp,
                "alarm_total": n_alarm,
                "false_alarms": fp,
                "safe_total": n_safe,
                "alarm_recall": tp / n_alarm if n_alarm else 0.0,
                "safe_false_alarm_rate": fp / n_safe if n_safe else 0.0,
            }
        )
    write_csv(
        Path(args.threshold_table),
        threshold_rows,
        [
            "threshold",
            "alarm_detected",
            "alarm_total",
            "false_alarms",
            "safe_total",
            "alarm_recall",
            "safe_false_alarm_rate",
        ],
    )

    miss_events = [row for row in event_table_rows if row["class_label"] == "alarm"]
    false_alarm_events = [row for row in event_table_rows if row["class_label"] == "safe"]
    report = "\n".join(
        [
            "# Semantic LOAO Hard-case Audit",
            "",
            "## Missed Alarm Events",
            "",
            markdown_table(
                ["event", "event failures", "semantic failures", "event min", "semantic min", "source frames"],
                [
                    [
                        row["event_id"],
                        row["event_only_failures"],
                        row["semantic_aux_failures"],
                        f"{float(row['event_only_min_score']):.6f}",
                        f"{float(row['semantic_aux_min_score']):.6f}",
                        row.get("source_frames", ""),
                    ]
                    for row in miss_events
                ],
            ),
            "",
            "## False-alarm Safe Events",
            "",
            markdown_table(
                ["event", "event failures", "semantic failures", "event max", "semantic max", "source frames"],
                [
                    [
                        row["event_id"],
                        row["event_only_failures"],
                        row["semantic_aux_failures"],
                        f"{float(row['event_only_max_score']):.6f}",
                        f"{float(row['semantic_aux_max_score']):.6f}",
                        row.get("source_frames", ""),
                    ]
                    for row in false_alarm_events
                ],
            ),
            "",
            "## Semantic-aux Threshold Check",
            "",
            markdown_table(
                ["threshold", "alarm detected", "false alarms", "alarm recall", "safe FAR"],
                [
                    [
                        f"{float(row['threshold']):.6f}",
                        f"{row['alarm_detected']}/{row['alarm_total']}",
                        f"{row['false_alarms']}/{row['safe_total']}",
                        f"{float(row['alarm_recall']):.6f}",
                        f"{float(row['safe_false_alarm_rate']):.6f}",
                    ]
                    for row in threshold_rows
                ],
            ),
            "",
            "## Interpretation",
            "",
            "- The hardest alarm is any alarm missed by both event-only and semantic-aux under LOAO.",
            "- Lowering the semantic-aux threshold alone only recovers all alarms at a substantially higher false-alarm count.",
            "- Repeated false alarms should be reviewed as hard negatives before any deployment-style claim.",
            "- Semantic ratios are exported separately to help determine whether errors come from profile semantics or event dynamics.",
            "",
        ]
    )
    write_text(Path(args.out), report)
    print(f"Wrote {args.failure_table}")
    print(f"Wrote {args.event_table}")
    print(f"Wrote {args.semantic_table}")
    print(f"Wrote {args.review_table}")
    print(f"Wrote {args.threshold_table}")
    print(f"Wrote {args.out}")
    return 0


def markdown_table(headers: List[str], rows: Iterable[Iterable[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(item) for item in row) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
