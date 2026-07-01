"""Create leave-one-alarm-out fixed-keyframe splits for semantic ATL."""

from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Dict, List

from next_phase_utils import read_csv, write_csv


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create semantic ATL leave-one-alarm-out splits.")
    parser.add_argument("--base-split", default="processed/splits/seed0_split.csv")
    parser.add_argument("--out-dir", default="processed/splits/semantic_loao")
    parser.add_argument("--seed", type=int, default=20260629)
    parser.add_argument("--limit-loao", type=int, default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = read_csv(Path(args.base_split))
    if not rows:
        raise RuntimeError(f"No rows in {args.base_split}")
    alarms = sorted([row for row in rows if row.get("class_label") == "alarm"], key=lambda row: row["event_id"])
    safes = sorted([row for row in rows if row.get("class_label") == "safe"], key=lambda row: row["event_id"])
    if len(alarms) < 3:
        raise RuntimeError("Need at least 3 alarm events for LOAO train/val/test.")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    loao_count = len(alarms) if args.limit_loao is None else min(args.limit_loao, len(alarms))
    index_rows: List[Dict[str, object]] = []
    fields = list(rows[0].keys())
    for idx, heldout in enumerate(alarms[:loao_count]):
        val_alarm = alarms[(idx + 1) % len(alarms)]
        split_rows: List[Dict[str, object]] = []
        rng = random.Random(args.seed + idx)
        shuffled_safes = list(safes)
        rng.shuffle(shuffled_safes)
        safe_test = {row["event_id"] for row in shuffled_safes[:40]}
        safe_val = {row["event_id"] for row in shuffled_safes[40:80]}
        for row in rows:
            item = dict(row)
            event_id = row["event_id"]
            if row.get("class_label") == "alarm":
                if event_id == heldout["event_id"]:
                    item["split"] = "test"
                elif event_id == val_alarm["event_id"]:
                    item["split"] = "val"
                else:
                    item["split"] = "train"
            else:
                if event_id in safe_test:
                    item["split"] = "test"
                elif event_id in safe_val:
                    item["split"] = "val"
                else:
                    item["split"] = "train"
            split_rows.append(item)
        loao_id = f"{idx:02d}"
        split_path = out_dir / f"loao_{loao_id}_split.csv"
        write_csv(split_path, split_rows, fields)
        counts: Dict[str, int] = {}
        for item in split_rows:
            key = f"{item['split']}_{item['class_label']}"
            counts[key] = counts.get(key, 0) + 1
        index_rows.append(
            {
                "loao_id": loao_id,
                "heldout_alarm": heldout["event_id"],
                "val_alarm": val_alarm["event_id"],
                "split_path": str(split_path),
                "train_alarm": counts.get("train_alarm", 0),
                "val_alarm_count": counts.get("val_alarm", 0),
                "test_alarm": counts.get("test_alarm", 0),
                "train_safe": counts.get("train_safe", 0),
                "val_safe": counts.get("val_safe", 0),
                "test_safe": counts.get("test_safe", 0),
            }
        )
    write_csv(
        out_dir / "loao_index.csv",
        index_rows,
        [
            "loao_id",
            "heldout_alarm",
            "val_alarm",
            "split_path",
            "train_alarm",
            "val_alarm_count",
            "test_alarm",
            "train_safe",
            "val_safe",
            "test_safe",
        ],
    )
    print(f"Wrote {out_dir / 'loao_index.csv'}")
    print(f"LOAO splits: {len(index_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
