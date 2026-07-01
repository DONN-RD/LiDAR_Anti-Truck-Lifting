"""Audit alarm-event coverage using existing prediction files."""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from next_phase_utils import fnum, load_simple_yaml, load_prediction_rows, mean, write_csv, write_text, markdown_table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run an existing-prediction leave-one-alarm-style audit.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640")
    parser.add_argument("--limit-folds", type=int, default=None)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--run-name", default="loao_analysis")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    pred_rows = load_prediction_rows(Path(paths.get("runs_dir", "runs")), args.run_prefix)
    alarm_rows = [row for row in pred_rows if str(row.get("class_label")) == "alarm" and str(row.get("split")) == "test"]
    by_event: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for row in alarm_rows:
        by_event[str(row.get("event_id", ""))].append(row)
    out_rows = []
    for event_id, rows in sorted(by_event.items()):
        if args.limit_folds is not None and len(out_rows) >= args.limit_folds:
            break
        out_rows.append(
            {
                "event_id": event_id,
                "test_appearances": len(rows),
                "detected_count": sum(1 for row in rows if int(float(row.get("prediction", 0))) == 1),
                "mean_score": mean(fnum(row.get("score")) for row in rows),
                "min_score": min([fnum(row.get("score")) for row in rows] or [0.0]),
                "families": ";".join(sorted({str(row.get("family", "")) for row in rows})),
                "status": "existing_seed_test_audit_not_true_loao_retraining",
            }
        )
    table_path = Path("reports/tables/table9_leave_one_alarm_audit.csv")
    fields = ["event_id", "test_appearances", "detected_count", "mean_score", "min_score", "families", "status"]
    write_csv(table_path, out_rows, fields)
    report = "\n".join(
        [
            "# Leave-one-alarm-style Audit",
            "",
            markdown_table(fields, [[row.get(field, "") for field in fields] for row in out_rows]),
            "",
            "## Boundary",
            "",
            "- This script audits existing seed test predictions by alarm event.",
            "- It is not a true leave-one-alarm-out retraining experiment.",
            "- A true LOAO claim requires retraining models with one alarm event held out each fold.",
            "",
        ]
    )
    write_text(Path("reports/leave_one_alarm_audit.md"), report)
    print(f"Wrote {table_path}")
    print("Wrote reports/leave_one_alarm_audit.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
