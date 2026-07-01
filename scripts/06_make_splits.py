"""Create event-level ATL train/val/test splits and few-shot subsets."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


ALARM_SHOTS = [5, 10, 20, 50, 100, 200]
SPLIT_COLUMNS = ["event_id", "class_label", "label_id", "split", "tensor_path", "frames"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build stratified event-level ATL splits.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--index", default="processed/atl_index.csv", help="ATL index CSV.")
    parser.add_argument("--seed-list", type=int, nargs="+", default=[0], help="Seeds to generate.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid config line {line_no}: {raw_line}")
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: List[Dict[str, str]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def split_one_class(rows: List[Dict[str, str]], rng: random.Random) -> List[Tuple[Dict[str, str], str]]:
    shuffled = list(rows)
    rng.shuffle(shuffled)
    n = len(shuffled)
    if n == 0:
        return []
    if n == 1:
        return [(shuffled[0], "train")]
    if n == 2:
        return [(shuffled[0], "train"), (shuffled[1], "test")]

    n_test = max(1, round(n * 0.2))
    n_val = max(1, round(n * 0.2))
    if n_test + n_val >= n:
        n_test = 1
        n_val = 1
    assignments: List[Tuple[Dict[str, str], str]] = []
    for idx, row in enumerate(shuffled):
        if idx < n_test:
            split = "test"
        elif idx < n_test + n_val:
            split = "val"
        else:
            split = "train"
        assignments.append((row, split))
    return assignments


def make_seed_split(rows: List[Dict[str, str]], seed: int) -> List[Dict[str, str]]:
    by_class: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    seen = set()
    for row in rows:
        event_id = row["event_id"]
        if event_id in seen:
            raise ValueError(f"duplicate event_id in ATL index: {event_id}")
        seen.add(event_id)
        by_class[row["class_label"]].append(row)

    rng = random.Random(seed)
    output: List[Dict[str, str]] = []
    for class_label in sorted(by_class):
        for row, split in split_one_class(by_class[class_label], rng):
            output.append(
                {
                    "event_id": row["event_id"],
                    "class_label": row["class_label"],
                    "label_id": row["label_id"],
                    "split": split,
                    "tensor_path": row["tensor_path"],
                    "frames": row["frames"],
                }
            )
    return sorted(output, key=lambda r: (r["split"], r["class_label"], r["event_id"]))


def make_fewshot(split_rows: List[Dict[str, str]], seed: int, shot: int) -> List[Dict[str, str]]:
    train_rows = [row for row in split_rows if row["split"] == "train"]
    eval_rows = [row for row in split_rows if row["split"] != "train"]
    alarm = [row for row in train_rows if row["class_label"] == "alarm"]
    safe = [row for row in train_rows if row["class_label"] == "safe"]
    if len(alarm) < shot:
        return []
    rng = random.Random(seed + shot * 1009)
    rng.shuffle(alarm)
    selected_alarm = alarm[:shot]
    split_order = {"train": 0, "val": 1, "test": 2}
    return sorted(
        selected_alarm + safe + eval_rows,
        key=lambda r: (split_order.get(r["split"], 99), r["class_label"], r["event_id"]),
    )


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(cell: object) -> str:
        return str(cell).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def summarize_split(rows: List[Dict[str, str]]) -> Dict[Tuple[str, str], int]:
    counts: Dict[Tuple[str, str], int] = defaultdict(int)
    for row in rows:
        counts[(row["split"], row["class_label"])] += 1
    return dict(counts)


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    split_dir = Path(paths["processed_dir"]) / "splits"
    split_dir.mkdir(parents=True, exist_ok=True)
    index_rows = read_csv(Path(args.index))

    report_lines = [
        "# ATL Event-Level Splits",
        "",
        f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- ATL index: `{args.index}`",
        f"- Seeds: `{args.seed_list}`",
        "",
        "## Seed Summaries",
        "",
    ]
    created = []
    fewshot_created = []
    warnings = []

    for seed in args.seed_list:
        split_rows = make_seed_split(index_rows, seed)
        split_path = split_dir / f"seed{seed}_split.csv"
        write_csv(split_path, split_rows, SPLIT_COLUMNS)
        smoke_json_path = split_dir / f"seed{seed}_smoke.json"
        smoke_json_path.write_text(
            json.dumps({"seed": seed, "rows": split_rows}, indent=2, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )
        created.append(split_path)
        created.append(smoke_json_path)
        counts = summarize_split(split_rows)
        report_lines.append(f"### Seed {seed}")
        report_lines.append("")
        report_lines.append(
            table(
                ["Split", "Class", "Events"],
                [(split, cls, count) for (split, cls), count in sorted(counts.items())],
            )
        )
        report_lines.append("")

        for shot in ALARM_SHOTS:
            fewshot_rows = make_fewshot(split_rows, seed, shot)
            if not fewshot_rows:
                warnings.append(f"seed {seed}: alarm_shots={shot} skipped; not enough train alarm events.")
                continue
            fewshot_path = split_dir / f"seed{seed}_fewshot_alarm{shot}.csv"
            write_csv(fewshot_path, fewshot_rows, SPLIT_COLUMNS)
            fewshot_created.append(fewshot_path)

    report_lines.extend(
        [
            "## Files",
            "",
            *[f"- `{path}`" for path in created],
            "",
            "## Few-Shot Files",
            "",
        ]
    )
    if fewshot_created:
        report_lines.extend(f"- `{path}`" for path in fewshot_created)
    else:
        report_lines.append("- None created in this run.")
    report_lines.extend(["", "## Warnings", ""])
    if warnings:
        report_lines.extend(f"- {warning}" for warning in warnings)
    else:
        report_lines.append("- None.")
    report_lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Splits are assigned only at event_id level.",
            "- Few-shot subsets alter train alarm counts only; val/test rows are not changed.",
        ]
    )

    report_path = Path(paths["reports_dir"]) / "06_splits.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"Wrote split files: {len(created)}")
    print(f"Wrote few-shot files: {len(fewshot_created)}")
    print(f"Wrote report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
