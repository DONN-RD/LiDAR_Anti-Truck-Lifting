"""Compare semantic multi-task ATL runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

from next_phase_utils import write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare semantic multi-task ATL runs.")
    parser.add_argument("--run-dirs", nargs="+", required=True)
    parser.add_argument("--split", default="test")
    parser.add_argument("--out", default="reports/semantic_multitask_atl_comparison.md")
    parser.add_argument("--table", default="reports/tables/table_semantic_multitask_atl_comparison.csv")
    return parser.parse_args()


def read_json(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def fnum(value: object) -> str:
    if value is None or value == "":
        return ""
    return f"{float(value):.6f}"


def row_from_metrics(run_dir: Path, metrics: Dict[str, object], scope: str, event_metrics: Dict[str, object]) -> Dict[str, object]:
    return {
        "run_name": run_dir.name,
        "mode": metrics.get("mode", ""),
        "model": metrics.get("model", ""),
        "scope": scope,
        "events": metrics.get("events", "") if scope == "all_events" else metrics.get("semantic_gold_events", ""),
        "alarm_recall": fnum(event_metrics.get("alarm_recall")),
        "safe_false_alarm_rate": fnum(event_metrics.get("safe_false_alarm_rate")),
        "balanced_accuracy": fnum(event_metrics.get("balanced_accuracy")),
        "f1": fnum(event_metrics.get("f1")),
        "auroc": fnum(event_metrics.get("auroc")),
        "auprc": fnum(event_metrics.get("auprc")),
        "tp": event_metrics.get("tp", ""),
        "fp": event_metrics.get("fp", ""),
        "tn": event_metrics.get("tn", ""),
        "fn": event_metrics.get("fn", ""),
    }


def main() -> int:
    args = parse_args()
    rows: List[Dict[str, object]] = []
    semantic_rows: List[Dict[str, object]] = []
    for raw in args.run_dirs:
        run_dir = Path(raw)
        metrics = read_json(run_dir / f"{args.split}_metrics.json")
        if not metrics:
            continue
        rows.append(row_from_metrics(run_dir, metrics, "all_events", metrics.get("event_metrics_all", {}) or {}))
        rows.append(
            row_from_metrics(
                run_dir,
                metrics,
                "semantic_gold_events",
                metrics.get("event_metrics_semantic_subset", {}) or {},
            )
        )
        sem = metrics.get("semantic_metrics", {}) or {}
        semantic_rows.append(
            {
                "run_name": run_dir.name,
                "mode": metrics.get("mode", ""),
                "model": metrics.get("model", ""),
                "semantic_keyframes": metrics.get("semantic_gold_keyframes", ""),
                "semantic_accuracy": fnum(sem.get("accuracy")),
                "semantic_macro_f1": fnum(sem.get("macro_f1")),
                "semantic_mean_iou": fnum(sem.get("mean_iou")),
            }
        )
    fields = [
        "run_name",
        "mode",
        "model",
        "scope",
        "events",
        "alarm_recall",
        "safe_false_alarm_rate",
        "balanced_accuracy",
        "f1",
        "auroc",
        "auprc",
        "tp",
        "fp",
        "tn",
        "fn",
    ]
    write_csv(Path(args.table), rows, fields)
    semantic_table = Path(args.table).with_name(Path(args.table).stem + "_semantic.csv")
    write_csv(
        semantic_table,
        semantic_rows,
        ["run_name", "mode", "model", "semantic_keyframes", "semantic_accuracy", "semantic_macro_f1", "semantic_mean_iou"],
    )

    def md_table(table_rows: List[Dict[str, object]], table_fields: List[str]) -> str:
        out = [
            "| " + " | ".join(table_fields) + " |",
            "| " + " | ".join(["---"] * len(table_fields)) + " |",
        ]
        for row in table_rows:
            out.append("| " + " | ".join(str(row.get(field, "")) for field in table_fields) + " |")
        return "\n".join(out)

    lines = [
        "# Semantic Multi-task ATL Comparison",
        "",
        "## Event Classification",
        "",
        md_table(rows, fields),
        "",
        "## Beam Semantic Auxiliary Head",
        "",
        md_table(
            semantic_rows,
            ["run_name", "mode", "model", "semantic_keyframes", "semantic_accuracy", "semantic_macro_f1", "semantic_mean_iou"],
        ),
        "",
        "## Interpretation Boundary",
        "",
        "- This comparison uses fixed keyframe tensors and event-level splits.",
        "- It tests whether semantic supervision helps the ATL classifier or interpretability route.",
        "- It does not replace the full 5-seed ACML event-level matrix.",
        "- Transformer is not assumed to be superior; it remains an optional later comparison.",
        "",
    ]
    write_text(Path(args.out), "\n".join(lines))
    print(f"Wrote {args.table}")
    print(f"Wrote {semantic_table}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
