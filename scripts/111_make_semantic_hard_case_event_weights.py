"""Create event weights for a hard-case-aware semantic ATL robustness test."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

from next_phase_utils import inum, markdown_table, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make semantic hard-case event weights.")
    parser.add_argument("--review-table", default="labels/semantic_loao_hard_case_review_candidates.csv")
    parser.add_argument("--nearest-table", default="reports/tables/table_semantic_k6_hard_case_nearest_controls.csv")
    parser.add_argument("--out", default="processed/splits/semantic_hard_case_event_weights.csv")
    parser.add_argument("--report", default="reports/semantic_k7_hard_case_event_weight_plan.md")
    parser.add_argument("--top-p0-controls", type=int, default=5)
    parser.add_argument("--p0-control-weight", type=float, default=3.0)
    parser.add_argument("--rescued-alarm-weight", type=float, default=2.0)
    parser.add_argument("--hard-safe-weight", type=float, default=3.0)
    parser.add_argument("--p2-safe-weight", type=float, default=2.0)
    return parser.parse_args()


def add_weight(rows: Dict[str, Dict[str, object]], event_id: str, weight: float, reason: str) -> None:
    if not event_id:
        return
    existing = rows.get(event_id)
    if existing is None:
        rows[event_id] = {"event_id": event_id, "sample_weight": weight, "reasons": reason}
        return
    existing["sample_weight"] = max(float(existing["sample_weight"]), weight)
    reasons = str(existing.get("reasons", ""))
    parts = [item for item in reasons.split(";") if item]
    if reason not in parts:
        parts.append(reason)
    existing["reasons"] = ";".join(parts)


def class_from_event(event_id: str) -> str:
    return event_id.split(":", 1)[0] if ":" in event_id else ""


def main() -> int:
    args = parse_args()
    weights: Dict[str, Dict[str, object]] = {}
    review_rows = read_csv(Path(args.review_table))
    nearest_rows = read_csv(Path(args.nearest_table))

    for row in nearest_rows:
        if row.get("hard_priority") != "P0":
            continue
        if row.get("hard_class_label") != "alarm":
            continue
        if inum(row.get("control_rank")) > args.top_p0_controls:
            continue
        add_weight(
            weights,
            str(row.get("control_event_id", "")),
            args.p0_control_weight,
            "p0_nearest_detected_alarm_control",
        )

    for row in review_rows:
        event_id = str(row.get("event_id", ""))
        priority = str(row.get("priority", ""))
        reason = str(row.get("reason", ""))
        class_label = str(row.get("class_label", class_from_event(event_id)))
        if class_label == "alarm" and reason == "missed_by_event_only_rescued_by_semantic_aux":
            add_weight(weights, event_id, args.rescued_alarm_weight, "semantic_aux_rescued_alarm")
        elif class_label == "safe" and reason == "repeated_semantic_aux_false_alarm":
            add_weight(weights, event_id, args.hard_safe_weight, "repeated_semantic_aux_hard_negative")
        elif class_label == "safe" and priority == "P2":
            add_weight(weights, event_id, args.p2_safe_weight, "repeated_event_only_hard_negative")

    rows: List[Dict[str, object]] = sorted(weights.values(), key=lambda item: str(item["event_id"]))
    for row in rows:
        row["class_label"] = class_from_event(str(row["event_id"]))
    write_csv(Path(args.out), rows, ["event_id", "class_label", "sample_weight", "reasons"])

    report = "\n".join(
        [
            "# K7 Hard-case Event Weight Plan",
            "",
            "## Purpose",
            "",
            "This table defines a controlled event-weighting test for semantic-aux ATL training.",
            "Weights are applied only to train rows in each split, so held-out LOAO test events are not leaked into training.",
            "",
            "## Weighted Events",
            "",
            markdown_table(
                ["event", "class", "sample weight", "reasons"],
                [[row["event_id"], row["class_label"], row["sample_weight"], row["reasons"]] for row in rows],
            ),
            "",
            "## Boundary",
            "",
            "- This is a robustness experiment, not a new claim.",
            "- P0 itself is not directly added to its held-out training fold.",
            "- Full evidence requires a complete LOAO run and comparison with the previous K5 LOAO baseline.",
            "",
            "## Next Commands",
            "",
            "```cmd",
            "cmd /c scripts\\run_semantic_multitask_atl_loao_hard_weight_smoke.cmd",
            "cmd /c scripts\\run_semantic_multitask_atl_loao_hard_weight_full.cmd",
            "```",
            "",
        ]
    )
    write_text(Path(args.report), report)
    print(f"Wrote {args.out}")
    print(f"Wrote {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
