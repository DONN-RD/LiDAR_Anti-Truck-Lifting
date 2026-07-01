"""Interpretable event features for ATL baselines."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import csv
import numpy as np


MAX_RANGE_M = 61.0


def load_split_rows(path: Path) -> List[Dict[str, str]]:
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload["rows"]
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def load_event_tensor(tensor_path: str) -> Tuple[np.ndarray, np.ndarray]:
    with np.load(tensor_path, allow_pickle=True) as data:
        x = np.asarray(data["x"], dtype=np.float32)
        heights = np.asarray(data["heights_mm"], dtype=np.float32) if "heights_mm" in data else np.asarray([])
    return x, heights


def _masked_median(values: np.ndarray, axis: int = 1) -> np.ndarray:
    masked = np.where(values > 0, values, np.nan)
    result = np.nanmedian(masked, axis=axis)
    return np.nan_to_num(result, nan=0.0)


def frame_rule_scores(x: np.ndarray, heights: np.ndarray) -> np.ndarray:
    if x.size == 0:
        return np.zeros(0, dtype=np.float32)
    d = np.asarray(x, dtype=np.float32) * MAX_RANGE_M
    diffs = np.abs(np.diff(d, axis=1))
    gap = diffs.max(axis=1) if diffs.size else np.zeros(d.shape[0], dtype=np.float32)
    left = _masked_median(d[:, 40:180])
    right = _masked_median(d[:, 540:680])
    side_delta = np.abs(left - right)
    central = d[:, 240:480]
    slope = np.abs(np.diff(central, axis=1)).mean(axis=1) if central.shape[1] > 1 else np.zeros(d.shape[0])

    gap_score = np.clip((gap - 0.5) / 5.0, 0.0, 1.0)
    side_score = np.clip(side_delta / 8.0, 0.0, 1.0)
    slope_score = np.clip(slope / 1.0, 0.0, 1.0)
    if heights.size == d.shape[0]:
        height_gate = np.where((heights >= 0) & (heights <= 3000), 1.0, 0.6)
    else:
        height_gate = np.ones(d.shape[0], dtype=np.float32)
    return (0.50 * gap_score + 0.30 * side_score + 0.20 * slope_score) * height_gate


def extract_event_features(x: np.ndarray, heights: np.ndarray) -> Dict[str, float]:
    if x.size == 0:
        return {name: 0.0 for name in FEATURE_NAMES}
    d = np.asarray(x, dtype=np.float32) * MAX_RANGE_M
    diffs = np.abs(np.diff(d, axis=1))
    gap_frame_max = diffs.max(axis=1) if diffs.size else np.zeros(d.shape[0])
    gap_frame_mean = diffs.mean(axis=1) if diffs.size else np.zeros(d.shape[0])
    left = _masked_median(d[:, 40:180])
    right = _masked_median(d[:, 540:680])
    side_delta = np.abs(left - right)
    side_delta_change = np.abs(np.diff(side_delta)) if side_delta.size > 1 else np.zeros(1)
    central = d[:, 240:480]
    slopes = np.abs(np.diff(central, axis=1)).mean(axis=1) if central.shape[1] > 1 else np.zeros(d.shape[0])
    discontinuity = (diffs > 0.75).mean(axis=1) if diffs.size else np.zeros(d.shape[0])

    if heights.size:
        h = heights.astype(np.float32)
        height_min = float(np.min(h))
        height_max = float(np.max(h))
        height_span = float(height_max - height_min)
        height_slope = float((h[-1] - h[0]) / max(1, len(h) - 1))
    else:
        height_min = height_max = height_span = height_slope = 0.0

    features = {
        "frames": float(d.shape[0]),
        "gap_max": float(np.max(gap_frame_max)),
        "gap_mean": float(np.mean(gap_frame_mean)),
        "gap_p95": float(np.percentile(gap_frame_max, 95)),
        "side_delta_mean": float(np.mean(side_delta)),
        "side_delta_max": float(np.max(side_delta)),
        "side_delta_change_mean": float(np.mean(side_delta_change)),
        "side_delta_change_max": float(np.max(side_delta_change)),
        "side_slope_mean": float(np.mean(slopes)),
        "side_slope_max": float(np.max(slopes)),
        "height_min_mm": height_min,
        "height_max_mm": height_max,
        "height_span_mm": height_span,
        "height_slope_mm_per_frame": height_slope,
        "scan_discontinuity_mean": float(np.mean(discontinuity)),
        "scan_discontinuity_max": float(np.max(discontinuity)),
    }
    return features


FEATURE_NAMES = [
    "frames",
    "gap_max",
    "gap_mean",
    "gap_p95",
    "side_delta_mean",
    "side_delta_max",
    "side_delta_change_mean",
    "side_delta_change_max",
    "side_slope_mean",
    "side_slope_max",
    "height_min_mm",
    "height_max_mm",
    "height_span_mm",
    "height_slope_mm_per_frame",
    "scan_discontinuity_mean",
    "scan_discontinuity_max",
]

