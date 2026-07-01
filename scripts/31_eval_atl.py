"""Evaluate an ATL event detector run."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List

import torch
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.data.atl_dataset import ATLEventDataset
from atl_lidar.eval_metrics import compute_binary_metrics
from atl_lidar.models.event_heads import ATLEventModel
from scripts30_support import collate, load_simple_yaml, write_csv


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate an ATL event-level detector.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--run-dir", required=True, help="Run directory containing best.pt.")
    parser.add_argument("--split", default=None, help="Split CSV/JSON. Default from run args or seed0 smoke.")
    parser.add_argument("--checkpoint", default="best.pt", help="Checkpoint filename.")
    parser.add_argument("--batch-size", type=int, default=16, help="Eval batch size.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    run_dir = Path(args.run_dir)
    run_args = json.loads((run_dir / "args.json").read_text(encoding="utf-8"))
    seed = int(run_args.get("seed", 0))
    split_path = Path(args.split) if args.split else Path(run_args.get("split") or Path(paths["processed_dir"]) / "splits" / f"seed{seed}_smoke.json")
    model_name = run_args.get("model", "cnn_tcn")
    window_len = int(run_args.get("window_len", 32))

    dataset = ATLEventDataset(split_path, split=None, window_len=window_len)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=0, collate_fn=collate)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = ATLEventModel(model_name).to(device)
    checkpoint = torch.load(run_dir / args.checkpoint, map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["model"])
    model.eval()

    prediction_rows: List[Dict[str, str]] = []
    with torch.no_grad():
        for batch in loader:
            x = batch["x"].to(device)
            heights = batch["heights"].to(device)
            logits = model(x, heights)
            scores = torch.sigmoid(logits).detach().cpu().numpy()
            labels = batch["y"].detach().cpu().numpy()
            for idx, score in enumerate(scores):
                prediction_rows.append(
                    {
                        "event_id": batch["event_id"][idx],
                        "split": batch["split"][idx],
                        "class_label": batch["class_label"][idx],
                        "label_id": str(int(labels[idx])),
                        "score": f"{float(score):.6f}",
                        "prediction": str(int(score >= 0.5)),
                        "tensor_path": batch["tensor_path"][idx],
                    }
                )

    eval_rows = [row for row in prediction_rows if row["split"] == "test"] or prediction_rows
    metrics = compute_binary_metrics(
        [int(row["label_id"]) for row in eval_rows],
        [float(row["score"]) for row in eval_rows],
        0.5,
    )
    metrics.update({"device": str(device), "checkpoint": str(run_dir / args.checkpoint), "eval_rows": len(eval_rows)})
    write_csv(
        run_dir / "predictions.csv",
        prediction_rows,
        ["event_id", "split", "class_label", "label_id", "score", "prediction", "tensor_path"],
    )
    write_csv(
        run_dir / "metrics.csv",
        [{key: value for key, value in metrics.items()}],
        list(metrics.keys()),
    )
    write_csv(
        run_dir / "confusion_matrix.csv",
        [
            {"actual": "alarm", "pred_alarm": metrics["tp"], "pred_safe": metrics["fn"]},
            {"actual": "safe", "pred_alarm": metrics["fp"], "pred_safe": metrics["tn"]},
        ],
        ["actual", "pred_alarm", "pred_safe"],
    )
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote predictions and metrics to: {run_dir}")
    print(
        "alarm_recall="
        f"{metrics['alarm_recall']} safe_false_alarm_rate={metrics['safe_false_alarm_rate']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
