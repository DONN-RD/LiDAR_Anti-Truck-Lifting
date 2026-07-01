"""Calibrate layered ATL safety-fusion policies from validation predictions."""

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
    POLICIES,
    apply_policy,
    calibrate_thresholds,
    decision_metrics,
    load_seed_scores,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Calibrate ATL layered safety fusion policies.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--risk-config", default="configs/risk_policy.yaml", help="Risk policy YAML.")
    parser.add_argument("--run-prefix", required=True, help="Existing ACML run prefix.")
    parser.add_argument("--run-name", default=None, help="Output run name.")
    parser.add_argument("--smoke", action="store_true", help="Use seed0 only and write safety_fusion_smoke.")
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


def build_report(
    run_name: str,
    run_prefix: str,
    seeds: List[int],
    calibration_rows: List[Dict[str, object]],
    run_dir: Path,
) -> str:
    return "\n".join(
        [
            "# Safety Fusion Calibration",
            "",
            f"- Generated at: {dt.datetime.now().isoformat(timespec='seconds')}",
            f"- Fusion run: `{run_name}`",
            f"- Existing run prefix: `{run_prefix}`",
            f"- Seeds: `{','.join(str(seed) for seed in seeds)}`",
            f"- Output dir: `{run_dir}`",
            "",
            "## Validation Metrics",
            "",
            table(
                [
                    "Seed",
                    "Policy",
                    "Notification recall",
                    "False notification rate",
                    "False stop rate",
                    "Unknown rate",
                    "Alarm-stop precision",
                ],
                [
                    (
                        row["seed"],
                        row["policy"],
                        f"{float(row['notification_recall']):.3f}",
                        f"{float(row['false_notification_rate']):.3f}",
                        f"{float(row['false_stop_rate']):.3f}",
                        f"{float(row['unknown_rate']):.3f}",
                        f"{float(row['alarm_stop_precision']):.3f}",
                    )
                    for row in calibration_rows
                ],
            ),
            "",
            "## Notes",
            "",
            "- Thresholds are calibrated from validation rows in existing predictions.csv files.",
            "- Evaluation must be done on held-out test rows using scripts/70_eval_fusion_safety_decision.py.",
            "- Height quality is currently unresolved and is recorded as an input flag, but it is not used as a hard unknown gate in this smoke policy because all current events would otherwise become unknown.",
            "- Detection height latency remains unavailable until replay height is calibrated.",
        ]
    ) + "\n"


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    runs_dir = Path(paths["runs_dir"])
    reports_dir = Path(paths["reports_dir"])
    seeds = [0] if args.smoke else [0, 1, 2, 3, 4]
    run_name = args.run_name or ("safety_fusion_smoke" if args.smoke else "safety_fusion_full")
    run_dir = runs_dir / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    seed_payload: Dict[str, Dict[str, object]] = {}
    calibration_rows: List[Dict[str, object]] = []
    threshold_rows: List[Dict[str, object]] = []
    for seed in seeds:
        rows = load_seed_scores(runs_dir, args.run_prefix, seed)
        thresholds = calibrate_thresholds(rows)
        seed_payload[str(seed)] = {"thresholds": thresholds}
        threshold_row = {"seed": seed}
        threshold_row.update({key: f"{value:.6f}" for key, value in thresholds.items()})
        threshold_rows.append(threshold_row)
        val_rows = [row for row in rows if row.split == "val"]
        for policy in POLICIES:
            decisions = [apply_policy(row, policy, thresholds) for row in val_rows]
            metrics = decision_metrics(val_rows, decisions)
            calibration_rows.append(
                {
                    "seed": seed,
                    "policy": policy,
                    **metrics,
                }
            )

    payload = {
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "run_name": run_name,
        "run_prefix": args.run_prefix,
        "risk_config": args.risk_config,
        "seeds": seeds,
        "policies": POLICIES,
        "seed_config": seed_payload,
        "calibration_source": "validation_split_existing_predictions",
        "height_gate": "recorded_not_hard_gated_due_global_unresolved_height",
    }
    (run_dir / "fusion_config.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    write_csv(
        run_dir / "thresholds.csv",
        threshold_rows,
        ["seed", "cnn_notify", "semantic_notify", "rule_notify", "cnn_stop", "semantic_stop", "rule_stop", "cnn_low"],
    )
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
    write_csv(run_dir / "calibration_metrics.csv", calibration_rows, metric_fields)
    report = build_report(run_name, args.run_prefix, seeds, calibration_rows, run_dir)
    (run_dir / "calibration_report.md").write_text(report, encoding="utf-8")
    (reports_dir / "safety_fusion_calibration.md").write_text(report, encoding="utf-8")

    print(f"Wrote {run_dir / 'fusion_config.json'}")
    print(f"Wrote {run_dir / 'thresholds.csv'}")
    print(f"Wrote {run_dir / 'calibration_metrics.csv'}")
    print(f"Wrote {run_dir / 'calibration_report.md'}")
    print(f"Seeds: {seeds}")
    print(f"Policies: {len(POLICIES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
