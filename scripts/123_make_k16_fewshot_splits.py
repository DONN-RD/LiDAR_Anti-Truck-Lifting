"""Create K16 few-shot alarm splits for saliency_k8 experiments."""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, markdown_table, read_csv, read_yaml, write_csv, write_json, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create K16 few-shot splits.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k16_smoke.yaml")
    parser.add_argument("--index", default="processed/ablation_indices/atl_keyframe_index_saliency_k8.csv")
    parser.add_argument("--out-dir", default="processed/splits/k16_fewshot_saliency_k8")
    return parser.parse_args()


def values_from_config(config: Dict[str, object], key: str, default: List[int]) -> List[int]:
    raw = config.get(key, default)
    if isinstance(raw, list):
        return [int(value) for value in raw]
    return [int(raw)]


def unique_events(index_rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    seen = set()
    events: List[Dict[str, object]] = []
    for row in index_rows:
        event_id = str(row.get("event_id", ""))
        if not event_id or event_id in seen:
            continue
        seen.add(event_id)
        events.append(
            {
                "event_id": event_id,
                "class_label": str(row.get("class_label", "alarm" if event_id.startswith("alarm:") else "safe")),
                "label_id": int(float(row.get("label_id", 1 if event_id.startswith("alarm:") else 0))),
                "tensor_path": row.get("source_tensor_path", ""),
                "frames": row.get("source_frames", ""),
            }
        )
    return events


def main() -> int:
    args = parse_args()
    read_yaml(args.paths)
    config = read_yaml(args.config)
    index_rows = read_csv(args.index)
    if not index_rows:
        raise RuntimeError(f"No index rows found: {args.index}")
    events = unique_events(index_rows)
    alarms = sorted([row for row in events if int(row["label_id"]) == 1], key=lambda row: str(row["event_id"]))
    safes = sorted([row for row in events if int(row["label_id"]) == 0], key=lambda row: str(row["event_id"]))
    seed_list = values_from_config(config, "seed_list", [0])
    shot_list = values_from_config(config, "alarm_shots", [5])
    safe_test = int(config.get("safe_test_per_split", 40))
    safe_val = int(config.get("safe_val_per_split", 40))
    alarm_val = int(config.get("alarm_val_per_split", 1))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fields = ["event_id", "class_label", "label_id", "split", "tensor_path", "frames"]
    manifest_rows: List[Dict[str, object]] = []

    for seed in seed_list:
        rng = random.Random(20260629 + seed)
        for shot in shot_list:
            if shot >= len(alarms):
                train_alarm = list(alarms)
                val_alarm = []
                test_alarm = []
            else:
                shuffled_alarm = list(alarms)
                rng.shuffle(shuffled_alarm)
                train_alarm = shuffled_alarm[:shot]
                remaining_alarm = shuffled_alarm[shot:]
                val_alarm = remaining_alarm[: min(alarm_val, max(0, len(remaining_alarm) - 1))]
                test_alarm = remaining_alarm[len(val_alarm) :]
            shuffled_safe = list(safes)
            rng.shuffle(shuffled_safe)
            test_safe = shuffled_safe[:safe_test]
            val_safe = shuffled_safe[safe_test : safe_test + safe_val]
            train_safe = shuffled_safe[safe_test + safe_val :]
            split_by_event: Dict[str, str] = {}
            for row in train_alarm + train_safe:
                split_by_event[str(row["event_id"])] = "train"
            for row in val_alarm + val_safe:
                split_by_event[str(row["event_id"])] = "val"
            for row in test_alarm + test_safe:
                split_by_event[str(row["event_id"])] = "test"
            split_rows = []
            for row in events:
                item = dict(row)
                item["split"] = split_by_event.get(str(row["event_id"]), "train")
                split_rows.append(item)
            split_path = out_dir / f"seed{seed}_shot{shot:02d}_split.csv"
            write_csv(split_path, split_rows, fields)
            manifest_rows.append(
                {
                    "seed": seed,
                    "alarm_shots": shot,
                    "fold": f"shot{shot:02d}",
                    "split_path": str(split_path),
                    "train_alarm": len(train_alarm),
                    "val_alarm": len(val_alarm),
                    "test_alarm": len(test_alarm),
                    "train_safe": len(train_safe),
                    "val_safe": len(val_safe),
                    "test_safe": len(test_safe),
                }
            )

    manifest_by_seed: Dict[int, List[Dict[str, object]]] = {}
    for row in manifest_rows:
        manifest_by_seed.setdefault(int(row["seed"]), []).append(row)
    for seed, rows in manifest_by_seed.items():
        write_json(
            Path("processed/splits") / f"k16_fewshot_saliency_k8_seed{seed}.json",
            {
                "seed": seed,
                "keyframe_index": args.index,
                "split_dir": str(out_dir),
                "folds": rows,
            },
        )
    write_csv(
        Path("processed/splits/k16_fewshot_saliency_k8_index.csv"),
        manifest_rows,
        ["seed", "alarm_shots", "fold", "split_path", "train_alarm", "val_alarm", "test_alarm", "train_safe", "val_safe", "test_safe"],
    )
    report = "\n".join(
        [
            "# K16 Few-Shot Split Report",
            "",
            f"- Keyframe index: `{args.index}`",
            f"- Seeds: {seed_list}",
            f"- Alarm shots: {shot_list}",
            "",
            markdown_table(
                ["seed", "shots", "train alarm", "val alarm", "test alarm", "train safe", "val safe", "test safe"],
                [
                    [
                        row["seed"],
                        row["alarm_shots"],
                        row["train_alarm"],
                        row["val_alarm"],
                        row["test_alarm"],
                        row["train_safe"],
                        row["val_safe"],
                        row["test_safe"],
                    ]
                    for row in manifest_rows
                ],
            ),
            "",
            "## Boundary",
            "",
            "- K16 is supplementary few-shot evidence.",
            "- Test alarms are held out from the few-shot alarm training subset.",
            "- These splits do not alter raw data.",
            "",
        ]
    )
    write_text("reports/k16_fewshot_split_report.md", report)
    append_status(f"K16 few-shot splits generated: {len(manifest_rows)} split files")
    print("Wrote processed/splits/k16_fewshot_saliency_k8_index.csv")
    print("Wrote reports/k16_fewshot_split_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
