"""Train ATL event detection models."""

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
from torch.utils.data import DataLoader, WeightedRandomSampler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.data.atl_dataset import ATLEventDataset
from atl_lidar.eval_metrics import compute_binary_metrics
from atl_lidar.models.event_heads import ATLEventModel, load_frog_ssl_encoder


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train an ATL event-level detector.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--split", default=None, help="Split CSV/JSON. Default: processed/splits/seed<seed>_smoke.json.")
    parser.add_argument("--model", default="cnn_tcn", help="Model name.")
    parser.add_argument("--pretrained", default=None, help="Optional FROG SSL checkpoint.")
    parser.add_argument("--seed", type=int, default=0, help="Random seed.")
    parser.add_argument("--epochs", type=int, default=1, help="Epoch count.")
    parser.add_argument("--max-steps", type=int, default=None, help="Optional max optimizer steps.")
    parser.add_argument("--batch-size", type=int, default=8, help="Batch size.")
    parser.add_argument("--window-len", type=int, default=32, help="Frames sampled per event.")
    parser.add_argument("--limit-events-per-class", type=int, default=None, help="Optional per-class cap.")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate.")
    parser.add_argument("--run-name", required=True, help="Run directory name under runs.")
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


def write_args_yaml(path: Path, args: argparse.Namespace) -> None:
    lines = [f"{key}: {json.dumps(value)}" for key, value in vars(args).items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def collate(batch: List[Dict[str, object]]) -> Dict[str, object]:
    return {
        "x": torch.stack([item["x"] for item in batch]),
        "heights": torch.stack([item["heights"] for item in batch]),
        "y": torch.stack([item["y"] for item in batch]),
        "event_id": [item["event_id"] for item in batch],
        "class_label": [item["class_label"] for item in batch],
        "split": [item["split"] for item in batch],
        "tensor_path": [item["tensor_path"] for item in batch],
    }


def make_loader(dataset: ATLEventDataset, batch_size: int, max_steps: int | None, num_workers: int) -> DataLoader:
    labels = [int(row["label_id"]) for row in dataset.rows]
    counts = {label: labels.count(label) for label in set(labels)}
    weights = [1.0 / counts[int(row["label_id"])] for row in dataset.rows]
    num_samples = batch_size * max_steps if max_steps is not None else max(len(dataset), batch_size)
    sampler = WeightedRandomSampler(weights, num_samples=num_samples, replacement=True)
    return DataLoader(
        dataset,
        batch_size=batch_size,
        sampler=sampler,
        num_workers=num_workers,
        collate_fn=collate,
    )


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[float, List[Dict[str, object]]]:
    model.eval()
    criterion = nn.BCEWithLogitsLoss()
    rows: List[Dict[str, object]] = []
    losses: List[float] = []
    with torch.no_grad():
        for batch in loader:
            x = batch["x"].to(device)
            heights = batch["heights"].to(device)
            y = batch["y"].to(device)
            logits = model(x, heights)
            loss = criterion(logits, y)
            scores = torch.sigmoid(logits).detach().cpu().numpy()
            losses.append(float(loss.detach().cpu()))
            for idx, score in enumerate(scores):
                rows.append(
                    {
                        "event_id": batch["event_id"][idx],
                        "split": batch["split"][idx],
                        "class_label": batch["class_label"][idx],
                        "label_id": int(y.detach().cpu().numpy()[idx]),
                        "score": float(score),
                        "prediction": int(score >= 0.5),
                        "tensor_path": batch["tensor_path"][idx],
                    }
                )
    return float(np.mean(losses)) if losses else 0.0, rows


def main() -> int:
    args = parse_args()
    set_seed(args.seed)
    paths = load_simple_yaml(Path(args.config))
    split_path = Path(args.split) if args.split else Path(paths["processed_dir"]) / "splits" / f"seed{args.seed}_smoke.json"
    run_dir = Path(paths["runs_dir"]) / args.run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "args.json").write_text(json.dumps(vars(args), indent=2) + "\n", encoding="utf-8")
    write_args_yaml(run_dir / "args.yaml", args)

    train_set = ATLEventDataset(
        split_path,
        split="train",
        window_len=args.window_len,
        limit_events_per_class=args.limit_events_per_class,
    )
    val_set = ATLEventDataset(
        split_path,
        split="val",
        window_len=args.window_len,
        limit_events_per_class=args.limit_events_per_class,
    )
    if len(train_set) == 0:
        raise ValueError("No train events found.")
    if len(val_set) == 0:
        val_set = train_set

    train_loader = make_loader(train_set, args.batch_size, args.max_steps, args.num_workers)
    val_loader = DataLoader(val_set, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, collate_fn=collate)
    labels = [int(row["label_id"]) for row in train_set.rows]
    pos = max(1, sum(labels))
    neg = max(1, len(labels) - sum(labels))
    pos_weight = torch.tensor([neg / pos], dtype=torch.float32)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = ATLEventModel(args.model).to(device)
    pretrained_result = None
    if args.pretrained:
        pretrained_result = load_frog_ssl_encoder(model, args.pretrained)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight.to(device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)

    rows: List[Dict[str, object]] = []
    best_val_loss = float("inf")
    global_step = 0
    stop = False
    for epoch in range(args.epochs):
        model.train()
        for batch_idx, batch in enumerate(train_loader):
            if args.max_steps is not None and global_step >= args.max_steps:
                stop = True
                break
            x = batch["x"].to(device)
            heights = batch["heights"].to(device)
            y = batch["y"].to(device)
            logits = model(x, heights)
            loss = criterion(logits, y)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            global_step += 1
            rows.append(
                {
                    "epoch": epoch,
                    "step": global_step,
                    "batch": batch_idx,
                    "train_loss": f"{float(loss.detach().cpu()):.8f}",
                    "val_loss": "",
                }
            )
            print(f"epoch={epoch} step={global_step} train_loss={float(loss.detach().cpu()):.6f}")
        val_loss, val_predictions = evaluate(model, val_loader, device)
        rows.append({"epoch": epoch, "step": global_step, "batch": "val", "train_loss": "", "val_loss": f"{val_loss:.8f}"})
        checkpoint = {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "epoch": epoch,
            "step": global_step,
            "val_loss": val_loss,
            "args": vars(args),
            "pretrained_result": pretrained_result,
        }
        torch.save(checkpoint, run_dir / "last.pt")
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(checkpoint, run_dir / "best.pt")
        if stop:
            break

    metrics = compute_binary_metrics(
        [int(row["label_id"]) for row in val_predictions],
        [float(row["score"]) for row in val_predictions],
        0.5,
    )
    metrics.update({"best_val_loss": best_val_loss, "steps": global_step, "device": str(device)})
    write_csv(run_dir / "metrics.csv", rows, ["epoch", "step", "batch", "train_loss", "val_loss"])
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    write_csv(
        run_dir / "predictions.csv",
        [
            {
                **row,
                "score": f"{float(row['score']):.6f}",
                "prediction": str(row["prediction"]),
                "label_id": str(row["label_id"]),
            }
            for row in val_predictions
        ],
        ["event_id", "split", "class_label", "label_id", "score", "prediction", "tensor_path"],
    )

    print(f"Wrote run: {run_dir}")
    print(f"best_val_loss={best_val_loss:.8f} steps={global_step} device={device}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
