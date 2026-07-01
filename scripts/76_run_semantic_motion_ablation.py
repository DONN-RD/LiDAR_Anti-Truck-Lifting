"""Summarize semantic-motion ablation evidence from existing full-run tables."""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from next_phase_utils import fnum, mean, read_csv, std, write_csv, write_text, markdown_table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize semantic-motion ablation evidence.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--seeds", nargs="+", type=int, default=[0])
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--run-name", default="ablation_analysis")
    return parser.parse_args()


def main() -> int:
    parse_args()
    rows = read_csv(Path("reports/tables/table2_main_results.csv"))
    by_method: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        method = str(row.get("Method", "")).rsplit("_seed", 1)[0]
        by_method[method].append(row)
    selected = ["cnn1d", "cnn_tcn", "cnn_transformer", "ours_sem_motion", "frog_ssl_cnn1d", "frog_ssl_cnn_tcn"]
    out_rows = []
    for method in selected:
        vals = by_method.get(method, [])
        out_rows.append(
            {
                "variant": method,
                "n_runs": len(vals),
                "mean_alarm_recall": mean(fnum(row.get("Alarm recall")) for row in vals),
                "mean_far": mean(fnum(row.get("Safe false alarm rate")) for row in vals),
                "mean_ba": mean(fnum(row.get("Balanced accuracy")) for row in vals),
                "std_ba": std(fnum(row.get("Balanced accuracy")) for row in vals),
                "mean_auprc": mean(fnum(row.get("AUPRC")) for row in vals),
                "status": "existing_full_run_summary",
            }
        )
    base = next((row for row in out_rows if row["variant"] == "cnn1d"), None)
    for row in out_rows:
        row["delta_ba_vs_cnn1d"] = float(row["mean_ba"]) - float(base["mean_ba"]) if base else ""
        row["delta_auprc_vs_cnn1d"] = float(row["mean_auprc"]) - float(base["mean_auprc"]) if base else ""
    table_path = Path("reports/tables/table4_ablation.csv")
    fields = [
        "variant",
        "n_runs",
        "mean_alarm_recall",
        "mean_far",
        "mean_ba",
        "std_ba",
        "mean_auprc",
        "delta_ba_vs_cnn1d",
        "delta_auprc_vs_cnn1d",
        "status",
    ]
    write_csv(table_path, out_rows, fields)
    report = "\n".join(
        [
            "# Semantic-motion Ablation Summary",
            "",
            markdown_table(fields, [[row.get(field, "") for field in fields] for row in out_rows]),
            "",
            "## Interpretation",
            "",
            "- This is an existing full-run summary, not a new retraining ablation.",
            "- Current evidence supports semantic-motion as competitive and interpretable, not uniformly better than CNN1D.",
            "- Auto-silver semantic labels can support additional weak-label analyses, but not human-verified segmentation claims.",
            "",
        ]
    )
    write_text(Path("reports/semantic_motion_ablation_report.md"), report)
    print(f"Wrote {table_path}")
    print("Wrote reports/semantic_motion_ablation_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
