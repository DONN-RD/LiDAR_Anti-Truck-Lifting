"""Generate K12 keyframe-ablation tensors and indices."""

from __future__ import annotations

import argparse
import csv
import hashlib
import random
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, markdown_table, read_yaml, write_csv, write_text


DEFAULT_VARIANTS = ["fixed_k5", "uniform_k5", "saliency_k5", "saliency_k8", "saliency_window_k12"]
HARD_ALARM = "alarm:portatl_alarm_0001"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create K12 keyframe ablation indices.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--config", default="configs/k12_k18_full.yaml")
    parser.add_argument("--base-index", default="processed/atl_index.csv")
    parser.add_argument("--out-dir", default="processed/ablation_indices")
    parser.add_argument("--tensor-root", default="processed/k12_keyframe_ablation_tensors")
    parser.add_argument("--variants", default=None, help="Comma-separated override, e.g. saliency_k5,saliency_k8.")
    parser.add_argument("--limit-events", type=int, default=None)
    parser.add_argument("--seed", type=int, default=0)
    return parser.parse_args()


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sanitize_event_id(event_id: str) -> str:
    digest = hashlib.sha1(event_id.encode("utf-8")).hexdigest()[:10]
    safe = "".join(ch if ch.isalnum() else "_" for ch in event_id)[:80]
    return f"{safe}_{digest}"


def event_seed(event_id: str, seed: int) -> int:
    digest = hashlib.sha1(event_id.encode("utf-8")).hexdigest()[:8]
    return int(digest, 16) + int(seed) * 1000003


def saliency_scores(x: np.ndarray) -> np.ndarray:
    frames = int(x.shape[0])
    if frames <= 1:
        return np.ones((max(frames, 1),), dtype=np.float32)
    temporal = np.abs(np.diff(x, axis=0)).mean(axis=1)
    temporal = np.concatenate([temporal[:1], temporal]).astype(np.float32)
    beam_grad = np.abs(np.diff(x, axis=1)).mean(axis=1).astype(np.float32)
    temporal_norm = temporal / max(float(np.percentile(temporal, 99)), 1e-9)
    grad_norm = beam_grad / max(float(np.percentile(beam_grad, 99)), 1e-9)
    return np.clip(0.7 * temporal_norm + 0.3 * grad_norm, 0.0, 10.0).astype(np.float32)


def keyframe_count(variant: str) -> int:
    if variant.endswith("_k12"):
        return 12
    if variant.endswith("_k8"):
        return 8
    return 5


def normalized_indices(frames: int, k: int, endpoints: bool = True) -> Tuple[List[int], List[float]]:
    if frames <= 0:
        return [0] * k, [0.0] * k
    if k == 1:
        return [0], [0.0]
    targets = np.linspace(0.0, 1.0, k) if endpoints else (np.arange(k, dtype=np.float32) + 0.5) / k
    indices = [int(round(float(value) * (frames - 1))) for value in targets]
    return [min(max(0, idx), frames - 1) for idx in indices], [float(value) for value in targets]


def saliency_binmax_indices(scores: np.ndarray, k: int) -> Tuple[List[int], List[float]]:
    frames = int(scores.shape[0])
    if frames <= 0:
        return [0] * k, [0.0] * k
    edges = np.linspace(0.0, 1.0, k + 1)
    centers = ((edges[:-1] + edges[1:]) / 2.0).tolist()
    selected: List[int] = []
    for start_frac, end_frac in zip(edges[:-1], edges[1:]):
        start = int(round(float(start_frac) * (frames - 1)))
        end = int(round(float(end_frac) * (frames - 1)))
        if end < start:
            start, end = end, start
        window = scores[start : end + 1]
        idx = start + int(np.argmax(window)) if window.size else start
        selected.append(min(max(0, idx), frames - 1))
    return selected, [float(value) for value in centers]


def dedupe_pad(indices: Sequence[int], scores: np.ndarray, frames: int, k: int) -> List[int]:
    valid: List[int] = []
    seen = set()
    for idx in indices:
        cur = min(max(0, int(idx)), max(0, frames - 1))
        if cur not in seen:
            seen.add(cur)
            valid.append(cur)
    if len(valid) > k:
        top = sorted(valid, key=lambda idx: float(scores[idx]), reverse=True)[:k]
        return sorted(top)
    if len(valid) < k:
        fill, _ = normalized_indices(frames, k, endpoints=True)
        for idx in fill:
            if idx not in seen:
                seen.add(idx)
                valid.append(idx)
            if len(valid) >= k:
                break
    if len(valid) < k and frames > 0:
        for idx in np.argsort(-scores).tolist():
            if int(idx) not in seen:
                seen.add(int(idx))
                valid.append(int(idx))
            if len(valid) >= k:
                break
    while len(valid) < k:
        valid.append(valid[-1] if valid else 0)
    return sorted(valid[:k])


def saliency_window_indices(scores: np.ndarray, k: int = 12, radius: int = 2, peaks: int = 3) -> Tuple[List[int], List[float]]:
    frames = int(scores.shape[0])
    if frames <= 0:
        return [0] * k, [0.0] * k
    min_sep = max(1, frames // max(4, peaks * 4))
    chosen_peaks: List[int] = []
    for idx in np.argsort(-scores).tolist():
        cur = int(idx)
        if all(abs(cur - prev) >= min_sep for prev in chosen_peaks):
            chosen_peaks.append(cur)
        if len(chosen_peaks) >= peaks:
            break
    if not chosen_peaks:
        chosen_peaks = [int(np.argmax(scores))]
    proposed: List[int] = []
    for peak in chosen_peaks:
        proposed.extend(range(peak - radius, peak + radius + 1))
    proposed.extend(np.argsort(-scores).tolist())
    indices = dedupe_pad(proposed, scores, frames, k)
    targets = [float(idx) / float(max(1, frames - 1)) for idx in indices]
    return indices, targets


def random_indices(event_id: str, frames: int, k: int, seed: int) -> Tuple[List[int], List[float]]:
    if frames <= 0:
        return [0] * k, [0.0] * k
    rng = random.Random(event_seed(event_id, seed))
    if frames >= k:
        indices = sorted(rng.sample(range(frames), k))
    else:
        indices = sorted([rng.randrange(frames) for _ in range(k)])
    targets = [float(idx) / float(max(1, frames - 1)) for idx in indices]
    return indices, targets


def select_indices(variant: str, event_id: str, x: np.ndarray, seed: int) -> Tuple[List[int], List[float], np.ndarray]:
    frames = int(x.shape[0])
    scores = saliency_scores(x)
    k = keyframe_count(variant)
    if variant == "fixed_k5":
        indices, targets = normalized_indices(frames, k, endpoints=True)
    elif variant == "uniform_k5":
        indices, targets = normalized_indices(frames, k, endpoints=False)
    elif variant.startswith("saliency_k"):
        indices, targets = saliency_binmax_indices(scores, k)
    elif variant == "saliency_window_k12":
        indices, targets = saliency_window_indices(scores, k=k)
    elif variant == "random_k5":
        indices, targets = random_indices(event_id, frames, k, seed)
    else:
        raise ValueError(f"Unsupported K12 keyframe variant: {variant}")
    return indices, targets, scores


def parse_variants(args: argparse.Namespace, config: Dict[str, object]) -> List[str]:
    if args.variants:
        return [item.strip() for item in str(args.variants).split(",") if item.strip()]
    values = config.get("k12_keyframe_variants", DEFAULT_VARIANTS)
    if isinstance(values, list):
        return [str(value) for value in values]
    return [item.strip() for item in str(values).split(",") if item.strip()]


def load_event_tensor(row: Dict[str, str]) -> Tuple[np.ndarray, np.ndarray]:
    with np.load(row["tensor_path"], allow_pickle=True) as data:
        x = np.asarray(data["x"], dtype=np.float32)
        heights = (
            np.asarray(data["heights_mm"], dtype=np.float32)
            if "heights_mm" in data
            else np.full((x.shape[0],), np.nan, dtype=np.float32)
        )
    if x.ndim != 2:
        fixed = np.zeros((max(1, int(x.shape[0]) if x.ndim >= 1 else 1), 720), dtype=np.float32)
        x = fixed
    return x, heights


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    config = read_yaml(args.config)
    hard_alarm = str(paths.get("hard_alarm_event_id", HARD_ALARM))
    variants = parse_variants(args, config)
    base_rows = read_csv(Path(args.base_index))
    if args.limit_events is not None:
        base_rows = base_rows[: args.limit_events]
    if not base_rows:
        raise RuntimeError(f"No base ATL rows found: {args.base_index}")

    out_dir = Path(args.out_dir)
    tensor_root = Path(args.tensor_root)
    out_dir.mkdir(parents=True, exist_ok=True)
    tensor_root.mkdir(parents=True, exist_ok=True)

    fields = [
        "event_id",
        "class_label",
        "label_id",
        "source_tensor_path",
        "keyframe_tensor_path",
        "source_frames",
        "keyframes",
        "num_bins",
        "selection_mode",
        "source_frame_indices",
        "target_values",
        "height_valid_for_latency",
    ]
    manifest_rows: List[Dict[str, object]] = []
    audit_rows: List[Dict[str, object]] = []
    p0_rows: List[Dict[str, object]] = []

    for variant in variants:
        variant_dir = tensor_root / variant
        variant_dir.mkdir(parents=True, exist_ok=True)
        index_rows: List[Dict[str, object]] = []
        for row in base_rows:
            event_id = str(row["event_id"])
            x, heights = load_event_tensor(row)
            frames = int(x.shape[0])
            indices, targets, scores = select_indices(variant, event_id, x, args.seed)
            key_x = x[indices, :] if frames else np.zeros((len(indices), 720), dtype=np.float32)
            key_heights = (
                heights[indices]
                if frames and len(heights) >= frames
                else np.full((len(indices),), np.nan, dtype=np.float32)
            )
            out_path = variant_dir / f"{sanitize_event_id(event_id)}.npz"
            np.savez_compressed(
                out_path,
                x=key_x.astype(np.float32),
                source_frame_indices=np.asarray(indices, dtype=np.int32),
                target_values=np.asarray(targets, dtype=np.float32),
                heights_mm=key_heights.astype(np.float32),
                event_id=np.asarray(event_id),
                class_label=np.asarray(row["class_label"]),
                label_id=np.asarray(int(float(row["label_id"])), dtype=np.int32),
                selection_mode=np.asarray(variant),
                saliency_scores=scores[indices].astype(np.float32) if len(scores) else np.zeros((len(indices),), dtype=np.float32),
            )
            index_rows.append(
                {
                    "event_id": event_id,
                    "class_label": row["class_label"],
                    "label_id": row["label_id"],
                    "source_tensor_path": row["tensor_path"],
                    "keyframe_tensor_path": str(out_path),
                    "source_frames": frames,
                    "keyframes": int(key_x.shape[0]),
                    "num_bins": int(key_x.shape[1]) if key_x.ndim == 2 else 0,
                    "selection_mode": variant,
                    "source_frame_indices": ";".join(str(idx) for idx in indices),
                    "target_values": ";".join(f"{float(value):.4f}" for value in targets),
                    "height_valid_for_latency": "no",
                }
            )
            selected_scores = scores[indices] if len(scores) else np.zeros((len(indices),), dtype=np.float32)
            audit = {
                "variant": variant,
                "event_id": event_id,
                "class_label": row["class_label"],
                "source_frames": frames,
                "keyframes": int(key_x.shape[0]),
                "selected_indices": ";".join(str(idx) for idx in indices),
                "selected_score_mean": float(np.mean(selected_scores)) if len(selected_scores) else 0.0,
                "event_score_p95": float(np.percentile(scores, 95)) if len(scores) else 0.0,
                "event_score_max": float(np.max(scores)) if len(scores) else 0.0,
            }
            audit_rows.append(audit)
            if event_id == hard_alarm:
                p0_rows.append(audit)
        index_path = out_dir / f"atl_keyframe_index_{variant}.csv"
        write_csv(index_path, index_rows, fields)
        manifest_rows.append(
            {
                "variant": variant,
                "index_path": str(index_path),
                "tensor_dir": str(variant_dir),
                "events": len(index_rows),
                "keyframes": keyframe_count(variant),
            }
        )

    write_csv(
        out_dir / "k12_keyframe_ablation_manifest.csv",
        manifest_rows,
        ["variant", "index_path", "tensor_dir", "events", "keyframes"],
    )
    write_csv(
        Path("reports/tables/table_k12_keyframe_ablation_index_summary.csv"),
        manifest_rows,
        ["variant", "index_path", "tensor_dir", "events", "keyframes"],
    )
    write_csv(
        Path("reports/tables/table_k12_keyframe_ablation_audit.csv"),
        audit_rows,
        [
            "variant",
            "event_id",
            "class_label",
            "source_frames",
            "keyframes",
            "selected_indices",
            "selected_score_mean",
            "event_score_p95",
            "event_score_max",
        ],
    )
    write_csv(
        Path("reports/tables/table_k12_p0_keyframe_indices.csv"),
        p0_rows,
        [
            "variant",
            "event_id",
            "class_label",
            "source_frames",
            "keyframes",
            "selected_indices",
            "selected_score_mean",
            "event_score_p95",
            "event_score_max",
        ],
    )

    report = "\n".join(
        [
            "# K12 Keyframe Ablation Index Report",
            "",
            "## Generated Variants",
            "",
            markdown_table(
                ["variant", "events", "keyframes", "index"],
                [[row["variant"], row["events"], row["keyframes"], row["index_path"]] for row in manifest_rows],
            ),
            "",
            "## P0 Selected Frames",
            "",
            markdown_table(
                ["variant", "source frames", "keyframes", "selected indices", "mean selected saliency"],
                [
                    [
                        row["variant"],
                        row["source_frames"],
                        row["keyframes"],
                        row["selected_indices"],
                        f"{float(row['selected_score_mean']):.6f}",
                    ]
                    for row in p0_rows
                ],
            ),
            "",
            "## Boundary",
            "",
            "- K12 changes only keyframe representation; the event labels and LOAO splits remain unchanged.",
            "- The saliency score is label-free and uses temporal change plus beam gradient.",
            "- Extra frames in k8/k12 variants receive event supervision; beam semantic auxiliary labels remain limited to confirmed keyframes.",
            "- These tensors are offline processed artifacts and are not field-safety certification evidence.",
            "",
        ]
    )
    write_text("reports/k12_keyframe_ablation_index_report.md", report)
    append_status(f"K12 keyframe ablation indices generated: {','.join(variants)}")
    print(f"Wrote {out_dir / 'k12_keyframe_ablation_manifest.csv'}")
    print("Wrote reports/k12_keyframe_ablation_index_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
