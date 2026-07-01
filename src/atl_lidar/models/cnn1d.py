"""Lightweight 1D CNN models for LiDAR scans."""

from __future__ import annotations

import torch
from torch import nn


class CNN1DEncoder(nn.Module):
    """Compact 1D CNN encoder for [batch, beams] scans."""

    def __init__(self, in_channels: int = 1, hidden_dim: int = 64, latent_dim: int = 128) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(in_channels, hidden_dim, kernel_size=7, padding=3),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(inplace=True),
            nn.Conv1d(hidden_dim, hidden_dim, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(inplace=True),
            nn.Conv1d(hidden_dim, latent_dim, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm1d(latent_dim),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.ndim == 2:
            x = x.unsqueeze(1)
        return self.net(x)


class MaskedBeamAutoencoder(nn.Module):
    """Masked beam reconstruction model for FROG self-supervised pretraining."""

    def __init__(self, input_len: int = 720, hidden_dim: int = 64, latent_dim: int = 128) -> None:
        super().__init__()
        self.input_len = input_len
        self.encoder = CNN1DEncoder(1, hidden_dim, latent_dim)
        self.decoder = nn.Sequential(
            nn.ConvTranspose1d(latent_dim, hidden_dim, kernel_size=4, stride=2, padding=1),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(inplace=True),
            nn.ConvTranspose1d(hidden_dim, hidden_dim, kernel_size=4, stride=2, padding=1),
            nn.BatchNorm1d(hidden_dim),
            nn.ReLU(inplace=True),
            nn.Conv1d(hidden_dim, 1, kernel_size=7, padding=3),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        encoded = self.encoder(x)
        decoded = self.decoder(encoded).squeeze(1)
        if decoded.shape[-1] != self.input_len:
            decoded = decoded[..., : self.input_len]
        return decoded

