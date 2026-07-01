"""Build a profile package for semantic LOAO hard cases."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import numpy as np

from next_phase_utils import fnum, markdown_table, read_csv, std, write_csv, write_text


FEATURE_FIELDS = [
    "profile_mean",
    "profile_std",
    "profile_p05",
    "profile_p50",
    "profile_p95",
    "temporal_abs_delta_mean",
    "temporal_abs_delta_p95",
    "beam_abs_grad_mean",
    "beam_abs_grad_p95",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make semantic LOAO hard-case profile package.")
    parser.add_argument("--index", default="processed/atl_keyframe_index.csv")
    parser.add_argument("--review-table", default="labels/semantic_loao_hard_case_review_candidates.csv")
    parser.add_argument("--semantic-table", default="reports/tables/table_semantic_loao_hard_semantics.csv")
    parser.add_argument("--out", default="reports/semantic_k6_hard_case_profile_package.md")
    parser.add_argument("--candidate-table", default="reports/tables/table_semantic_k6_hard_case_profiles.csv")
    parser.add_argument("--reference-table", default="reports/tables/table_semantic_k6_reference_profiles.csv")
    parser.add_argument("--figure-dir", default="reports/figures/semantic_k6_hard_cases")
    return parser.parse_args()


def load_tensor(path: str) -> np.ndarray:
    with np.load(Path(path), allow_pickle=True) as data:
        return np.asarray(data["x"], dtype=np.float32)


def percentile(values: np.ndarray, q: float) -> float:
    if values.size == 0:
        return 0.0
    return float(np.percentile(values, q))


def profile_features(x: np.ndarray) -> Dict[str, float]:
    temporal = np.abs(np.diff(x, axis=0)) if x.shape[0] > 1 else np.asarray([], dtype=np.float32)
    beam_grad = np.abs(np.diff(x, axis=1)) if x.shape[1] > 1 else np.asarray([], dtype=np.float32)
    return {
        "profile_mean": float(np.mean(x)),
        "profile_std": float(np.std(x)),
        "profile_p05": percentile(x, 5),
        "profile_p50": percentile(x, 50),
        "profile_p95": percentile(x, 95),
        "temporal_abs_delta_mean": float(np.mean(temporal)) if temporal.size else 0.0,
        "temporal_abs_delta_p95": percentile(temporal, 95),
        "beam_abs_grad_mean": float(np.mean(beam_grad)) if beam_grad.size else 0.0,
        "beam_abs_grad_p95": percentile(beam_grad, 95),
    }


def summarize_reference(rows: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for class_label in sorted({str(row["class_label"]) for row in rows}):
        group = [row for row in rows if str(row["class_label"]) == class_label]
        item: Dict[str, object] = {"class_label": class_label, "n_events": len(group)}
        for field in FEATURE_FIELDS:
            values = [fnum(row.get(field)) for row in group]
            item[f"{field}_mean"] = sum(values) / len(values) if values else 0.0
            item[f"{field}_std"] = std(values)
        out.append(item)
    return out


def z_score(value: float, ref_mean: float, ref_std: float) -> float:
    if abs(ref_std) < 1e-12:
        return 0.0
    return (value - ref_mean) / ref_std


def make_figures(candidate_rows: Sequence[Dict[str, object]], figure_dir: Path) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover - optional plotting dependency
        print(f"Skipping figures: {exc}")
        return

    figure_dir.mkdir(parents=True, exist_ok=True)
    for row in candidate_rows:
        x = load_tensor(str(row["keyframe_tensor_path"]))
        event_id = str(row["event_id"])
        safe_name = event_id.replace(":", "_").replace("/", "_").replace("\\", "_")
        fig_path = figure_dir / f"{safe_name}.png"
        plt.figure(figsize=(10, 4))
        for idx in range(x.shape[0]):
            plt.plot(x[idx], linewidth=0.8, alpha=0.75, label=f"kf{idx}")
        plt.title(event_id)
        plt.xlabel("beam index")
        plt.ylabel("normalized LiDAR value")
        plt.legend(loc="upper right", fontsize=7, ncol=5)
        plt.tight_layout()
        plt.savefig(fig_path, dpi=150)
        plt.close()
        row["figure_path"] = str(fig_path)


def selected_candidate_rows(rows: Sequence[Dict[str, object]]) -> List[Sequence[object]]:
    fields = [
        "priority",
        "event_id",
        "reason",
        "profile_mean_z_by_class",
        "temporal_abs_delta_mean_z_by_class",
        "beam_abs_grad_mean_z_by_class",
        "gap_ratio",
        "unknown_noise_ratio",
    ]
    out: List[Sequence[object]] = []
    for row in rows:
        out.append(
            [
                row.get("priority", ""),
                row.get("event_id", ""),
                row.get("reason", ""),
                f"{fnum(row.get('profile_mean_z_by_class')):.3f}",
                f"{fnum(row.get('temporal_abs_delta_mean_z_by_class')):.3f}",
                f"{fnum(row.get('beam_abs_grad_mean_z_by_class')):.3f}",
                f"{fnum(row.get('gap_ratio')):.4f}",
                f"{fnum(row.get('unknown_noise_ratio')):.4f}",
            ]
        )
    return out


def main() -> int:
    args = parse_args()
    index_rows = read_csv(Path(args.index))
    review_rows = read_csv(Path(args.review_table))
    semantic_rows = {str(row.get("event_id", "")): row for row in read_csv(Path(args.semantic_table))}
    review_by_event = {str(row.get("event_id", "")): row for row in review_rows}

    all_profile_rows: List[Dict[str, object]] = []
    for row in index_rows:
        tensor_path = str(row.get("keyframe_tensor_path", ""))
        if not tensor_path or not Path(tensor_path).exists():
            continue
        features = profile_features(load_tensor(tensor_path))
        all_profile_rows.append(
            {
                "event_id": row.get("event_id", ""),
                "class_label": row.get("class_label", ""),
                "label_id": row.get("label_id", ""),
                "source_frames": row.get("source_frames", ""),
                "keyframe_tensor_path": tensor_path,
                **features,
            }
        )

    reference_rows = summarize_reference(all_profile_rows)
    ref_by_class = {str(row["class_label"]): row for row in reference_rows}

    candidate_rows: List[Dict[str, object]] = []
    all_by_event = {str(row["event_id"]): row for row in all_profile_rows}
    for review in review_rows:
        event_id = str(review.get("event_id", ""))
        base = dict(all_by_event.get(event_id, {}))
        if not base:
            continue
        sem = semantic_rows.get(event_id, {})
        class_ref = ref_by_class.get(str(base.get("class_label", "")), {})
        row: Dict[str, object] = {
            **base,
            "priority": review.get("priority", ""),
            "reason": review.get("reason", ""),
            "event_only_failures": review.get("event_only_failures", ""),
            "semantic_aux_failures": review.get("semantic_aux_failures", ""),
            "event_only_max_score": review.get("event_only_max_score", ""),
            "semantic_aux_max_score": review.get("semantic_aux_max_score", ""),
            "semantic_source": sem.get("semantic_source", ""),
            "container_ratio": sem.get("container_ratio", ""),
            "chassis_ratio": sem.get("chassis_ratio", ""),
            "gap_ratio": sem.get("gap_ratio", ""),
            "unknown_noise_ratio": sem.get("unknown_noise_ratio", ""),
        }
        for field in FEATURE_FIELDS:
            row[f"{field}_z_by_class"] = z_score(
                fnum(row.get(field)),
                fnum(class_ref.get(f"{field}_mean")),
                fnum(class_ref.get(f"{field}_std")),
            )
        candidate_rows.append(row)

    candidate_rows.sort(key=lambda row: (str(row.get("priority", "")), str(row.get("event_id", ""))))
    make_figures(candidate_rows, Path(args.figure_dir))

    candidate_fields = [
        "priority",
        "reason",
        "event_id",
        "class_label",
        "source_frames",
        "event_only_failures",
        "semantic_aux_failures",
        "event_only_max_score",
        "semantic_aux_max_score",
        "semantic_source",
        "container_ratio",
        "chassis_ratio",
        "gap_ratio",
        "unknown_noise_ratio",
        *FEATURE_FIELDS,
        "profile_mean_z_by_class",
        "temporal_abs_delta_mean_z_by_class",
        "beam_abs_grad_mean_z_by_class",
        "figure_path",
        "keyframe_tensor_path",
    ]
    write_csv(Path(args.candidate_table), candidate_rows, candidate_fields)

    reference_fields = ["class_label", "n_events"]
    for field in FEATURE_FIELDS:
        reference_fields.extend([f"{field}_mean", f"{field}_std"])
    write_csv(Path(args.reference_table), reference_rows, reference_fields)

    report = "\n".join(
        [
            "# K6 Semantic LOAO Hard-case Profile Package",
            "",
            "## Purpose",
            "",
            "This package starts K6 by profiling the LOAO hard alarms and hard negatives before any new training run.",
            "It uses fixed keyframe tensors and semantic ratios only; raw data are not modified.",
            "",
            "## Candidate Profile Summary",
            "",
            markdown_table(
                [
                    "priority",
                    "event",
                    "reason",
                    "profile mean z",
                    "temporal delta z",
                    "beam grad z",
                    "gap ratio",
                    "unknown+noise ratio",
                ],
                selected_candidate_rows(candidate_rows),
            ),
            "",
            "## Reference Groups",
            "",
            markdown_table(
                [
                    "class",
                    "n",
                    "mean profile_mean",
                    "mean temporal_delta",
                    "mean beam_grad",
                ],
                [
                    [
                        row.get("class_label", ""),
                        row.get("n_events", ""),
                        f"{fnum(row.get('profile_mean_mean')):.6f}",
                        f"{fnum(row.get('temporal_abs_delta_mean_mean')):.6f}",
                        f"{fnum(row.get('beam_abs_grad_mean_mean')):.6f}",
                    ]
                    for row in reference_rows
                ],
            ),
            "",
            "## Interpretation",
            "",
            "- `alarm:portatl_alarm_0001` remains the P0 case because both event-only and semantic-aux miss it under LOAO.",
            "- The threshold curve shows that catching the P0 alarm by score threshold alone raises false alarms from 9/520 to 25/520.",
            "- P1 hard negatives should be reviewed before hard-negative training, because they may represent alarm-like safe dynamics, semantic ambiguity, or residual label/context issues.",
            "- K6 should next compare these cases qualitatively against normal detected alarms and normal rejected safe events, then test targeted training changes.",
            "",
            "## Outputs",
            "",
            f"- `{args.candidate_table}`",
            f"- `{args.reference_table}`",
            f"- `{args.figure_dir}`",
            "",
        ]
    )
    write_text(Path(args.out), report)
    print(f"Wrote {args.candidate_table}")
    print(f"Wrote {args.reference_table}")
    print(f"Wrote {args.figure_dir}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
