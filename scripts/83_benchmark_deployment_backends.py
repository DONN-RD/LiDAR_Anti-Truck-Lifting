"""Summarize deployment backend benchmark evidence from existing table5."""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from next_phase_utils import fnum, mean, read_csv, std, write_csv, write_text, markdown_table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize ATL deployment backend benchmarks.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640")
    parser.add_argument("--select-one", action="store_true")
    parser.add_argument("--repeats", type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=1)
    return parser.parse_args()


def method_from_model(model: str, run_prefix: str) -> str:
    name = model
    if name.startswith(run_prefix + "_"):
        name = name[len(run_prefix) + 1 :]
    if "_seed" in name:
        name = name.rsplit("_seed", 1)[0]
    return name


def main() -> int:
    args = parse_args()
    rows = read_csv(Path("reports/tables/table5_deployment.csv"))
    if args.select_one:
        rows = rows[: min(len(rows), 9)]
    grouped: Dict[tuple, List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        method = method_from_model(str(row.get("Model", "")), args.run_prefix)
        grouped[(method, str(row.get("Precision", "")))].append(row)
    out_rows = []
    for (method, precision), vals in sorted(grouped.items()):
        latencies = [fnum(row.get("Latency p50 ms")) for row in vals if row.get("Latency p50 ms") not in {"", None}]
        p95s = [fnum(row.get("Latency p95 ms")) for row in vals if row.get("Latency p95 ms") not in {"", None}]
        unsupported = sum(1 for row in vals if "unsupported" in str(row.get("Metric drop vs FP32", "")).lower())
        out_rows.append(
            {
                "method": method,
                "precision": precision,
                "n_rows": len(vals),
                "mean_latency_p50_ms": mean(latencies),
                "std_latency_p50_ms": std(latencies),
                "mean_latency_p95_ms": mean(p95s),
                "unsupported_rows": unsupported,
                "status": "unsupported" if unsupported == len(vals) else "measured",
            }
        )
    table_path = Path("reports/tables/table_deployment_backend_summary.csv")
    fields = ["method", "precision", "n_rows", "mean_latency_p50_ms", "std_latency_p50_ms", "mean_latency_p95_ms", "unsupported_rows", "status"]
    write_csv(table_path, out_rows, fields)
    report = "\n".join(
        [
            "# Deployment Backend Report",
            "",
            markdown_table(fields, [[row.get(field, "") for field in fields] for row in out_rows[:80]]),
            "",
            "## Interpretation",
            "",
            "- ONNX FP32 has measured latency benefits in the existing benchmark table.",
            "- ONNX INT8 PTQ rows are unsupported where ConvInteger is not implemented by the runtime.",
            "- Do not claim INT8 speedup unless a supported QLinear/QDQ backend benchmark succeeds.",
            "",
        ]
    )
    write_text(Path("reports/deployment_backend_report.md"), report)
    print(f"Wrote {table_path}")
    print("Wrote reports/deployment_backend_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
