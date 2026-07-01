"""Compare P0 LOAO architecture diagnostic runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

from next_phase_utils import fnum, inum, markdown_table, read_csv, write_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare semantic P0 architecture diagnostic runs.")
    parser.add_argument(
        "--run-dir",
        action="append",
        default=[],
        help="Run directory to include. Can be repeated.",
    )
    parser.add_argument("--heldout-event", default="alarm:portatl_alarm_0001")
    parser.add_argument("--out", default="reports/semantic_k9_p0_arch_diagnostic.md")
    parser.add_argument("--table", default="reports/tables/table_semantic_k9_p0_arch_diagnostic.csv")
    parser.add_argument("--title", default="K9 P0 Architecture Diagnostic")
    return parser.parse_args()


def read_json(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def default_run_dirs() -> List[str]:
    return [
        "runs/semantic_multitask_atl_aux_loao_00",
        "runs/semantic_multitask_atl_aux_loao_hard_weight_00",
        "runs/semantic_multitask_atl_aux_p0_diag_cnn",
        "runs/semantic_multitask_atl_aux_p0_diag_tcn",
        "runs/semantic_multitask_atl_aux_p0_diag_transformer",
    ]


def summarize_run(run_dir: Path, heldout_event: str) -> Dict[str, object] | None:
    pred_path = run_dir / "test_predictions.csv"
    if not pred_path.exists():
        return None
    config = read_json(run_dir / "config.json")
    metrics = read_json(run_dir / "test_metrics.json")
    pred_rows = read_csv(pred_path)
    heldout = next((row for row in pred_rows if row.get("event_id") == heldout_event), None)
    if heldout is None:
        heldout = next((row for row in pred_rows if inum(row.get("label_id")) == 1), {})
    false_alarms = [
        row
        for row in pred_rows
        if inum(row.get("label_id")) == 0 and fnum(row.get("score")) >= 0.5
    ]
    event_metrics = metrics.get("event_metrics_all", {}) if isinstance(metrics, dict) else {}
    semantic_metrics = metrics.get("semantic_metrics", {}) if isinstance(metrics, dict) else {}
    return {
        "run_dir": str(run_dir),
        "run_name": run_dir.name,
        "model": config.get("model", ""),
        "mode": config.get("mode", ""),
        "epochs": config.get("epochs", ""),
        "event_weight_table": config.get("event_weight_table", ""),
        "heldout_event": heldout.get("event_id", ""),
        "heldout_score": heldout.get("score", ""),
        "heldout_detected": "yes" if fnum(heldout.get("score")) >= 0.5 else "no",
        "false_alarms": len(false_alarms),
        "test_safe": sum(1 for row in pred_rows if inum(row.get("label_id")) == 0),
        "test_alarm_recall": event_metrics.get("alarm_recall", ""),
        "test_far": event_metrics.get("safe_false_alarm_rate", ""),
        "test_ba": event_metrics.get("balanced_accuracy", ""),
        "semantic_macro_f1": semantic_metrics.get("macro_f1", ""),
        "semantic_mean_iou": semantic_metrics.get("mean_iou", ""),
    }


def main() -> int:
    args = parse_args()
    run_dirs = args.run_dir or default_run_dirs()
    rows: List[Dict[str, object]] = []
    for value in run_dirs:
        item = summarize_run(Path(value), args.heldout_event)
        if item is not None:
            rows.append(item)
    rows.sort(key=lambda row: (str(row.get("model", "")), str(row.get("run_name", ""))))
    fields = [
        "run_name",
        "model",
        "mode",
        "epochs",
        "event_weight_table",
        "heldout_event",
        "heldout_score",
        "heldout_detected",
        "false_alarms",
        "test_safe",
        "test_alarm_recall",
        "test_far",
        "test_ba",
        "semantic_macro_f1",
        "semantic_mean_iou",
        "run_dir",
    ]
    write_csv(Path(args.table), rows, fields)
    report = "\n".join(
        [
            f"# {args.title}",
            "",
            "## Purpose",
            "",
            "K7 hard weighting failed as a standalone model, and K8 fusion still misses P0. This diagnostic checks whether changing the temporal representation can improve the P0 held-out score.",
            "",
            "## P0 Diagnostic Summary",
            "",
            markdown_table(
                [
                    "run",
                    "model",
                    "heldout score",
                    "detected",
                    "false alarms",
                    "semantic macro F1",
                ],
                [
                    [
                        row.get("run_name", ""),
                        row.get("model", ""),
                        "" if row.get("heldout_score") == "" else f"{fnum(row.get('heldout_score')):.6f}",
                        row.get("heldout_detected", ""),
                        f"{row.get('false_alarms', '')}/{row.get('test_safe', '')}",
                        "" if row.get("semantic_macro_f1") == "" else f"{fnum(row.get('semantic_macro_f1')):.6f}",
                    ]
                    for row in rows
                ],
            ),
            "",
            "## Interpretation Guide",
            "",
            "- If TCN or Transformer raises P0 above 0.5 without a large false-alarm increase, expand to full LOAO architecture comparison.",
            "- If all architectures miss P0, the problem is likely data/representation rather than a simple temporal encoder choice.",
            "- This diagnostic is not a Transformer-best claim.",
            "",
            "## Outputs",
            "",
            f"- `{args.table}`",
            "",
        ]
    )
    write_text(Path(args.out), report)
    print(f"Wrote {args.table}")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
