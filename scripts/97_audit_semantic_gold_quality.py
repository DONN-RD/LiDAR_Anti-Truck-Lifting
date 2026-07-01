"""Deep audit of pseudo labels against human-confirmed semantic gold."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

from next_phase_utils import LABELS, inum, markdown_table, read_jsonl, write_csv, write_text


LABEL_TO_ID = {label: idx for idx, label in enumerate(LABELS)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit human-confirmed semantic gold and pseudo-label quality.")
    parser.add_argument("--gold", default="labels/gold_label_tasks_human_confirmed.jsonl")
    parser.add_argument("--pseudo", default="labels/pseudo_labels.jsonl")
    parser.add_argument("--out-report", default="reports/semantic_gold_quality_deep_audit.md")
    parser.add_argument("--out-confusion", default="reports/tables/table_semantic_gold_confusion.csv")
    parser.add_argument("--out-metrics", default="reports/tables/table_semantic_gold_metrics.csv")
    parser.add_argument("--out-boundary", default="reports/tables/table_semantic_gold_boundary.csv")
    return parser.parse_args()


def spans_to_array(spans: Sequence[Dict[str, object]], length: int = 720) -> List[str]:
    labels = ["unknown"] * length
    for span in spans:
        start = max(0, inum(span.get("start_beam_idx", span.get("start", 0))))
        end = min(length - 1, inum(span.get("end_beam_idx", span.get("end", start))))
        if end < start:
            start, end = end, start
        label = str(span.get("label", "unknown"))
        if label not in LABEL_TO_ID:
            label = "unknown"
        for beam_idx in range(start, end + 1):
            labels[beam_idx] = label
    return labels


def array_boundaries(labels: Sequence[str]) -> List[int]:
    return [idx for idx in range(1, len(labels)) if labels[idx] != labels[idx - 1]]


def nearest_distance(value: int, candidates: Sequence[int]) -> int:
    if not candidates:
        return 720
    return min(abs(value - candidate) for candidate in candidates)


def load_pseudo_for_gold(pseudo_path: Path, gold_keys: set[Tuple[str, int]]) -> Dict[Tuple[str, int], List[str]]:
    arrays: Dict[Tuple[str, int], List[str]] = {key: ["unknown"] * 720 for key in gold_keys}
    with pseudo_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            key = (str(row.get("event_id", "")), inum(row.get("source_frame_idx", -1), -1))
            if key not in arrays:
                continue
            beam_idx = inum(row.get("beam_idx", -1), -1)
            if 0 <= beam_idx < 720:
                label = str(row.get("pseudo_label", "unknown"))
                if label not in LABEL_TO_ID:
                    label = "unknown"
                arrays[key][beam_idx] = label
    return arrays


def metrics_from_confusion(confusion: List[List[int]]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    total = sum(sum(row) for row in confusion)
    correct = sum(confusion[idx][idx] for idx in range(len(LABELS)))
    for idx, label in enumerate(LABELS):
        tp = confusion[idx][idx]
        row_sum = sum(confusion[idx])
        col_sum = sum(confusion[row][idx] for row in range(len(LABELS)))
        fp = col_sum - tp
        fn = row_sum - tp
        tn = total - tp - fp - fn
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        iou = tp / (tp + fp + fn) if (tp + fp + fn) else 0.0
        rows.append(
            {
                "label": label,
                "support": row_sum,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "tn": tn,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "iou": iou,
            }
        )
    rows.append(
        {
            "label": "overall",
            "support": total,
            "tp": correct,
            "fp": "",
            "fn": "",
            "tn": "",
            "precision": "",
            "recall": "",
            "f1": sum(float(row["f1"]) for row in rows) / len(LABELS),
            "iou": sum(float(row["iou"]) for row in rows) / len(LABELS),
        }
    )
    return rows


def main() -> int:
    args = parse_args()
    gold_rows = read_jsonl(Path(args.gold))
    gold_keys = {(str(row.get("event_id", "")), inum(row.get("source_frame_idx", -1), -1)) for row in gold_rows}
    pseudo_arrays = load_pseudo_for_gold(Path(args.pseudo), gold_keys)
    confusion = [[0 for _ in LABELS] for _ in LABELS]
    event_counts = Counter(str(row.get("class_label", "unknown")) for row in gold_rows)
    boundary_rows: List[Dict[str, object]] = []
    mismatch_examples: List[Tuple[str, int, int, str, str]] = []
    total_boundary_distance = 0
    total_boundaries = 0

    for row in gold_rows:
        event_id = str(row.get("event_id", ""))
        frame_idx = inum(row.get("source_frame_idx", -1), -1)
        keyframe_idx = inum(row.get("keyframe_idx", -1), -1)
        key = (event_id, frame_idx)
        gold_array = spans_to_array(row.get("gold_labels", []) or [])
        pseudo_array = pseudo_arrays.get(key, ["unknown"] * 720)
        for beam_idx, (gold_label, pseudo_label) in enumerate(zip(gold_array, pseudo_array)):
            confusion[LABEL_TO_ID[gold_label]][LABEL_TO_ID[pseudo_label]] += 1
            if gold_label != pseudo_label and len(mismatch_examples) < 20:
                mismatch_examples.append((event_id, keyframe_idx, beam_idx, gold_label, pseudo_label))
        gold_boundaries = array_boundaries(gold_array)
        pseudo_boundaries = array_boundaries(pseudo_array)
        distances = [nearest_distance(boundary, pseudo_boundaries) for boundary in gold_boundaries]
        total_boundary_distance += sum(distances)
        total_boundaries += len(distances)
        boundary_rows.append(
            {
                "task_id": row.get("task_id", ""),
                "event_id": event_id,
                "keyframe_idx": keyframe_idx,
                "gold_boundary_count": len(gold_boundaries),
                "pseudo_boundary_count": len(pseudo_boundaries),
                "mean_nearest_boundary_error_beams": sum(distances) / len(distances) if distances else "",
                "max_nearest_boundary_error_beams": max(distances) if distances else "",
            }
        )

    metric_rows = metrics_from_confusion(confusion)
    confusion_rows: List[Dict[str, object]] = []
    for gold_idx, gold_label in enumerate(LABELS):
        row: Dict[str, object] = {"gold_label": gold_label}
        for pseudo_idx, pseudo_label in enumerate(LABELS):
            row[f"pred_{pseudo_label}"] = confusion[gold_idx][pseudo_idx]
        row["support"] = sum(confusion[gold_idx])
        confusion_rows.append(row)

    write_csv(Path(args.out_confusion), confusion_rows, ["gold_label"] + [f"pred_{label}" for label in LABELS] + ["support"])
    write_csv(Path(args.out_metrics), metric_rows, ["label", "support", "tp", "fp", "fn", "tn", "precision", "recall", "f1", "iou"])
    write_csv(
        Path(args.out_boundary),
        boundary_rows,
        [
            "task_id",
            "event_id",
            "keyframe_idx",
            "gold_boundary_count",
            "pseudo_boundary_count",
            "mean_nearest_boundary_error_beams",
            "max_nearest_boundary_error_beams",
        ],
    )
    overall = next(row for row in metric_rows if row["label"] == "overall")
    accuracy = sum(confusion[idx][idx] for idx in range(len(LABELS))) / max(1, sum(sum(row) for row in confusion))
    report = "\n".join(
        [
            "# Semantic Gold Deep Audit",
            "",
            f"- Gold input: `{args.gold}`",
            f"- Pseudo input: `{args.pseudo}`",
            f"- Gold tasks: {len(gold_rows)}",
            f"- Events covered: {len({row.get('event_id') for row in gold_rows})}",
            f"- Class task counts: {dict(event_counts)}",
            f"- Matched beams: {sum(sum(row) for row in confusion)}",
            f"- Overall accuracy: {accuracy:.4f}",
            f"- Macro F1: {float(overall['f1']):.4f}",
            f"- Mean IoU: {float(overall['iou']):.4f}",
            f"- Mean nearest boundary error: {total_boundary_distance / total_boundaries if total_boundaries else 0.0:.3f} beams",
            "",
            "## Per-class Metrics",
            "",
            markdown_table(
                ["label", "support", "precision", "recall", "f1", "iou"],
                [
                    (
                        row["label"],
                        row["support"],
                        f"{float(row['precision']):.4f}" if row["precision"] != "" else "",
                        f"{float(row['recall']):.4f}" if row["recall"] != "" else "",
                        f"{float(row['f1']):.4f}",
                        f"{float(row['iou']):.4f}",
                    )
                    for row in metric_rows
                    if row["label"] != "overall"
                ],
            ),
            "",
            "## Mismatch Examples",
            "",
            markdown_table(
                ["event_id", "keyframe_idx", "beam_idx", "gold", "pseudo"],
                mismatch_examples,
            )
            if mismatch_examples
            else "No mismatches found.",
            "",
            "## Boundary",
            "",
            "- This audit compares heuristic pseudo labels against the human-confirmed semantic gold subset.",
            "- Metrics are beam-level single-line LiDAR profile semantics, not 3D point-cloud instance segmentation.",
            "- Event-level split constraints must still be used for any training experiment.",
            "",
        ]
    )
    write_text(Path(args.out_report), report)
    print(f"Wrote {args.out_report}")
    print(f"Wrote {args.out_confusion}")
    print(f"Wrote {args.out_metrics}")
    print(f"Wrote {args.out_boundary}")
    print(f"Overall accuracy: {accuracy:.4f}")
    print(f"Macro F1: {float(overall['f1']):.4f}")
    print(f"Mean IoU: {float(overall['iou']):.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
