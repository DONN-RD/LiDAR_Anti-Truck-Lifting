"""Evaluate calibrated layered ATL safety-fusion policies on held-out test events."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from atl_lidar.decision.safety_fusion import (
    apply_policy,
    decision_metrics,
    load_seed_scores,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate ATL layered safety-fusion policies.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--risk-config", default="configs/risk_policy.yaml", help="Risk policy YAML.")
    parser.add_argument("--fusion-run", required=True, help="Fusion run directory.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def write_csv(path: Path, rows: List[Dict[str, object]], fields: Iterable[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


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


def family_summary(metrics_rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    grouped: Dict[str, List[Dict[str, object]]] = {}
    for row in metrics_rows:
        grouped.setdefault(str(row["policy"]), []).append(row)
    out = []
    for policy, rows in sorted(grouped.items()):
        out.append(
            {
                "policy": policy,
                "runs": len(rows),
                "notification_recall_mean": sum(float(row["notification_recall"]) for row in rows)
                / len(rows),
                "false_notification_rate_mean": sum(
                    float(row["false_notification_rate"]) for row in rows
                )
                / len(rows),
                "false_stop_rate_mean": sum(float(row["false_stop_rate"]) for row in rows)
                / len(rows),
                "unknown_rate_mean": sum(float(row["unknown_rate"]) for row in rows) / len(rows),
                "alarm_stop_precision_mean": sum(
                    float(row["alarm_stop_precision"]) for row in rows
                )
                / len(rows),
            }
        )
    return out


def build_report(fusion_run: Path, metrics_rows: List[Dict[str, object]]) -> str:
    summary = family_summary(metrics_rows)
    best = sorted(
        summary,
        key=lambda row: (
            -float(row["notification_recall_mean"]),
            float(row["false_notification_rate_mean"]),
            float(row["false_stop_rate_mean"]),
        ),
    )[0]
    return "\n".join(
        [
            "# Safety Fusion Test Evaluation",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Fusion run: `{fusion_run}`",
            f"- Best safety-priority policy: `{best['policy']}`",
            "",
            "## Policy Summary",
            "",
            table(
                [
                    "Policy",
                    "Runs",
                    "Notification recall",
                    "False notification rate",
                    "False stop rate",
                    "Unknown rate",
                    "Alarm-stop precision",
                ],
                [
                    (
                        row["policy"],
                        row["runs"],
                        f"{float(row['notification_recall_mean']):.3f}",
                        f"{float(row['false_notification_rate_mean']):.3f}",
                        f"{float(row['false_stop_rate_mean']):.3f}",
                        f"{float(row['unknown_rate_mean']):.3f}",
                        f"{float(row['alarm_stop_precision_mean']):.3f}",
                    )
                    for row in summary
                ],
            ),
            "",
            "## Notes",
            "",
            "- Metrics are computed on held-out test rows only.",
            "- `unknown` is available as a decision state, but global height failure is not hard-gated in this smoke run.",
            "- Detection height latency remains empty because height_source is unresolved.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    runs_dir = Path(paths["runs_dir"])
    reports_dir = Path(paths["reports_dir"])
    fusion_run = Path(args.fusion_run)
    config = json.loads((fusion_run / "fusion_config.json").read_text(encoding="utf-8"))
    run_prefix = str(config["run_prefix"])
    policies = list(config["policies"])
    seeds = [int(seed) for seed in config["seeds"]]

    prediction_rows: List[Dict[str, object]] = []
    metrics_rows: List[Dict[str, object]] = []
    for seed in seeds:
        rows = load_seed_scores(runs_dir, run_prefix, seed)
        test_rows = [row for row in rows if row.split == "test"]
        thresholds = config["seed_config"][str(seed)]["thresholds"]
        for policy in policies:
            decisions = [apply_policy(row, policy, thresholds) for row in test_rows]
            metrics_rows.append({"seed": seed, "policy": policy, **decision_metrics(test_rows, decisions)})
            for row, decision in zip(test_rows, decisions):
                prediction_rows.append(
                    {
                        "seed": seed,
                        "policy": policy,
                        "event_id": row.event_id,
                        "class_label": row.class_label,
                        "label_id": row.label_id,
                        "cnn1d_score": f"{row.cnn1d_score:.6f}",
                        "semantic_motion_score": f"{row.semantic_motion_score:.6f}",
                        "rule_score": f"{row.rule_score:.6f}",
                        "decision": decision,
                        "height_quality": row.height_quality,
                        "pointcloud_quality": row.pointcloud_quality,
                        "pseudo_semantic_confidence": row.pseudo_semantic_confidence,
                    }
                )

    pred_fields = [
        "seed",
        "policy",
        "event_id",
        "class_label",
        "label_id",
        "cnn1d_score",
        "semantic_motion_score",
        "rule_score",
        "decision",
        "height_quality",
        "pointcloud_quality",
        "pseudo_semantic_confidence",
    ]
    metric_fields = [
        "seed",
        "policy",
        "n",
        "n_alarm",
        "n_safe",
        "notification_recall",
        "miss_rate_at_notification_layer",
        "false_notification_rate",
        "false_stop_rate",
        "unknown_rate",
        "alarm_stop_precision",
        "alarm_stop_count",
    ]
    write_csv(fusion_run / "test_decisions.csv", prediction_rows, pred_fields)
    write_csv(fusion_run / "test_metrics.csv", metrics_rows, metric_fields)
    write_csv(reports_dir / "tables" / "table_safety_fusion_metrics.csv", metrics_rows, metric_fields)
    report = build_report(fusion_run, metrics_rows)
    (fusion_run / "test_report.md").write_text(report, encoding="utf-8")
    (reports_dir / "safety_fusion_report.md").write_text(report, encoding="utf-8")

    print(f"Wrote {fusion_run / 'test_decisions.csv'}")
    print(f"Wrote {fusion_run / 'test_metrics.csv'}")
    print(f"Wrote {reports_dir / 'tables' / 'table_safety_fusion_metrics.csv'}")
    print(f"Wrote {reports_dir / 'safety_fusion_report.md'}")
    print(f"Decision rows: {len(prediction_rows)}")
    print(f"Metric rows: {len(metrics_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
