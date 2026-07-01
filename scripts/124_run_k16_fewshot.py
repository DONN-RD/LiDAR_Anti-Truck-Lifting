"""Run K16 few-shot saliency-k8 experiments."""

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
    parser = argparse.ArgumentParser(description="Train/evaluate K16 few-shot variants.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k16_smoke.yaml")
    parser.add_argument("--split-json", required=True)
    parser.add_argument("--run-prefix", default="k16_fewshot")
    parser.add_argument("--keyframe-variant", default="saliency_k8")
    parser.add_argument("--keyframe-index", default="processed/ablation_indices/atl_keyframe_index_saliency_k8.csv")
    parser.add_argument("--gold", default=None)
    parser.add_argument("--expected-keyframes", type=int, default=8)
    parser.add_argument("--fold-limit", type=int, default=None)
    return parser.parse_args()


def run_command(cmd: List[str]) -> None:
    print("RUN " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def str_list(config: Dict[str, object], key: str, default: List[str]) -> List[str]:
    raw = config.get(key, default)
    if isinstance(raw, list):
        return [str(item) for item in raw]
    return [item.strip() for item in str(raw).split(",") if item.strip()]


def optional_arg(cmd: List[str], name: str, value: object) -> None:
    if value is not None and value != "":
        cmd.extend([name, str(value)])


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    config = read_yaml(args.config)
    manifest = read_json(args.split_json)
    if not manifest.get("folds"):
        raise RuntimeError(f"No folds found in {args.split_json}")

    models = str_list(config, "model_list", ["tcn"])
    modes = str_list(config, "mode_list", ["event_only"])
    gold = str(args.gold or paths.get("human_semantic_labels", "labels/gold_label_tasks_human_confirmed.jsonl"))
    fold_limit = args.fold_limit if args.fold_limit is not None else config.get("fold_limit")

    for mode in modes:
        if mode not in {"event_only", "semantic_aux"}:
            raise RuntimeError(f"Unsupported K16 mode: {mode}")
        semantic_weight = 0.0 if mode == "event_only" else float(config.get("semantic_aux_weight", 0.2))
        for model in models:
            if model not in {"cnn", "tcn", "transformer"}:
                raise RuntimeError(f"Unsupported K16 model: {model}")
            print(f"==== K16 mode={mode} model={model} split={args.split_json} ====", flush=True)
            cmd = [
                sys.executable,
                "-u",
                "scripts/81_train_saliency_loao.py",
                "--paths",
                args.paths,
                "--config",
                args.config,
                "--split-json",
                args.split_json,
                "--model",
                model,
                "--mode",
                mode,
                "--run-prefix",
                f"{args.run_prefix}_{args.keyframe_variant}_{mode}",
                "--keyframe-index",
                args.keyframe_index,
                "--gold",
                gold,
                "--semantic-loss-weight",
                str(semantic_weight),
                "--max-keyframes",
                str(args.expected_keyframes),
            ]
            optional_arg(cmd, "--fold-limit", fold_limit)
            run_command(cmd)

    append_status(
        "K16 few-shot training completed: "
        f"split_json={args.split_json}, modes={','.join(modes)}, models={','.join(models)}"
    )
    print("K16 few-shot training completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
