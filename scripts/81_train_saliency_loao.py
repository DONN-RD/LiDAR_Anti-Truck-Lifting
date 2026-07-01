"""Run LOAO training by delegating to existing semantic multitask trainers."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, read_json, read_yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train LOAO folds with a selected keyframe index.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k11_smoke.yaml")
    parser.add_argument("--split-json", required=True)
    parser.add_argument("--model", choices=["cnn", "tcn", "transformer"], default="tcn")
    parser.add_argument("--mode", choices=["semantic_aux", "event_only"], default="semantic_aux")
    parser.add_argument("--run-prefix", default="k11_saliency_loao")
    parser.add_argument("--fold-limit", type=int, default=None)
    parser.add_argument("--keyframe-index", default=None)
    parser.add_argument("--gold", default=None)
    parser.add_argument("--semantic-loss-weight", type=float, default=None)
    parser.add_argument("--max-keyframes", type=int, default=None, help="Expected keyframes per event tensor.")
    return parser.parse_args()


def run_command(cmd: List[str]) -> None:
    print("RUN " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def optional_arg(cmd: List[str], name: str, value: object) -> None:
    if value is not None and value != "":
        cmd.extend([name, str(value)])


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    config = read_yaml(args.config)
    manifest = read_json(args.split_json)
    folds = list(manifest.get("folds", []))
    if args.fold_limit is not None:
        folds = folds[: args.fold_limit]
    seed = int(manifest.get("seed", 0))
    if not folds:
        raise RuntimeError(f"No folds in {args.split_json}")

    index_path = str(args.keyframe_index or paths.get("saliency_keyframe_index", "processed/atl_keyframe_index_saliency.csv"))
    gold_path = str(args.gold or paths.get("human_semantic_labels", "labels/gold_label_tasks_human_confirmed.jsonl"))
    epochs = int(config.get("epochs", 1))
    max_steps = config.get("max_steps")
    batch_size = int(config.get("batch_size", 4))
    lr = float(config.get("lr", 0.001))
    num_workers = int(config.get("num_workers", 0))
    semantic_weight = float(args.semantic_loss_weight if args.semantic_loss_weight is not None else config.get("semantic_aux_weight", 0.2))
    device = str(config.get("device", "auto"))
    expected_keyframes = int(args.max_keyframes or config.get("expected_keyframes", 5))

    for fold in folds:
        fold_id = str(fold.get("fold", "00"))
        run_name = f"{args.run_prefix}_{args.model}_seed{seed}_fold{fold_id}"
        split_path = str(fold["split_path"])
        print(f"==== LOAO {args.run_prefix} {args.model} seed={seed} fold={fold_id} heldout={fold.get('heldout_alarm')} ====", flush=True)
        train_cmd = [
            sys.executable,
            "-u",
            "scripts/100_train_semantic_multitask_atl.py",
            "--run-name",
            run_name,
            "--mode",
            args.mode,
            "--model",
            args.model,
            "--seed",
            str(seed),
            "--split",
            split_path,
            "--index",
            index_path,
            "--gold",
            gold_path,
            "--expected-keyframes",
            str(expected_keyframes),
            "--epochs",
            str(epochs),
            "--batch-size",
            str(batch_size),
            "--lr",
            str(lr),
            "--semantic-loss-weight",
            str(semantic_weight),
            "--num-workers",
            str(num_workers),
            "--device",
            device,
        ]
        optional_arg(train_cmd, "--max-steps", max_steps)
        run_command(train_cmd)
        for split in ["val", "test"]:
            eval_cmd = [
                sys.executable,
                "-u",
                "scripts/101_eval_semantic_multitask_atl.py",
                "--run-dir",
                str(Path("runs") / run_name),
                "--split",
                split,
                "--batch-size",
                str(max(batch_size, 16)),
                "--num-workers",
                str(num_workers),
                "--device",
                device,
            ]
            run_command(eval_cmd)
    append_status(f"LOAO training completed: prefix={args.run_prefix}, model={args.model}, seed={seed}, folds={len(folds)}")
    print("LOAO training completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
