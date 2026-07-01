"""Build threshold operating curves from existing ACML predictions."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import math
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import matplotlib.pyplot as plt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sweep thresholds for existing ACML predictions.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--risk-config", default="configs/risk_policy.yaml", help="Risk policy YAML.")
    parser.add_argument("--run-prefix", required=True, help="Run prefix to analyze.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def load_risk_policy(path: Path) -> Dict[str, float]:
    text = path.read_text(encoding="utf-8")
    policy: Dict[str, float] = {
        "threshold_start": 0.0,
        "threshold_stop": 1.0,
        "threshold_num": 1001.0,
        "risk_target_false_alarm": 0.001,
        "notification_recall_target": 1.0,
    }
    current_section = ""
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.strip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()
        if line.endswith(":") and indent == 0:
            current_section = line[:-1]
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        try:
            number = float(value)
        except ValueError:
            continue
        if current_section == "threshold_grid":
            policy[f"threshold_{key}"] = number
        else:
            policy[key] = number
    return policy


def thresholds_from_policy(policy: Dict[str, float]) -> List[float]:
    start = float(policy.get("threshold_start", 0.0))
    stop = float(policy.get("threshold_stop", 1.0))
    num = int(policy.get("threshold_num", 1001))
    if num <= 1:
        return [start]
    step = (stop - start) / (num - 1)
    return [start + i * step for i in range(num)]


def family_from_name(name: str, run_prefix: str) -> Tuple[str, str, str]:
    suffix = name
    if suffix.startswith(run_prefix + "_"):
        suffix = suffix[len(run_prefix) + 1 :]
    seed = ""
    if "_seed" in suffix:
        base, seed_part = suffix.rsplit("_seed", 1)
        seed = seed_part
    else:
        base = suffix
    mapping = [
        ("classical_rf", "Classical RF"),
        ("rule", "Rule baseline"),
        ("frog_ssl_cnn_transformer", "FROG SSL + Transformer"),
        ("frog_ssl_cnn_tcn", "FROG SSL + TCN"),
        ("frog_ssl_cnn1d", "FROG SSL + CNN1D"),
        ("cnn_transformer", "ATL Transformer"),
        ("cnn_tcn", "ATL TCN"),
        ("cnn1d", "ATL CNN1D"),
        ("ours_sem_motion", "Ours semantic-motion"),
    ]
    for prefix, family in mapping:
        if base.startswith(prefix):
            return base, family, seed
    return base, base, seed


def read_predictions(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if row.get("split", "test") != "test":
                continue
            rows.append(
                {
                    "event_id": row.get("event_id", ""),
                    "label": int(float(row.get("label_id", "0"))),
                    "score": float(row.get("score", "0")),
                    "prediction": int(float(row.get("prediction", "0"))),
                }
            )
    return rows


def metric_row(labels: List[int], scores: List[float], threshold: float) -> Dict[str, float]:
    preds = [1 if score >= threshold else 0 for score in scores]
    tp = sum(1 for y, p in zip(labels, preds) if y == 1 and p == 1)
    fp = sum(1 for y, p in zip(labels, preds) if y == 0 and p == 1)
    tn = sum(1 for y, p in zip(labels, preds) if y == 0 and p == 0)
    fn = sum(1 for y, p in zip(labels, preds) if y == 1 and p == 0)
    n_alarm = tp + fn
    n_safe = tn + fp
    n_total = len(labels)
    recall = tp / n_alarm if n_alarm else 0.0
    miss_rate = fn / n_alarm if n_alarm else 0.0
    far = fp / n_safe if n_safe else 0.0
    specificity = tn / n_safe if n_safe else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    notification_rate = (tp + fp) / n_total if n_total else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    ba = 0.5 * (recall + specificity)
    return {
        "threshold": threshold,
        "n_total": n_total,
        "n_alarm": n_alarm,
        "n_safe": n_safe,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "alarm_recall": recall,
        "miss_rate": miss_rate,
        "safe_false_alarm_rate": far,
        "precision": precision,
        "notification_rate": notification_rate,
        "f1": f1,
        "balanced_accuracy": ba,
    }


def average_precision(labels: List[int], scores: List[float]) -> float:
    pairs = sorted(zip(scores, labels), reverse=True)
    positives = sum(labels)
    if positives == 0:
        return 0.0
    tp = 0
    fp = 0
    area = 0.0
    prev_recall = 0.0
    for _, label in pairs:
        if label == 1:
            tp += 1
        else:
            fp += 1
        recall = tp / positives
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        area += precision * max(0.0, recall - prev_recall)
        prev_recall = recall
    return area


def write_csv(path: Path, rows: List[Dict[str, object]], fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def find_operating_points(
    curve_rows: List[Dict[str, object]], false_alarm_target: float
) -> List[Dict[str, object]]:
    grouped: Dict[str, List[Dict[str, object]]] = {}
    for row in curve_rows:
        grouped.setdefault(str(row["method"]), []).append(row)

    output: List[Dict[str, object]] = []
    for method, rows in grouped.items():
        recall1 = [row for row in rows if float(row["alarm_recall"]) >= 1.0]
        if recall1:
            recall1_best = min(
                recall1,
                key=lambda row: (
                    float(row["safe_false_alarm_rate"]),
                    -float(row["threshold"]),
                    float(row["notification_rate"]),
                ),
            )
        else:
            recall1_best = max(rows, key=lambda row: float(row["alarm_recall"]))

        far_ok = [
            row for row in rows if float(row["safe_false_alarm_rate"]) <= false_alarm_target
        ]
        if far_ok:
            far_best = max(
                far_ok,
                key=lambda row: (
                    float(row["alarm_recall"]),
                    float(row["threshold"]),
                    -float(row["safe_false_alarm_rate"]),
                ),
            )
        else:
            far_best = min(rows, key=lambda row: float(row["safe_false_alarm_rate"]))

        output.append(
            {
                "method": method,
                "family": recall1_best["family"],
                "seed": recall1_best["seed"],
                "n_alarm": recall1_best["n_alarm"],
                "n_safe": recall1_best["n_safe"],
                "recall1_available": "yes" if recall1 else "no",
                "recall1_threshold": recall1_best["threshold"],
                "recall1_alarm_recall": recall1_best["alarm_recall"],
                "recall1_safe_false_alarm_rate": recall1_best["safe_false_alarm_rate"],
                "recall1_precision": recall1_best["precision"],
                "recall1_notification_rate": recall1_best["notification_rate"],
                "far_target": false_alarm_target,
                "far_target_available": "yes" if far_ok else "no",
                "far_target_threshold": far_best["threshold"],
                "far_target_alarm_recall": far_best["alarm_recall"],
                "far_target_safe_false_alarm_rate": far_best["safe_false_alarm_rate"],
                "far_target_precision": far_best["precision"],
                "far_target_notification_rate": far_best["notification_rate"],
            }
        )
    return sorted(output, key=lambda row: (str(row["family"]), str(row["method"])))


def table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    def clean(value: object) -> str:
        return str(value).replace("\n", " ").replace("|", "\\|")

    header_list = list(headers)
    lines = [
        "| " + " | ".join(header_list) + " |",
        "| " + " | ".join(["---"] * len(header_list)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(clean(cell) for cell in row) + " |")
    return "\n".join(lines)


def write_summary(
    path: Path,
    run_prefix: str,
    run_count: int,
    curve_count: int,
    op_rows: List[Dict[str, object]],
    ap_rows: List[Dict[str, object]],
) -> None:
    best = max(ap_rows, key=lambda row: float(row["auprc"])) if ap_rows else None
    family_recall1: Dict[str, List[float]] = {}
    for row in op_rows:
        family_recall1.setdefault(str(row["family"]), []).append(
            float(row["recall1_safe_false_alarm_rate"])
        )
    family_rows = []
    for family, values in sorted(family_recall1.items()):
        family_rows.append((family, len(values), f"{sum(values) / len(values):.6f}", min(values)))

    lines = [
        "# Threshold Operating Curve Summary",
        "",
        f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- Run prefix: `{run_prefix}`",
        f"- Prediction runs: {run_count}",
        f"- Curve rows: {curve_count}",
        "",
        "## Best AUPRC Run",
        "",
        f"- `{best['method']}` AUPRC={float(best['auprc']):.6f}" if best else "- none",
        "",
        "## Recall=1 False Alarm Summary By Family",
        "",
        table(
            ["Family", "Runs", "Mean recall=1 FAR", "Min recall=1 FAR"],
            family_rows,
        ),
        "",
        "## Interpretation",
        "",
        "- These are development operating points from small held-out event splits.",
        "- A recall=1 point on 3 alarm events per seed does not certify field miss risk.",
        "- Use scripts/68_exact_risk_report.py for exact binomial risk bounds.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_curve_figure(curve_rows: List[Dict[str, object]], out_png: Path, out_pdf: Path) -> None:
    families = sorted({str(row["family"]) for row in curve_rows})
    plt.figure(figsize=(8, 5))
    for family in families:
        rows = [row for row in curve_rows if row["family"] == family]
        by_threshold: Dict[float, List[Tuple[float, float]]] = {}
        for row in rows:
            by_threshold.setdefault(float(row["threshold"]), []).append(
                (float(row["safe_false_alarm_rate"]), float(row["alarm_recall"]))
            )
        xs = []
        ys = []
        for threshold in sorted(by_threshold):
            values = by_threshold[threshold]
            xs.append(sum(value[0] for value in values) / len(values))
            ys.append(sum(value[1] for value in values) / len(values))
        plt.plot(xs, ys, linewidth=1.6, label=family)
    plt.xlabel("Safe false alarm rate")
    plt.ylabel("Alarm recall")
    plt.title("Recall vs false alarm operating curve")
    plt.xlim(-0.01, 1.01)
    plt.ylim(-0.02, 1.02)
    plt.grid(True, alpha=0.25)
    plt.legend(fontsize=7, loc="lower right")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_png, dpi=200)
    plt.savefig(out_pdf)
    plt.close()


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    policy = load_risk_policy(Path(args.risk_config))
    thresholds = thresholds_from_policy(policy)
    false_alarm_target = float(policy.get("risk_target_false_alarm", 0.001))
    root = Path(paths["root"])
    runs_dir = Path(paths["runs_dir"])
    reports_dir = Path(paths["reports_dir"])
    figures_dir = root / "paper" / "figures"

    curve_rows: List[Dict[str, object]] = []
    ap_rows: List[Dict[str, object]] = []
    run_count = 0
    for run_dir in sorted(path for path in runs_dir.glob(f"{args.run_prefix}*") if path.is_dir()):
        pred_path = run_dir / "predictions.csv"
        if not pred_path.exists():
            continue
        rows = read_predictions(pred_path)
        if not rows:
            continue
        run_count += 1
        method, family, seed = family_from_name(run_dir.name, args.run_prefix)
        labels = [int(row["label"]) for row in rows]
        scores = [float(row["score"]) for row in rows]
        ap_rows.append(
            {
                "method": run_dir.name,
                "family": family,
                "seed": seed,
                "auprc": average_precision(labels, scores),
            }
        )
        for threshold in thresholds:
            metrics = metric_row(labels, scores, threshold)
            metrics.update({"method": run_dir.name, "family": family, "seed": seed})
            curve_rows.append(metrics)

    if not curve_rows:
        raise RuntimeError(f"No predictions found for run prefix {args.run_prefix}")

    op_rows = find_operating_points(curve_rows, false_alarm_target)

    curve_path = reports_dir / "tables" / "table_operating_curve.csv"
    op_path = reports_dir / "tables" / "table_recall1_operating_points.csv"
    ap_path = reports_dir / "tables" / "table_operating_curve_auprc.csv"
    summary_path = reports_dir / "operating_curve_summary.md"
    curve_fields = [
        "method",
        "family",
        "seed",
        "threshold",
        "n_total",
        "n_alarm",
        "n_safe",
        "tp",
        "fp",
        "tn",
        "fn",
        "alarm_recall",
        "miss_rate",
        "safe_false_alarm_rate",
        "precision",
        "notification_rate",
        "f1",
        "balanced_accuracy",
    ]
    op_fields = [
        "method",
        "family",
        "seed",
        "n_alarm",
        "n_safe",
        "recall1_available",
        "recall1_threshold",
        "recall1_alarm_recall",
        "recall1_safe_false_alarm_rate",
        "recall1_precision",
        "recall1_notification_rate",
        "far_target",
        "far_target_available",
        "far_target_threshold",
        "far_target_alarm_recall",
        "far_target_safe_false_alarm_rate",
        "far_target_precision",
        "far_target_notification_rate",
    ]
    write_csv(curve_path, curve_rows, curve_fields)
    write_csv(op_path, op_rows, op_fields)
    write_csv(ap_path, ap_rows, ["method", "family", "seed", "auprc"])
    make_curve_figure(
        curve_rows,
        figures_dir / "recall_false_alarm_curve.png",
        figures_dir / "recall_false_alarm_curve.pdf",
    )
    write_summary(summary_path, args.run_prefix, run_count, len(curve_rows), op_rows, ap_rows)

    best = max(ap_rows, key=lambda row: float(row["auprc"]))
    print(f"Wrote {curve_path}")
    print(f"Wrote {op_path}")
    print(f"Wrote {ap_path}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {figures_dir / 'recall_false_alarm_curve.png'}")
    print(f"Wrote {figures_dir / 'recall_false_alarm_curve.pdf'}")
    print(f"Prediction runs: {run_count}")
    print(f"Curve rows: {len(curve_rows)}")
    print(f"Best AUPRC run: {best['method']} ({float(best['auprc']):.6f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
