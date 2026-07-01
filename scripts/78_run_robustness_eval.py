"""Robustness slices from existing predictions and event metadata."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

from next_phase_utils import binary_metrics, fnum, load_prediction_rows, load_simple_yaml, read_csv, write_csv, write_text, markdown_table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate robustness slices from existing predictions.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640")
    parser.add_argument("--limit-events", type=int, default=None)
    return parser.parse_args()


def length_bin(frames: float) -> str:
    if frames <= 100:
        return "short_<=100"
    if frames <= 300:
        return "mid_101_300"
    if frames <= 800:
        return "long_301_800"
    return "very_long_>800"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    index_rows = read_csv(Path(paths.get("processed_dir", "processed")) / "atl_index.csv")
    meta: Dict[str, Dict[str, str]] = {row.get("event_id", ""): row for row in index_rows}
    pred_rows = load_prediction_rows(Path(paths.get("runs_dir", "runs")), args.run_prefix)
    if args.limit_events is not None:
        allowed = set(list(meta.keys())[: args.limit_events])
        pred_rows = [row for row in pred_rows if row.get("event_id") in allowed]
    for row in pred_rows:
        frames = fnum(meta.get(str(row.get("event_id", "")), {}).get("frames"))
        row["length_bin"] = length_bin(frames)
    out_rows: List[Dict[str, object]] = []
    for family in sorted({str(row.get("family", "")) for row in pred_rows}):
        for bin_name in ["short_<=100", "mid_101_300", "long_301_800", "very_long_>800"]:
            subset = [row for row in pred_rows if row.get("family") == family and row.get("length_bin") == bin_name and row.get("split") == "test"]
            if not subset:
                continue
            metrics = binary_metrics(subset)
            out_rows.append({"family": family, "slice": bin_name, **metrics})
    table_path = Path("reports/tables/table6_robustness.csv")
    fields = ["family", "slice", "n", "n_alarm", "n_safe", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy", "precision"]
    write_csv(table_path, out_rows, fields)
    report = "\n".join(
        [
            "# Robustness Slice Report",
            "",
            markdown_table(fields, [[row.get(field, "") for field in fields] for row in out_rows[:80]]),
            "",
            "## Boundary",
            "",
            "- Slices use existing full-run predictions only.",
            "- Event length leakage remains a known confound and should be reported next to these robustness slices.",
            "",
        ]
    )
    write_text(Path("reports/robustness_report.md"), report)
    print(f"Wrote {table_path}")
    print("Wrote reports/robustness_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
