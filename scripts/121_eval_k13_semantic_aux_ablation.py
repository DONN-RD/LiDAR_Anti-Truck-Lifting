"""Aggregate K13 semantic auxiliary ablation predictions."""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, exact_upper_bound, fnum, inum, markdown_table, read_csv, read_json, read_yaml, write_csv, write_text


SEMANTIC_VARIANTS = ["event_only", "human_semantic_aux", "shuffled_semantic_aux"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate K13 semantic auxiliary ablation summary.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--run-prefix", default="k13_semantic_aux_ablation")
    parser.add_argument("--keyframe-variant", default="saliency_k8")
    parser.add_argument("--model", default="tcn")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--out", default="reports/k13_semantic_aux_ablation_report.md")
    parser.add_argument("--tag", default="", help="Optional output suffix, e.g. _smoke.")
    return parser.parse_args()


def fmt(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.6f}"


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


def parse_identity(run_dir: Path, prefix: str) -> Tuple[str, str, str, int, str]:
    pattern = rf"^{re.escape(prefix)}_(?P<keyframe>.+)_(?P<semantic>{'|'.join(SEMANTIC_VARIANTS)})_(?P<model>cnn|tcn|transformer)_seed(?P<seed>\d+)_fold(?P<fold>\d+)$"
    match = re.match(pattern, run_dir.name)
    if match:
        return match.group("keyframe"), match.group("semantic"), match.group("model"), int(match.group("seed")), match.group("fold")
    config = read_json(run_dir / "config.json")
    return "", "", str(config.get("model", "")), int(config.get("seed", 0)), ""


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    runs_dir = Path(str(paths.get("runs_dir", "runs")))
    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    hard_alarm = str(paths.get("hard_alarm_event_id", "alarm:portatl_alarm_0001"))
    run_dirs = sorted([path for path in runs_dir.glob(f"{args.run_prefix}_{args.keyframe_variant}_*_seed*_fold*") if (path / "test_predictions.csv").exists()])
    if not run_dirs:
        raise RuntimeError(f"No K13 run dirs found under {runs_dir}")

    detail_rows: List[Dict[str, object]] = []
    alarm_rows: List[Dict[str, object]] = []
    grouped: Dict[Tuple[str, str, str, int], List[Dict[str, str]]] = defaultdict(list)
    for run_dir in run_dirs:
        keyframe, semantic_variant, model, seed, fold = parse_identity(run_dir, args.run_prefix)
        if keyframe != args.keyframe_variant or model != args.model or seed != args.seed:
            continue
        test_rows = read_csv(run_dir / "test_predictions.csv")
        grouped[(keyframe, semantic_variant, model, seed)].extend(test_rows)
        metrics = confusion(test_rows, args.threshold)
        heldout = next((row for row in test_rows if inum(row.get("label_id")) == 1), {})
        detail_rows.append(
            {
                "keyframe_variant": keyframe,
                "semantic_variant": semantic_variant,
                "run_name": run_dir.name,
                "model": model,
                "seed": seed,
                "fold": fold,
                "heldout_alarm": heldout.get("event_id", ""),
                "heldout_score": fmt(fnum(heldout.get("score"))),
                "heldout_detected": "yes" if fnum(heldout.get("score")) >= args.threshold else "no",
                "false_alarms": metrics["fp"],
                "test_safe": metrics["n_safe"],
                "run_dir": str(run_dir),
            }
        )
        alarm_rows.append(
            {
                "keyframe_variant": keyframe,
                "semantic_variant": semantic_variant,
                "model": model,
                "seed": seed,
                "fold": fold,
                "heldout_alarm": heldout.get("event_id", ""),
                "score": fmt(fnum(heldout.get("score"))),
                "detected": "yes" if fnum(heldout.get("score")) >= args.threshold else "no",
                "is_p0": "yes" if heldout.get("event_id") == hard_alarm else "no",
                "false_alarms": metrics["fp"],
                "test_safe": metrics["n_safe"],
            }
        )

    summary_rows: List[Dict[str, object]] = []
    threshold_rows: List[Dict[str, object]] = []
    for (keyframe, semantic_variant, model, seed), rows in sorted(grouped.items()):
        metrics = confusion(rows, args.threshold)
        p0 = next((row for row in rows if row.get("event_id") == hard_alarm), None)
        missed = sorted([row.get("event_id", "") for row in rows if inum(row.get("label_id")) == 1 and fnum(row.get("score")) < args.threshold])
        summary_rows.append(
            {
                "keyframe_variant": keyframe,
                "semantic_variant": semantic_variant,
                "model": model,
                "seed": seed,
                "folds": len([row for row in detail_rows if row["keyframe_variant"] == keyframe and row["semantic_variant"] == semantic_variant]),
                "alarm_detected": f"{metrics['tp']}/{metrics['n_alarm']}",
                "false_alarms": f"{metrics['fp']}/{metrics['n_safe']}",
                "alarm_recall": fmt(metrics["alarm_recall"]),
                "safe_false_alarm_rate": fmt(metrics["safe_false_alarm_rate"]),
                "balanced_accuracy": fmt(metrics["balanced_accuracy"]),
                "f1": fmt(metrics["f1"]),
                "miss_upper95": fmt(exact_upper_bound(int(metrics["fn"]), int(metrics["n_alarm"]), args.confidence)),
                "false_alarm_upper95": fmt(exact_upper_bound(int(metrics["fp"]), int(metrics["n_safe"]), args.confidence)),
                "p0_score": "" if p0 is None else fmt(fnum(p0.get("score"))),
                "p0_detected": "" if p0 is None else ("yes" if fnum(p0.get("score")) >= args.threshold else "no"),
                "missed_alarm_events": ";".join(missed),
            }
        )
        for threshold in sorted(set([i / 100 for i in range(101)] + [fnum(row.get("score")) for row in rows])):
            cur = confusion(rows, threshold)
            threshold_rows.append(
                {
                    "keyframe_variant": keyframe,
                    "semantic_variant": semantic_variant,
                    "model": model,
                    "seed": seed,
                    "threshold": fmt(threshold),
                    "alarm_detected": f"{cur['tp']}/{cur['n_alarm']}",
                    "false_alarms": f"{cur['fp']}/{cur['n_safe']}",
                    "alarm_recall": fmt(cur["alarm_recall"]),
                    "safe_false_alarm_rate": fmt(cur["safe_false_alarm_rate"]),
                    "balanced_accuracy": fmt(cur["balanced_accuracy"]),
                }
            )

    by_sem = {row["semantic_variant"]: row for row in summary_rows}
    negative_rows: List[Dict[str, object]] = []
    human = by_sem.get("human_semantic_aux")
    event_only = by_sem.get("event_only")
    shuffled = by_sem.get("shuffled_semantic_aux")
    if human and event_only:
        negative_rows.append(
            {
                "comparison": "human_semantic_aux_minus_event_only",
                "delta_alarm_recall": fmt(fnum(human["alarm_recall"]) - fnum(event_only["alarm_recall"])),
                "delta_false_alarm_rate": fmt(fnum(human["safe_false_alarm_rate"]) - fnum(event_only["safe_false_alarm_rate"])),
                "delta_balanced_accuracy": fmt(fnum(human["balanced_accuracy"]) - fnum(event_only["balanced_accuracy"])),
                "human_p0_detected": human["p0_detected"],
                "other_p0_detected": event_only["p0_detected"],
            }
        )
    if human and shuffled:
        negative_rows.append(
            {
                "comparison": "human_semantic_aux_minus_shuffled_semantic_aux",
                "delta_alarm_recall": fmt(fnum(human["alarm_recall"]) - fnum(shuffled["alarm_recall"])),
                "delta_false_alarm_rate": fmt(fnum(human["safe_false_alarm_rate"]) - fnum(shuffled["safe_false_alarm_rate"])),
                "delta_balanced_accuracy": fmt(fnum(human["balanced_accuracy"]) - fnum(shuffled["balanced_accuracy"])),
                "human_p0_detected": human["p0_detected"],
                "other_p0_detected": shuffled["p0_detected"],
            }
        )

    tag = args.tag
    write_csv(
        tables_dir / f"table_k13_semantic_aux_ablation_summary{tag}.csv",
        summary_rows,
        [
            "keyframe_variant",
            "semantic_variant",
            "model",
            "seed",
            "folds",
            "alarm_detected",
            "false_alarms",
            "alarm_recall",
            "safe_false_alarm_rate",
            "balanced_accuracy",
            "f1",
            "miss_upper95",
            "false_alarm_upper95",
            "p0_score",
            "p0_detected",
            "missed_alarm_events",
        ],
    )
    write_csv(
        tables_dir / f"table_k13_semantic_aux_alarm_by_alarm{tag}.csv",
        alarm_rows,
        ["keyframe_variant", "semantic_variant", "model", "seed", "fold", "heldout_alarm", "score", "detected", "is_p0", "false_alarms", "test_safe"],
    )
    write_csv(
        tables_dir / f"table_k13_semantic_aux_negative_control{tag}.csv",
        negative_rows,
        ["comparison", "delta_alarm_recall", "delta_false_alarm_rate", "delta_balanced_accuracy", "human_p0_detected", "other_p0_detected"],
    )
    write_csv(
        tables_dir / f"table_k13_semantic_aux_threshold_curve{tag}.csv",
        threshold_rows,
        ["keyframe_variant", "semantic_variant", "model", "seed", "threshold", "alarm_detected", "false_alarms", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy"],
    )

    alignment_text = "K13 semantic alignment audit table not found."
    alignment_rows = read_csv(tables_dir / "table_k13_semantic_alignment.csv")
    if alignment_rows:
        exact = sum(1 for row in alignment_rows if row.get("exact_match") == "yes")
        with_gold = sum(1 for row in alignment_rows if row.get("exact_match") != "no_gold")
        within1 = sum(1 for row in alignment_rows if row.get("within_1") == "yes")
        alignment_text = f"Semantic alignment for {args.keyframe_variant}: exact {exact}/{with_gold}, within-one-frame {within1}/{with_gold}."

    report = "\n".join(
        [
            "# K13 Semantic Auxiliary Ablation Report",
            "",
            "## Summary",
            "",
            markdown_table(
                ["semantic variant", "folds", "alarm detected", "false alarms", "BA", "P0 detected"],
                [
                    [
                        row["semantic_variant"],
                        row["folds"],
                        row["alarm_detected"],
                        row["false_alarms"],
                        row["balanced_accuracy"],
                        row["p0_detected"],
                    ]
                    for row in summary_rows
                ],
            ),
            "",
            "## Negative Controls",
            "",
            markdown_table(
                ["comparison", "delta recall", "delta FAR", "delta BA", "human P0", "other P0"],
                [
                    [
                        row["comparison"],
                        row["delta_alarm_recall"],
                        row["delta_false_alarm_rate"],
                        row["delta_balanced_accuracy"],
                        row["human_p0_detected"],
                        row["other_p0_detected"],
                    ]
                    for row in negative_rows
                ],
            ),
            "",
            "## Alignment Audit",
            "",
            f"- {alignment_text}",
            "",
            "## Boundary",
            "",
            "- K13 tests whether the semantic auxiliary objective contributes beyond keyframe representation.",
            "- If semantic labels are not aligned with saliency-selected frames, the semantic-aux result should be interpreted as a methodology/negative-control audit, not proof of object-level semantic causality.",
            "- Event-only results remain valid event-level representation evidence.",
            "",
        ]
    )
    report_path = Path(args.out)
    if tag and args.out == "reports/k13_semantic_aux_ablation_report.md":
        report_path = Path(f"reports/k13_semantic_aux_ablation_report{tag}.md")
    write_text(report_path, report)
    append_status(f"K13 semantic auxiliary ablation summary generated from {len(run_dirs)} run dirs")
    print(f"Wrote {report_path}")
    print(f"Wrote {tables_dir / f'table_k13_semantic_aux_ablation_summary{tag}.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
