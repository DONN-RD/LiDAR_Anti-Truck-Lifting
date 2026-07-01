"""Deployment helpers for ATL event models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import torch

from atl_lidar.models.event_heads import ATLEventModel


def infer_event_model_dims(state: Dict[str, torch.Tensor]) -> Tuple[int, int]:
    hidden_dim = int(state["frame_encoder.net.0.weight"].shape[0])
    latent_dim = int(state["frame_encoder.net.6.weight"].shape[0])
    return hidden_dim, latent_dim


def load_event_model_from_run(
    run_dir: Path,
    checkpoint_name: str = "best.pt",
    map_location: str | torch.device = "cpu",
) -> tuple[ATLEventModel, Dict[str, object], Dict[str, object]]:
    args_path = run_dir / "args.json"
    checkpoint_path = run_dir / checkpoint_name
    if not args_path.exists():
        raise FileNotFoundError(f"missing run args: {args_path}")
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"missing checkpoint: {checkpoint_path}")

    run_args = json.loads(args_path.read_text(encoding="utf-8"))
    checkpoint = torch.load(checkpoint_path, map_location=map_location, weights_only=False)
    state = checkpoint.get("model", checkpoint)
    hidden_dim, latent_dim = infer_event_model_dims(state)
    model = ATLEventModel(
        str(run_args.get("model", "cnn_tcn")),
        hidden_dim=hidden_dim,
        latent_dim=latent_dim,
    )
    model.load_state_dict(state)
    model.eval()
    return model, run_args, checkpoint


def count_parameters(model: torch.nn.Module) -> int:
    return int(sum(param.numel() for param in model.parameters()))
