"""Prepare a few-shot alarm evidence table without fabricating retraining results."""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from next_phase_utils import fnum, load_simple_yaml, mean, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create ATL few-shot alarm protocol/evidence table.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--shots", nargs="+", type=int, default=[5, 10])
    parser.add_argument("--seeds", nargs="+", type=int, default=[0])
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--run-name", default="fewshot_analysis")
    return parser.parse_args()


def method_group(method: str) -> str:
    if method.startswith("frog_ssl_cnn"):
        return "frog_ssl"
    if method in {"cnn1d", "cnn_tcn", "cnn_transformer"}:
        return "atl_only"
    return "other"


def main() -> int:
    args = parse_args()
    load_simple_yaml(Path(args.config))
    rows = read_csv(Path("reports/tables/table2_main_results.csv"))
    grouped: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        method = str(row.get("Method", "")).rsplit("_seed", 1)[0]
        grouped[method_group(method)].append(row)
    atl_ba = mean(fnum(row.get("Balanced accuracy")) for row in grouped.get("atl_only", []))
    frog_ba = mean(fnum(row.get("Balanced accuracy")) for row in grouped.get("frog_ssl", []))
    atl_recall = mean(fnum(row.get("Alarm recall")) for row in grouped.get("atl_only", []))
    frog_recall = mean(fnum(row.get("Alarm recall")) for row in grouped.get("frog_ssl", []))
    out_rows = []
    for shot in args.shots:
        feasible = "yes" if shot <= 13 else "no"
        out_rows.append(
            {
                "alarm_shots": shot,
                "available_alarm_events": 13,
                "feasible_without_replacement": feasible,
                "atl_only_full_data_mean_ba": atl_ba,
                "frog_ssl_full_data_mean_ba": frog_ba,
                "atl_only_full_data_mean_recall": atl_recall,
                "frog_ssl_full_data_mean_recall": frog_recall,
                "status": "protocol_ready_training_not_run",
            }
        )
    table_path = Path("reports/tables/table3_fewshot.csv")
    write_csv(
        table_path,
        out_rows,
        [
            "alarm_shots",
            "available_alarm_events",
            "feasible_without_replacement",
            "atl_only_full_data_mean_ba",
            "frog_ssl_full_data_mean_ba",
            "atl_only_full_data_mean_recall",
            "frog_ssl_full_data_mean_recall",
            "status",
        ],
    )
    report = "\n".join(
        [
            "# Few-shot Alarm Study",
            "",
            "- Status: protocol_ready_training_not_run",
            "- No few-shot retraining was performed by this script.",
            "- The table records shot feasibility and full-data ATL-only vs FROG-SSL context.",
            "- Because only 13 alarm events exist, shot settings above 13 require replacement or cross-validation reuse.",
            "- Any future few-shot performance claim must come from an explicit retraining run.",
            "",
        ]
    )
    write_text(Path("reports/fewshot_alarm_report.md"), report)
    print(f"Wrote {table_path}")
    print("Wrote reports/fewshot_alarm_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
