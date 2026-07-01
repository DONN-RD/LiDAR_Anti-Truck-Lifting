"""Aggregate K16 few-shot saliency-k8 predictions."""

from __future__ import annotations

import argparse
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, exact_upper_bound, fnum, inum, markdown_table, read_csv, read_json, read_yaml, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate K16 few-shot summary.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--run-prefix", default="k16_fewshot")
    parser.add_argument("--keyframe-variant", default="saliency_k8")
    parser.add_argument("--model", default="tcn")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--tag", default="", help="Optional output suffix, e.g. _smoke.")
    parser.add_argument("--out", default="reports/k16_fewshot_report.md")
    return parser.parse_args()


def fmt(value: object, digits: int = 6) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.{digits}f}"


def confusion(rows: Iterable[Dict[str, str]], threshold: float) -> Dict[str, object]:
    tp = fp = tn = fn = 0
    for row in rows:
        label = inum(row.get("label_id"))
        pred = 1 if fnum(row.get("score")) >= threshold else 0
        if label == 1 and pred == 1:
            tp += 1
        elif label == 1:
            fn += 1
        elif pred == 1:
            fp += 1
        else:
            tn += 1
    n_alarm = tp + fn
    n_safe = fp + tn
    recall = tp / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    specificity = tn / n_safe if n_safe else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + specificity),
        "precision": precision,
        "f1": f1,
    }


def parse_identity(run_dir: Path, run_prefix: str, keyframe_variant: str) -> Tuple[str, str, str, int, int]:
    pattern = (
        rf"^{re.escape(run_prefix)}_{re.escape(keyframe_variant)}_"
        rf"(?P<mode>event_only|semantic_aux)_(?P<model>cnn|tcn|transformer)_"
        rf"seed(?P<seed>\d+)_foldshot(?P<shot>\d+)$"
    )
    match = re.match(pattern, run_dir.name)
    if match:
        return keyframe_variant, match.group("mode"), match.group("model"), int(match.group("seed")), int(match.group("shot"))

    config = read_json(run_dir / "config.json")
    split_name = Path(str(config.get("split", ""))).name
    shot_match = re.search(r"shot(?P<shot>\d+)", split_name)
    return (
        keyframe_variant,
        str(config.get("mode", "")),
        str(config.get("model", "")),
        int(config.get("seed", 0)),
        int(shot_match.group("shot")) if shot_match else -1,
    )


def split_counts(split_path: str, hard_alarm: str) -> Dict[str, object]:
    counts: Dict[str, int] = defaultdict(int)
    p0_split = "not_found"
    for row in read_csv(split_path):
        split = str(row.get("split", ""))
        label = inum(row.get("label_id"), 1 if str(row.get("event_id", "")).startswith("alarm:") else 0)
        class_name = "alarm" if label == 1 else "safe"
        counts[f"{split}_{class_name}"] += 1
        if str(row.get("event_id", "")) == hard_alarm:
            p0_split = split
    return {
        "train_alarm": counts["train_alarm"],
        "val_alarm": counts["val_alarm"],
        "test_alarm": counts["test_alarm"],
        "train_safe": counts["train_safe"],
        "val_safe": counts["val_safe"],
        "test_safe": counts["test_safe"],
        "p0_split": p0_split,
    }


def mean(values: List[float]) -> float:
    return float(sum(values) / len(values)) if values else 0.0


def stdev(values: List[float]) -> float:
    return float(statistics.stdev(values)) if len(values) >= 2 else 0.0


def output_path(base: str, tag: str) -> Path:
    path = Path(base)
    if tag and not path.stem.endswith(tag):
        return path.with_name(path.stem + tag + path.suffix)
    return path


def maybe_write_plot(summary_rows: List[Dict[str, object]], figures_dir: Path, tag: str) -> str:
    if not summary_rows:
        return ""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover - optional dependency
        print(f"Plot skipped: {exc}", flush=True)
        return ""

    rows = sorted(summary_rows, key=lambda row: (str(row["mode"]), int(row["alarm_shots"])))
    shots = [int(row["alarm_shots"]) for row in rows]
    recall = [fnum(row["alarm_recall_mean"]) for row in rows]
    far = [fnum(row["safe_false_alarm_rate_mean"]) for row in rows]
    figures_dir.mkdir(parents=True, exist_ok=True)
    out = figures_dir / f"fig_k16_fewshot_recall{tag}.png"
    fig, ax1 = plt.subplots(figsize=(6.2, 3.8))
    ax1.plot(shots, recall, marker="o", color="#1f77b4", label="Alarm recall")
    ax1.set_xlabel("Alarm shots")
    ax1.set_ylabel("Alarm recall")
    ax1.set_ylim(-0.02, 1.02)
    ax2 = ax1.twinx()
    ax2.plot(shots, far, marker="s", color="#d62728", label="Safe false alarm rate")
    ax2.set_ylabel("Safe false alarm rate")
    ymax = max(0.1, max(far) * 1.2 if far else 0.1)
    ax2.set_ylim(0.0, ymax)
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [line.get_label() for line in lines], loc="best", fontsize=8)
    ax1.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return str(out)


def baseline_text(tables_dir: Path) -> List[str]:
    lines: List[str] = []
    k14 = [
        row
        for row in read_csv(tables_dir / "table_k14_recall1_thresholds.csv")
        if row.get("variant") == "saliency_k8" and row.get("model") == "tcn"
    ]
    if k14:
        row = k14[0]
        lines.append(
            "- K14 saliency_k8 recall1 reference: "
            f"{row.get('alarm_detected', '')} alarms, {row.get('false_alarms', '')} false notifications "
            f"at threshold {row.get('threshold', '')}."
        )
    k13 = [
        row
        for row in read_csv(tables_dir / "table_k13_semantic_aux_ablation_summary.csv")
        if row.get("keyframe_variant") == "saliency_k8" and row.get("semantic_variant") == "event_only"
    ]
    if k13:
        row = k13[0]
        lines.append(
            "- K13 event_only reference: "
            f"{row.get('alarm_detected', '')} alarms, {row.get('false_alarms', '')} false alarms at threshold 0.5."
        )
    return lines


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    runs_dir = Path(str(paths.get("runs_dir", "runs")))
    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    figures_dir = Path(str(paths.get("figures_dir", "paper/figures")))
    hard_alarm = str(paths.get("hard_alarm_event_id", "alarm:portatl_alarm_0001"))

    pattern = f"{args.run_prefix}_{args.keyframe_variant}_*_{args.model}_seed*_foldshot*"
    run_dirs = sorted([path for path in runs_dir.glob(pattern) if (path / "test_predictions.csv").exists()])
    if not run_dirs:
        raise RuntimeError(f"No K16 run dirs found under {runs_dir} with pattern {pattern}")

    by_seed_rows: List[Dict[str, object]] = []
    alarm_rows: List[Dict[str, object]] = []
    threshold_rows: List[Dict[str, object]] = []
    recall1_rows: List[Dict[str, object]] = []

    for run_dir in run_dirs:
        keyframe, mode, model, seed, shot = parse_identity(run_dir, args.run_prefix, args.keyframe_variant)
        if keyframe != args.keyframe_variant or model != args.model or shot < 0:
            continue
        config = read_json(run_dir / "config.json")
        counts = split_counts(str(config.get("split", "")), hard_alarm)
        rows = read_csv(run_dir / "test_predictions.csv")
        metrics = confusion(rows, args.threshold)
        p0 = next((row for row in rows if row.get("event_id") == hard_alarm), None)
        missed = sorted([row.get("event_id", "") for row in rows if inum(row.get("label_id")) == 1 and fnum(row.get("score")) < args.threshold])
        by_seed_rows.append(
            {
                "keyframe_variant": keyframe,
                "mode": mode,
                "model": model,
                "seed": seed,
                "alarm_shots": shot,
                "run_name": run_dir.name,
                "train_alarm": counts["train_alarm"],
                "val_alarm": counts["val_alarm"],
                "test_alarm": metrics["n_alarm"],
                "train_safe": counts["train_safe"],
                "val_safe": counts["val_safe"],
                "test_safe": metrics["n_safe"],
                "alarm_detected": f"{metrics['tp']}/{metrics['n_alarm']}",
                "false_alarms": f"{metrics['fp']}/{metrics['n_safe']}",
                "alarm_recall": fmt(metrics["alarm_recall"]),
                "safe_false_alarm_rate": fmt(metrics["safe_false_alarm_rate"]),
                "balanced_accuracy": fmt(metrics["balanced_accuracy"]),
                "f1": fmt(metrics["f1"]),
                "miss_upper95": fmt(exact_upper_bound(int(metrics["fn"]), int(metrics["n_alarm"]), args.confidence)),
                "false_alarm_upper95": fmt(exact_upper_bound(int(metrics["fp"]), int(metrics["n_safe"]), args.confidence)),
                "p0_split": counts["p0_split"],
                "p0_score": "" if p0 is None else fmt(fnum(p0.get("score"))),
                "p0_detected": "not_in_test" if p0 is None else ("yes" if fnum(p0.get("score")) >= args.threshold else "no"),
                "missed_alarm_events": ";".join(missed),
                "run_dir": str(run_dir),
            }
        )
        for row in rows:
            if inum(row.get("label_id")) != 1:
                continue
            alarm_rows.append(
                {
                    "keyframe_variant": keyframe,
                    "mode": mode,
                    "model": model,
                    "seed": seed,
                    "alarm_shots": shot,
                    "event_id": row.get("event_id", ""),
                    "score": fmt(fnum(row.get("score"))),
                    "detected": "yes" if fnum(row.get("score")) >= args.threshold else "no",
                    "is_p0": "yes" if row.get("event_id") == hard_alarm else "no",
                    "run_name": run_dir.name,
                }
            )
        thresholds = sorted(set([args.threshold, 0.0, 1.0] + [fnum(row.get("score")) for row in rows]))
        best_recall1: Dict[str, object] | None = None
        for threshold in thresholds:
            cur = confusion(rows, threshold)
            threshold_row = {
                "keyframe_variant": keyframe,
                "mode": mode,
                "model": model,
                "seed": seed,
                "alarm_shots": shot,
                "threshold": fmt(threshold),
                "alarm_detected": f"{cur['tp']}/{cur['n_alarm']}",
                "false_alarms": f"{cur['fp']}/{cur['n_safe']}",
                "alarm_recall": fmt(cur["alarm_recall"]),
                "safe_false_alarm_rate": fmt(cur["safe_false_alarm_rate"]),
                "balanced_accuracy": fmt(cur["balanced_accuracy"]),
            }
            threshold_rows.append(threshold_row)
            if cur["n_alarm"] > 0 and cur["alarm_recall"] >= 1.0:
                if best_recall1 is None:
                    best_recall1 = dict(threshold_row)
                else:
                    far = fnum(threshold_row["safe_false_alarm_rate"])
                    best_far = fnum(best_recall1["safe_false_alarm_rate"])
                    threshold_value = fnum(threshold_row["threshold"])
                    best_threshold = fnum(best_recall1["threshold"])
                    if far < best_far or (far == best_far and threshold_value > best_threshold):
                        best_recall1 = dict(threshold_row)
        if best_recall1 is not None:
            recall1_rows.append(best_recall1)

    grouped: Dict[Tuple[str, str, str, int], List[Dict[str, object]]] = defaultdict(list)
    for row in by_seed_rows:
        grouped[(str(row["keyframe_variant"]), str(row["mode"]), str(row["model"]), int(row["alarm_shots"]))].append(row)

    summary_rows: List[Dict[str, object]] = []
    for (keyframe, mode, model, shot), rows in sorted(grouped.items()):
        recalls = [fnum(row["alarm_recall"]) for row in rows]
        fars = [fnum(row["safe_false_alarm_rate"]) for row in rows]
        bas = [fnum(row["balanced_accuracy"]) for row in rows]
        f1s = [fnum(row["f1"]) for row in rows]
        false_counts = [float(str(row["false_alarms"]).split("/")[0]) for row in rows]
        total_tp = sum(int(str(row["alarm_detected"]).split("/")[0]) for row in rows)
        total_alarm = sum(int(str(row["alarm_detected"]).split("/")[1]) for row in rows)
        total_fp = sum(int(str(row["false_alarms"]).split("/")[0]) for row in rows)
        total_safe = sum(int(str(row["false_alarms"]).split("/")[1]) for row in rows)
        p0_test_rows = [row for row in rows if row["p0_detected"] != "not_in_test"]
        p0_detected = sum(1 for row in p0_test_rows if row["p0_detected"] == "yes")
        summary_rows.append(
            {
                "keyframe_variant": keyframe,
                "mode": mode,
                "model": model,
                "alarm_shots": shot,
                "seeds": len(rows),
                "alarm_detected_total": f"{total_tp}/{total_alarm}",
                "false_alarms_total": f"{total_fp}/{total_safe}",
                "alarm_recall_mean": fmt(mean(recalls)),
                "alarm_recall_std": fmt(stdev(recalls)),
                "safe_false_alarm_rate_mean": fmt(mean(fars)),
                "safe_false_alarm_rate_std": fmt(stdev(fars)),
                "balanced_accuracy_mean": fmt(mean(bas)),
                "balanced_accuracy_std": fmt(stdev(bas)),
                "f1_mean": fmt(mean(f1s)),
                "false_alarms_mean": fmt(mean(false_counts)),
                "p0_test_seeds": len(p0_test_rows),
                "p0_detected_test_seeds": f"{p0_detected}/{len(p0_test_rows)}",
                "train_alarm_mean": fmt(mean([float(row["train_alarm"]) for row in rows]), 2),
                "test_alarm_mean": fmt(mean([float(row["test_alarm"]) for row in rows]), 2),
                "test_safe_mean": fmt(mean([float(row["test_safe"]) for row in rows]), 2),
            }
        )

    tag = args.tag
    write_csv(
        tables_dir / f"table_k16_fewshot_by_seed{tag}.csv",
        by_seed_rows,
        [
            "keyframe_variant",
            "mode",
            "model",
            "seed",
            "alarm_shots",
            "run_name",
            "train_alarm",
            "val_alarm",
            "test_alarm",
            "train_safe",
            "val_safe",
            "test_safe",
            "alarm_detected",
            "false_alarms",
            "alarm_recall",
            "safe_false_alarm_rate",
            "balanced_accuracy",
            "f1",
            "miss_upper95",
            "false_alarm_upper95",
            "p0_split",
            "p0_score",
            "p0_detected",
            "missed_alarm_events",
            "run_dir",
        ],
    )
    write_csv(
        tables_dir / f"table_k16_fewshot_summary{tag}.csv",
        summary_rows,
        [
            "keyframe_variant",
            "mode",
            "model",
            "alarm_shots",
            "seeds",
            "alarm_detected_total",
            "false_alarms_total",
            "alarm_recall_mean",
            "alarm_recall_std",
            "safe_false_alarm_rate_mean",
            "safe_false_alarm_rate_std",
            "balanced_accuracy_mean",
            "balanced_accuracy_std",
            "f1_mean",
            "false_alarms_mean",
            "p0_test_seeds",
            "p0_detected_test_seeds",
            "train_alarm_mean",
            "test_alarm_mean",
            "test_safe_mean",
        ],
    )
    write_csv(
        tables_dir / f"table_k16_fewshot_alarm_by_alarm{tag}.csv",
        alarm_rows,
        ["keyframe_variant", "mode", "model", "seed", "alarm_shots", "event_id", "score", "detected", "is_p0", "run_name"],
    )
    write_csv(
        tables_dir / f"table_k16_fewshot_threshold_curve{tag}.csv",
        threshold_rows,
        ["keyframe_variant", "mode", "model", "seed", "alarm_shots", "threshold", "alarm_detected", "false_alarms", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy"],
    )
    write_csv(
        tables_dir / f"table_k16_fewshot_recall1_operating_points{tag}.csv",
        recall1_rows,
        ["keyframe_variant", "mode", "model", "seed", "alarm_shots", "threshold", "alarm_detected", "false_alarms", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy"],
    )

    plot_path = maybe_write_plot(summary_rows, figures_dir, tag)
    lines = [
        "# K16 Few-Shot Supplementary Report",
        "",
        f"- Run prefix: `{args.run_prefix}`",
        f"- Keyframe variant: `{args.keyframe_variant}`",
        f"- Model: `{args.model}`",
        f"- Event threshold: {args.threshold:.6f}",
        f"- Runs aggregated: {len(by_seed_rows)}",
        "",
        "## Reference",
        "",
        *(baseline_text(tables_dir) or ["- No K13/K14 reference tables found."]),
        "",
        "## Few-Shot Summary",
        "",
        markdown_table(
            ["shots", "seeds", "alarm detected", "false alarms", "recall mean", "FAR mean", "BA mean", "P0 test"],
            [
                [
                    row["alarm_shots"],
                    row["seeds"],
                    row["alarm_detected_total"],
                    row["false_alarms_total"],
                    row["alarm_recall_mean"],
                    row["safe_false_alarm_rate_mean"],
                    row["balanced_accuracy_mean"],
                    row["p0_detected_test_seeds"],
                ]
                for row in summary_rows
            ],
        ),
        "",
        "## Outputs",
        "",
        f"- Summary: `reports/tables/table_k16_fewshot_summary{tag}.csv`",
        f"- By seed: `reports/tables/table_k16_fewshot_by_seed{tag}.csv`",
        f"- Alarm detail: `reports/tables/table_k16_fewshot_alarm_by_alarm{tag}.csv`",
        f"- Threshold curve: `reports/tables/table_k16_fewshot_threshold_curve{tag}.csv`",
        f"- Recall-1 operating points: `reports/tables/table_k16_fewshot_recall1_operating_points{tag}.csv`",
        f"- Figure: `{plot_path}`" if plot_path else "- Figure: not generated.",
        "",
        "## Interpretation Boundary",
        "",
        "- K16 is supplementary scarce-alarm-label evidence, not a replacement for the full LOAO K12/K14 result.",
        "- P0 comparability depends on whether P0 is in each few-shot test split; the by-seed table records p0_split.",
        "- This does not resolve the K15 perturbation robustness risk and does not certify field false-alarm probability.",
        "- Current semantic labels remain interpretability/audit evidence, not causal evidence for saliency_k8 unless aligned-frame controls improve.",
        "",
    ]
    report_path = output_path(args.out, tag)
    write_text(report_path, "\n".join(lines))
    append_status(f"K16 few-shot report generated: runs={len(by_seed_rows)}, tag={tag or 'full'}")
    print(f"Wrote {report_path}")
    print(f"Wrote reports/tables/table_k16_fewshot_summary{tag}.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
