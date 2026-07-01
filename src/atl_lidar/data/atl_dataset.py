"""ATL event dataset for event-level detection."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import torch
from torch.utils.data import Dataset

from atl_lidar.features import load_split_rows


class ATLEventDataset(Dataset):
    """Load ATL event tensors as fixed-length frame sequences."""

    def __init__(
        self,
        split_path: Path,
        split: Optional[str] = None,
        window_len: int = 32,
        limit_events_per_class: Optional[int] = None,
    ) -> None:
        rows = load_split_rows(split_path)
        if split is not None:
            rows = [row for row in rows if row["split"] == split]
        if limit_events_per_class is not None:
            rows = self._limit_per_class(rows, limit_events_per_class)
        self.rows = rows
        self.window_len = window_len

    @staticmethod
    def _limit_per_class(rows: List[Dict[str, str]], limit: int) -> List[Dict[str, str]]:
        counts: Dict[str, int] = defaultdict(int)
        selected: List[Dict[str, str]] = []
        for row in rows:
            class_label = row["class_label"]
            if counts[class_label] >= limit:
                continue
            selected.append(row)
            counts[class_label] += 1
        return selected

    def __len__(self) -> int:
        return len(self.rows)

    def _sample_indices(self, frame_count: int) -> np.ndarray:
        if frame_count <= 0:
            return np.zeros(self.window_len, dtype=np.int64)
        if frame_count >= self.window_len:
            return np.linspace(0, frame_count - 1, self.window_len).round().astype(np.int64)
        base = np.arange(frame_count, dtype=np.int64)
        pad = np.full(self.window_len - frame_count, frame_count - 1, dtype=np.int64)
        return np.concatenate([base, pad])

    def __getitem__(self, idx: int) -> Dict[str, object]:
        row = self.rows[idx]
        with np.load(row["tensor_path"], allow_pickle=True) as data:
            x = np.asarray(data["x"], dtype=np.float32)
            heights = np.asarray(data["heights_mm"], dtype=np.float32) if "heights_mm" in data else np.zeros(x.shape[0], dtype=np.float32)
        indices = self._sample_indices(x.shape[0])
        if x.shape[0] == 0:
            sequence = np.zeros((self.window_len, 720), dtype=np.float32)
            height_seq = np.zeros(self.window_len, dtype=np.float32)
        else:
            sequence = x[indices]
            height_seq = heights[indices] if heights.size else np.zeros(self.window_len, dtype=np.float32)
        return {
            "x": torch.from_numpy(sequence.astype(np.float32)),
            "heights": torch.from_numpy(height_seq.astype(np.float32)),
            "y": torch.tensor(float(row["label_id"]), dtype=torch.float32),
            "event_id": row["event_id"],
            "class_label": row["class_label"],
            "split": row["split"],
            "tensor_path": row["tensor_path"],
        }

