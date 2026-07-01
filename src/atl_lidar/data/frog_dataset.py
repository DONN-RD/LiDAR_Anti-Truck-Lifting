"""FROG scan dataset for self-supervised pretraining."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Optional

import h5py
import numpy as np
import torch
from torch.utils.data import Dataset


MAX_RANGE_M = 61.0


def normalize_scans(scans: np.ndarray) -> np.ndarray:
    x = np.asarray(scans, dtype=np.float32)
    x = np.nan_to_num(x, nan=0.0, posinf=MAX_RANGE_M, neginf=0.0)
    x = np.clip(x, 0.0, MAX_RANGE_M) / MAX_RANGE_M
    return x.astype(np.float32)


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


class FrogScanDataset(Dataset):
    """FROG scans as normalized [720] tensors."""

    def __init__(self, processed_dir: Path, frog_manifest: Path, limit_scans: Optional[int] = None) -> None:
        self.scans = self._load_scans(processed_dir, frog_manifest, limit_scans)

    def _load_scans(self, processed_dir: Path, frog_manifest: Path, limit_scans: Optional[int]) -> np.ndarray:
        npz_path = processed_dir / "frog_tensors" / "frog_scans.npz"
        if npz_path.exists():
            with np.load(npz_path, allow_pickle=True) as data:
                x = np.asarray(data["x"], dtype=np.float32)
            return x[:limit_scans] if limit_scans is not None else x

        rows = read_csv(frog_manifest)
        arrays: List[np.ndarray] = []
        total = 0
        for row in rows:
            if limit_scans is not None and total >= limit_scans:
                break
            with h5py.File(row["path"], "r") as handle:
                scans = handle["scans"]
                take = scans.shape[0]
                if limit_scans is not None:
                    take = min(take, limit_scans - total)
                if take <= 0:
                    continue
                arrays.append(normalize_scans(scans[:take]))
                total += take
        if not arrays:
            return np.zeros((0, 720), dtype=np.float32)
        return np.concatenate(arrays, axis=0).astype(np.float32)

    def __len__(self) -> int:
        return int(self.scans.shape[0])

    def __getitem__(self, idx: int) -> torch.Tensor:
        return torch.from_numpy(self.scans[idx])

