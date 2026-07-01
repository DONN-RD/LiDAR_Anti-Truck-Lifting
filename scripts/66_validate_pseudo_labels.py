"""Validate pseudo semantic labels against completed gold labels when available."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


LABELS = ["container", "chassis", "wheel", "ground", "gap", "noise", "unknown"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate ATL pseudo semantic labels.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--pseudo", default="labels/pseudo_labels.jsonl", help="Pseudo label JSONL.")
    parser.add_argument("--gold", default="labels/gold_label_tasks.jsonl", help="Gold label task JSONL.")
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


def read_jsonl(path: Path) -> List[Dict[str, object]]:
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_csv(path: Path, rows: List[Dict[str, object]], fields: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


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


def pseudo_key(row: Dict[str, object]) -> Tuple[str, int, int]:
    return (str(row["event_id"]), int(row["source_frame_idx"]), int(row["beam_idx"]))


def extract_gold_labels(gold_rows: List[Dict[str, object]]) -> Dict[Tuple[str, int, int], str]:
    labels: Dict[Tuple[str, int, int], str] = {}
    for task in gold_rows:
        completed = bool(task.get("completed")) or bool(task.get("labels_complete")) or bool(task.get("gold_labels"))
        if not completed:
            continue
        event_id = str(task.get("event_id", ""))
        source_frame_idx = int(task.get("source_frame_idx", -1))
        gold = task.get("gold_labels", [])
        if isinstance(gold, dict):
            items = gold.items()
            for beam_idx, label in items:
                labels[(event_id, source_frame_idx, int(beam_idx))] = str(label)
        elif isinstance(gold, list):
            for item in gold:
                if isinstance(item, dict):
                    if "beam_idx" in item and "label" in item:
                        labels[(event_id, source_frame_idx, int(item["beam_idx"]))] = str(item["label"])
                    elif "start_beam_idx" in item and "end_beam_idx" in item and "label" in item:
                        start = int(item["start_beam_idx"])
                        end = int(item["end_beam_idx"])
                        for beam_idx in range(start, end + 1):
                            labels[(event_id, source_frame_idx, beam_idx)] = str(item["label"])
        beam_labels = task.get("beam_labels")
        if isinstance(beam_labels, list):
            for beam_idx, label in enumerate(beam_labels):
                if label:
                    labels[(event_id, source_frame_idx, beam_idx)] = str(label)
    return labels


def summarize_pseudo(pseudo_rows: List[Dict[str, object]], gold_labels: Dict[Tuple[str, int, int], str]) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    total = len(pseudo_rows)
    counts = Counter(str(row.get("pseudo_label", "unknown")) for row in pseudo_rows)
    conf_sum = defaultdict(float)
    high_conf = Counter()
    matched = 0
    correct = 0
    per_label_correct = Counter()
    per_label_matched = Counter()
    for row in pseudo_rows:
        label = str(row.get("pseudo_label", "unknown"))
        confidence = float(row.get("confidence", 0.0))
        conf_sum[label] += confidence
        if confidence >= 0.8:
            high_conf[label] += 1
        key = pseudo_key(row)
        if key in gold_labels:
            matched += 1
            per_label_matched[label] += 1
            if gold_labels[key] == label:
                correct += 1
                per_label_correct[label] += 1
    rows: List[Dict[str, object]] = []
    for label in LABELS:
        count = counts.get(label, 0)
        label_matched = per_label_matched.get(label, 0)
        rows.append(
            {
                "label": label,
                "count": count,
                "coverage_fraction": count / total if total else 0.0,
                "mean_confidence": conf_sum[label] / count if count else 0.0,
                "high_confidence_count": high_conf.get(label, 0),
                "gold_matched_count": label_matched,
                "gold_accuracy": per_label_correct.get(label, 0) / label_matched if label_matched else "",
            }
        )
    overall = {
        "pseudo_rows": total,
        "gold_rows": len(gold_labels),
        "gold_matched_rows": matched,
        "gold_accuracy": correct / matched if matched else None,
        "events": len({str(row.get("event_id", "")) for row in pseudo_rows}),
        "frames": len({(str(row.get("event_id", "")), int(row.get("source_frame_idx", -1))) for row in pseudo_rows}),
    }
    return rows, overall


def build_report(table_rows: List[Dict[str, object]], overall: Dict[str, object], pseudo_path: Path, gold_path: Path) -> str:
    accuracy = overall["gold_accuracy"]
    accuracy_text = f"{float(accuracy):.3f}" if accuracy is not None else "not_available"
    label_type_counts = overall.get("label_type_counts", {})
    auto_silver = any("auto_silver" in str(label_type) for label_type in label_type_counts)
    human_confirmed = any("human_confirmed" in str(label_type) for label_type in label_type_counts)
    if overall["gold_matched_rows"] and auto_silver:
        status = "auto_silver_comparison_available"
        comparison_name = "Auto-silver matched rows"
        accuracy_name = "Auto-silver agreement"
        matched_header = "Auto-silver matched"
        accuracy_header = "Auto-silver agreement"
    elif overall["gold_matched_rows"]:
        status = "gold_comparison_available"
        comparison_name = "Gold matched rows"
        accuracy_name = "Gold accuracy"
        matched_header = "Gold matched"
        accuracy_header = "Gold accuracy"
    else:
        status = "coverage_confidence_only"
        comparison_name = "Gold matched rows"
        accuracy_name = "Gold accuracy"
        matched_header = "Gold matched"
        accuracy_header = "Gold accuracy"
    if auto_silver:
        interpretation = [
            "- The supervised event labels for alarm/safe already exist and are not missing.",
            "- The comparison file is auto-silver semantic labeling, not human semantic gold.",
            "- The reported agreement is pseudo-vs-auto-silver consistency, not pseudo-vs-human-gold accuracy.",
            "- These labels can support weak semantic-motion experiments and qualitative analysis with explicit provenance.",
            "- Do not use this report as evidence that semantic segmentation has been manually verified.",
        ]
    elif human_confirmed:
        interpretation = [
            "- The supervised event labels for alarm/safe already exist and are not missing.",
            "- Gold labels in this report are the human-confirmed beam/span-level semantic subset.",
            "- The reported accuracy is pseudo-vs-human-confirmed semantic gold agreement on matched keyframes.",
            "- The confirmed subset covers selected keyframes, not every frame from all 213 events.",
            "- These labels can now support semantic-head and semantic-motion supervised experiments with explicit provenance.",
        ]
    else:
        interpretation = [
            "- The supervised event labels for alarm/safe already exist and are not missing.",
            "- Gold labels in this report refer only to beam/span-level semantic labels, not to event-level alarm/safe labels.",
            "- Current pseudo labels provide weak semantic coverage and confidence statistics only.",
            "- No strong semantic segmentation or semantic correctness claim is supported until gold labels are completed.",
            "- These labels can support qualitative inspection, gold-label task prioritization, and weak semantic-motion experiments with explicit provenance.",
        ]
    return "\n".join(
        [
            "# Pseudo Semantic Label Quality",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Pseudo labels: `{pseudo_path}`",
            f"- Gold tasks: `{gold_path}`",
            f"- Status: `{status}`",
            f"- Comparison label types: {label_type_counts}",
            f"- Pseudo rows: {overall['pseudo_rows']}",
            f"- Events covered: {overall['events']}",
            f"- Frames covered: {overall['frames']}",
            f"- {comparison_name}: {overall['gold_matched_rows']}",
            f"- {accuracy_name}: {accuracy_text}",
            "",
            "## Label Quality Table",
            "",
            table(
                [
                    "Label",
                    "Count",
                    "Coverage",
                    "Mean confidence",
                    "High confidence",
                    matched_header,
                    accuracy_header,
                ],
                [
                    (
                        row["label"],
                        row["count"],
                        f"{float(row['coverage_fraction']):.3f}",
                        f"{float(row['mean_confidence']):.3f}",
                        row["high_confidence_count"],
                        row["gold_matched_count"],
                        row["gold_accuracy"] if row["gold_accuracy"] != "" else "",
                    )
                    for row in table_rows
                ],
            ),
            "",
            "## Research Interpretation",
            "",
            *interpretation,
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    pseudo_path = Path(args.pseudo)
    gold_path = Path(args.gold)
    reports_dir = Path(paths["reports_dir"])
    pseudo_rows = read_jsonl(pseudo_path)
    gold_rows = read_jsonl(gold_path)
    gold_labels = extract_gold_labels(gold_rows)
    table_rows, overall = summarize_pseudo(pseudo_rows, gold_labels)
    overall["label_type_counts"] = dict(Counter(str(row.get("label_type", "unknown")) for row in gold_rows))
    table_path = reports_dir / "tables" / "table_pseudo_label_quality.csv"
    fields = [
        "label",
        "count",
        "coverage_fraction",
        "mean_confidence",
        "high_confidence_count",
        "gold_matched_count",
        "gold_accuracy",
    ]
    write_csv(table_path, table_rows, fields)
    report_path = reports_dir / "pseudo_label_quality.md"
    report_path.write_text(build_report(table_rows, overall, pseudo_path, gold_path), encoding="utf-8")
    print(f"Wrote {table_path}")
    print(f"Wrote {report_path}")
    print(f"Pseudo rows: {overall['pseudo_rows']}")
    print(f"Gold matched rows: {overall['gold_matched_rows']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
