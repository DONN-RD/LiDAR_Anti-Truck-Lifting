"""Weak semantic heads for future ATL semantic evidence experiments."""

from __future__ import annotations

import torch
from torch import nn


class WeakSemanticHead(nn.Module):
    """Per-bin weak semantic head; requires pseudo or gold labels before use."""

    def __init__(self, in_channels: int, num_classes: int = 6) -> None:
        super().__init__()
        self.proj = nn.Conv1d(in_channels, num_classes, kernel_size=1)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.proj(features)

