"""Temporal modules for ATL sequence models."""

from __future__ import annotations

import torch
from torch import nn


class TemporalConvBlock(nn.Module):
    """Residual temporal convolution block."""

    def __init__(self, channels: int, kernel_size: int = 3, dilation: int = 1) -> None:
        super().__init__()
        padding = dilation * (kernel_size - 1) // 2
        self.net = nn.Sequential(
            nn.Conv1d(channels, channels, kernel_size, padding=padding, dilation=dilation),
            nn.BatchNorm1d(channels),
            nn.ReLU(inplace=True),
            nn.Conv1d(channels, channels, kernel_size, padding=padding, dilation=dilation),
            nn.BatchNorm1d(channels),
        )
        self.activation = nn.ReLU(inplace=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.activation(x + self.net(x))


class TemporalConvNet(nn.Module):
    """Small TCN stack for future ATL event models."""

    def __init__(self, channels: int, layers: int = 3) -> None:
        super().__init__()
        self.blocks = nn.Sequential(
            *[TemporalConvBlock(channels, dilation=2**idx) for idx in range(layers)]
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.blocks(x)

