"""Train semantic-aware ATL event classifier on fixed keyframes."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.eval_metrics import compute_binary_metrics
from atl_lidar.models.cnn1d import CNN1DEncoder
from atl_lidar.models.temporal import TemporalConvNet
from next_phase_utils import LABELS, inum, read_csv, read_jsonl, write_csv, write_text


LABEL_TO_ID = {label: idx for idx, label in enumerate(LABELS)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train semantic-aware ATL multi-task model.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--split", default="processed/splits/seed0_split.csv")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--gold", default="labels/gold_label_tasks_human_confirmed.jsonl")
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--mode", choices=["event_only", "semantic_aux"], default="semantic_aux")
    parser.add_argument("--model", choices=["cnn", "tcn", "transformer"], default="cnn")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--latent", type=int, default=128)
    parser.add_argument("--expected-keyframes", type=int, default=5)
    parser.add_argument("--semantic-loss-weight", type=float, default=0.2)
    parser.add_argument("--event-weight-table", default=None)
    parser.add_argument("--event-weight-column", default="sample_weight")
    parser.add_argument("--limit-train-events-per-class", type=int, default=None)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    return parser.parse_args()


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def device_from_arg(value: str) -> torch.device:
    if value == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(value)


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


def load_split_rows(split_path: Path, index_path: Path) -> List[Dict[str, str]]:
    keyframe_by_event = {
        str(row.get("event_id", "")): str(row.get("keyframe_tensor_path", ""))
        for row in read_csv(index_path)
        if row.get("event_id") and row.get("keyframe_tensor_path")
    }
    rows: List[Dict[str, str]] = []
    for row in read_csv(split_path):
        event_id = str(row.get("event_id", ""))
        if event_id not in keyframe_by_event:
            continue
        item = dict(row)
        item["keyframe_tensor_path"] = keyframe_by_event[event_id]
        rows.append(item)
    return rows


def limit_train_rows(rows: Sequence[Dict[str, str]], limit: int | None) -> List[Dict[str, str]]:
    if limit is None:
        return list(rows)
    counts: Dict[str, int] = defaultdict(int)
    selected: List[Dict[str, str]] = []
    for row in rows:
        label = str(row.get("class_label", ""))
        if counts[label] >= limit:
            continue
        selected.append(dict(row))
        counts[label] += 1
    return selected


def load_event_weights(path: str | None, column: str) -> Dict[str, float]:
    if not path:
        return {}
    rows = read_csv(Path(path))
    weights: Dict[str, float] = {}
    for row in rows:
        event_id = str(row.get("event_id", ""))
        if not event_id:
            continue
        value = row.get(column, row.get("event_weight", row.get("weight", "1.0")))
        try:
            weights[event_id] = max(0.0, float(value))
        except (TypeError, ValueError):
            weights[event_id] = 1.0
    return weights


def load_semantic_gold(gold_path: Path) -> Dict[str, Dict[int, np.ndarray]]:
    out: Dict[str, Dict[int, np.ndarray]] = defaultdict(dict)
    for row in read_jsonl(gold_path):
        if not row.get("completed", False):
            continue
        event_id = str(row.get("event_id", ""))
        keyframe_idx = inum(row.get("keyframe_idx", 0))
        out[event_id][keyframe_idx] = spans_to_ids(row.get("gold_labels", []) or [])
    return dict(out)


class KeyframeMultiTaskDataset(Dataset):
    def __init__(
        self,
        rows: Sequence[Dict[str, str]],
        semantic_gold: Dict[str, Dict[int, np.ndarray]],
        expected_keyframes: int = 5,
    ) -> None:
        self.rows = list(rows)
        self.semantic_gold = semantic_gold
        self.expected_keyframes = max(1, int(expected_keyframes))

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> Dict[str, object]:
        row = self.rows[idx]
        event_id = str(row["event_id"])
        with np.load(row["keyframe_tensor_path"], allow_pickle=True) as data:
            x = np.asarray(data["x"], dtype=np.float32)
        if x.ndim != 2 or x.shape != (self.expected_keyframes, 720):
            fixed = np.zeros((self.expected_keyframes, 720), dtype=np.float32)
            frames = min(self.expected_keyframes, x.shape[0] if x.ndim >= 1 else 0)
            beams = min(720, x.shape[1] if x.ndim == 2 else 0)
            if frames and beams:
                fixed[:frames, :beams] = x[:frames, :beams]
            x = fixed
        y_sem = np.full((self.expected_keyframes, 720), LABEL_TO_ID["unknown"], dtype=np.int64)
        sem_mask = np.zeros((self.expected_keyframes,), dtype=np.bool_)
        for keyframe_idx, labels in self.semantic_gold.get(event_id, {}).items():
            if 0 <= keyframe_idx < self.expected_keyframes:
                y_sem[keyframe_idx] = labels
                sem_mask[keyframe_idx] = True
        return {
            "x": torch.from_numpy(x.astype(np.float32)),
            "y": torch.tensor(float(row["label_id"]), dtype=torch.float32),
            "y_sem": torch.from_numpy(y_sem),
            "sem_mask": torch.from_numpy(sem_mask),
            "event_id": event_id,
            "class_label": str(row.get("class_label", "")),
            "split": str(row.get("split", "")),
            "has_semantics": bool(sem_mask.any()),
            "keyframe_tensor_path": str(row.get("keyframe_tensor_path", "")),
        }


def collate(batch: List[Dict[str, object]]) -> Dict[str, object]:
    return {
        "x": torch.stack([item["x"] for item in batch]),
        "y": torch.stack([item["y"] for item in batch]),
        "y_sem": torch.stack([item["y_sem"] for item in batch]),
        "sem_mask": torch.stack([item["sem_mask"] for item in batch]),
        "event_id": [str(item["event_id"]) for item in batch],
        "class_label": [str(item["class_label"]) for item in batch],
        "split": [str(item["split"]) for item in batch],
        "has_semantics": [bool(item["has_semantics"]) for item in batch],
        "keyframe_tensor_path": [str(item["keyframe_tensor_path"]) for item in batch],
    }


class RawBeamSemanticHead(nn.Module):
    def __init__(self, hidden: int, classes: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(2, hidden, kernel_size=5, padding=2),
            nn.ReLU(inplace=True),
            nn.Conv1d(hidden, hidden, kernel_size=5, padding=2),
            nn.ReLU(inplace=True),
            nn.Conv1d(hidden, classes, kernel_size=1),
        )
        self.register_buffer("position", torch.linspace(0.0, 1.0, 720).view(1, 1, 720))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, frames, beams = x.shape
        flat = x.reshape(batch * frames, 1, beams)
        pos = self.position.expand(batch * frames, -1, -1)
        logits = self.net(torch.cat([flat, pos], dim=1))
        return logits.reshape(batch, frames, len(LABELS), beams)


class SemanticAwareATLModel(nn.Module):
    def __init__(self, mode: str, model_name: str, hidden: int = 64, latent: int = 128) -> None:
        super().__init__()
        self.mode = mode
        self.model_name = model_name
        self.frame_encoder = CNN1DEncoder(1, hidden_dim=hidden, latent_dim=latent)
        if model_name == "tcn":
            self.temporal = TemporalConvNet(latent, layers=2)
            self.temporal_kind = "tcn"
        elif model_name == "transformer":
            layer = nn.TransformerEncoderLayer(
                d_model=latent,
                nhead=4,
                dim_feedforward=latent * 2,
                dropout=0.1,
                batch_first=True,
            )
            self.temporal = nn.TransformerEncoder(layer, num_layers=1)
            self.temporal_kind = "transformer"
        else:
            self.temporal = nn.Identity()
            self.temporal_kind = "mean"
        self.semantic_head = RawBeamSemanticHead(hidden, len(LABELS)) if mode == "semantic_aux" else None
        classifier_in = latent + (len(LABELS) if mode == "semantic_aux" else 0)
        self.classifier = nn.Sequential(
            nn.LayerNorm(classifier_in),
            nn.Linear(classifier_in, latent),
            nn.ReLU(inplace=True),
            nn.Dropout(0.1),
            nn.Linear(latent, 1),
        )

    def encode_event(self, x: torch.Tensor) -> torch.Tensor:
        batch, frames, beams = x.shape
        encoded = self.frame_encoder(x.reshape(batch * frames, beams))
        pooled = encoded.mean(dim=-1).reshape(batch, frames, -1)
        if self.temporal_kind == "tcn":
            temporal = self.temporal(pooled.transpose(1, 2)).transpose(1, 2)
        elif self.temporal_kind == "transformer":
            temporal = self.temporal(pooled)
        else:
            temporal = pooled
        return temporal.mean(dim=1)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor | None]:
        event_feature = self.encode_event(x)
        semantic_logits = self.semantic_head(x) if self.semantic_head is not None else None
        if semantic_logits is not None:
            semantic_summary = torch.softmax(semantic_logits, dim=2).mean(dim=(1, 3))
            event_feature = torch.cat([event_feature, semantic_summary], dim=1)
        event_logits = self.classifier(event_feature).squeeze(-1)
        return event_logits, semantic_logits


def make_train_loader(
    dataset: KeyframeMultiTaskDataset,
    batch_size: int,
    max_steps: int | None,
    workers: int,
    event_weights: Dict[str, float] | None = None,
) -> DataLoader:
    event_weights = event_weights or {}
    labels = [int(row["label_id"]) for row in dataset.rows]
    counts = {label: max(1, labels.count(label)) for label in set(labels)}
    weights = [
        (1.0 / counts[int(row["label_id"])]) * event_weights.get(str(row.get("event_id", "")), 1.0)
        for row in dataset.rows
    ]
    num_samples = batch_size * max_steps if max_steps is not None else max(batch_size, len(dataset))
    sampler = WeightedRandomSampler(weights, num_samples=num_samples, replacement=True)
    return DataLoader(dataset, batch_size=batch_size, sampler=sampler, num_workers=workers, collate_fn=collate)


def semantic_class_weights(rows: Sequence[Dict[str, str]], semantic_gold: Dict[str, Dict[int, np.ndarray]]) -> torch.Tensor:
    counts = Counter()
    for row in rows:
        for arr in semantic_gold.get(str(row.get("event_id", "")), {}).values():
            counts.update(int(x) for x in arr.reshape(-1))
    total = sum(counts.values())
    weights = []
    for idx in range(len(LABELS)):
        count = max(1, counts.get(idx, 0))
        weights.append(math.sqrt(total / count) if total else 1.0)
    mean_weight = sum(weights) / len(weights)
    return torch.tensor([w / mean_weight for w in weights], dtype=torch.float32)


def semantic_loss_value(
    semantic_logits: torch.Tensor | None,
    y_sem: torch.Tensor,
    sem_mask: torch.Tensor,
    criterion: nn.Module,
) -> torch.Tensor | None:
    if semantic_logits is None:
        return None
    mask = sem_mask.bool()
    if not bool(mask.any()):
        return None
    selected_logits = semantic_logits[mask]
    selected_labels = y_sem[mask]
    return criterion(selected_logits, selected_labels)


def evaluate_event_metrics(model: nn.Module, loader: DataLoader, device: torch.device) -> Dict[str, object]:
    model.eval()
    rows: List[Dict[str, object]] = []
    with torch.no_grad():
        for batch in loader:
            x = batch["x"].to(device)
            y = batch["y"].to(device)
            logits, _ = model(x)
            scores = torch.sigmoid(logits).cpu().numpy()
            for idx, score in enumerate(scores):
                rows.append(
                    {
                        "event_id": batch["event_id"][idx],
                        "label_id": int(y.cpu().numpy()[idx]),
                        "score": float(score),
                        "prediction": int(float(score) >= 0.5),
                        "has_semantics": bool(batch["has_semantics"][idx]),
                    }
                )
    all_metrics = compute_binary_metrics([int(r["label_id"]) for r in rows], [float(r["score"]) for r in rows], 0.5)
    sem_rows = [row for row in rows if row["has_semantics"]]
    semantic_metrics = compute_binary_metrics(
        [int(r["label_id"]) for r in sem_rows],
        [float(r["score"]) for r in sem_rows],
        0.5,
    ) if sem_rows else {}
    return {
        "all": all_metrics,
        "semantic_subset": semantic_metrics,
        "rows": rows,
    }


def main() -> int:
    args = parse_args()
    set_seed(args.seed)
    device = device_from_arg(args.device)
    run_dir = Path("runs") / args.run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    rows = load_split_rows(Path(args.split), Path(args.index))
    semantic_gold = load_semantic_gold(Path(args.gold))
    train_rows = limit_train_rows([row for row in rows if row.get("split") == "train"], args.limit_train_events_per_class)
    val_rows = [row for row in rows if row.get("split") == "val"]
    if not train_rows:
        raise ValueError("No train rows found.")
    if not val_rows:
        val_rows = train_rows

    train_ds = KeyframeMultiTaskDataset(train_rows, semantic_gold, args.expected_keyframes)
    val_ds = KeyframeMultiTaskDataset(val_rows, semantic_gold, args.expected_keyframes)
    event_weights = load_event_weights(args.event_weight_table, args.event_weight_column)
    train_loader = make_train_loader(train_ds, args.batch_size, args.max_steps, args.num_workers, event_weights)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, collate_fn=collate)

    labels = [int(row["label_id"]) for row in train_rows]
    pos = max(1, sum(labels))
    neg = max(1, len(labels) - sum(labels))
    event_criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([neg / pos], dtype=torch.float32).to(device))
    semantic_criterion = nn.CrossEntropyLoss(weight=semantic_class_weights(train_rows, semantic_gold).to(device))
    model = SemanticAwareATLModel(args.mode, args.model, args.hidden, args.latent).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)

    metrics_rows: List[Dict[str, object]] = []
    best_val_loss = float("inf")
    best_path = run_dir / "best.pt"
    global_steps = 0
    stop = False
    for epoch in range(1, args.epochs + 1):
        if args.max_steps is not None and global_steps >= args.max_steps:
            break
        model.train()
        train_losses: List[float] = []
        train_event_losses: List[float] = []
        train_semantic_losses: List[float] = []
        for batch in train_loader:
            if args.max_steps is not None and global_steps >= args.max_steps:
                stop = True
                break
            x = batch["x"].to(device)
            y = batch["y"].to(device)
            y_sem = batch["y_sem"].to(device)
            sem_mask = batch["sem_mask"].to(device)
            event_logits, semantic_logits = model(x)
            event_loss = event_criterion(event_logits, y)
            sem_loss = semantic_loss_value(semantic_logits, y_sem, sem_mask, semantic_criterion)
            loss = event_loss
            if sem_loss is not None:
                loss = loss + args.semantic_loss_weight * sem_loss
                train_semantic_losses.append(float(sem_loss.detach().cpu()))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            train_losses.append(float(loss.detach().cpu()))
            train_event_losses.append(float(event_loss.detach().cpu()))
            global_steps += 1
        val_losses: List[float] = []
        val_event_losses: List[float] = []
        val_semantic_losses: List[float] = []
        model.eval()
        with torch.no_grad():
            for batch in val_loader:
                x = batch["x"].to(device)
                y = batch["y"].to(device)
                y_sem = batch["y_sem"].to(device)
                sem_mask = batch["sem_mask"].to(device)
                event_logits, semantic_logits = model(x)
                event_loss = event_criterion(event_logits, y)
                sem_loss = semantic_loss_value(semantic_logits, y_sem, sem_mask, semantic_criterion)
                loss = event_loss
                if sem_loss is not None:
                    loss = loss + args.semantic_loss_weight * sem_loss
                    val_semantic_losses.append(float(sem_loss.detach().cpu()))
                val_losses.append(float(loss.detach().cpu()))
                val_event_losses.append(float(event_loss.detach().cpu()))
        val_metric_pack = evaluate_event_metrics(model, val_loader, device)
        val_metrics = val_metric_pack["all"]
        row = {
            "epoch": epoch,
            "global_steps": global_steps,
            "train_loss": float(np.mean(train_losses)) if train_losses else 0.0,
            "train_event_loss": float(np.mean(train_event_losses)) if train_event_losses else 0.0,
            "train_semantic_loss": float(np.mean(train_semantic_losses)) if train_semantic_losses else 0.0,
            "val_loss": float(np.mean(val_losses)) if val_losses else 0.0,
            "val_event_loss": float(np.mean(val_event_losses)) if val_event_losses else 0.0,
            "val_semantic_loss": float(np.mean(val_semantic_losses)) if val_semantic_losses else 0.0,
            "val_alarm_recall": val_metrics.get("alarm_recall"),
            "val_safe_false_alarm_rate": val_metrics.get("safe_false_alarm_rate"),
            "val_balanced_accuracy": val_metrics.get("balanced_accuracy"),
            "val_auprc": val_metrics.get("auprc"),
        }
        metrics_rows.append(row)
        val_loss = float(row["val_loss"])
        checkpoint = {
            "model": model.state_dict(),
            "args": vars(args),
            "labels": LABELS,
            "epoch": epoch,
            "global_steps": global_steps,
            "val_loss": val_loss,
        }
        torch.save(checkpoint, run_dir / "last.pt")
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(checkpoint, best_path)
        print(
            "epoch={} loss={:.4f} val_loss={:.4f} val_ba={}".format(
                epoch,
                float(row["train_loss"]),
                val_loss,
                "" if row["val_balanced_accuracy"] is None else f"{float(row['val_balanced_accuracy']):.4f}",
            )
        )
        if stop:
            break

    fields = [
        "epoch",
        "global_steps",
        "train_loss",
        "train_event_loss",
        "train_semantic_loss",
        "val_loss",
        "val_event_loss",
        "val_semantic_loss",
        "val_alarm_recall",
        "val_safe_false_alarm_rate",
        "val_balanced_accuracy",
        "val_auprc",
    ]
    write_csv(run_dir / "metrics.csv", metrics_rows, fields)
    write_json(run_dir / "config.json", vars(args))
    semantic_event_count = len({event_id for event_id in semantic_gold})
    summary = {
        "run_dir": str(run_dir),
        "mode": args.mode,
        "model": args.model,
        "device": str(device),
        "train_events": len(train_rows),
        "val_events": len(val_rows),
        "train_semantic_events": len({row["event_id"] for row in train_rows if row["event_id"] in semantic_gold}),
        "val_semantic_events": len({row["event_id"] for row in val_rows if row["event_id"] in semantic_gold}),
        "semantic_gold_events_total": semantic_event_count,
        "best_val_loss": best_val_loss,
        "best_checkpoint": str(best_path),
        "semantic_loss_weight": args.semantic_loss_weight if args.mode == "semantic_aux" else 0.0,
        "event_weight_table": args.event_weight_table or "",
        "weighted_train_events": sum(1 for row in train_rows if event_weights.get(str(row.get("event_id", "")), 1.0) != 1.0),
        "expected_keyframes": args.expected_keyframes,
    }
    write_json(run_dir / "metrics.json", summary)
    report = "\n".join(
        [
            "# Semantic Multi-task ATL Training",
            "",
            f"- Run directory: `{run_dir}`",
            f"- Mode: `{args.mode}`",
            f"- Event model: `{args.model}`",
            f"- Device: `{device}`",
            f"- Train/val events: {len(train_rows)}/{len(val_rows)}",
            f"- Train/val semantic-gold events: {summary['train_semantic_events']}/{summary['val_semantic_events']}",
            f"- Best val loss: {best_val_loss:.6f}",
            f"- Event weight table: `{args.event_weight_table or ''}`",
            f"- Weighted train events: {summary['weighted_train_events']}",
            "",
            "## Boundary",
            "",
            f"- Inputs are fixed keyframe tensors with shape {args.expected_keyframes} x 720.",
            "- Event supervision uses alarm/safe labels from the event split.",
            "- Semantic auxiliary loss is applied only where human-confirmed beam labels exist.",
            "- This is a smoke protocol unless run with the full wrapper.",
            "",
        ]
    )
    write_text(Path("reports") / f"semantic_multitask_atl_train_{args.run_name}.md", report)
    print(f"Wrote {run_dir}")
    print(f"Wrote reports/semantic_multitask_atl_train_{args.run_name}.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
