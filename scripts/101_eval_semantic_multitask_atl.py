"""Evaluate semantic-aware ATL multi-task runs."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
import torch
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.eval_metrics import compute_binary_metrics
from next_phase_utils import LABELS, write_csv, write_text


def load_train_module():
    path = Path(__file__).with_name("100_train_semantic_multitask_atl.py")
    spec = importlib.util.spec_from_file_location("semantic_multitask_train", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


train_mod = load_train_module()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate semantic-aware ATL multi-task model.")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--split", default="test", choices=["train", "val", "test"])
    parser.add_argument("--split-file", default=None)
    parser.add_argument("--index", default=None)
    parser.add_argument("--gold", default=None)
    parser.add_argument("--checkpoint", default="best.pt")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    return parser.parse_args()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def device_from_arg(value: str) -> torch.device:
    if value == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(value)


def confusion_from_arrays(truth: np.ndarray, pred: np.ndarray) -> List[List[int]]:
    confusion = [[0 for _ in LABELS] for _ in LABELS]
    for gold, guess in zip(truth.reshape(-1), pred.reshape(-1)):
        confusion[int(gold)][int(guess)] += 1
    return confusion


def add_confusion(total: List[List[int]], part: List[List[int]]) -> None:
    for row_idx in range(len(LABELS)):
        for col_idx in range(len(LABELS)):
            total[row_idx][col_idx] += part[row_idx][col_idx]


def metrics_from_confusion(confusion: Sequence[Sequence[int]]) -> Dict[str, object]:
    total = sum(sum(row) for row in confusion)
    correct = sum(confusion[idx][idx] for idx in range(len(LABELS)))
    rows: List[Dict[str, object]] = []
    f1s: List[float] = []
    ious: List[float] = []
    for idx, label in enumerate(LABELS):
        tp = int(confusion[idx][idx])
        support = int(sum(confusion[idx]))
        predicted = int(sum(confusion[row][idx] for row in range(len(LABELS))))
        fp = predicted - tp
        fn = support - tp
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        iou = tp / (tp + fp + fn) if (tp + fp + fn) else 0.0
        f1s.append(f1)
        ious.append(iou)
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
    return {
        "accuracy": correct / total if total else None,
        "macro_f1": sum(f1s) / len(f1s) if f1s else None,
        "mean_iou": sum(ious) / len(ious) if ious else None,
        "per_class": rows,
    }


def fmt_metric(value: object) -> str:
    if value is None or value == "":
        return ""
    return f"{float(value):.4f}"


def markdown_metrics(metrics: Dict[str, object]) -> List[str]:
    return [
        f"- Threshold: {float(metrics.get('threshold', 0.5)):.3f}",
        f"- Alarm recall: {fmt_metric(metrics.get('alarm_recall'))}",
        f"- Safe false alarm rate: {fmt_metric(metrics.get('safe_false_alarm_rate'))}",
        f"- Balanced accuracy: {fmt_metric(metrics.get('balanced_accuracy'))}",
        f"- F1: {fmt_metric(metrics.get('f1'))}",
        f"- AUROC: {fmt_metric(metrics.get('auroc'))}",
        f"- AUPRC: {fmt_metric(metrics.get('auprc'))}",
        f"- Confusion TP/FP/TN/FN: {metrics.get('tp')}/{metrics.get('fp')}/{metrics.get('tn')}/{metrics.get('fn')}",
    ]


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir)
    checkpoint_path = run_dir / args.checkpoint
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    ckpt_args = dict(checkpoint.get("args", {}))
    split_file = Path(args.split_file or ckpt_args.get("split", "processed/splits/seed0_split.csv"))
    index_path = Path(args.index or ckpt_args.get("index", "processed/atl_keyframe_index.csv"))
    gold_path = Path(args.gold or ckpt_args.get("gold", "labels/gold_label_tasks_human_confirmed.jsonl"))
    rows = train_mod.load_split_rows(split_file, index_path)
    eval_rows = [row for row in rows if row.get("split") == args.split]
    semantic_gold = train_mod.load_semantic_gold(gold_path)
    expected_keyframes = int(ckpt_args.get("expected_keyframes", 5))
    dataset = train_mod.KeyframeMultiTaskDataset(eval_rows, semantic_gold, expected_keyframes)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, collate_fn=train_mod.collate)

    device = device_from_arg(args.device)
    model = train_mod.SemanticAwareATLModel(
        ckpt_args.get("mode", "semantic_aux"),
        ckpt_args.get("model", "cnn"),
        int(ckpt_args.get("hidden", 64)),
        int(ckpt_args.get("latent", 128)),
    ).to(device)
    model.load_state_dict(checkpoint["model"])
    model.eval()

    pred_rows: List[Dict[str, object]] = []
    confusion = [[0 for _ in LABELS] for _ in LABELS]
    semantic_frames = 0
    with torch.no_grad():
        for batch in loader:
            x = batch["x"].to(device)
            y = batch["y"].to(device)
            y_sem = batch["y_sem"]
            sem_mask = batch["sem_mask"].bool()
            event_logits, semantic_logits = model(x)
            scores = torch.sigmoid(event_logits).cpu().numpy()
            labels = y.cpu().numpy()
            for idx, score in enumerate(scores):
                pred_rows.append(
                    {
                        "event_id": batch["event_id"][idx],
                        "split": batch["split"][idx],
                        "class_label": batch["class_label"][idx],
                        "label_id": int(labels[idx]),
                        "score": float(score),
                        "prediction": int(float(score) >= 0.5),
                        "has_semantics": bool(batch["has_semantics"][idx]),
                        "keyframe_tensor_path": batch["keyframe_tensor_path"][idx],
                    }
                )
            if semantic_logits is not None and bool(sem_mask.any()):
                sem_pred = semantic_logits.cpu().argmax(dim=2).numpy()
                truth = y_sem.numpy()
                mask = sem_mask.numpy()
                add_confusion(confusion, confusion_from_arrays(truth[mask], sem_pred[mask]))
                semantic_frames += int(mask.sum())

    all_metrics = compute_binary_metrics(
        [int(row["label_id"]) for row in pred_rows],
        [float(row["score"]) for row in pred_rows],
        0.5,
    )
    semantic_event_rows = [row for row in pred_rows if row["has_semantics"]]
    semantic_event_metrics = compute_binary_metrics(
        [int(row["label_id"]) for row in semantic_event_rows],
        [float(row["score"]) for row in semantic_event_rows],
        0.5,
    ) if semantic_event_rows else {}
    semantic_metrics = metrics_from_confusion(confusion) if semantic_frames else {
        "accuracy": None,
        "macro_f1": None,
        "mean_iou": None,
        "per_class": [],
    }

    write_csv(
        run_dir / f"{args.split}_predictions.csv",
        pred_rows,
        ["event_id", "split", "class_label", "label_id", "score", "prediction", "has_semantics", "keyframe_tensor_path"],
    )
    write_csv(
        run_dir / f"{args.split}_semantic_metrics.csv",
        semantic_metrics["per_class"],
        ["label", "support", "predicted", "precision", "recall", "f1", "iou"],
    )
    confusion_rows = []
    for idx, label in enumerate(LABELS):
        row = {"gold_label": label, "support": sum(confusion[idx])}
        for pred_idx, pred_label in enumerate(LABELS):
            row[f"pred_{pred_label}"] = confusion[idx][pred_idx]
        confusion_rows.append(row)
    write_csv(
        run_dir / f"{args.split}_semantic_confusion.csv",
        confusion_rows,
        ["gold_label"] + [f"pred_{label}" for label in LABELS] + ["support"],
    )

    summary = {
        "run_dir": str(run_dir),
        "checkpoint": str(checkpoint_path),
        "split": args.split,
        "mode": ckpt_args.get("mode", ""),
        "model": ckpt_args.get("model", ""),
        "events": len(pred_rows),
        "semantic_gold_events": len(semantic_event_rows),
        "semantic_gold_keyframes": semantic_frames,
        "event_metrics_all": all_metrics,
        "event_metrics_semantic_subset": semantic_event_metrics,
        "semantic_metrics": {
            "accuracy": semantic_metrics["accuracy"],
            "macro_f1": semantic_metrics["macro_f1"],
            "mean_iou": semantic_metrics["mean_iou"],
        },
        "expected_keyframes": expected_keyframes,
    }
    write_json(run_dir / f"{args.split}_metrics.json", summary)

    table_rows = [
        {
            "run_name": run_dir.name,
            "mode": ckpt_args.get("mode", ""),
            "model": ckpt_args.get("model", ""),
            "scope": "all_events",
            "events": len(pred_rows),
            "alarm_recall": all_metrics.get("alarm_recall"),
            "safe_false_alarm_rate": all_metrics.get("safe_false_alarm_rate"),
            "balanced_accuracy": all_metrics.get("balanced_accuracy"),
            "auprc": all_metrics.get("auprc"),
        },
        {
            "run_name": run_dir.name,
            "mode": ckpt_args.get("mode", ""),
            "model": ckpt_args.get("model", ""),
            "scope": "semantic_gold_events",
            "events": len(semantic_event_rows),
            "alarm_recall": semantic_event_metrics.get("alarm_recall", ""),
            "safe_false_alarm_rate": semantic_event_metrics.get("safe_false_alarm_rate", ""),
            "balanced_accuracy": semantic_event_metrics.get("balanced_accuracy", ""),
            "auprc": semantic_event_metrics.get("auprc", ""),
        },
        {
            "run_name": run_dir.name,
            "mode": ckpt_args.get("mode", ""),
            "model": ckpt_args.get("model", ""),
            "scope": "beam_semantics",
            "events": semantic_frames,
            "alarm_recall": "",
            "safe_false_alarm_rate": "",
            "balanced_accuracy": semantic_metrics["macro_f1"] if semantic_metrics["macro_f1"] is not None else "",
            "auprc": semantic_metrics["mean_iou"] if semantic_metrics["mean_iou"] is not None else "",
        },
    ]
    table_path = Path("reports/tables") / f"table_semantic_multitask_atl_metrics_{run_dir.name}.csv"
    write_csv(
        table_path,
        table_rows,
        ["run_name", "mode", "model", "scope", "events", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy", "auprc"],
    )

    semantic_event_metric_lines = (
        markdown_metrics(semantic_event_metrics)
        if semantic_event_metrics
        else ["- No semantic-gold events in this split."]
    )
    lines = [
        "# Semantic Multi-task ATL Evaluation",
        "",
        f"- Run directory: `{run_dir}`",
        f"- Checkpoint: `{checkpoint_path}`",
        f"- Split: `{args.split}`",
        f"- Mode: `{ckpt_args.get('mode', '')}`",
        f"- Event model: `{ckpt_args.get('model', '')}`",
        f"- Expected keyframes: {expected_keyframes}",
        f"- Test events: {len(pred_rows)}",
        f"- Test semantic-gold events: {len(semantic_event_rows)}",
        "",
        "## Event Metrics: All Test Events",
        "",
        *markdown_metrics(all_metrics),
        "",
        "## Event Metrics: Semantic-Gold Test Subset",
        "",
        *semantic_event_metric_lines,
        "",
        "## Beam-Level Semantic Auxiliary Head",
        "",
        f"- Semantic gold keyframes evaluated: {semantic_frames}",
        f"- Accuracy: {fmt_metric(semantic_metrics['accuracy'])}",
        f"- Macro F1: {fmt_metric(semantic_metrics['macro_f1'])}",
        f"- Mean IoU: {fmt_metric(semantic_metrics['mean_iou'])}",
        "",
        "## Boundary",
        "",
        "- This is event-level ATL classification with optional beam-level auxiliary supervision.",
        "- Beam semantic metrics are single-line LiDAR profile labels, not 3D instance segmentation.",
        "- The semantic-gold subset covers only confirmed keyframes, so all-event and semantic-subset metrics are reported separately.",
        "",
    ]
    report_path = Path("reports") / f"semantic_multitask_atl_eval_{run_dir.name}.md"
    write_text(report_path, "\n".join(lines))
    print(f"Wrote {run_dir / f'{args.split}_metrics.json'}")
    print(f"Wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
