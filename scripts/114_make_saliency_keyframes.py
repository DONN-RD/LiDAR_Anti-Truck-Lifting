"""Build saliency-selected fixed keyframe tensors from processed ATL tensors."""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np


BIN_EDGES = np.asarray([0.0, 0.125, 0.375, 0.625, 0.875, 1.0], dtype=np.float32)
BIN_CENTERS = np.asarray([0.0625, 0.25, 0.5, 0.75, 0.9375], dtype=np.float32)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make saliency keyframes for ATL semantic experiments.")
    parser.add_argument("--base-index", default="processed/atl_index.csv")
    parser.add_argument("--out-dir", default="processed/atl_keyframe_tensors_saliency")
    parser.add_argument("--out-index", default="processed/atl_keyframe_index_saliency.csv")
    parser.add_argument("--report", default="reports/keyframe_saliency_resampling_report.md")
    parser.add_argument("--limit-events", type=int, default=None)
    return parser.parse_args()


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: List[Dict[str, object]], fields: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


def sanitize_event_id(event_id: str) -> str:
    digest = hashlib.sha1(event_id.encode("utf-8")).hexdigest()[:10]
    safe = "".join(ch if ch.isalnum() else "_" for ch in event_id)[:80]
    return f"{safe}_{digest}"


def saliency_scores(x: np.ndarray) -> np.ndarray:
    frames = x.shape[0]
    if frames <= 1:
        return np.ones((frames,), dtype=np.float32)
    temporal = np.abs(np.diff(x, axis=0)).mean(axis=1)
    temporal = np.concatenate([temporal[:1], temporal]).astype(np.float32)
    beam_grad = np.abs(np.diff(x, axis=1)).mean(axis=1).astype(np.float32)
    temporal_norm = temporal / max(float(np.percentile(temporal, 99)), 1e-9)
    grad_norm = beam_grad / max(float(np.percentile(beam_grad, 99)), 1e-9)
    return np.clip(0.7 * temporal_norm + 0.3 * grad_norm, 0.0, 10.0).astype(np.float32)


def select_binmax_indices(scores: np.ndarray) -> List[int]:
    frames = int(scores.shape[0])
    if frames <= 0:
        return [0, 0, 0, 0, 0]
    if frames == 1:
        return [0, 0, 0, 0, 0]
    selected: List[int] = []
    for start_frac, end_frac in zip(BIN_EDGES[:-1], BIN_EDGES[1:]):
        start = int(round(float(start_frac) * (frames - 1)))
        end = int(round(float(end_frac) * (frames - 1)))
        if end < start:
            start, end = end, start
        window = scores[start : end + 1]
        if window.size == 0:
            selected.append(min(max(0, start), frames - 1))
        else:
            selected.append(start + int(np.argmax(window)))
    return [min(max(0, idx), frames - 1) for idx in selected]


def markdown_table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(item) for item in row) + " |")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    base_rows = read_csv(Path(args.base_index))
    if args.limit_events is not None:
        base_rows = base_rows[: args.limit_events]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    output_rows: List[Dict[str, object]] = []
    audit_rows: List[Dict[str, object]] = []
    for row in base_rows:
        event_id = row["event_id"]
        with np.load(row["tensor_path"], allow_pickle=True) as data:
            x = np.asarray(data["x"], dtype=np.float32)
            heights = (
                np.asarray(data["heights_mm"], dtype=np.float32)
                if "heights_mm" in data
                else np.full((x.shape[0],), np.nan, dtype=np.float32)
            )
        frames = int(x.shape[0])
        scores = saliency_scores(x)
        indices = select_binmax_indices(scores)
        key_x = x[indices, :] if frames else np.zeros((5, 720), dtype=np.float32)
        key_heights = heights[indices] if frames and len(heights) >= frames else np.full((5,), np.nan, dtype=np.float32)
        out_path = out_dir / f"{sanitize_event_id(event_id)}.npz"
        np.savez_compressed(
            out_path,
            x=key_x.astype(np.float32),
            source_frame_indices=np.asarray(indices, dtype=np.int32),
            target_values=BIN_CENTERS,
            heights_mm=key_heights.astype(np.float32),
            event_id=np.asarray(event_id),
            class_label=np.asarray(row["class_label"]),
            label_id=np.asarray(int(float(row["label_id"])), dtype=np.int32),
            selection_mode=np.asarray("saliency_binmax"),
            saliency_scores=scores[indices].astype(np.float32),
        )
        output_rows.append(
            {
                "event_id": event_id,
                "class_label": row["class_label"],
                "label_id": row["label_id"],
                "source_tensor_path": row["tensor_path"],
                "keyframe_tensor_path": str(out_path),
                "source_frames": frames,
                "keyframes": 5,
                "num_bins": int(key_x.shape[1]) if key_x.ndim == 2 else 0,
                "selection_mode": "saliency_binmax",
                "source_frame_indices": ";".join(str(idx) for idx in indices),
                "target_values": ";".join(f"{float(value):.4f}" for value in BIN_CENTERS),
                "height_valid_for_latency": "no",
            }
        )
        audit_rows.append(
            {
                "event_id": event_id,
                "class_label": row["class_label"],
                "source_frames": frames,
                "selected_indices": ";".join(str(idx) for idx in indices),
                "selected_score_mean": float(np.mean(scores[indices])) if frames else 0.0,
                "event_score_p95": float(np.percentile(scores, 95)) if frames else 0.0,
                "event_score_max": float(np.max(scores)) if frames else 0.0,
            }
        )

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
    write_csv(Path(args.out_index), output_rows, fields)
    write_csv(Path("reports/tables/table_keyframe_saliency_resampling_audit.csv"), audit_rows, [
        "event_id",
        "class_label",
        "source_frames",
        "selected_indices",
        "selected_score_mean",
        "event_score_p95",
        "event_score_max",
    ])

    p0_rows = [row for row in audit_rows if row["event_id"] == "alarm:portatl_alarm_0001"]
    report = "\n".join(
        [
            "# ATL Saliency Keyframe Resampling",
            "",
            f"- Events: {len(output_rows)}",
            f"- Output index: `{args.out_index}`",
            f"- Output dir: `{args.out_dir}`",
            "",
            "## Method",
            "",
            "- Each event is split into five normalized-progress bins.",
            "- The selected frame in each bin maximizes a label-free saliency score from frame-to-frame change and beam gradient.",
            "- Raw data are not modified; tensors are written under processed outputs.",
            "",
            "## P0 Selection",
            "",
            markdown_table(
                ["event", "frames", "selected indices", "selected score mean", "score max"],
                [
                    [
                        row["event_id"],
                        row["source_frames"],
                        row["selected_indices"],
                        f"{float(row['selected_score_mean']):.6f}",
                        f"{float(row['event_score_max']):.6f}",
                    ]
                    for row in p0_rows
                ],
            ),
            "",
            "## Boundary",
            "",
            "- This is a keyframe representation experiment, not a field-safety claim.",
            "- Height remains unresolved, so these are not height-latency keyframes.",
            "- Selection is label-free and may be evaluated under the same event-level splits.",
            "",
        ]
    )
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(report, encoding="utf-8")
    print(f"Wrote {args.out_index}")
    print(f"Wrote {args.out_dir}")
    print(f"Wrote {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
