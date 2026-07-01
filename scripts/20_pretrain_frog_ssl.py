"""Self-supervised FROG pretraining with masked beam reconstruction."""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, random_split

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.data.frog_dataset import FrogScanDataset
from atl_lidar.models.cnn1d import MaskedBeamAutoencoder


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pretrain a 1D CNN on FROG masked beam reconstruction.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--seed", type=int, default=0, help="Random seed.")
    parser.add_argument("--limit-scans", type=int, default=None, help="Optional scan cap for smoke runs.")
    parser.add_argument("--epochs", type=int, default=1, help="Epoch count.")
    parser.add_argument("--max-steps", type=int, default=None, help="Optional max optimizer steps.")
    parser.add_argument("--batch-size", type=int, default=8, help="Batch size.")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate.")
    parser.add_argument("--mask-ratio", type=float, default=0.15, help="Random beam mask ratio.")
    parser.add_argument("--run-name", default="frog_ssl_seed0", help="Run directory name under runs.")
    parser.add_argument("--num-workers", type=int, default=0, help="DataLoader workers.")
    return parser.parse_args()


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


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def write_csv(path: Path, rows: List[Dict[str, object]], columns: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def make_mask(x: torch.Tensor, mask_ratio: float) -> torch.Tensor:
    mask = torch.rand_like(x) < mask_ratio
    if not mask.any():
        mask[:, torch.randint(0, x.shape[1], (1,), device=x.device)] = True
    return mask


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    mask_ratio: float,
    epoch: int,
    max_steps: int | None,
    global_step: int,
) -> tuple[int, List[Dict[str, object]], float]:
    model.train()
    rows: List[Dict[str, object]] = []
    best_loss = float("inf")
    for batch_idx, batch in enumerate(loader):
        if max_steps is not None and global_step >= max_steps:
            break
        x = batch.to(device=device, dtype=torch.float32)
        mask = make_mask(x, mask_ratio)
        masked = x.clone()
        masked[mask] = 0.0
        pred = model(masked)
        masked_loss = torch.mean((pred[mask] - x[mask]) ** 2)
        smooth_loss = torch.mean((pred - x) ** 2)
        loss = masked_loss + 0.10 * smooth_loss

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()

        global_step += 1
        loss_value = float(loss.detach().cpu())
        masked_value = float(masked_loss.detach().cpu())
        best_loss = min(best_loss, loss_value)
        rows.append(
            {
                "epoch": epoch,
                "step": global_step,
                "batch": batch_idx,
                "loss": f"{loss_value:.8f}",
                "masked_mse": f"{masked_value:.8f}",
                "mask_ratio": f"{mask.float().mean().item():.6f}",
            }
        )
        print(f"epoch={epoch} step={global_step} loss={loss_value:.6f} masked_mse={masked_value:.6f}")
    return global_step, rows, best_loss


def main() -> int:
    args = parse_args()
    set_seed(args.seed)
    paths = load_simple_yaml(Path(args.config))
    run_dir = Path(paths["runs_dir"]) / args.run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "args.json").write_text(json.dumps(vars(args), indent=2) + "\n", encoding="utf-8")

    dataset = FrogScanDataset(
        processed_dir=Path(paths["processed_dir"]),
        frog_manifest=Path(paths["processed_dir"]) / "frog_manifest.csv",
        limit_scans=args.limit_scans,
    )
    if len(dataset) == 0:
        raise ValueError("FROG dataset is empty; run scripts/05_preprocess_frog.py or check FROG paths.")
    val_size = max(1, min(len(dataset) // 10, 256))
    train_size = len(dataset) - val_size
    train_set, _ = random_split(
        dataset,
        [train_size, val_size],
        generator=torch.Generator().manual_seed(args.seed),
    )
    loader = DataLoader(
        train_set,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        drop_last=False,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = MaskedBeamAutoencoder(input_len=720).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)

    all_rows: List[Dict[str, object]] = []
    best_loss = float("inf")
    global_step = 0
    for epoch in range(args.epochs):
        global_step, rows, epoch_best = run_epoch(
            model, loader, optimizer, device, args.mask_ratio, epoch, args.max_steps, global_step
        )
        all_rows.extend(rows)
        checkpoint = {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "epoch": epoch,
            "step": global_step,
            "best_loss": min(best_loss, epoch_best),
            "args": vars(args),
        }
        torch.save(checkpoint, run_dir / "last.pt")
        if epoch_best < best_loss:
            best_loss = epoch_best
            torch.save(checkpoint, run_dir / "best.pt")
        if args.max_steps is not None and global_step >= args.max_steps:
            break

    metrics_path = run_dir / "metrics.csv"
    write_csv(metrics_path, all_rows, ["epoch", "step", "batch", "loss", "masked_mse", "mask_ratio"])
    summary = {
        "dataset_scans": len(dataset),
        "train_scans": train_size,
        "val_scans": val_size,
        "steps": global_step,
        "best_loss": best_loss,
        "device": str(device),
    }
    (run_dir / "metrics.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote checkpoints and metrics to: {run_dir}")
    print(f"best_loss={best_loss:.8f} steps={global_step} device={device}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
