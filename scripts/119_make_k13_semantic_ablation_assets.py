"""Prepare K13 semantic auxiliary ablation assets and alignment audit."""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, inum, markdown_table, read_csv, read_yaml, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create K13 semantic ablation labels and alignment audit.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--gold", default=None)
    parser.add_argument("--keyframe-index", default="processed/ablation_indices/atl_keyframe_index_saliency_k8.csv")
    parser.add_argument("--variant", default="saliency_k8")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out-shuffled", default="labels/k13_gold_label_tasks_shuffled_event_seed0.jsonl")
    parser.add_argument("--out-alignment", default="reports/tables/table_k13_semantic_alignment.csv")
    parser.add_argument("--out-report", default="reports/k13_semantic_alignment_audit.md")
    return parser.parse_args()


def read_jsonl(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: Iterable[Dict[str, object]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")
            count += 1
    return count


def parse_indices(value: str) -> List[int]:
    return [inum(item) for item in str(value).split(";") if str(item).strip() != ""]


def gold_by_event_keyframe(rows: Sequence[Dict[str, object]]) -> Dict[tuple[str, int], Dict[str, object]]:
    out: Dict[tuple[str, int], Dict[str, object]] = {}
    for row in rows:
        event_id = str(row.get("event_id", ""))
        keyframe_idx = inum(row.get("keyframe_idx", 0))
        if event_id:
            out[(event_id, keyframe_idx)] = row
    return out


def build_alignment_rows(gold_rows: Sequence[Dict[str, object]], index_rows: Sequence[Dict[str, str]], variant: str) -> List[Dict[str, object]]:
    gold_map = gold_by_event_keyframe(gold_rows)
    rows: List[Dict[str, object]] = []
    for item in index_rows:
        event_id = str(item.get("event_id", ""))
        source_indices = parse_indices(str(item.get("source_frame_indices", "")))
        for keyframe_idx, source_frame_idx in enumerate(source_indices):
            gold = gold_map.get((event_id, keyframe_idx))
            if gold is None:
                rows.append(
                    {
                        "variant": variant,
                        "event_id": event_id,
                        "class_label": item.get("class_label", ""),
                        "keyframe_idx": keyframe_idx,
                        "model_source_frame_idx": source_frame_idx,
                        "gold_source_frame_idx": "",
                        "abs_delta": "",
                        "exact_match": "no_gold",
                        "within_1": "",
                        "gold_selection_mode": "",
                    }
                )
                continue
            gold_frame = inum(gold.get("source_frame_idx", -999999))
            delta = abs(source_frame_idx - gold_frame)
            rows.append(
                {
                    "variant": variant,
                    "event_id": event_id,
                    "class_label": item.get("class_label", ""),
                    "keyframe_idx": keyframe_idx,
                    "model_source_frame_idx": source_frame_idx,
                    "gold_source_frame_idx": gold_frame,
                    "abs_delta": delta,
                    "exact_match": "yes" if delta == 0 else "no",
                    "within_1": "yes" if delta <= 1 else "no",
                    "gold_selection_mode": str(gold.get("selection_mode", "")),
                }
            )
    return rows


def make_shuffled_rows(gold_rows: Sequence[Dict[str, object]], seed: int) -> List[Dict[str, object]]:
    rng = random.Random(20260629 + int(seed))
    by_kf: Dict[int, List[Dict[str, object]]] = defaultdict(list)
    for row in gold_rows:
        by_kf[inum(row.get("keyframe_idx", 0))].append(row)
    donor_by_target_id: Dict[int, Dict[str, object]] = {}
    for keyframe_idx, rows in by_kf.items():
        donors = list(rows)
        rng.shuffle(donors)
        if len(donors) > 1:
            for offset in range(len(donors)):
                if str(donors[offset].get("event_id", "")) == str(rows[offset].get("event_id", "")):
                    donors[offset], donors[(offset + 1) % len(donors)] = donors[(offset + 1) % len(donors)], donors[offset]
        for target, donor in zip(rows, donors):
            donor_by_target_id[id(target)] = donor

    shuffled: List[Dict[str, object]] = []
    for row in gold_rows:
        donor = donor_by_target_id[id(row)]
        item = dict(row)
        item["gold_labels"] = donor.get("gold_labels", [])
        item["label_type"] = "k13_shuffled_semantic_gold"
        item["human_confirmed"] = False
        item["semantic_review_status"] = "shuffled_negative_control"
        item["semantic_review_note"] = "K13 negative control: semantic spans shuffled across events within the same keyframe index."
        item["k13_shuffled_from_event_id"] = str(donor.get("event_id", ""))
        item["k13_shuffled_from_keyframe_idx"] = inum(donor.get("keyframe_idx", 0))
        item["completed"] = True
        item["labels_complete"] = True
        shuffled.append(item)
    return shuffled


def summarize_alignment(rows: Sequence[Dict[str, object]]) -> Dict[str, object]:
    rows_with_gold = [row for row in rows if row["exact_match"] != "no_gold"]
    exact = sum(1 for row in rows_with_gold if row["exact_match"] == "yes")
    within1 = sum(1 for row in rows_with_gold if row["within_1"] == "yes")
    deltas = [inum(row["abs_delta"]) for row in rows_with_gold if row["abs_delta"] != ""]
    return {
        "rows": len(rows),
        "rows_with_gold": len(rows_with_gold),
        "exact_matches": exact,
        "within1_matches": within1,
        "exact_rate": exact / len(rows_with_gold) if rows_with_gold else 0.0,
        "within1_rate": within1 / len(rows_with_gold) if rows_with_gold else 0.0,
        "median_abs_delta": sorted(deltas)[len(deltas) // 2] if deltas else "",
        "max_abs_delta": max(deltas) if deltas else "",
    }


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    gold_path = Path(args.gold or str(paths.get("human_semantic_labels", "labels/gold_label_tasks_human_confirmed.jsonl")))
    gold_rows = read_jsonl(gold_path)
    index_rows = read_csv(args.keyframe_index)
    if not gold_rows:
        raise RuntimeError(f"No semantic gold rows found: {gold_path}")
    if not index_rows:
        raise RuntimeError(f"No keyframe index rows found: {args.keyframe_index}")

    alignment_rows = build_alignment_rows(gold_rows, index_rows, args.variant)
    shuffled_rows = make_shuffled_rows(gold_rows, args.seed)
    write_jsonl(Path(args.out_shuffled), shuffled_rows)
    write_csv(
        args.out_alignment,
        alignment_rows,
        [
            "variant",
            "event_id",
            "class_label",
            "keyframe_idx",
            "model_source_frame_idx",
            "gold_source_frame_idx",
            "abs_delta",
            "exact_match",
            "within_1",
            "gold_selection_mode",
        ],
    )
    summary = summarize_alignment(alignment_rows)
    label_types = Counter(str(row.get("label_type", "")) for row in gold_rows)
    report = "\n".join(
        [
            "# K13 Semantic Label Alignment Audit",
            "",
            "## Inputs",
            "",
            f"- Semantic gold: `{gold_path}`",
            f"- Keyframe index: `{args.keyframe_index}`",
            f"- Variant: `{args.variant}`",
            f"- Shuffled negative-control labels: `{args.out_shuffled}`",
            "",
            "## Alignment Summary",
            "",
            markdown_table(
                ["rows", "rows with gold", "exact matches", "within 1 frame", "exact rate", "within1 rate", "median abs delta", "max abs delta"],
                [
                    [
                        summary["rows"],
                        summary["rows_with_gold"],
                        summary["exact_matches"],
                        summary["within1_matches"],
                        f"{float(summary['exact_rate']):.6f}",
                        f"{float(summary['within1_rate']):.6f}",
                        summary["median_abs_delta"],
                        summary["max_abs_delta"],
                    ]
                ],
            ),
            "",
            "## Label Provenance",
            "",
            markdown_table(["label_type", "rows"], [[key, value] for key, value in sorted(label_types.items())]),
            "",
            "## Boundary",
            "",
            "- The confirmed semantic labels were produced for normalized-progress keyframes.",
            "- If exact/within-one-frame alignment is low for a saliency keyframe variant, K13 semantic-aux results should be treated as a negative-control/methodology audit rather than proof of object-level semantic benefit.",
            "- Event-level alarm/safe labels remain valid; this audit only concerns beam-level auxiliary labels.",
            "",
        ]
    )
    write_text(args.out_report, report)
    append_status(f"K13 semantic assets generated for {args.variant}: shuffled={args.out_shuffled}")
    print(f"Wrote {args.out_shuffled}")
    print(f"Wrote {args.out_alignment}")
    print(f"Wrote {args.out_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
