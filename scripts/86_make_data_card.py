"""Create an ATL data card for the current study state."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from next_phase_utils import read_csv, read_jsonl, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create ATL data card.")
    parser.add_argument("--config", default="configs/paths.yaml")
    return parser.parse_args()


def main() -> int:
    parse_args()
    index_rows = read_csv(Path("processed/atl_index.csv"))
    key_rows = read_csv(Path("processed/atl_keyframe_index.csv"))
    silver_rows = read_jsonl(Path("labels/semantic_silver_auto_labels.jsonl"))
    human_rows = read_jsonl(Path("labels/gold_label_tasks_human_confirmed.jsonl"))
    class_counts = Counter(row.get("class_label", "") for row in index_rows)
    frame_counts = [int(float(row.get("frames", 0))) for row in index_rows]
    key_modes = Counter(row.get("selection_mode", "") for row in key_rows)
    report = "\n".join(
        [
            "# ATL Data Card",
            "",
            "## Scope",
            "",
            "- Task: anti-truck-lifting rare-event detection with single-line vertical LiDAR.",
            "- Raw folders: data/port_atl/anonymized_events/alarm and data/port_atl/anonymized_events/safe.",
            "- Raw data folders were not modified by the next-phase scripts.",
            "",
            "## Counts",
            "",
            f"- Events: {len(index_rows)}",
            f"- Class counts: {dict(class_counts)}",
            f"- Frame count min/mean/max: {min(frame_counts or [0])}/{sum(frame_counts)/len(frame_counts) if frame_counts else 0:.1f}/{max(frame_counts or [0])}",
            f"- Keyframe rows: {len(key_rows)}",
            f"- Keyframe selection modes: {dict(key_modes)}",
            f"- Auto-silver semantic tasks: {len(silver_rows)}",
            f"- Human-confirmed semantic gold tasks: {len(human_rows)}",
            "",
            "## Labeling",
            "",
            "- Event-level alarm/safe labels are folder-derived supervised labels.",
            "- Human-confirmed semantic gold labels are stored in labels/gold_label_tasks_human_confirmed.jsonl.",
            "- Provenance: LLM-assisted prelabeling followed by full human confirmation.",
            "- The human-confirmed semantic subset covers selected keyframes, not every frame from all events.",
            "",
            "## Limitations",
            "",
            "- Only 13 alarm events are available.",
            "- Height decoding remains unresolved; keyframes currently use normalized progress.",
            "- Event length leakage is a known confound and must be reported.",
            "- Current data cannot certify field miss/false-alarm probability below 0.001.",
            "- Synthetic data is training-only and cannot be used as validation/test evidence.",
            "",
        ]
    )
    write_text(Path("reports/data_card_atl.md"), report)
    print("Wrote reports/data_card_atl.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
