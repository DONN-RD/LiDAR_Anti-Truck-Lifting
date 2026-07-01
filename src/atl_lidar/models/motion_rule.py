"""Motion consistency helpers for weak semantic-motion ATL models."""

from __future__ import annotations

import torch


def height_motion_score(heights: torch.Tensor) -> torch.Tensor:
    """Return a simple normalized height-motion score per event."""
    if heights.ndim != 2 or heights.shape[1] == 0:
        return torch.zeros(heights.shape[0], device=heights.device)
    span = heights.max(dim=1).values - heights.min(dim=1).values
    return torch.clamp(span / 1000.0, 0.0, 1.0)

