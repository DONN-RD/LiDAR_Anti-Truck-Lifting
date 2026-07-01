"""Run K13 semantic auxiliary ablation experiments."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, read_csv, read_json, read_yaml


DEFAULT_VARIANTS = ["event_only", "human_semantic_aux", "shuffled_semantic_aux"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train/evaluate K13 semantic auxiliary ablation variants.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k13_smoke.yaml")
    parser.add_argument("--manifest", default="processed/ablation_indices/k12_keyframe_ablation_manifest.csv")
    parser.add_argument("--split-json", required=True)
    parser.add_argument("--keyframe-variant", default="saliency_k8")
    parser.add_argument("--expected-keyframes", type=int, default=None)
    parser.add_argument("--model", choices=["cnn", "tcn", "transformer"], default="tcn")
    parser.add_argument("--run-prefix", default="k13_semantic_aux_ablation")
    parser.add_argument("--variants", default=None)
    parser.add_argument("--human-gold", default=None)
    parser.add_argument("--shuffled-gold", default="labels/k13_gold_label_tasks_shuffled_event_seed0.jsonl")
    parser.add_argument("--fold-limit", type=int, default=None)
    return parser.parse_args()


def run_command(cmd: List[str]) -> None:
    print("RUN " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def parse_variants(value: str | None, config: Dict[str, object]) -> List[str]:
    if value:
        return [item.strip() for item in value.split(",") if item.strip()]
    raw = config.get("k13_semantic_variants", DEFAULT_VARIANTS)
    if isinstance(raw, list):
        values = [str(item) for item in raw]
    else:
        values = [item.strip() for item in str(raw).split(",") if item.strip()]
    aliases = {
        "semantic_aux": "human_semantic_aux",
        "pseudo_semantic_aux": "human_semantic_aux",
    }
    out: List[str] = []
    for value in values:
        mapped = aliases.get(value, value)
        if mapped in DEFAULT_VARIANTS and mapped not in out:
            out.append(mapped)
    return out or list(DEFAULT_VARIANTS)


def manifest_row(path: str, variant: str) -> Dict[str, str]:
    for row in read_csv(path):
        if row.get("variant") == variant:
            return row
    raise RuntimeError(f"Variant {variant} not found in {path}")


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    config = read_yaml(args.config)
    split_manifest = read_json(args.split_json)
    seed = int(split_manifest.get("seed", 0))
    row = manifest_row(args.manifest, args.keyframe_variant)
    variants = parse_variants(args.variants, config)
    fold_limit = args.fold_limit if args.fold_limit is not None else config.get("fold_limit")
    expected_keyframes = int(args.expected_keyframes or row.get("keyframes", 8))
    human_gold = str(args.human_gold or paths.get("human_semantic_labels", "labels/gold_label_tasks_human_confirmed.jsonl"))

    for variant in variants:
        if variant == "event_only":
            mode = "event_only"
            gold = human_gold
            semantic_weight = 0.0
        elif variant == "human_semantic_aux":
            mode = "semantic_aux"
            gold = human_gold
            semantic_weight = float(config.get("semantic_aux_weight", 0.2))
        elif variant == "shuffled_semantic_aux":
            mode = "semantic_aux"
            gold = args.shuffled_gold
            semantic_weight = float(config.get("semantic_aux_weight", 0.2))
        else:
            raise RuntimeError(f"Unsupported K13 variant: {variant}")
        print(f"==== K13 variant={variant} keyframe={args.keyframe_variant} model={args.model} ====", flush=True)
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
            args.model,
            "--mode",
            mode,
            "--run-prefix",
            f"{args.run_prefix}_{args.keyframe_variant}_{variant}",
            "--keyframe-index",
            str(row["index_path"]),
            "--gold",
            gold,
            "--semantic-loss-weight",
            str(semantic_weight),
            "--max-keyframes",
            str(expected_keyframes),
        ]
        if fold_limit is not None and fold_limit != "":
            cmd.extend(["--fold-limit", str(fold_limit)])
        run_command(cmd)
    append_status(
        "K13 semantic auxiliary ablation training completed: "
        f"keyframe={args.keyframe_variant}, model={args.model}, seed={seed}, variants={','.join(variants)}"
    )
    print("K13 semantic auxiliary ablation training completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
