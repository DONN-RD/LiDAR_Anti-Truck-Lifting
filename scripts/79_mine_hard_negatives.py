"""Mine high-scoring safe events from existing predictions."""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from next_phase_utils import fnum, load_prediction_rows, load_simple_yaml, mean, write_csv, write_text, markdown_table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mine hard negative safe events.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640")
    parser.add_argument("--top-k", type=int, default=20)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    pred_rows = load_prediction_rows(Path(paths.get("runs_dir", "runs")), args.run_prefix)
    safe_rows = [row for row in pred_rows if row.get("class_label") == "safe" and row.get("split") == "test"]
    by_event: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for row in safe_rows:
        by_event[str(row.get("event_id", ""))].append(row)
    candidates = []
    for event_id, rows in by_event.items():
        max_score = max([fnum(row.get("score")) for row in rows] or [0.0])
        false_positive_count = sum(1 for row in rows if int(float(row.get("prediction", 0))) == 1)
        candidates.append(
            {
                "event_id": event_id,
                "class_label": "safe",
                "max_score": max_score,
                "mean_score": mean(fnum(row.get("score")) for row in rows),
                "false_positive_count": false_positive_count,
                "test_appearances": len(rows),
                "families": ";".join(sorted({str(row.get("family", "")) for row in rows})),
                "status": "candidate_for_review_or_hard_negative_training",
            }
        )
    candidates.sort(key=lambda row: (float(row["max_score"]), int(row["false_positive_count"])), reverse=True)
    candidates = candidates[: args.top_k]
    out_path = Path("labels/hard_negative_candidates.csv")
    fields = ["event_id", "class_label", "max_score", "mean_score", "false_positive_count", "test_appearances", "families", "status"]
    write_csv(out_path, candidates, fields)
    report = "\n".join(
        [
            "# Hard Negative Mining Report",
            "",
            markdown_table(fields, [[row.get(field, "") for field in fields] for row in candidates]),
            "",
            "## Boundary",
            "",
            "- These are safe events that existing models score highly as alarm-like.",
            "- They are candidates for manual review or future training-set hard-negative mining.",
            "- They must not be moved into test labels or raw folders.",
            "",
        ]
    )
    write_text(Path("reports/hard_negative_report.md"), report)
    print(f"Wrote {out_path}")
    print("Wrote reports/hard_negative_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
