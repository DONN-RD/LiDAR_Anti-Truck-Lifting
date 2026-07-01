"""Generate training-only physics-style counterfactual keyframe tensors."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Dict, List

import numpy as np

from next_phase_utils import load_simple_yaml, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate training-only ATL counterfactual keyframe tensors.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--pseudo", default="labels/pseudo_labels.jsonl")
    parser.add_argument("--out", default="processed/synthetic_counterfactuals_smoke")
    parser.add_argument("--limit-events", type=int, default=None)
    parser.add_argument("--variants-per-event", type=int, default=2)
    parser.add_argument("--seed", type=int, default=17)
    return parser.parse_args()


def stable_id(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def make_variant(x: np.ndarray, variant_idx: int, rng: np.random.Generator) -> np.ndarray:
    y = np.array(x, dtype=np.float32, copy=True)
    shift = [2, -3, 5, -6][variant_idx % 4]
    y = np.roll(y, shift=shift, axis=1)
    if shift > 0:
        y[:, :shift] = 0
    elif shift < 0:
        y[:, shift:] = 0
    scale = 1.0 + [0.04, -0.05, 0.08, -0.08][variant_idx % 4]
    y *= scale
    center = 360 + [0, -45, 45, 80][variant_idx % 4]
    width = 8 + 4 * (variant_idx % 3)
    start = max(0, center - width)
    end = min(y.shape[1], center + width)
    y[:, start:end] *= 0.25
    noise = rng.normal(0.0, 0.0025, size=y.shape).astype(np.float32)
    y = np.clip(y + noise, 0.0, 1.0)
    return y.astype(np.float32)


def main() -> int:
    args = parse_args()
    load_simple_yaml(Path(args.config))
    rows = read_csv(Path(args.index))
    if args.limit_events is not None:
        alarm_rows = [row for row in rows if row.get("class_label") == "alarm"]
        safe_rows = [row for row in rows if row.get("class_label") == "safe"]
        half = max(1, args.limit_events // 2)
        rows = alarm_rows[:half] + safe_rows[: max(0, args.limit_events - half)]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_rows: List[Dict[str, object]] = []
    rng = np.random.default_rng(args.seed)
    for row in rows:
        source_path = Path(str(row.get("keyframe_tensor_path", "")))
        if not source_path.exists():
            continue
        data = np.load(source_path, allow_pickle=True)
        x = np.asarray(data["x"], dtype=np.float32)
        for variant_idx in range(max(1, args.variants_per_event)):
            synthetic_id = f"cf_{stable_id(str(row.get('event_id')) + ':' + str(variant_idx))}"
            out_path = out_dir / f"{synthetic_id}.npz"
            y = make_variant(x, variant_idx, rng)
            np.savez_compressed(
                out_path,
                x=y,
                source_event_id=str(row.get("event_id", "")),
                class_label=str(row.get("class_label", "")),
                label_id=int(float(row.get("label_id", 0))),
                source_keyframe_tensor_path=str(source_path),
                generation_method="physics_counterfactual_shift_gap_noise",
                training_only=True,
                variant_idx=variant_idx,
            )
            manifest_rows.append(
                {
                    "synthetic_id": synthetic_id,
                    "synthetic_path": str(out_path),
                    "source_event_id": row.get("event_id", ""),
                    "class_label": row.get("class_label", ""),
                    "label_id": row.get("label_id", ""),
                    "source_keyframe_tensor_path": str(source_path),
                    "generation_method": "physics_counterfactual_shift_gap_noise",
                    "training_only": "yes",
                    "variant_idx": variant_idx,
                }
            )
    manifest_path = out_dir / "manifest.csv"
    write_csv(
        manifest_path,
        manifest_rows,
        [
            "synthetic_id",
            "synthetic_path",
            "source_event_id",
            "class_label",
            "label_id",
            "source_keyframe_tensor_path",
            "generation_method",
            "training_only",
            "variant_idx",
        ],
    )
    report = "\n".join(
        [
            "# Physics Counterfactual Generation",
            "",
            f"- Output directory: `{out_dir}`",
            f"- Source events read: {len(rows)}",
            f"- Synthetic tensors written: {len(manifest_rows)}",
            f"- Variants per event: {max(1, args.variants_per_event)}",
            "- Boundary: synthetic tensors are training-only and must not be used in validation or test evidence.",
            "- Transformations: small beam shifts, localized gap attenuation, scale perturbation, and weak Gaussian noise.",
            "",
        ]
    )
    write_text(Path("reports/counterfactual_generation_report.md"), report)
    print(f"Wrote {manifest_path}")
    print("Wrote reports/counterfactual_generation_report.md")
    print(f"Synthetic tensors: {len(manifest_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
