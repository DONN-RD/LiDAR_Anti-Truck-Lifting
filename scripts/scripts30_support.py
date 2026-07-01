"""Shared helpers for ATL train/eval scripts."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, Iterable, List

import torch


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


def write_csv(path: Path, rows: List[Dict[str, object]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def collate(batch: List[Dict[str, object]]) -> Dict[str, object]:
    return {
        "x": torch.stack([item["x"] for item in batch]),
        "heights": torch.stack([item["heights"] for item in batch]),
        "y": torch.stack([item["y"] for item in batch]),
        "event_id": [item["event_id"] for item in batch],
        "class_label": [item["class_label"] for item in batch],
        "split": [item["split"] for item in batch],
        "tensor_path": [item["tensor_path"] for item in batch],
    }
