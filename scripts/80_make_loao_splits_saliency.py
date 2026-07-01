"""Create K11 saliency-keyframe leave-one-alarm-out splits."""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, read_csv, read_yaml, write_csv, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create K11 saliency LOAO splits.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k11_smoke.yaml")
    parser.add_argument("--out-dir", default="processed/splits/k11_saliency_loao")
    parser.add_argument("--fold-limit", type=int, default=None)
    parser.add_argument("--seed-list", default=None, help="Comma separated seed override.")
    return parser.parse_args()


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


def seed_values(config: Dict[str, object], override: str | None) -> List[int]:
    if override:
        return [int(item.strip()) for item in override.split(",") if item.strip()]
    values = config.get("seed_list", [0])
    if isinstance(values, list):
        return [int(v) for v in values]
    return [int(values)]


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    config = read_yaml(args.config)
    index_path = Path(str(paths.get("saliency_keyframe_index", "processed/atl_keyframe_index_saliency.csv")))
    index_rows = read_csv(index_path)
    if not index_rows:
        raise RuntimeError(f"No saliency index rows found: {index_path}")
    events = unique_events(index_rows)
    alarms = sorted([row for row in events if row["label_id"] == 1], key=lambda row: str(row["event_id"]))
    safes = sorted([row for row in events if row["label_id"] == 0], key=lambda row: str(row["event_id"]))
    if len(alarms) < 3:
        raise RuntimeError("Need at least 3 alarm events for LOAO.")
    if len(safes) < 2:
        raise RuntimeError("Need safe events for LOAO.")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fold_limit = args.fold_limit if args.fold_limit is not None else config.get("fold_limit")
    fold_count = len(alarms) if fold_limit is None else min(int(fold_limit), len(alarms))
    safe_test_per_fold = int(config.get("safe_test_per_fold", 40))
    safe_val_per_fold = int(config.get("safe_val_per_fold", 40))
    alarm_val_per_fold = int(config.get("alarm_val_per_fold", 1))
    fields = ["event_id", "class_label", "label_id", "split", "tensor_path", "frames"]

    all_index_rows: List[Dict[str, object]] = []
    for seed in seed_values(config, args.seed_list):
        seed_dir = out_dir / f"seed{seed}"
        seed_dir.mkdir(parents=True, exist_ok=True)
        fold_rows: List[Dict[str, object]] = []
        for fold_idx, heldout in enumerate(alarms[:fold_count]):
            rng = random.Random(seed * 100000 + fold_idx + 20260629)
            other_alarms = [row for row in alarms if row["event_id"] != heldout["event_id"]]
            val_alarm_ids = {str(row["event_id"]) for row in other_alarms[:alarm_val_per_fold]}
            shuffled_safes = list(safes)
            rng.shuffle(shuffled_safes)
            safe_test_ids = {str(row["event_id"]) for row in shuffled_safes[:safe_test_per_fold]}
            safe_val_ids = {
                str(row["event_id"])
                for row in shuffled_safes[safe_test_per_fold : safe_test_per_fold + safe_val_per_fold]
            }
            split_rows: List[Dict[str, object]] = []
            for row in events:
                event_id = str(row["event_id"])
                item = dict(row)
                if int(row["label_id"]) == 1:
                    if event_id == heldout["event_id"]:
                        item["split"] = "test"
                    elif event_id in val_alarm_ids:
                        item["split"] = "val"
                    else:
                        item["split"] = "train"
                else:
                    if event_id in safe_test_ids:
                        item["split"] = "test"
                    elif event_id in safe_val_ids:
                        item["split"] = "val"
                    else:
                        item["split"] = "train"
                split_rows.append(item)
            fold_id = f"{fold_idx:02d}"
            split_path = seed_dir / f"fold{fold_id}_split.csv"
            write_csv(split_path, split_rows, fields)
            counts: Dict[str, int] = {}
            for item in split_rows:
                key = f"{item['split']}_{item['class_label']}"
                counts[key] = counts.get(key, 0) + 1
            record = {
                "seed": seed,
                "fold": fold_id,
                "heldout_alarm": heldout["event_id"],
                "split_path": str(split_path),
                "train_alarm": counts.get("train_alarm", 0),
                "val_alarm": counts.get("val_alarm", 0),
                "test_alarm": counts.get("test_alarm", 0),
                "train_safe": counts.get("train_safe", 0),
                "val_safe": counts.get("val_safe", 0),
                "test_safe": counts.get("test_safe", 0),
            }
            fold_rows.append(record)
            all_index_rows.append(record)
        manifest_path = Path("processed/splits") / f"k11_saliency_loao_seed{seed}.json"
        write_json(
            manifest_path,
            {
                "seed": seed,
                "fold_count": len(fold_rows),
                "keyframe_index": str(index_path),
                "split_dir": str(seed_dir),
                "folds": fold_rows,
            },
        )
    write_csv(
        Path("processed/splits/k11_saliency_loao_index.csv"),
        all_index_rows,
        [
            "seed",
            "fold",
            "heldout_alarm",
            "split_path",
            "train_alarm",
            "val_alarm",
            "test_alarm",
            "train_safe",
            "val_safe",
            "test_safe",
        ],
    )
    append_status(f"K11 saliency LOAO splits generated from {index_path}: {len(all_index_rows)} folds")
    print(f"Wrote processed/splits/k11_saliency_loao_index.csv")
    print(f"Seeds: {','.join(str(v) for v in seed_values(config, args.seed_list))}")
    print(f"Folds: {len(all_index_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
