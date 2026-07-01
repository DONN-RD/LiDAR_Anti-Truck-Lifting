"""Compare semantic LOAO hard cases with normal control events."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

from next_phase_utils import LABELS, fnum, inum, markdown_table, read_csv, write_csv, write_text


PROFILE_FIELDS = [
    "profile_mean",
    "profile_std",
    "profile_p05",
    "profile_p50",
    "profile_p95",
    "temporal_abs_delta_mean",
    "temporal_abs_delta_p95",
    "beam_abs_grad_mean",
    "beam_abs_grad_p95",
]

SEMANTIC_FIELDS = [
    "container_ratio",
    "chassis_ratio",
    "wheel_ratio",
    "ground_ratio",
    "gap_ratio",
    "noise_ratio",
    "unknown_ratio",
    "gap_chassis_ratio",
    "gap_container_ratio",
    "unknown_noise_ratio",
]

DISTANCE_FIELDS = [
    "profile_mean",
    "profile_std",
    "profile_p95",
    "temporal_abs_delta_mean",
    "temporal_abs_delta_p95",
    "beam_abs_grad_mean",
    "beam_abs_grad_p95",
    "container_ratio",
    "chassis_ratio",
    "gap_ratio",
    "unknown_noise_ratio",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare semantic LOAO hard cases to normal controls.")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--loao-index", default="processed/splits/semantic_loao/loao_index.csv")
    parser.add_argument("--event-template", default="runs/semantic_multitask_atl_event_only_loao_{loao_id}")
    parser.add_argument("--semantic-template", default="runs/semantic_multitask_atl_aux_loao_{loao_id}")
    parser.add_argument("--gold", default="labels/gold_label_tasks_human_confirmed.jsonl")
    parser.add_argument("--pseudo", default="labels/pseudo_labels.jsonl")
    parser.add_argument("--review-table", default="labels/semantic_loao_hard_case_review_candidates.csv")
    parser.add_argument("--out", default="reports/semantic_k6_hard_case_control_comparison.md")
    parser.add_argument("--all-table", default="reports/tables/table_semantic_k6_all_event_profile_loao.csv")
    parser.add_argument("--nearest-table", default="reports/tables/table_semantic_k6_hard_case_nearest_controls.csv")
    parser.add_argument("--summary-table", default="reports/tables/table_semantic_k6_hard_case_control_summary.csv")
    parser.add_argument("--top-k", type=int, default=5)
    return parser.parse_args()


def load_jsonl(path: Path) -> Iterable[Dict[str, object]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def load_tensor(path: str) -> np.ndarray:
    with np.load(Path(path), allow_pickle=True) as data:
        return np.asarray(data["x"], dtype=np.float32)


def percentile(values: np.ndarray, q: float) -> float:
    if values.size == 0:
        return 0.0
    return float(np.percentile(values, q))


def profile_features(x: np.ndarray) -> Dict[str, float]:
    temporal = np.abs(np.diff(x, axis=0)) if x.shape[0] > 1 else np.asarray([], dtype=np.float32)
    beam_grad = np.abs(np.diff(x, axis=1)) if x.shape[1] > 1 else np.asarray([], dtype=np.float32)
    return {
        "profile_mean": float(np.mean(x)),
        "profile_std": float(np.std(x)),
        "profile_p05": percentile(x, 5),
        "profile_p50": percentile(x, 50),
        "profile_p95": percentile(x, 95),
        "temporal_abs_delta_mean": float(np.mean(temporal)) if temporal.size else 0.0,
        "temporal_abs_delta_p95": percentile(temporal, 95),
        "beam_abs_grad_mean": float(np.mean(beam_grad)) if beam_grad.size else 0.0,
        "beam_abs_grad_p95": percentile(beam_grad, 95),
    }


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


def semantic_summary(counts: Counter) -> Dict[str, object]:
    total = sum(counts.values())
    out: Dict[str, object] = {"semantic_beams": total}
    for label in LABELS:
        value = int(counts.get(label, 0))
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


def load_semantic_by_event(gold_path: Path, pseudo_path: Path) -> Dict[str, Dict[str, object]]:
    gold_counts: Dict[str, Counter] = defaultdict(Counter)
    for row in load_jsonl(gold_path):
        event_id = str(row.get("event_id", ""))
        if event_id:
            gold_counts[event_id].update(span_counts(row.get("gold_labels", []) or []))

    pseudo_counts: Dict[str, Counter] = defaultdict(Counter)
    for row in load_jsonl(pseudo_path):
        event_id = str(row.get("event_id", ""))
        if event_id:
            pseudo_counts[event_id][str(row.get("pseudo_label", "unknown"))] += 1

    events = set(gold_counts) | set(pseudo_counts)
    out: Dict[str, Dict[str, object]] = {}
    for event_id in events:
        if gold_counts.get(event_id):
            source = "human_confirmed_gold"
            counts = gold_counts[event_id]
        else:
            source = "pseudo_labels"
            counts = pseudo_counts[event_id]
        out[event_id] = {"semantic_source": source, **semantic_summary(counts)}
    return out


def read_pred(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for row in read_csv(path):
        rows.append(
            {
                "event_id": row.get("event_id", ""),
                "class_label": row.get("class_label", ""),
                "label_id": inum(row.get("label_id")),
                "score": fnum(row.get("score")),
                "prediction": inum(row.get("prediction")),
            }
        )
    return rows


def load_loao_scores(args: argparse.Namespace) -> Dict[str, Dict[str, object]]:
    by_event: Dict[str, Dict[str, object]] = {}
    for row in read_csv(Path(args.loao_index)):
        loao_id = str(row.get("loao_id", ""))
        event_rows = read_pred(Path(args.event_template.format(loao_id=loao_id)) / "test_predictions.csv")
        sem_rows = read_pred(Path(args.semantic_template.format(loao_id=loao_id)) / "test_predictions.csv")
        sem_by_event = {str(item["event_id"]): item for item in sem_rows}
        for event in event_rows:
            event_id = str(event["event_id"])
            sem = sem_by_event.get(event_id)
            if sem is None:
                continue
            item = by_event.setdefault(
                event_id,
                {
                    "event_id": event_id,
                    "class_label": event["class_label"],
                    "label_id": event["label_id"],
                    "loao_test_appearances": 0,
                    "event_only_scores": [],
                    "semantic_aux_scores": [],
                    "event_only_failures": 0,
                    "semantic_aux_failures": 0,
                },
            )
            item["loao_test_appearances"] = int(item["loao_test_appearances"]) + 1
            item["event_only_scores"].append(float(event["score"]))
            item["semantic_aux_scores"].append(float(sem["score"]))
            label = inum(event["label_id"])
            if (label == 1 and float(event["score"]) < 0.5) or (label == 0 and float(event["score"]) >= 0.5):
                item["event_only_failures"] = int(item["event_only_failures"]) + 1
            if (label == 1 and float(sem["score"]) < 0.5) or (label == 0 and float(sem["score"]) >= 0.5):
                item["semantic_aux_failures"] = int(item["semantic_aux_failures"]) + 1
    for item in by_event.values():
        for prefix in ["event_only", "semantic_aux"]:
            values = list(item.pop(f"{prefix}_scores"))
            item[f"{prefix}_score_mean"] = sum(values) / len(values) if values else 0.0
            item[f"{prefix}_score_min"] = min(values) if values else 0.0
            item[f"{prefix}_score_max"] = max(values) if values else 0.0
    return by_event


def build_all_rows(args: argparse.Namespace) -> List[Dict[str, object]]:
    semantic_by_event = load_semantic_by_event(Path(args.gold), Path(args.pseudo))
    score_by_event = load_loao_scores(args)
    rows: List[Dict[str, object]] = []
    for row in read_csv(Path(args.index)):
        event_id = str(row.get("event_id", ""))
        tensor_path = str(row.get("keyframe_tensor_path", ""))
        if not event_id or not tensor_path or not Path(tensor_path).exists():
            continue
        score = score_by_event.get(event_id, {})
        sem = semantic_by_event.get(event_id, {})
        rows.append(
            {
                "event_id": event_id,
                "class_label": row.get("class_label", score.get("class_label", "")),
                "label_id": row.get("label_id", score.get("label_id", "")),
                "source_frames": row.get("source_frames", ""),
                "selection_mode": row.get("selection_mode", ""),
                "keyframe_tensor_path": tensor_path,
                **profile_features(load_tensor(tensor_path)),
                "semantic_source": sem.get("semantic_source", ""),
                **{field: sem.get(field, "") for field in SEMANTIC_FIELDS},
                "loao_test_appearances": score.get("loao_test_appearances", 0),
                "event_only_failures": score.get("event_only_failures", 0),
                "semantic_aux_failures": score.get("semantic_aux_failures", 0),
                "event_only_score_mean": score.get("event_only_score_mean", ""),
                "event_only_score_min": score.get("event_only_score_min", ""),
                "event_only_score_max": score.get("event_only_score_max", ""),
                "semantic_aux_score_mean": score.get("semantic_aux_score_mean", ""),
                "semantic_aux_score_min": score.get("semantic_aux_score_min", ""),
                "semantic_aux_score_max": score.get("semantic_aux_score_max", ""),
            }
        )
    return rows


def class_stats(rows: Sequence[Dict[str, object]], fields: Sequence[str]) -> Dict[str, Dict[str, Tuple[float, float]]]:
    out: Dict[str, Dict[str, Tuple[float, float]]] = {}
    for class_label in sorted({str(row.get("class_label", "")) for row in rows}):
        group = [row for row in rows if str(row.get("class_label", "")) == class_label]
        out[class_label] = {}
        for field in fields:
            values = [fnum(row.get(field)) for row in group]
            mean = sum(values) / len(values) if values else 0.0
            if len(values) < 2:
                sd = 0.0
            else:
                sd = math.sqrt(sum((value - mean) ** 2 for value in values) / (len(values) - 1))
            out[class_label][field] = (mean, sd)
    return out


def percentile_rank(value: float, values: Sequence[float]) -> float:
    if not values:
        return 0.0
    return sum(1 for item in values if item <= value) / len(values)


def distance(a: Dict[str, object], b: Dict[str, object], stats: Dict[str, Tuple[float, float]]) -> float:
    total = 0.0
    used = 0
    for field in DISTANCE_FIELDS:
        mean, sd = stats.get(field, (0.0, 0.0))
        if abs(sd) < 1e-12:
            continue
        delta = (fnum(a.get(field)) - fnum(b.get(field))) / sd
        total += delta * delta
        used += 1
    return math.sqrt(total / used) if used else 0.0


def control_pool(candidate: Dict[str, object], rows: Sequence[Dict[str, object]], hard_events: set[str]) -> List[Dict[str, object]]:
    class_label = str(candidate.get("class_label", ""))
    candidates = [row for row in rows if str(row.get("class_label", "")) == class_label and str(row.get("event_id", "")) not in hard_events]
    if class_label == "alarm":
        return [row for row in candidates if fnum(row.get("semantic_aux_score_min")) >= 0.5]
    if class_label == "safe":
        return [row for row in candidates if fnum(row.get("semantic_aux_score_max")) < 0.5]
    return candidates


def z_value(row: Dict[str, object], stats: Dict[str, Tuple[float, float]], field: str) -> float:
    mean, sd = stats.get(field, (0.0, 0.0))
    if abs(sd) < 1e-12:
        return 0.0
    return (fnum(row.get(field)) - mean) / sd


def main() -> int:
    args = parse_args()
    all_rows = build_all_rows(args)
    review_rows = read_csv(Path(args.review_table))
    review_by_event = {str(row.get("event_id", "")): row for row in review_rows}
    hard_events = set(review_by_event)
    stats = class_stats(all_rows, DISTANCE_FIELDS + ["profile_mean", "temporal_abs_delta_mean", "beam_abs_grad_mean"])
    by_event = {str(row.get("event_id", "")): row for row in all_rows}

    for row in all_rows:
        class_label = str(row.get("class_label", ""))
        group = [item for item in all_rows if str(item.get("class_label", "")) == class_label]
        for field in ["profile_mean", "temporal_abs_delta_mean", "beam_abs_grad_mean"]:
            values = [fnum(item.get(field)) for item in group]
            row[f"{field}_percentile_by_class"] = percentile_rank(fnum(row.get(field)), values)

    nearest_rows: List[Dict[str, object]] = []
    summary_rows: List[Dict[str, object]] = []
    for review in review_rows:
        event_id = str(review.get("event_id", ""))
        candidate = by_event.get(event_id)
        if not candidate:
            continue
        class_label = str(candidate.get("class_label", ""))
        pool = control_pool(candidate, all_rows, hard_events)
        class_stat = stats.get(class_label, {})
        ranked = sorted(pool, key=lambda row: distance(candidate, row, class_stat))
        nearest = ranked[: args.top_k]
        summary_rows.append(
            {
                "event_id": event_id,
                "priority": review.get("priority", ""),
                "reason": review.get("reason", ""),
                "class_label": class_label,
                "normal_control_pool_size": len(pool),
                "nearest_distance": distance(candidate, nearest[0], class_stat) if nearest else "",
                "profile_mean_z_by_class": z_value(candidate, class_stat, "profile_mean"),
                "temporal_abs_delta_mean_z_by_class": z_value(candidate, class_stat, "temporal_abs_delta_mean"),
                "beam_abs_grad_mean_z_by_class": z_value(candidate, class_stat, "beam_abs_grad_mean"),
                "profile_mean_percentile_by_class": candidate.get("profile_mean_percentile_by_class", ""),
                "temporal_abs_delta_mean_percentile_by_class": candidate.get("temporal_abs_delta_mean_percentile_by_class", ""),
                "beam_abs_grad_mean_percentile_by_class": candidate.get("beam_abs_grad_mean_percentile_by_class", ""),
                "semantic_aux_score_min": candidate.get("semantic_aux_score_min", ""),
                "semantic_aux_score_max": candidate.get("semantic_aux_score_max", ""),
            }
        )
        for rank, control in enumerate(nearest, start=1):
            nearest_rows.append(
                {
                    "hard_event_id": event_id,
                    "hard_priority": review.get("priority", ""),
                    "hard_reason": review.get("reason", ""),
                    "hard_class_label": class_label,
                    "control_rank": rank,
                    "control_event_id": control.get("event_id", ""),
                    "control_class_label": control.get("class_label", ""),
                    "distance": distance(candidate, control, class_stat),
                    "hard_semantic_aux_score_max": candidate.get("semantic_aux_score_max", ""),
                    "control_semantic_aux_score_max": control.get("semantic_aux_score_max", ""),
                    "hard_profile_mean": candidate.get("profile_mean", ""),
                    "control_profile_mean": control.get("profile_mean", ""),
                    "hard_temporal_abs_delta_mean": candidate.get("temporal_abs_delta_mean", ""),
                    "control_temporal_abs_delta_mean": control.get("temporal_abs_delta_mean", ""),
                    "hard_beam_abs_grad_mean": candidate.get("beam_abs_grad_mean", ""),
                    "control_beam_abs_grad_mean": control.get("beam_abs_grad_mean", ""),
                    "hard_gap_ratio": candidate.get("gap_ratio", ""),
                    "control_gap_ratio": control.get("gap_ratio", ""),
                    "hard_unknown_noise_ratio": candidate.get("unknown_noise_ratio", ""),
                    "control_unknown_noise_ratio": control.get("unknown_noise_ratio", ""),
                }
            )

    all_fields = [
        "event_id",
        "class_label",
        "label_id",
        "source_frames",
        "selection_mode",
        "semantic_source",
        *PROFILE_FIELDS,
        *SEMANTIC_FIELDS,
        "loao_test_appearances",
        "event_only_failures",
        "semantic_aux_failures",
        "event_only_score_mean",
        "event_only_score_min",
        "event_only_score_max",
        "semantic_aux_score_mean",
        "semantic_aux_score_min",
        "semantic_aux_score_max",
        "profile_mean_percentile_by_class",
        "temporal_abs_delta_mean_percentile_by_class",
        "beam_abs_grad_mean_percentile_by_class",
        "keyframe_tensor_path",
    ]
    write_csv(Path(args.all_table), all_rows, all_fields)
    write_csv(
        Path(args.nearest_table),
        nearest_rows,
        [
            "hard_event_id",
            "hard_priority",
            "hard_reason",
            "hard_class_label",
            "control_rank",
            "control_event_id",
            "control_class_label",
            "distance",
            "hard_semantic_aux_score_max",
            "control_semantic_aux_score_max",
            "hard_profile_mean",
            "control_profile_mean",
            "hard_temporal_abs_delta_mean",
            "control_temporal_abs_delta_mean",
            "hard_beam_abs_grad_mean",
            "control_beam_abs_grad_mean",
            "hard_gap_ratio",
            "control_gap_ratio",
            "hard_unknown_noise_ratio",
            "control_unknown_noise_ratio",
        ],
    )
    write_csv(
        Path(args.summary_table),
        summary_rows,
        [
            "event_id",
            "priority",
            "reason",
            "class_label",
            "normal_control_pool_size",
            "nearest_distance",
            "profile_mean_z_by_class",
            "temporal_abs_delta_mean_z_by_class",
            "beam_abs_grad_mean_z_by_class",
            "profile_mean_percentile_by_class",
            "temporal_abs_delta_mean_percentile_by_class",
            "beam_abs_grad_mean_percentile_by_class",
            "semantic_aux_score_min",
            "semantic_aux_score_max",
        ],
    )

    p0_rows = [row for row in summary_rows if row.get("priority") == "P0"]
    p1_rows = [row for row in summary_rows if row.get("priority") == "P1"]
    report = "\n".join(
        [
            "# K6 Hard-case Control Comparison",
            "",
            "## Purpose",
            "",
            "This analysis compares LOAO hard cases against normal correctly handled control events.",
            "It is a diagnostic step before any hard-case-aware retraining.",
            "",
            "## Hard-case Summary",
            "",
            markdown_table(
                [
                    "priority",
                    "event",
                    "reason",
                    "control pool",
                    "nearest distance",
                    "profile mean z",
                    "temporal delta z",
                    "beam grad z",
                    "semantic score max",
                ],
                [
                    [
                        row.get("priority", ""),
                        row.get("event_id", ""),
                        row.get("reason", ""),
                        row.get("normal_control_pool_size", ""),
                        "" if row.get("nearest_distance") == "" else f"{fnum(row.get('nearest_distance')):.4f}",
                        f"{fnum(row.get('profile_mean_z_by_class')):.3f}",
                        f"{fnum(row.get('temporal_abs_delta_mean_z_by_class')):.3f}",
                        f"{fnum(row.get('beam_abs_grad_mean_z_by_class')):.3f}",
                        "" if row.get("semantic_aux_score_max") == "" else f"{fnum(row.get('semantic_aux_score_max')):.6f}",
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## Nearest Normal Controls",
            "",
            markdown_table(
                ["hard event", "rank", "control event", "distance", "control semantic max"],
                [
                    [
                        row.get("hard_event_id", ""),
                        row.get("control_rank", ""),
                        row.get("control_event_id", ""),
                        f"{fnum(row.get('distance')):.4f}",
                        f"{fnum(row.get('control_semantic_aux_score_max')):.6f}",
                    ]
                    for row in nearest_rows
                    if int(row.get("control_rank", 0)) <= 3
                ],
            ),
            "",
            "## Interpretation",
            "",
            "- P0 rows are the highest-priority alarm misses that remain unresolved by semantic-aux.",
            "- A small nearest-control distance means the aggregate fixed-keyframe profile resembles normally handled events, so the error may depend on subtler dynamics or training scarcity.",
            "- A large or outlying class z-score means the event sits at the edge of the current representation and should motivate targeted robustness rather than threshold-only tuning.",
            "- Hard safe events with close normal-safe controls should be reviewed before changing labels; they may require hard-negative training or a secondary review state rather than a stricter notification gate.",
            "",
            "## K6 Decision",
            "",
            f"- P0 count: {len(p0_rows)}.",
            f"- P1 count: {len(p1_rows)}.",
            "- This step does not make a new performance claim; it selects the mechanism for the next robustness experiment.",
            "",
            "## Outputs",
            "",
            f"- `{args.all_table}`",
            f"- `{args.nearest_table}`",
            f"- `{args.summary_table}`",
            "",
        ]
    )
    write_text(Path(args.out), report)
    print(f"Wrote {args.all_table}")
    print(f"Wrote {args.nearest_table}")
    print(f"Wrote {args.summary_table}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
