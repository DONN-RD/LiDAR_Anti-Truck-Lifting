"""Train a beam-level semantic head on human-confirmed ATL semantic gold."""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

from next_phase_utils import LABELS, inum, read_csv, read_jsonl, write_csv, write_text


LABEL_TO_ID = {label: idx for idx, label in enumerate(LABELS)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train semantic beam head on human-confirmed labels.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--gold", default="labels/gold_label_tasks_human_confirmed.jsonl")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--run-name", default="semantic_beam_head_smoke")
    parser.add_argument("--model", choices=["cnn", "transformer"], default="cnn")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--limit-events", type=int, default=None)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    parser.add_argument("--no-position-channel", action="store_true", help="Disable normalized beam-position input channel.")
    return parser.parse_args()


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def spans_to_ids(spans: Sequence[Dict[str, object]], length: int = 720) -> np.ndarray:
    labels = np.full((length,), LABEL_TO_ID["unknown"], dtype=np.int64)
    for span in spans:
        start = max(0, inum(span.get("start_beam_idx", span.get("start", 0))))
        end = min(length - 1, inum(span.get("end_beam_idx", span.get("end", start))))
        if end < start:
            start, end = end, start
        label = str(span.get("label", "unknown"))
        labels[start : end + 1] = LABEL_TO_ID.get(label, LABEL_TO_ID["unknown"])
    return labels


def stratified_events(rows: Sequence[Dict[str, object]], limit_events: int | None) -> List[str]:
    by_class: Dict[str, List[str]] = defaultdict(list)
    for row in rows:
        event_id = str(row.get("event_id", ""))
        class_label = str(row.get("class_label", ""))
        if event_id and event_id not in by_class[class_label]:
            by_class[class_label].append(event_id)
    for events in by_class.values():
        events.sort()
    if limit_events is None:
        return sorted({event for events in by_class.values() for event in events})
    alarm = by_class.get("alarm", [])
    safe = by_class.get("safe", [])
    alarm_take = min(len(alarm), max(1, limit_events // 3))
    safe_take = max(0, limit_events - alarm_take)
    selected = alarm[:alarm_take] + safe[:safe_take]
    return sorted(selected)


def split_events(rows: Sequence[Dict[str, object]], seed: int, limit_events: int | None) -> Dict[str, List[str]]:
    selected = set(str(event) for event in stratified_events(rows, limit_events))
    by_class: Dict[str, List[str]] = defaultdict(list)
    for row in rows:
        event_id = str(row.get("event_id", ""))
        if event_id in selected and event_id not in by_class[str(row.get("class_label", ""))]:
            by_class[str(row.get("class_label", ""))].append(event_id)
    rng = random.Random(seed)
    splits = {"train": [], "val": [], "test": []}
    for events in by_class.values():
        events = sorted(events)
        rng.shuffle(events)
        n = len(events)
        if n <= 2:
            splits["train"].extend(events[:1])
            splits["val"].extend(events[1:2])
            splits["test"].extend(events[2:])
            continue
        n_train = max(1, int(round(0.6 * n)))
        n_val = max(1, int(round(0.2 * n)))
        if n_train + n_val >= n:
            n_train = max(1, n - 2)
            n_val = 1
        splits["train"].extend(events[:n_train])
        splits["val"].extend(events[n_train : n_train + n_val])
        splits["test"].extend(events[n_train + n_val :])
    for key in splits:
        splits[key] = sorted(splits[key])
    return splits


def index_by_event(index_path: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for row in read_csv(index_path):
        event_id = str(row.get("event_id", ""))
        if event_id:
            out[event_id] = str(row.get("keyframe_tensor_path", ""))
    return out


class SemanticBeamDataset(Dataset):
    def __init__(
        self,
        rows: Sequence[Dict[str, object]],
        tensor_paths: Dict[str, str],
        event_ids: Sequence[str],
        use_position: bool = True,
    ):
        self.rows = [row for row in rows if str(row.get("event_id", "")) in set(event_ids)]
        self.tensor_paths = tensor_paths
        self.cache: Dict[str, np.ndarray] = {}
        self.use_position = use_position
        self.position = np.linspace(0.0, 1.0, 720, dtype=np.float32)

    def __len__(self) -> int:
        return len(self.rows)

    def _load_event_tensor(self, event_id: str) -> np.ndarray:
        if event_id not in self.cache:
            path = Path(self.tensor_paths[event_id])
            data = np.load(path, allow_pickle=True)
            self.cache[event_id] = np.asarray(data["x"], dtype=np.float32)
        return self.cache[event_id]

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        row = self.rows[idx]
        event_id = str(row.get("event_id", ""))
        keyframe_idx = inum(row.get("keyframe_idx", 0))
        x_event = self._load_event_tensor(event_id)
        x = x_event[keyframe_idx].astype(np.float32)
        if self.use_position:
            x = np.stack([x, self.position], axis=0)
        else:
            x = x[None, :]
        y = spans_to_ids(row.get("gold_labels", []) or [])
        return torch.from_numpy(x), torch.from_numpy(y)


class BeamCNN(nn.Module):
    def __init__(self, hidden: int, classes: int, input_channels: int = 1):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(input_channels, hidden, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.Conv1d(hidden, hidden, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.Conv1d(hidden, classes, kernel_size=1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class BeamTransformer(nn.Module):
    def __init__(self, hidden: int, classes: int, length: int = 720, input_channels: int = 1):
        super().__init__()
        self.in_proj = nn.Linear(input_channels, hidden)
        self.pos = nn.Parameter(torch.zeros(1, length, hidden))
        layer = nn.TransformerEncoderLayer(d_model=hidden, nhead=4, dim_feedforward=hidden * 2, dropout=0.1, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, num_layers=2)
        self.out = nn.Linear(hidden, classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.transpose(1, 2)
        h = self.in_proj(x) + self.pos[:, : x.shape[1], :]
        h = self.encoder(h)
        return self.out(h).transpose(1, 2)


def build_model(name: str, hidden: int, input_channels: int) -> nn.Module:
    if name == "transformer":
        return BeamTransformer(hidden, len(LABELS), input_channels=input_channels)
    return BeamCNN(hidden, len(LABELS), input_channels=input_channels)


def confusion_from_model(model: nn.Module, loader: DataLoader, device: torch.device) -> List[List[int]]:
    confusion = [[0 for _ in LABELS] for _ in LABELS]
    model.eval()
    with torch.no_grad():
        for x, y in loader:
            x = x.to(device)
            logits = model(x)
            pred = logits.argmax(dim=1).cpu().numpy()
            truth = y.numpy()
            for gold, guess in zip(truth.reshape(-1), pred.reshape(-1)):
                confusion[int(gold)][int(guess)] += 1
    return confusion


def metrics_from_confusion(confusion: List[List[int]]) -> Dict[str, float]:
    total = sum(sum(row) for row in confusion)
    correct = sum(confusion[i][i] for i in range(len(LABELS)))
    f1s = []
    ious = []
    for idx in range(len(LABELS)):
        tp = confusion[idx][idx]
        row_sum = sum(confusion[idx])
        col_sum = sum(confusion[row][idx] for row in range(len(LABELS)))
        fp = col_sum - tp
        fn = row_sum - tp
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1s.append(2 * precision * recall / (precision + recall) if (precision + recall) else 0.0)
        ious.append(tp / (tp + fp + fn) if (tp + fp + fn) else 0.0)
    return {
        "accuracy": correct / total if total else 0.0,
        "macro_f1": sum(f1s) / len(f1s),
        "mean_iou": sum(ious) / len(ious),
    }


def class_weights(rows: Sequence[Dict[str, object]]) -> torch.Tensor:
    counts = Counter()
    for row in rows:
        arr = spans_to_ids(row.get("gold_labels", []) or [])
        counts.update(int(x) for x in arr)
    weights = []
    total = sum(counts.values())
    for idx in range(len(LABELS)):
        count = max(1, counts.get(idx, 0))
        weights.append(math.sqrt(total / count))
    mean_weight = sum(weights) / len(weights)
    return torch.tensor([w / mean_weight for w in weights], dtype=torch.float32)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    args = parse_args()
    set_seed(args.seed)
    device = torch.device("cuda" if args.device == "auto" and torch.cuda.is_available() else args.device)
    if args.device == "auto" and not torch.cuda.is_available():
        device = torch.device("cpu")
    gold_rows = read_jsonl(Path(args.gold))
    tensor_paths = index_by_event(Path(args.index))
    gold_rows = [row for row in gold_rows if str(row.get("event_id", "")) in tensor_paths]
    splits = split_events(gold_rows, args.seed, args.limit_events)
    train_rows = [row for row in gold_rows if str(row.get("event_id", "")) in set(splits["train"])]
    run_dir = Path("runs") / args.run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    use_position = not args.no_position_channel
    input_channels = 2 if use_position else 1
    train_ds = SemanticBeamDataset(gold_rows, tensor_paths, splits["train"], use_position=use_position)
    val_ds = SemanticBeamDataset(gold_rows, tensor_paths, splits["val"], use_position=use_position)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=args.num_workers)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)
    model = build_model(args.model, args.hidden, input_channels).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights(train_rows).to(device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    metrics_rows: List[Dict[str, object]] = []
    best_macro_f1 = -1.0
    best_path = run_dir / "best.pt"
    global_steps = 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        losses: List[float] = []
        for x, y in train_loader:
            x = x.to(device)
            y = y.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.item()))
            global_steps += 1
            if args.max_steps is not None and global_steps >= args.max_steps:
                break
        val_confusion = confusion_from_model(model, val_loader, device) if len(val_ds) else [[0 for _ in LABELS] for _ in LABELS]
        val_metrics = metrics_from_confusion(val_confusion)
        row = {
            "epoch": epoch,
            "train_loss": sum(losses) / len(losses) if losses else 0.0,
            "val_accuracy": val_metrics["accuracy"],
            "val_macro_f1": val_metrics["macro_f1"],
            "val_mean_iou": val_metrics["mean_iou"],
            "global_steps": global_steps,
        }
        metrics_rows.append(row)
        if val_metrics["macro_f1"] > best_macro_f1:
            best_macro_f1 = val_metrics["macro_f1"]
            torch.save({"model_state": model.state_dict(), "args": vars(args), "labels": LABELS, "splits": splits}, best_path)
        print(f"epoch={epoch} train_loss={row['train_loss']:.4f} val_macro_f1={row['val_macro_f1']:.4f} val_miou={row['val_mean_iou']:.4f}")
        if args.max_steps is not None and global_steps >= args.max_steps:
            break
    torch.save({"model_state": model.state_dict(), "args": vars(args), "labels": LABELS, "splits": splits}, run_dir / "last.pt")
    write_csv(run_dir / "metrics.csv", metrics_rows, ["epoch", "train_loss", "val_accuracy", "val_macro_f1", "val_mean_iou", "global_steps"])
    write_json(run_dir / "config.json", vars(args))
    write_json(run_dir / "splits.json", splits)
    summary = {
        "run_dir": str(run_dir),
        "model": args.model,
        "device": str(device),
        "train_events": len(splits["train"]),
        "val_events": len(splits["val"]),
        "test_events": len(splits["test"]),
        "train_tasks": len(train_ds),
        "val_tasks": len(val_ds),
        "input_channels": input_channels,
        "use_position_channel": use_position,
        "best_val_macro_f1": best_macro_f1,
        "best_checkpoint": str(best_path),
    }
    write_json(run_dir / "metrics.json", summary)
    report = "\n".join(
        [
            "# Semantic Beam Head Training",
            "",
            f"- Run directory: `{run_dir}`",
            f"- Model: `{args.model}`",
            f"- Device: `{device}`",
            f"- Position channel: {use_position}",
            f"- Train/val/test events: {len(splits['train'])}/{len(splits['val'])}/{len(splits['test'])}",
            f"- Train/val tasks: {len(train_ds)}/{len(val_ds)}",
            f"- Best val macro F1: {best_macro_f1:.4f}",
            "",
            "## Boundary",
            "",
            "- Split is event-level, so keyframes from the same event do not cross train/val/test.",
            "- This is beam-level single-line LiDAR semantic labeling, not 3D instance segmentation.",
            "- This script trains only the semantic head, not ATL alarm/safe multi-task classification.",
            "",
        ]
    )
    write_text(Path("reports/semantic_beam_head_train_report.md"), report)
    print(f"Wrote {run_dir}")
    print("Wrote reports/semantic_beam_head_train_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
