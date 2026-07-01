"""Assemble next-phase evidence status tables."""

from __future__ import annotations

import argparse
from pathlib import Path

from next_phase_utils import read_csv, write_csv, write_text, markdown_table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create next-phase summary tables.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640")
    return parser.parse_args()


def exists(path: str) -> str:
    return "yes" if Path(path).exists() else "no"


def main() -> int:
    parse_args()
    rows = [
        {"phase": "J3 semantic auto-silver", "artifact": "labels/semantic_silver_auto_labels.jsonl", "exists": exists("labels/semantic_silver_auto_labels.jsonl"), "claim_status": "auto_silver_not_human_gold"},
        {"phase": "J3 human-confirmed semantic gold", "artifact": "labels/gold_label_tasks_human_confirmed.jsonl", "exists": exists("labels/gold_label_tasks_human_confirmed.jsonl"), "claim_status": "human_confirmed_subset"},
        {"phase": "J3 pseudo vs human-confirmed gold", "artifact": "reports/pseudo_label_quality.md", "exists": exists("reports/pseudo_label_quality.md"), "claim_status": "pseudo_vs_human_confirmed_gold"},
        {"phase": "J5 safety fusion", "artifact": "reports/safety_fusion_report.md", "exists": exists("reports/safety_fusion_report.md"), "claim_status": "smoke_only"},
        {"phase": "J6 counterfactuals", "artifact": "reports/synthetic_data_audit.md", "exists": exists("reports/synthetic_data_audit.md"), "claim_status": "training_only_artifact"},
        {"phase": "J7 ablation", "artifact": "reports/semantic_motion_ablation_report.md", "exists": exists("reports/semantic_motion_ablation_report.md"), "claim_status": "existing_full_run_summary"},
        {"phase": "J8 hard negatives", "artifact": "reports/hard_negative_report.md", "exists": exists("reports/hard_negative_report.md"), "claim_status": "review_candidates"},
        {"phase": "J9 deployment", "artifact": "reports/deployment_backend_report.md", "exists": exists("reports/deployment_backend_report.md"), "claim_status": "fp32_supported_int8_not_supported"},
        {"phase": "J10 data card", "artifact": "reports/data_card_atl.md", "exists": exists("reports/data_card_atl.md"), "claim_status": "documentation"},
    ]
    table_path = Path("reports/tables/table_next_evidence_status.csv")
    fields = ["phase", "artifact", "exists", "claim_status"]
    write_csv(table_path, rows, fields)
    report = "\n".join(["# Next-phase Evidence Status", "", markdown_table(fields, [[row[field] for field in fields] for row in rows]), ""])
    write_text(Path("reports/next_phase_tables_report.md"), report)
    print(f"Wrote {table_path}")
    print("Wrote reports/next_phase_tables_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
