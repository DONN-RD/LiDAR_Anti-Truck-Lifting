"""Create next-phase summary figures."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from next_phase_utils import fnum, read_csv, write_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create next-phase figures.")
    parser.add_argument("--config", default="configs/paths.yaml")
    parser.add_argument("--run-prefix", default="acml_full_20260626_102640")
    return parser.parse_args()


def save_bar(path: Path, labels, values, title: str, ylabel: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, 4))
    plt.bar(labels, values, color="#3b6ea8")
    plt.title(title)
    plt.ylabel(ylabel)
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(path, dpi=180)
    plt.close()


def main() -> int:
    parse_args()
    pseudo = read_csv(Path("reports/tables/table_pseudo_label_quality.csv"))
    if pseudo:
        save_bar(
            Path("paper/figures/semantic_auto_silver_distribution.png"),
            [row.get("label", "") for row in pseudo],
            [fnum(row.get("gold_matched_count")) for row in pseudo],
            "Pseudo labels matched to auto-silver frames",
            "Matched beams",
        )
    ablation = read_csv(Path("reports/tables/table4_ablation.csv"))
    if ablation:
        save_bar(
            Path("paper/figures/ablation_balanced_accuracy.png"),
            [row.get("variant", "") for row in ablation],
            [fnum(row.get("mean_ba")) for row in ablation],
            "Existing full-run balanced accuracy summary",
            "Mean balanced accuracy",
        )
    deployment = read_csv(Path("reports/tables/table_deployment_backend_summary.csv"))
    measured = [row for row in deployment if row.get("status") == "measured"]
    if measured:
        save_bar(
            Path("paper/figures/deployment_backend_latency.png"),
            [row.get("method", "") + " " + row.get("precision", "") for row in measured[:12]],
            [fnum(row.get("mean_latency_p50_ms")) for row in measured[:12]],
            "Deployment p50 latency summary",
            "Latency p50 ms",
        )
    report = "\n".join(
        [
            "# Next-phase Figures",
            "",
            "- paper/figures/semantic_auto_silver_distribution.png",
            "- paper/figures/ablation_balanced_accuracy.png",
            "- paper/figures/deployment_backend_latency.png",
            "",
        ]
    )
    write_text(Path("reports/next_phase_figures_report.md"), report)
    print("Wrote reports/next_phase_figures_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
