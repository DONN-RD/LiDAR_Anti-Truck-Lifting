"""Event-level ATL detection heads."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import torch
from torch import nn

from atl_lidar.models.cnn1d import CNN1DEncoder
from atl_lidar.models.temporal import TemporalConvNet


class ATLEventModel(nn.Module):
    """Frame CNN plus optional temporal aggregator for event detection."""

    def __init__(self, model_name: str = "cnn_tcn", hidden_dim: int = 64, latent_dim: int = 128) -> None:
        super().__init__()
        self.model_name = model_name
        self.frame_encoder = CNN1DEncoder(1, hidden_dim=hidden_dim, latent_dim=latent_dim)
        if "tcn" in model_name or model_name == "ours_sem_motion":
            self.temporal = TemporalConvNet(latent_dim, layers=2)
            self.temporal_kind = "tcn"
        elif "transformer" in model_name:
            layer = nn.TransformerEncoderLayer(
                d_model=latent_dim,
                nhead=4,
                dim_feedforward=latent_dim * 2,
                dropout=0.1,
                batch_first=True,
            )
            self.temporal = nn.TransformerEncoder(layer, num_layers=1)
            self.temporal_kind = "transformer"
        else:
            self.temporal = nn.Identity()
            self.temporal_kind = "mean"
        self.classifier = nn.Sequential(
            nn.LayerNorm(latent_dim),
            nn.Linear(latent_dim, latent_dim),
            nn.ReLU(inplace=True),
            nn.Dropout(0.1),
            nn.Linear(latent_dim, 1),
        )

    def encode_frames(self, x: torch.Tensor) -> torch.Tensor:
        batch, frames, beams = x.shape
        encoded = self.frame_encoder(x.reshape(batch * frames, beams))
        pooled = encoded.mean(dim=-1)
        return pooled.reshape(batch, frames, -1)

    def forward(self, x: torch.Tensor, heights: torch.Tensor | None = None) -> torch.Tensor:
        features = self.encode_frames(x)
        if self.temporal_kind == "tcn":
            temporal = self.temporal(features.transpose(1, 2)).transpose(1, 2)
        elif self.temporal_kind == "transformer":
            temporal = self.temporal(features)
        else:
            temporal = features
        event_feature = temporal.mean(dim=1)
        return self.classifier(event_feature).squeeze(-1)


def load_frog_ssl_encoder(model: ATLEventModel, checkpoint_path: str) -> Dict[str, object]:
    path = Path(checkpoint_path)
    if not path.exists():
        raise FileNotFoundError(f"pretrained checkpoint not found: {path}")
    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    state = checkpoint.get("model", checkpoint)
    mapped = {}
    for key, value in state.items():
        if key.startswith("encoder."):
            mapped[key.replace("encoder.", "frame_encoder.", 1)] = value
    result = model.load_state_dict(mapped, strict=False)
    return {"missing_keys": list(result.missing_keys), "unexpected_keys": list(result.unexpected_keys)}
