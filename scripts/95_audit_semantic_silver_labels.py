"""Audit completed LLM auto-silver semantic labels."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from next_phase_utils import (
    LABELS,
    load_simple_yaml,
    markdown_table,
    read_jsonl,
    task_span_counts,
    write_csv,
    write_text,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit auto-silver semantic label artifacts.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--silver", default="labels/semantic_silver_auto_labels.jsonl")
    parser.add_argument("--tasks", default="labels/gold_label_tasks.jsonl")
    parser.add_argument("--imported", default="labels/gold_label_tasks_auto_silver.jsonl")
    parser.add_argument("--out-report", default="reports/semantic_silver_label_audit.md")
    parser.add_argument("--out-table", default="reports/tables/table_semantic_silver_label_audit.csv")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    silver = read_jsonl(Path(args.silver))
    tasks = read_jsonl(Path(args.tasks))
    imported = read_jsonl(Path(args.imported))
    task_ids = [str(row.get("task_id", "")) for row in tasks]
    silver_ids = [str(row.get("task_id", "")) for row in silver]
    imported_ids = [str(row.get("task_id", "")) for row in imported]
    missing = [task_id for task_id in task_ids if task_id not in set(silver_ids)]
    duplicate_count = len(silver_ids) - len(set(silver_ids))
    status_counts = Counter(str(row.get("status", "")) for row in silver)
    label_type_counts = Counter(str(row.get("label_type", "")) for row in silver)
    provider_counts = Counter()
    failures = []
    for row in silver:
        for provider in row.get("providers", []) or []:
            if not isinstance(provider, dict):
                continue
            key = (str(provider.get("provider", "")), str(provider.get("model", "")), bool(provider.get("ok")))
            provider_counts[key] += 1
            if not provider.get("ok"):
                failures.append((row.get("task_id", ""), provider.get("provider", ""), provider.get("model", ""), provider.get("error", "")))
    label_counts, source_counts, coverage = task_span_counts(silver)
    table_rows = []
    total_beams = sum(label_counts.values())
    for label in LABELS:
        count = int(label_counts.get(label, 0))
        table_rows.append(
            {
                "label": label,
                "beam_count": count,
                "coverage_fraction": count / total_beams if total_beams else 0.0,
            }
        )
    write_csv(Path(args.out_table), table_rows, ["label", "beam_count", "coverage_fraction"])
    imported_label_types = Counter(str(row.get("label_type", "")) for row in imported)
    ok = (
        len(silver) == len(tasks)
        and len(imported) == len(tasks)
        and not missing
        and duplicate_count == 0
        and set(imported_ids) == set(task_ids)
        and min(coverage or [0]) == 720
        and max(coverage or [0]) == 720
    )
    failure_rows = markdown_table(
        ["task_id", "provider", "model", "error"],
        [(task_id, provider, model, str(error)[:120]) for task_id, provider, model, error in failures[:20]],
    )
    label_table = markdown_table(
        ["label", "beam_count", "coverage_fraction"],
        [(row["label"], row["beam_count"], f"{float(row['coverage_fraction']):.4f}") for row in table_rows],
    )
    provider_table = markdown_table(
        ["provider", "model", "ok", "count"],
        [(provider, model, ok, count) for (provider, model, ok), count in sorted(provider_counts.items())],
    )
    report = "\n".join(
        [
            "# Semantic Silver Label Audit",
            "",
            f"- Status: {'PASS' if ok else 'CHECK'}",
            f"- Silver rows: {len(silver)}",
            f"- Expected task rows: {len(tasks)}",
            f"- Imported rows: {len(imported)}",
            f"- Duplicate silver task_ids: {duplicate_count}",
            f"- Missing task_ids: {len(missing)}",
            f"- Status counts: {dict(status_counts)}",
            f"- Silver label types: {dict(label_type_counts)}",
            f"- Imported label types: {dict(imported_label_types)}",
            f"- Beam coverage per task: min={min(coverage or [0])}, max={max(coverage or [0])}",
            f"- Total labeled beams: {total_beams}",
            f"- Provider failure records: {len(failures)}",
            "",
            "## Label Distribution",
            "",
            label_table,
            "",
            "## Source Distribution",
            "",
            markdown_table(["source", "beam_count"], [(key, value) for key, value in sorted(source_counts.items())]),
            "",
            "## Provider Outcomes",
            "",
            provider_table,
            "",
            "## Provider Failures",
            "",
            failure_rows if failures else "No provider failures recorded in the completed silver rows.",
            "",
            "## Interpretation",
            "",
            "- These are auto-silver semantic labels, not human semantic gold.",
            "- The imported compatibility file intentionally uses the existing gold_labels field for downstream scripts.",
            "- The four partial/fallback tasks should be retained with status metadata or re-run if a zero-provider-failure corpus is required.",
            "- Pseudo-vs-auto-silver agreement can support weak-label consistency analysis, not manual segmentation accuracy.",
            "",
        ]
    )
    write_text(Path(args.out_report), report)
    print(f"Wrote {args.out_report}")
    print(f"Wrote {args.out_table}")
    print(f"Status: {'PASS' if ok else 'CHECK'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
