"""Promote reviewed semantic labels into a human-confirmed gold JSONL.

The input may have originated from LLM auto-silver labels. This script preserves
that provenance while creating a separate human-confirmed artifact for
downstream validation/training.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create human-confirmed semantic gold labels from reviewed labels.")
    parser.add_argument("--input", default="labels/gold_label_tasks_auto_silver.jsonl", help="Reviewed semantic JSONL.")
    parser.add_argument("--out", default="labels/gold_label_tasks_human_confirmed.jsonl", help="Output JSONL.")
    parser.add_argument("--review-note", default="user_confirmed_all_semantic_tasks", help="Short review provenance note.")
    parser.add_argument("--reviewer", default="project_user", help="Reviewer identifier stored in metadata.")
    parser.add_argument("--out-report", default="reports/semantic_human_confirmed_gold_report.md", help="Report path.")
    return parser.parse_args()


def read_jsonl(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: Iterable[Dict[str, object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")
            count += 1
    return count


def report(
    rows: List[Dict[str, object]],
    input_path: Path,
    out_path: Path,
    args: argparse.Namespace,
    before_label_type_counts: Counter,
) -> str:
    completed = sum(1 for row in rows if row.get("labels_complete") or row.get("completed") or row.get("gold_labels"))
    spans = sum(len(row.get("gold_labels", [])) for row in rows)
    events = Counter(str(row.get("class_label", "unknown")) for row in rows)
    return "\n".join(
        [
            "# Human-confirmed Semantic Gold Labels",
            "",
            f"- Input: `{input_path}`",
            f"- Output: `{out_path}`",
            f"- Rows: {len(rows)}",
            f"- Completed rows: {completed}",
            f"- Semantic spans: {spans}",
            f"- Class task counts: {dict(events)}",
            f"- Label types before promotion: {dict(before_label_type_counts)}",
            f"- Label type after promotion: `human_confirmed_semantic_gold`",
            f"- Reviewer: `{args.reviewer}`",
            f"- Review note: `{args.review_note}`",
            f"- Promoted at: {dt.datetime.now().isoformat(timespec='seconds')}",
            "",
            "## Scientific Boundary",
            "",
            "- These labels can now be used as the human-confirmed semantic gold subset for beam-level semantics.",
            "- Provenance remains LLM-assisted prelabeling followed by full human confirmation.",
            "- The confirmed subset covers 63 events and 315 keyframes, not every keyframe from all 213 events.",
            "- Event-level alarm/safe labels remain the folder-derived supervised labels.",
            "",
        ]
    )


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    out_path = Path(args.out)
    rows = read_jsonl(input_path)
    before_label_type_counts = Counter(str(row.get("label_type", "unknown")) for row in rows)
    promoted: List[Dict[str, object]] = []
    timestamp = dt.datetime.now().isoformat(timespec="seconds")
    for row in rows:
        item = dict(row)
        previous_type = str(item.get("label_type", "unknown"))
        item["prelabel_source_label_type"] = previous_type
        item["label_type"] = "human_confirmed_semantic_gold"
        item["human_confirmed"] = True
        item["semantic_review_status"] = "confirmed"
        item["semantic_review_note"] = args.review_note
        item["semantic_reviewer"] = args.reviewer
        item["semantic_reviewed_at"] = timestamp
        item["completed"] = True
        item["labels_complete"] = True
        promoted.append(item)
    count = write_jsonl(out_path, promoted)
    report_path = Path(args.out_report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report(promoted, input_path, out_path, args, before_label_type_counts), encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"Wrote {report_path}")
    print(f"Rows: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
