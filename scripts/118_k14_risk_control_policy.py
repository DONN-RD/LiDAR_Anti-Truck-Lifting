"""Build K14 operating curves and layered risk-control policies."""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.atl_lidar_next.common import append_status, exact_upper_bound, fnum, inum, markdown_table, read_csv, read_yaml, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate K14 risk operating curves and layered policy tables.")
    parser.add_argument("--paths", default="configs/k11_k18_paths.yaml")
    parser.add_argument("--run-prefix", default="k12_keyframe_ablation")
    parser.add_argument("--variants", default=None, help="Comma-separated variant filter.")
    parser.add_argument("--model", default="tcn")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--baseline-false-alarms", type=int, default=9)
    parser.add_argument("--confidence", type=float, default=0.95)
    parser.add_argument("--tag", default="", help="Optional output suffix, e.g. _smoke.")
    parser.add_argument("--out", default=None)
    return parser.parse_args()


def parse_run_identity(run_dir: Path, prefix: str) -> Tuple[str, str, int, str]:
    pattern = rf"^{re.escape(prefix)}_(?P<variant>.+)_(?P<model>cnn|tcn|transformer)_seed(?P<seed>\d+)_fold(?P<fold>\d+)$"
    match = re.match(pattern, run_dir.name)
    if match:
        return match.group("variant"), match.group("model"), int(match.group("seed")), match.group("fold")
    pattern_k11 = rf"^{re.escape(prefix)}_(?P<model>cnn|tcn|transformer)_seed(?P<seed>\d+)_fold(?P<fold>\d+)$"
    match = re.match(pattern_k11, run_dir.name)
    if match:
        return prefix, match.group("model"), int(match.group("seed")), match.group("fold")
    return "", "", 0, ""


def selected_variants(value: str | None) -> set[str] | None:
    if not value:
        return None
    return {item.strip() for item in value.split(",") if item.strip()}


def load_grouped_predictions(args: argparse.Namespace, runs_dir: Path) -> Dict[Tuple[str, str, int], List[Dict[str, object]]]:
    variants = selected_variants(args.variants)
    grouped: Dict[Tuple[str, str, int], List[Dict[str, object]]] = defaultdict(list)
    for run_dir in sorted(runs_dir.glob(f"{args.run_prefix}_*_seed*_fold*")):
        pred_path = run_dir / "test_predictions.csv"
        if not pred_path.exists():
            continue
        variant, model, seed, fold = parse_run_identity(run_dir, args.run_prefix)
        if not variant or model != args.model or seed != args.seed:
            continue
        if variants is not None and variant not in variants:
            continue
        for row in read_csv(pred_path):
            item = dict(row)
            item["variant"] = variant
            item["model"] = model
            item["seed"] = seed
            item["fold"] = fold
            item["run_dir"] = str(run_dir)
            grouped[(variant, model, seed)].append(item)
    return grouped


def threshold_grid(scores: Sequence[float]) -> List[float]:
    base = [idx / 100.0 for idx in range(101)]
    values = set(base)
    values.update(float(score) for score in scores)
    values.update(max(0.0, min(1.0, float(score) - 1e-9)) for score in scores)
    values.update(max(0.0, min(1.0, float(score) + 1e-9)) for score in scores)
    return sorted(values)


def single_threshold_metrics(rows: Sequence[Dict[str, object]], threshold: float) -> Dict[str, object]:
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
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "alarm_detected": f"{tp}/{n_alarm}",
        "false_alarms": f"{fp}/{n_safe}",
        "alarm_recall": recall,
        "safe_false_alarm_rate": far,
        "balanced_accuracy": 0.5 * (recall + specificity),
    }


def layered_metrics(rows: Sequence[Dict[str, object]], notify_threshold: float, stop_threshold: float) -> Dict[str, object]:
    if stop_threshold < notify_threshold:
        stop_threshold = notify_threshold
    ntp = nfp = ntn = nfn = 0
    stp = sfp = stn = sfn = 0
    unknown_alarm = unknown_safe = 0
    for row in rows:
        label = inum(row.get("label_id"))
        score = fnum(row.get("score"))
        notify = score >= notify_threshold
        stop = score >= stop_threshold
        unknown = notify and not stop
        if label == 1 and notify:
            ntp += 1
        elif label == 1:
            nfn += 1
        elif notify:
            nfp += 1
        else:
            ntn += 1
        if label == 1 and stop:
            stp += 1
        elif label == 1:
            sfn += 1
        elif stop:
            sfp += 1
        else:
            stn += 1
        if unknown and label == 1:
            unknown_alarm += 1
        elif unknown:
            unknown_safe += 1
    n_alarm = ntp + nfn
    n_safe = nfp + ntn
    return {
        "notify_threshold": notify_threshold,
        "stop_threshold": stop_threshold,
        "notification_alarm_detected": f"{ntp}/{n_alarm}",
        "false_notifications": f"{nfp}/{n_safe}",
        "notification_recall": ntp / n_alarm if n_alarm else 0.0,
        "false_notification_rate": nfp / n_safe if n_safe else 0.0,
        "stop_alarm_detected": f"{stp}/{n_alarm}",
        "false_stops": f"{sfp}/{n_safe}",
        "stop_recall": stp / n_alarm if n_alarm else 0.0,
        "false_stop_rate": sfp / n_safe if n_safe else 0.0,
        "unknown_alarm_count": unknown_alarm,
        "unknown_safe_count": unknown_safe,
        "unknown_count": unknown_alarm + unknown_safe,
        "unknown_rate": (unknown_alarm + unknown_safe) / max(1, len(rows)),
        "n_alarm": n_alarm,
        "n_safe": n_safe,
    }


def best_recall1_threshold(curve_rows: Sequence[Dict[str, object]]) -> Dict[str, object] | None:
    rows = [row for row in curve_rows if fnum(row.get("alarm_recall")) >= 1.0]
    if not rows:
        return None
    rows = sorted(rows, key=lambda row: (inum(str(row.get("false_alarms", "0/0")).split("/")[0]), -fnum(row.get("threshold"))))
    return rows[0]


def best_target_false_stop(curve_rows: Sequence[Dict[str, object]], target_fp: int) -> Dict[str, object] | None:
    rows = [row for row in curve_rows if inum(str(row.get("false_alarms", "0/0")).split("/")[0]) <= target_fp]
    if not rows:
        return None
    rows = sorted(
        rows,
        key=lambda row: (
            -fnum(row.get("alarm_recall")),
            inum(str(row.get("false_alarms", "0/0")).split("/")[0]),
            -fnum(row.get("threshold")),
        ),
    )
    return rows[0]


def best_balanced_accuracy(curve_rows: Sequence[Dict[str, object]]) -> Dict[str, object]:
    return sorted(curve_rows, key=lambda row: (-fnum(row.get("balanced_accuracy")), inum(str(row.get("false_alarms", "0/0")).split("/")[0])))[0]


def fmt(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, str):
        return value
    return f"{float(value):.9f}"


def add_policy_row(
    rows: List[Dict[str, object]],
    variant: str,
    model: str,
    seed: int,
    policy: str,
    pred_rows: Sequence[Dict[str, object]],
    notify_threshold: float,
    stop_threshold: float,
    confidence: float,
) -> None:
    metrics = layered_metrics(pred_rows, notify_threshold, stop_threshold)
    false_stop_count = inum(str(metrics["false_stops"]).split("/")[0])
    false_notify_count = inum(str(metrics["false_notifications"]).split("/")[0])
    rows.append(
        {
            "variant": variant,
            "model": model,
            "seed": seed,
            "policy": policy,
            "notify_threshold": fmt(metrics["notify_threshold"]),
            "stop_threshold": fmt(metrics["stop_threshold"]),
            "notification_alarm_detected": metrics["notification_alarm_detected"],
            "false_notifications": metrics["false_notifications"],
            "notification_recall": fmt(metrics["notification_recall"]),
            "false_notification_rate": fmt(metrics["false_notification_rate"]),
            "stop_alarm_detected": metrics["stop_alarm_detected"],
            "false_stops": metrics["false_stops"],
            "stop_recall": fmt(metrics["stop_recall"]),
            "false_stop_rate": fmt(metrics["false_stop_rate"]),
            "unknown_alarm_count": metrics["unknown_alarm_count"],
            "unknown_safe_count": metrics["unknown_safe_count"],
            "unknown_rate": fmt(metrics["unknown_rate"]),
            "false_notification_upper95": fmt(exact_upper_bound(false_notify_count, int(metrics["n_safe"]), confidence)),
            "false_stop_upper95": fmt(exact_upper_bound(false_stop_count, int(metrics["n_safe"]), confidence)),
        }
    )


def make_figures(curve_rows: Sequence[Dict[str, object]], policy_rows: Sequence[Dict[str, object]], tag: str) -> List[str]:
    written: List[str] = []
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return written

    figures_dir = Path("paper/figures")
    figures_dir.mkdir(parents=True, exist_ok=True)
    suffix = tag or ""

    fig, ax = plt.subplots(figsize=(7, 4.5))
    grouped: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for row in curve_rows:
        grouped[str(row["variant"])].append(row)
    for variant, rows in sorted(grouped.items()):
        rows = sorted(rows, key=lambda row: fnum(row.get("safe_false_alarm_rate")))
        ax.plot(
            [fnum(row.get("safe_false_alarm_rate")) for row in rows],
            [fnum(row.get("alarm_recall")) for row in rows],
            label=variant,
            linewidth=1.5,
        )
    ax.set_xlabel("Safe false notification rate")
    ax.set_ylabel("Alarm recall")
    ax.set_title("K14 recall-FAR operating curve")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)
    out = figures_dir / f"fig_k14_recall_far_curve{suffix}.png"
    fig.tight_layout()
    fig.savefig(out, dpi=180)
    plt.close(fig)
    written.append(str(out))

    selected = [row for row in policy_rows if row["policy"] in {"single_recall1", "layered_recall1_notify_k5_stop"}]
    if selected:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        labels = [f"{row['variant']}:{row['policy']}" for row in selected]
        x = np.arange(len(labels))
        ax.bar(x - 0.18, [fnum(row["notification_recall"]) for row in selected], width=0.36, label="notify recall")
        ax.bar(x + 0.18, [fnum(row["false_stop_rate"]) for row in selected], width=0.36, label="false stop rate")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
        ax.set_ylim(0.0, 1.05)
        ax.set_title("K14 layered policy tradeoff")
        ax.grid(True, axis="y", alpha=0.25)
        ax.legend(fontsize=8)
        out = figures_dir / f"fig_k14_policy_tradeoff{suffix}.png"
        fig.tight_layout()
        fig.savefig(out, dpi=180)
        plt.close(fig)
        written.append(str(out))
    return written


def main() -> int:
    args = parse_args()
    paths = read_yaml(args.paths)
    runs_dir = Path(str(paths.get("runs_dir", "runs")))
    tables_dir = Path(str(paths.get("tables_dir", "reports/tables")))
    report_path = Path(args.out or f"reports/k14_risk_control_report{args.tag}.md")
    grouped = load_grouped_predictions(args, runs_dir)
    if not grouped:
        raise RuntimeError(f"No prediction rows found for prefix={args.run_prefix}, model={args.model}, seed={args.seed}")

    curve_rows: List[Dict[str, object]] = []
    recall1_rows: List[Dict[str, object]] = []
    policy_rows: List[Dict[str, object]] = []

    for (variant, model, seed), pred_rows in sorted(grouped.items()):
        scores = [fnum(row.get("score")) for row in pred_rows]
        local_curve: List[Dict[str, object]] = []
        for threshold in threshold_grid(scores):
            metrics = single_threshold_metrics(pred_rows, threshold)
            row = {
                "variant": variant,
                "model": model,
                "seed": seed,
                "threshold_value": threshold,
                "threshold": fmt(threshold),
                **{key: fmt(value) if isinstance(value, float) else value for key, value in metrics.items()},
            }
            curve_rows.append(row)
            local_curve.append(row)
        recall1 = best_recall1_threshold(local_curve)
        strict = best_target_false_stop(local_curve, args.baseline_false_alarms)
        best_ba = best_balanced_accuracy(local_curve)
        if recall1 is not None:
            recall1_rows.append(
                {
                    "variant": variant,
                    "model": model,
                    "seed": seed,
                    "threshold": fmt(recall1["threshold_value"]),
                    "alarm_detected": recall1["alarm_detected"],
                    "false_alarms": recall1["false_alarms"],
                    "alarm_recall": recall1["alarm_recall"],
                    "safe_false_alarm_rate": recall1["safe_false_alarm_rate"],
                    "balanced_accuracy": recall1["balanced_accuracy"],
                }
            )
        add_policy_row(policy_rows, variant, model, seed, "single_default05", pred_rows, 0.5, 0.5, args.confidence)
        if recall1 is not None:
            recall_thr = float(recall1["threshold_value"])
            add_policy_row(policy_rows, variant, model, seed, "single_recall1", pred_rows, recall_thr, recall_thr, args.confidence)
        if strict is not None:
            strict_thr = float(strict["threshold_value"])
            add_policy_row(policy_rows, variant, model, seed, "single_k5_false_stop", pred_rows, strict_thr, strict_thr, args.confidence)
        if recall1 is not None and strict is not None:
            recall_thr = float(recall1["threshold_value"])
            strict_thr = max(recall_thr, float(strict["threshold_value"]))
            add_policy_row(
                policy_rows,
                variant,
                model,
                seed,
                "layered_recall1_notify_k5_stop",
                pred_rows,
                recall_thr,
                strict_thr,
                args.confidence,
            )
        add_policy_row(
            policy_rows,
            variant,
            model,
            seed,
            "single_best_ba",
            pred_rows,
            float(best_ba["threshold_value"]),
            float(best_ba["threshold_value"]),
            args.confidence,
        )

    tag = args.tag
    write_csv(
        tables_dir / f"table_k14_operating_curve{tag}.csv",
        curve_rows,
        [
            "variant",
            "model",
            "seed",
            "threshold",
            "alarm_detected",
            "false_alarms",
            "alarm_recall",
            "safe_false_alarm_rate",
            "balanced_accuracy",
            "tp",
            "fp",
            "tn",
            "fn",
            "n_alarm",
            "n_safe",
        ],
    )
    write_csv(
        tables_dir / f"table_k14_recall1_thresholds{tag}.csv",
        recall1_rows,
        ["variant", "model", "seed", "threshold", "alarm_detected", "false_alarms", "alarm_recall", "safe_false_alarm_rate", "balanced_accuracy"],
    )
    write_csv(
        tables_dir / f"table_k14_layered_policy{tag}.csv",
        policy_rows,
        [
            "variant",
            "model",
            "seed",
            "policy",
            "notify_threshold",
            "stop_threshold",
            "notification_alarm_detected",
            "false_notifications",
            "notification_recall",
            "false_notification_rate",
            "stop_alarm_detected",
            "false_stops",
            "stop_recall",
            "false_stop_rate",
            "unknown_alarm_count",
            "unknown_safe_count",
            "unknown_rate",
            "false_notification_upper95",
            "false_stop_upper95",
        ],
    )
    figures = make_figures(curve_rows, policy_rows, tag)

    focus_rows = [row for row in policy_rows if row["variant"] == "saliency_k8"]
    if not focus_rows:
        focus_rows = policy_rows[:10]
    report = "\n".join(
        [
            "# K14 Risk-Controlled Operating Report",
            "",
            "## Recall-1 Thresholds",
            "",
            markdown_table(
                ["variant", "threshold", "alarm detected", "false alarms", "FAR"],
                [
                    [row["variant"], row["threshold"], row["alarm_detected"], row["false_alarms"], row["safe_false_alarm_rate"]]
                    for row in recall1_rows
                ],
            ),
            "",
            "## Layered Policy Focus",
            "",
            markdown_table(
                ["variant", "policy", "notify thr", "stop thr", "notify recall", "false notify", "stop recall", "false stop", "unknown alarms", "unknown safes"],
                [
                    [
                        row["variant"],
                        row["policy"],
                        row["notify_threshold"],
                        row["stop_threshold"],
                        row["notification_alarm_detected"],
                        row["false_notifications"],
                        row["stop_alarm_detected"],
                        row["false_stops"],
                        row["unknown_alarm_count"],
                        row["unknown_safe_count"],
                    ]
                    for row in focus_rows
                ],
            ),
            "",
            "## Interpretation",
            "",
            "- K14 separates notification from confirmed stop decisions; it does not certify field risk.",
            f"- The false-stop target row uses the K5 semantic-aux reference false alarms ({args.baseline_false_alarms}/520) as a development comparator.",
            "- Rows with high notification recall and lower stop false alarms should be treated as triage policies requiring operator/secondary confirmation.",
            "- Replay/live domain-gap evidence still prevents online equivalence claims.",
            "",
            "## Outputs",
            "",
            f"- `reports/tables/table_k14_operating_curve{tag}.csv`",
            f"- `reports/tables/table_k14_recall1_thresholds{tag}.csv`",
            f"- `reports/tables/table_k14_layered_policy{tag}.csv`",
            *[f"- `{path}`" for path in figures],
            "",
        ]
    )
    write_text(report_path, report)
    append_status(f"K14 risk operating report generated: {report_path}")
    print(f"Wrote {report_path}")
    print(f"Wrote {tables_dir / f'table_k14_layered_policy{tag}.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
