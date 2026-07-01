"""Generate smoke ACML figures from aggregated tables."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make ACML smoke figures.")
    parser.add_argument("--paths", default="configs/paths.yaml", help="Path config YAML.")
    parser.add_argument("--run-root", default="runs", help="Run root.")
    parser.add_argument("--out", default="paper/figures", help="Output figure dir.")
    return parser.parse_args()


def save_fig(fig: plt.Figure, out_dir: Path, name: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_dir / f"{name}.png", dpi=180)
    fig.savefig(out_dir / f"{name}.pdf")
    plt.close(fig)


def numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0.0)


def cell_float(value: object) -> float:
    parsed = pd.to_numeric(value, errors="coerce")
    if pd.isna(parsed):
        return 0.0
    return float(parsed)


def main() -> int:
    args = parse_args()
    paths = yaml.safe_load(Path(args.paths).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    table2_path = Path(paths["reports_dir"]) / "tables" / "table2_main_results.csv"
    df = pd.read_csv(table2_path) if table2_path.exists() else pd.DataFrame()
    if df.empty:
        df = pd.DataFrame({"Method": ["smoke-not-run"], "Balanced accuracy": [0], "Alarm recall": [0], "Safe false alarm rate": [0]})

    table3_path = Path(paths["reports_dir"]) / "tables" / "table3_fewshot.csv"
    fewshot = pd.read_csv(table3_path) if table3_path.exists() else pd.DataFrame()

    fig, ax = plt.subplots(figsize=(8, 4))
    if not fewshot.empty and "Alarm shots" in fewshot:
        shots = numeric(fewshot["Alarm shots"])
        ax.plot(shots, numeric(fewshot.get("ATL only balanced accuracy", pd.Series([0] * len(fewshot)))), marker="o", label="ATL only")
        ax.plot(
            shots,
            numeric(fewshot.get("FROG pretrained balanced accuracy", pd.Series([0] * len(fewshot)))),
            marker="s",
            label="FROG SSL",
        )
        ax.set_xlabel("Alarm shots")
        ax.set_ylabel("Balanced accuracy")
        ax.legend()
    else:
        ax.bar(df["Method"], numeric(df["Balanced accuracy"]))
        ax.set_ylabel("Balanced accuracy")
        ax.tick_params(axis="x", rotation=35)
    ax.set_ylim(0, 1)
    ax.set_title("Few-shot Transfer Curve")
    save_fig(fig, out_dir, "fig3_fewshot_curve")

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(numeric(df["Safe false alarm rate"]), numeric(df["Alarm recall"]))
    for _, row in df.iterrows():
        ax.annotate(
            str(row["Method"])[:18],
            (cell_float(row["Safe false alarm rate"]), cell_float(row["Alarm recall"])),
            fontsize=7,
        )
    ax.set_xlabel("Safe false alarm rate")
    ax.set_ylabel("Alarm recall")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("Smoke Safety Operating Points")
    save_fig(fig, out_dir, "fig4_alarm_recall_vs_false_alarm")

    fig, ax = plt.subplots(figsize=(7, 4))
    latency = numeric(df.get("Detection height latency mm", pd.Series([0] * len(df))))
    ax.bar(df["Method"], latency)
    ax.set_ylabel("Detection height latency mm")
    ax.tick_params(axis="x", rotation=35)
    ax.set_title("Smoke Detection Height Latency")
    save_fig(fig, out_dir, "fig5_detection_height_latency")

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.text(0.5, 0.5, "Deployment smoke pending Phase I", ha="center", va="center")
    ax.axis("off")
    save_fig(fig, out_dir, "fig8_deployment_latency")

    print(f"Wrote figures to: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
