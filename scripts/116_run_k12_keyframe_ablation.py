"""Run K12 keyframe ablation training/evaluation variants."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, read_csv, read_json, read_yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train/evaluate K12 keyframe ablation variants.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k12_smoke.yaml")
    parser.add_argument("--manifest", default="processed/ablation_indices/k12_keyframe_ablation_manifest.csv")
    parser.add_argument("--split-json", required=True)
    parser.add_argument("--model", choices=["cnn", "tcn", "transformer"], default="tcn")
    parser.add_argument("--mode", choices=["semantic_aux", "event_only"], default="semantic_aux")
    parser.add_argument("--run-prefix", default="k12_keyframe_ablation")
    parser.add_argument("--variants", default=None, help="Comma-separated variant filter.")
    parser.add_argument("--fold-limit", type=int, default=None)
    return parser.parse_args()


def run_command(cmd: List[str]) -> None:
    print("RUN " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def parse_variants(value: str | None, config: Dict[str, object]) -> List[str]:
    if value:
        return [item.strip() for item in value.split(",") if item.strip()]
    raw = config.get("k12_keyframe_variants", [])
    if isinstance(raw, list):
        return [str(item) for item in raw]
    return [item.strip() for item in str(raw).split(",") if item.strip()]


def main() -> int:
    args = parse_args()
    read_yaml(args.paths)
    config = read_yaml(args.config)
    read_json(args.split_json)
    manifest_rows = read_csv(args.manifest)
    if not manifest_rows:
        raise RuntimeError(f"No K12 manifest rows found: {args.manifest}")
    variants = parse_variants(args.variants, config)
    variant_rows = {row["variant"]: row for row in manifest_rows if row.get("variant")}
    missing = [variant for variant in variants if variant not in variant_rows]
    if missing:
        raise RuntimeError(f"K12 variants missing from manifest: {','.join(missing)}")
    fold_limit = args.fold_limit if args.fold_limit is not None else config.get("fold_limit")

    for variant in variants:
        row = variant_rows[variant]
        print(f"==== K12 variant={variant} model={args.model} keyframes={row.get('keyframes')} ====", flush=True)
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
            args.mode,
            "--run-prefix",
            f"{args.run_prefix}_{variant}",
            "--keyframe-index",
            str(row["index_path"]),
            "--max-keyframes",
            str(row["keyframes"]),
        ]
        if fold_limit is not None and fold_limit != "":
            cmd.extend(["--fold-limit", str(fold_limit)])
        run_command(cmd)

    append_status(
        "K12 keyframe ablation training completed: "
        f"model={args.model}, variants={','.join(variants)}, split={args.split_json}"
    )
    print("K12 keyframe ablation training completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
