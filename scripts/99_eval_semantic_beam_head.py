"""Evaluate a trained semantic beam head."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader

from next_phase_utils import LABELS, inum, markdown_table, read_jsonl, write_csv, write_text
from scripts98_support import (
    BeamCNN,
    BeamTransformer,
    SemanticBeamDataset,
    index_by_event,
    metrics_from_confusion,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate semantic beam head.")
    parser.add_argument("--run-dir", default="runs/semantic_beam_head_smoke")
    parser.add_argument("--gold", default="labels/gold_label_tasks_human_confirmed.jsonl")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--checkpoint", default="best.pt")
    parser.add_argument("--split", choices=["train", "val", "test"], default="test")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    parser.add_argument("--out-report", default="reports/semantic_beam_head_eval_report.md")
    return parser.parse_args()


def build_model(model_name: str, hidden: int, input_channels: int) -> nn.Module:
    if model_name == "transformer":
        return BeamTransformer(hidden, len(LABELS), input_channels=input_channels)
    return BeamCNN(hidden, len(LABELS), input_channels=input_channels)


def per_class_rows(confusion: List[List[int]]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for idx, label in enumerate(LABELS):
        tp = confusion[idx][idx]
        support = sum(confusion[idx])
        predicted = sum(confusion[row][idx] for row in range(len(LABELS)))
        fp = predicted - tp
        fn = support - tp
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        iou = tp / (tp + fp + fn) if (tp + fp + fn) else 0.0
        rows.append(
            {
                "label": label,
                "support": support,
                "predicted": predicted,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "iou": iou,
            }
        )
    return rows


def confusion_rows(confusion: List[List[int]]) -> List[Dict[str, object]]:
    rows = []
    for idx, label in enumerate(LABELS):
        row: Dict[str, object] = {"gold_label": label}
        for pred_idx, pred_label in enumerate(LABELS):
            row[f"pred_{pred_label}"] = confusion[idx][pred_idx]
        row["support"] = sum(confusion[idx])
        rows.append(row)
    return rows


def task_metrics(model: nn.Module, dataset: SemanticBeamDataset, device: torch.device) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    model.eval()
    with torch.no_grad():
        for idx, row in enumerate(dataset.rows):
            x, y = dataset[idx]
            logits = model(x.unsqueeze(0).to(device))
            pred = logits.argmax(dim=1).cpu().numpy()[0]
            truth = y.numpy()
            correct = int((pred == truth).sum())
            rows.append(
                {
                    "task_id": row.get("task_id", ""),
                    "event_id": row.get("event_id", ""),
                    "class_label": row.get("class_label", ""),
                    "keyframe_idx": row.get("keyframe_idx", ""),
                    "beam_accuracy": correct / len(truth),
                    "mismatch_count": int(len(truth) - correct),
                }
            )
    return rows


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    checkpoint_path = run_dir / args.checkpoint
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    train_args = checkpoint.get("args", {})
    splits = checkpoint.get("splits", {})
    model_name = str(train_args.get("model", "cnn"))
    hidden = int(train_args.get("hidden", 64))
    use_position = not bool(train_args.get("no_position_channel", False))
    input_channels = 2 if use_position else 1
    device = torch.device("cuda" if args.device == "auto" and torch.cuda.is_available() else args.device)
    if args.device == "auto" and not torch.cuda.is_available():
        device = torch.device("cpu")
    model = build_model(model_name, hidden, input_channels).to(device)
    model.load_state_dict(checkpoint["model_state"])
    gold_rows = read_jsonl(Path(args.gold))
    tensor_paths = index_by_event(Path(args.index))
    event_ids = splits.get(args.split, [])
    dataset = SemanticBeamDataset(gold_rows, tensor_paths, event_ids, use_position=use_position)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
    confusion = [[0 for _ in LABELS] for _ in LABELS]
    model.eval()
    with torch.no_grad():
        for x, y in loader:
            logits = model(x.to(device))
            pred = logits.argmax(dim=1).cpu().numpy()
            truth = y.numpy()
            for gold, guess in zip(truth.reshape(-1), pred.reshape(-1)):
                confusion[int(gold)][int(guess)] += 1
    metrics = metrics_from_confusion(confusion)
    class_rows = per_class_rows(confusion)
    task_rows = task_metrics(model, dataset, device)
    fields = ["label", "support", "predicted", "precision", "recall", "f1", "iou"]
    metrics_path = Path("reports/tables/table_semantic_beam_head_metrics.csv")
    confusion_path = Path("reports/tables/table_semantic_beam_head_confusion.csv")
    task_path = run_dir / f"{args.split}_task_metrics.csv"
    write_csv(metrics_path, class_rows, fields)
    write_csv(confusion_path, confusion_rows(confusion), ["gold_label"] + [f"pred_{label}" for label in LABELS] + ["support"])
    write_csv(task_path, task_rows, ["task_id", "event_id", "class_label", "keyframe_idx", "beam_accuracy", "mismatch_count"])
    report = "\n".join(
        [
            "# Semantic Beam Head Evaluation",
            "",
            f"- Run directory: `{run_dir}`",
            f"- Checkpoint: `{checkpoint_path}`",
            f"- Split: `{args.split}`",
            f"- Model: `{model_name}`",
            f"- Position channel: {use_position}",
            f"- Events: {len(event_ids)}",
            f"- Tasks: {len(dataset)}",
            f"- Accuracy: {metrics['accuracy']:.4f}",
            f"- Macro F1: {metrics['macro_f1']:.4f}",
            f"- Mean IoU: {metrics['mean_iou']:.4f}",
            "",
            "## Per-class Metrics",
            "",
            markdown_table(
                ["label", "support", "precision", "recall", "f1", "iou"],
                [
                    (
                        row["label"],
                        row["support"],
                        f"{float(row['precision']):.4f}",
                        f"{float(row['recall']):.4f}",
                        f"{float(row['f1']):.4f}",
                        f"{float(row['iou']):.4f}",
                    )
                    for row in class_rows
                ],
            ),
            "",
            "## Boundary",
            "",
            "- Evaluation uses event-level held-out split from the training run.",
            "- Metrics are beam-level semantics for single-line LiDAR profiles.",
            "- This is not an ATL alarm/safe event-classification result.",
            "",
        ]
    )
    write_text(Path(args.out_report), report)
    summary = {"split": args.split, **metrics, "tasks": len(dataset), "events": len(event_ids)}
    (run_dir / f"{args.split}_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {args.out_report}")
    print(f"Wrote {metrics_path}")
    print(f"Wrote {confusion_path}")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Macro F1: {metrics['macro_f1']:.4f}")
    print(f"Mean IoU: {metrics['mean_iou']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
