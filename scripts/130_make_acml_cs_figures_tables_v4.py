"""ACML/CS-style paper figures and tables for the ATL saliency-TCN package.

Version 4 reduces the visual dominance of numeric callouts, uses more compact
vector icons, avoids long text blocks inside panels, and writes ACML/JMLR-style
booktabs tables that correspond to the figure evidence.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle


ROOT = Path(__file__).resolve().parents[1]

COL = {
    "ink": "#1F1F1F",
    "muted": "#666666",
    "axis": "#4D4D4D",
    "grid": "#E6E6E6",
    "paper": "#FFFFFF",
    "soft": "#F6F7F8",
    "soft2": "#EEF2F6",
    "navy": "#1F4E79",
    "navy2": "#3B74A4",
    "navy_soft": "#DCEAF5",
    "blue_soft": "#E9F1F8",
    "teal": "#2B8C7E",
    "teal_soft": "#E1F1EE",
    "red": "#B6423C",
    "red_soft": "#F3E0DE",
    "gold": "#C47F1A",
    "gold_soft": "#F5E8D1",
    "violet": "#665A9E",
    "violet_soft": "#E8E5F3",
    "grey": "#8C939B",
    "grey_soft": "#EEF0F2",
    "green": "#2F7D47",
    "green_soft": "#DDEDDC",
}

VARIANT_ORDER = ["fixed_k5", "uniform_k5", "saliency_k5", "saliency_k8", "saliency_window_k12"]
VARIANT_LABEL = {
    "fixed_k5": "Fixed K5",
    "uniform_k5": "Uniform K5",
    "saliency_k5": "Saliency K5",
    "saliency_k8": "Saliency K8",
    "saliency_window_k12": "Window K12",
}
VARIANT_COLOR = {
    "fixed_k5": "#C9CED3",
    "uniform_k5": "#A7B0BA",
    "saliency_k5": "#7FAED0",
    "saliency_k8": COL["navy"],
    "saliency_window_k12": COL["gold"],
}
VARIANT_HATCH = {
    "fixed_k5": "///",
    "uniform_k5": "\\\\\\",
    "saliency_k5": "...",
    "saliency_k8": "",
    "saliency_window_k12": "xx",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make ACML CS-style v4 figures and tables.")
    parser.add_argument("--tables-dir", default="reports/tables")
    parser.add_argument("--out-dir", default="paper/figures/acml_cs_v4")
    parser.add_argument("--latex-tables-dir", default="paper/tables/acml_cs_v4")
    parser.add_argument("--latex-snippet-dir", default="paper/latex/acml_cs_v4")
    parser.add_argument("--reports-dir", default="reports")
    parser.add_argument("--dpi", type=int, default=600)
    return parser.parse_args()


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "font.size": 7.5,
            "axes.labelsize": 7.5,
            "axes.titlesize": 8.6,
            "xtick.labelsize": 7.0,
            "ytick.labelsize": 7.0,
            "legend.fontsize": 6.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.75,
            "legend.frameon": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def table(tables_dir: Path, name: str) -> pd.DataFrame:
    path = tables_dir / name
    if not path.exists():
        raise FileNotFoundError(path)
    return pd.read_csv(path)


def fnum(value: object, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        v = float(value)
        if math.isnan(v):
            return default
        return v
    except (TypeError, ValueError):
        return default


def ratio(value: object) -> tuple[float, float]:
    text = str(value)
    if "/" not in text:
        return fnum(value), 0.0
    a, b = text.split("/", 1)
    return fnum(a), fnum(b)


def indices(value: object) -> list[int]:
    out: list[int] = []
    for part in str(value).split(";"):
        if part.strip():
            out.append(int(float(part)))
    return out


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return path.name


def save(fig: plt.Figure, base: Path, dpi: int) -> list[Path]:
    base.parent.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for ext in ("svg", "pdf", "png", "tiff"):
        p = base.with_suffix(f".{ext}")
        kw: dict[str, object] = {"bbox_inches": "tight", "facecolor": "white", "pad_inches": 0.025}
        if ext in {"png", "tiff"}:
            kw["dpi"] = dpi
        fig.savefig(p, **kw)
        paths.append(p)
    plt.close(fig)
    return paths


def write_csv(path: Path, rows: Sequence[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def panel(ax: plt.Axes, label: str, x: float = -0.055, y: float = 1.035) -> None:
    ax.text(x, y, label, transform=ax.transAxes, ha="left", va="bottom", fontsize=10.5, fontweight="bold", color=COL["ink"])


def clean(ax: plt.Axes, grid: bool = False) -> None:
    ax.tick_params(length=2.6, width=0.7, color=COL["axis"], labelcolor=COL["ink"])
    ax.spines["left"].set_color(COL["axis"])
    ax.spines["bottom"].set_color(COL["axis"])
    if grid:
        ax.grid(axis="x", color=COL["grid"], lw=0.45, zorder=0)


def ax_off(ax: plt.Axes) -> None:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_axis_off()


def rounded_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str = "",
    fc: str = COL["soft"],
    ec: str = COL["grey"],
    lw: float = 0.8,
    title_color: str = COL["ink"],
    body_color: str = COL["muted"],
    title_size: float = 7.6,
    body_size: float = 6.7,
    radius: float = 0.018,
    ha: str = "center",
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.010,rounding_size={radius}",
        transform=ax.transAxes,
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h * 0.63, title, transform=ax.transAxes, ha=ha, va="center", fontsize=title_size, fontweight="bold", color=title_color)
    if body:
        ax.text(x + w / 2, y + h * 0.34, body, transform=ax.transAxes, ha=ha, va="center", fontsize=body_size, color=body_color, linespacing=1.08)
    return patch


def arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str = COL["axis"], lw: float = 0.9) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            transform=ax.transAxes,
            arrowstyle="-|>",
            mutation_scale=8.5,
            linewidth=lw,
            color=color,
            shrinkA=3,
            shrinkB=3,
        )
    )


def mini_icon(ax: plt.Axes, x: float, y: float, kind: str, color: str = COL["navy"], scale: float = 1.0) -> None:
    tr = ax.transAxes
    if kind == "lidar":
        ax.add_patch(Circle((x, y), 0.018 * scale, transform=tr, facecolor="white", edgecolor=color, lw=0.8))
        for ang in np.linspace(-35, 35, 5):
            r1, r2 = 0.026 * scale, 0.075 * scale
            ax.plot([x + r1 * np.cos(np.deg2rad(ang)), x + r2 * np.cos(np.deg2rad(ang))], [y + r1 * np.sin(np.deg2rad(ang)), y + r2 * np.sin(np.deg2rad(ang))], transform=tr, color=color, lw=0.55)
    elif kind == "grid":
        w = 0.065 * scale
        ax.add_patch(Rectangle((x - w / 2, y - w / 2), w, w, transform=tr, facecolor="white", edgecolor=color, lw=0.75))
        for d in (-w / 6, w / 6):
            ax.plot([x - w / 2, x + w / 2], [y + d, y + d], transform=tr, color=color, lw=0.5)
            ax.plot([x + d, x + d], [y - w / 2, y + w / 2], transform=tr, color=color, lw=0.5)
    elif kind == "tcn":
        xs = np.linspace(-0.045, 0.045, 40) * scale + x
        ys = y + 0.012 * scale * np.sin(np.linspace(0, 2.4 * np.pi, 40))
        ax.plot(xs, ys, transform=tr, color=color, lw=0.8)
        for dx, ht in zip([-0.030, -0.010, 0.012, 0.030], [0.016, 0.026, 0.036, 0.046]):
            ax.add_patch(Rectangle((x + dx * scale, y - 0.036 * scale), 0.010 * scale, ht * scale, transform=tr, facecolor=color, edgecolor="none", alpha=0.9))
    elif kind == "shield":
        pts = np.array([[0, 0.045], [0.033, 0.024], [0.027, -0.024], [0, -0.045], [-0.027, -0.024], [-0.033, 0.024]]) * scale
        ax.add_patch(Polygon(pts + [x, y], transform=tr, closed=True, facecolor="white", edgecolor=color, lw=0.8))
        ax.plot([x - 0.014 * scale, x - 0.004 * scale, x + 0.020 * scale], [y, y - 0.013 * scale, y + 0.017 * scale], transform=tr, color=color, lw=1.0)
    elif kind == "chip":
        w = 0.052 * scale
        ax.add_patch(Rectangle((x - w / 2, y - w / 2), w, w, transform=tr, facecolor="white", edgecolor=color, lw=0.8))
        for k in np.linspace(-0.019, 0.019, 3) * scale:
            ax.plot([x - w / 2 - 0.008 * scale, x - w / 2], [y + k, y + k], transform=tr, color=color, lw=0.5)
            ax.plot([x + w / 2, x + w / 2 + 0.008 * scale], [y + k, y + k], transform=tr, color=color, lw=0.5)
    elif kind == "check":
        ax.add_patch(Circle((x, y), 0.033 * scale, transform=tr, facecolor="white", edgecolor=color, lw=0.8))
        ax.plot([x - 0.017 * scale, x - 0.004 * scale, x + 0.021 * scale], [y - 0.002 * scale, y - 0.017 * scale, y + 0.018 * scale], transform=tr, color=color, lw=1.1)
    elif kind == "x":
        ax.add_patch(Circle((x, y), 0.033 * scale, transform=tr, facecolor="white", edgecolor=color, lw=0.8))
        ax.plot([x - 0.017 * scale, x + 0.017 * scale], [y - 0.017 * scale, y + 0.017 * scale], transform=tr, color=color, lw=1.0)
        ax.plot([x - 0.017 * scale, x + 0.017 * scale], [y + 0.017 * scale, y - 0.017 * scale], transform=tr, color=color, lw=1.0)
    elif kind == "review":
        ax.add_patch(Rectangle((x - 0.027 * scale, y - 0.032 * scale), 0.054 * scale, 0.064 * scale, transform=tr, facecolor="white", edgecolor=color, lw=0.8))
        for yy in (-0.014, 0.004, 0.022):
            ax.plot([x - 0.017 * scale, x + 0.017 * scale], [y + yy * scale, y + yy * scale], transform=tr, color=color, lw=0.55)
        ax.plot([x - 0.018 * scale, x - 0.004 * scale, x + 0.020 * scale], [y - 0.023 * scale, y - 0.035 * scale, y - 0.006 * scale], transform=tr, color=color, lw=0.9)
    elif kind == "speed":
        ax.add_patch(Circle((x, y), 0.036 * scale, transform=tr, facecolor="white", edgecolor=color, lw=0.8))
        for ang in np.linspace(210, 330, 5):
            ax.plot([x, x + 0.026 * scale * np.cos(np.deg2rad(ang))], [y, y + 0.026 * scale * np.sin(np.deg2rad(ang))], transform=tr, color=color, lw=0.45, alpha=0.55)
        ax.plot([x, x + 0.025 * scale], [y, y + 0.012 * scale], transform=tr, color=color, lw=1.0)


def metric_chip(ax: plt.Axes, x: float, y: float, text: str, fc: str, ec: str, color: str, w: float = 0.13) -> None:
    rounded_box(ax, x, y, w, 0.095, text, "", fc=fc, ec=ec, title_color=color, title_size=7.8, lw=0.8, radius=0.025)


def fig1(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    dataset = table(tables_dir, "table1_dataset_updated.csv")
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k14 = table(tables_dir, "table6_k14_risk_operating_policy.csv")
    p0 = table(tables_dir, "table_k12_p0_keyframe_indices.csv")
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]
    alarm = dataset[dataset["class"] == "alarm"].iloc[0]
    safe = dataset[dataset["class"] == "safe"].iloc[0]
    fixed = p0[p0["variant"] == "fixed_k5"].iloc[0]
    sal = p0[p0["variant"] == "saliency_k8"].iloc[0]

    fig = plt.figure(figsize=(7.2, 3.85))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.10, 0.92], width_ratios=[0.95, 1.05, 1.45], hspace=0.38, wspace=0.34)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1:])
    ax_off(ax_a)
    ax_off(ax_b)

    panel(ax_a, "a", x=0.0, y=0.98)
    ax_a.text(0.04, 0.98, "Saliency-TCN inference pipeline", transform=ax_a.transAxes, ha="left", va="top", fontsize=8.4, fontweight="bold")
    steps = [
        ("LiDAR events", f"{int(fnum(alarm['events']))} alarms / {int(fnum(safe['events']))} safe", "lidar", COL["grey_soft"], COL["grey"], COL["ink"]),
        ("Event tensor", "8 keyframes x 720 bins", "grid", COL["blue_soft"], COL["navy2"], COL["navy"]),
        ("Saliency K8", f"P0 score {float(sal8['p0_score']):.2f}", "grid", COL["navy_soft"], COL["navy"], COL["navy"]),
        ("TCN classifier", f"{sal8['alarm_detected']} alarms", "tcn", COL["navy_soft"], COL["navy"], COL["navy"]),
        ("Layered policy", f"notify {layered['notification_alarm_detected']}\nstop {layered['stop_alarm_detected']}", "shield", COL["teal_soft"], COL["teal"], COL["teal"]),
    ]
    xs = np.linspace(0.050, 0.810, len(steps))
    w, h, y = 0.150, 0.34, 0.38
    for i, (x, (title, body, icon, fc, ec, tc)) in enumerate(zip(xs, steps)):
        rounded_box(ax_a, x, y, w, h, title, body, fc=fc, ec=ec, title_color=tc, body_color=COL["ink"], title_size=6.8, body_size=5.8)
        mini_icon(ax_a, x + 0.025, y + h - 0.075, icon, color=ec, scale=0.78)
        if i < len(xs) - 1:
            arrow(ax_a, (x + w + 0.008, y + h / 2), (xs[i + 1] - 0.006, y + h / 2), color=COL["axis"], lw=0.75)
    summary = [
        ("13/13 alarm recall", COL["navy"]),
        ("P0 recovered", COL["gold"]),
        ("bounded policy claim", COL["teal"]),
    ]
    for i, (txt, color) in enumerate(summary):
        x = 0.28 + i * 0.19
        rounded_box(ax_a, x, 0.155, 0.155, 0.095, txt, "", fc="white", ec=color, title_color=color, title_size=6.25, radius=0.018)

    panel(ax_b, "b", x=-0.10, y=1.02)
    ax_b.text(0.02, 0.98, "Evaluation protocol", transform=ax_b.transAxes, ha="left", va="top", fontsize=8.3, fontweight="bold")
    rows = [("LOAO folds", "13"), ("safe windows", "520"), ("raw data", "unchanged")]
    for i, (name, val) in enumerate(rows):
        yy = 0.68 - i * 0.23
        rounded_box(ax_b, 0.06, yy, 0.88, 0.14, "", "", fc="white", ec=COL["grid"], radius=0.014)
        ax_b.text(0.13, yy + 0.07, name, transform=ax_b.transAxes, ha="left", va="center", fontsize=6.4, color=COL["muted"], fontweight="bold")
        ax_b.text(0.86, yy + 0.07, val, transform=ax_b.transAxes, ha="right", va="center", fontsize=6.8, color=COL["navy"])

    panel(ax_c, "c", x=-0.055, y=1.02)
    ax_c.set_title("P0 keyframe selection", loc="left", fontweight="bold", pad=5)
    frames = int(fnum(sal["source_frames"]))
    fixed_idx = indices(fixed["selected_indices"])
    sal_idx = indices(sal["selected_indices"])
    ax_c.set_xlim(0, frames - 1)
    ax_c.set_ylim(-0.35, 1.35)
    ax_c.hlines([0.82, 0.28], 0, frames - 1, color=COL["grid"], lw=1.0, zorder=1)
    ax_c.scatter(fixed_idx, [0.82] * len(fixed_idx), s=25, color=COL["grey"], edgecolor="white", linewidth=0.45, zorder=3)
    ax_c.scatter(sal_idx, [0.28] * len(sal_idx), s=32, color=COL["navy"], edgecolor="white", linewidth=0.45, zorder=4)
    for x in sal_idx:
        ax_c.vlines(x, 0.14, 0.42, color=COL["navy"], lw=0.55, alpha=0.55)
    ax_c.set_yticks([0.82, 0.28])
    ax_c.set_yticklabels(["fixed K5", "saliency K8"])
    ax_c.set_xlabel("P0 source-frame index")
    ax_c.text(0.985, 0.88, "P0 recovered: score 0.91", transform=ax_c.transAxes, ha="right", va="center", fontsize=7.0, color=COL["navy"], fontweight="bold")
    ax_c.spines["left"].set_visible(False)
    ax_c.tick_params(axis="y", length=0)
    clean(ax_c)

    src = source_dir / "fig01_method_overview_source.csv"
    write_csv(
        src,
        [
            {"item": "alarm_events", "value": int(fnum(alarm["events"]))},
            {"item": "safe_events", "value": int(fnum(safe["events"]))},
            {"item": "loao_folds", "value": int(fnum(sal8["folds"]))},
            {"item": "saliency_k8_alarm_detected", "value": sal8["alarm_detected"]},
            {"item": "saliency_k8_p0_score", "value": f"{float(sal8['p0_score']):.6f}"},
            {"item": "layered_policy_notify", "value": layered["notification_alarm_detected"]},
            {"item": "layered_policy_stop", "value": layered["stop_alarm_detected"]},
            {"item": "p0_fixed_indices", "value": fixed["selected_indices"]},
            {"item": "p0_saliency_indices", "value": sal["selected_indices"]},
        ],
    )
    paths = save(fig, out_dir / "fig_acml01_method_overview_v4", dpi)
    return {"figure": "fig_acml01_method_overview_v4", "role": "method_overview", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def fig2(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k11 = table(tables_dir, "table3_k11_saliency_loao_main.csv")
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k14 = table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k17 = table(tables_dir, "table9_k17_deployment.csv")
    tcn0 = k11[(k11["model"] == "tcn") & (k11["seed"] == 0)].iloc[0]
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]
    int8 = k17[k17["artifact"] == "onnx_int8_qlinear"].iloc[0]

    fig = plt.figure(figsize=(7.2, 4.1))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.08, 0.92], hspace=0.28)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_off(ax_a)
    ax_off(ax_b)

    panel(ax_a, "a", x=0.0, y=0.98)
    ax_a.text(0.04, 0.98, "Evidence ladder for the accepted claim", transform=ax_a.transAxes, ha="left", va="top", fontsize=8.4, fontweight="bold")
    cards = [
        ("K11", "Baseline", "P0 missed", tcn0["alarm_detected"], "tcn", COL["grey_soft"], COL["grey"]),
        ("K12", "Saliency K8", "P0 recovered", sal8["alarm_detected"], "check", COL["navy_soft"], COL["navy"]),
        ("K14", "Layered policy", "notify recall", layered["notification_alarm_detected"], "shield", COL["teal_soft"], COL["teal"]),
        ("K17", "CPU artifact", "runtime only", f"{float(int8['speedup_vs_torch_fp32']):.2f}x", "speed", COL["violet_soft"], COL["violet"]),
    ]
    xs = [0.065, 0.300, 0.535, 0.770]
    for i, (x, (tag, title, body, metric, icon, fc, ec)) in enumerate(zip(xs, cards)):
        rounded_box(ax_a, x, 0.30, 0.165, 0.42, "", "", fc=fc, ec=ec, title_color=ec, body_color=COL["ink"], title_size=6.6, body_size=5.8)
        ax_a.text(x + 0.020, 0.675, tag, transform=ax_a.transAxes, ha="left", va="center", fontsize=6.2, fontweight="bold", color=ec)
        mini_icon(ax_a, x + 0.083, 0.590, icon, color=ec, scale=0.72)
        ax_a.text(x + 0.083, 0.505, title, transform=ax_a.transAxes, ha="center", va="center", fontsize=6.4, fontweight="bold", color=ec)
        ax_a.text(x + 0.083, 0.423, body, transform=ax_a.transAxes, ha="center", va="center", fontsize=5.7, color=COL["ink"])
        rounded_box(ax_a, x + 0.035, 0.325, 0.095, 0.055, str(metric), "", fc="white", ec=ec, title_color=ec, title_size=5.8, radius=0.012)
        if i < len(xs) - 1:
            arrow(ax_a, (x + 0.175, 0.51), (xs[i + 1] - 0.010, 0.51), color=COL["axis"], lw=0.75)
    ax_a.text(0.50, 0.12, "Main support: K12 recovery.  Engineering scope: K14 policy and K17 CPU artifact.", transform=ax_a.transAxes, ha="center", va="center", fontsize=6.2, color=COL["muted"])

    panel(ax_b, "b", x=0.0, y=0.96)
    ax_b.text(0.04, 0.96, "Claim boundary stated explicitly", transform=ax_b.transAxes, ha="left", va="top", fontsize=8.3, fontweight="bold")
    rows = [
        ("check", "Support", "K8 LOAO + P0", "main claim", COL["navy"], COL["navy_soft"]),
        ("review", "Aux.", "semantic / few-shot", "controls", COL["grey"], COL["grey_soft"]),
        ("x", "Out", "field / live / robust", "out of scope", COL["red"], COL["red_soft"]),
    ]
    for i, (icon, status, claim, evidence, color, fc) in enumerate(rows):
        y = 0.60 - i * 0.235
        rounded_box(ax_b, 0.060, y, 0.155, 0.155, "", "", fc=fc, ec=color, title_color=color, title_size=6.8, radius=0.018)
        mini_icon(ax_b, 0.092, y + 0.078, icon, color=color, scale=0.56)
        ax_b.text(0.157, y + 0.078, status, transform=ax_b.transAxes, ha="center", va="center", fontsize=6.1, fontweight="bold", color=color)
        rounded_box(ax_b, 0.235, y, 0.380, 0.155, claim, "", fc="white", ec=COL["grid"], title_color=COL["ink"], title_size=6.4, radius=0.014)
        rounded_box(ax_b, 0.640, y, 0.295, 0.155, evidence, "", fc="white", ec=COL["grid"], title_color=color, title_size=6.4, radius=0.014)

    src = source_dir / "fig02_evidence_ladder_source.csv"
    write_csv(
        src,
        [
            {"stage": "K11", "metric": tcn0["alarm_detected"], "takeaway": f"P0 {tcn0['p0_detected']}"},
            {"stage": "K12", "metric": sal8["alarm_detected"], "takeaway": f"P0 {sal8['p0_detected']}"},
            {"stage": "K14", "metric": layered["notification_alarm_detected"], "takeaway": f"stop {layered['stop_alarm_detected']}"},
            {"stage": "K17", "metric": f"{float(int8['speedup_vs_torch_fp32']):.6f}", "takeaway": int8["allowed_claim"]},
        ],
    )
    paths = save(fig, out_dir / "fig_acml02_evidence_ladder_v4", dpi)
    return {"figure": "fig_acml02_evidence_ladder_v4", "role": "evidence_ladder", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def fig3(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k13 = table(tables_dir, "table5_k13_semantic_aux_ablation.csv")
    k16 = table(tables_dir, "table8_k16_fewshot.csv")
    k12["order"] = k12["variant"].map({v: i for i, v in enumerate(VARIANT_ORDER)})
    k12 = k12.sort_values("order")

    fig = plt.figure(figsize=(7.2, 4.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1.0], width_ratios=[1.12, 0.95, 1.0], hspace=0.48, wspace=0.42)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, :2])
    ax_c = fig.add_subplot(gs[1, 2])

    panel(ax_a, "a", x=-0.045, y=1.03)
    ax_a.set_title("Keyframe ablation identifies saliency K8 as the only full-recall TCN variant", loc="left", fontweight="bold", pad=6)
    labels = [VARIANT_LABEL[v] for v in k12["variant"]]
    y = np.arange(len(k12))[::-1]
    recall = pd.to_numeric(k12["alarm_recall"]) * 100
    false = [ratio(v)[0] for v in k12["false_alarms"]]
    colors = [VARIANT_COLOR[v] for v in k12["variant"]]
    bars = ax_a.barh(y, recall, color=colors, edgecolor=COL["ink"], linewidth=0.35, height=0.62, zorder=2)
    for bar, variant in zip(bars, k12["variant"]):
        bar.set_hatch(VARIANT_HATCH[variant])
    for yi, row, rec, fa in zip(y, k12.itertuples(), recall, false):
        color = "white" if row.variant == "saliency_k8" else COL["ink"]
        ax_a.text(rec - 1.3, yi, str(row.alarm_detected), ha="right", va="center", fontsize=6.8, color=color, fontweight="bold" if row.variant == "saliency_k8" else "normal")
        ax_a.text(101.0, yi, f"FA {int(fa)}/520", ha="left", va="center", fontsize=6.35, color=COL["muted"])
        if str(row.p0_detected).lower() == "yes":
            ax_a.text(96.0, yi, "P0", ha="center", va="center", fontsize=6.0, fontweight="bold", color=COL["gold"])
    ax_a.axvline(100, color=COL["grid"], lw=0.85, ls="--", zorder=0)
    ax_a.set_xlim(70, 110)
    ax_a.set_xlabel("alarm recall (%)")
    ax_a.set_yticks(y)
    ax_a.set_yticklabels(labels)
    ax_a.text(1.0, 1.01, "right labels show false alarms", transform=ax_a.transAxes, ha="right", va="bottom", fontsize=6.2, color=COL["muted"])
    clean(ax_a, grid=True)

    panel(ax_b, "b", x=-0.045, y=1.04)
    ax_b.set_title("Semantic auxiliary labels are not the causal driver", loc="left", fontweight="bold", pad=6)
    sem_labels = ["event only", "semantic aux", "shuffled aux"]
    yy = np.arange(3)
    det = np.array([ratio(v)[0] for v in k13["alarm_detected"]])
    fal = np.array([ratio(v)[0] for v in k13["false_alarms"]])
    ax_b.barh(yy + 0.17, det, height=0.26, color=COL["navy"], label="detected alarms")
    ax_b.barh(yy - 0.17, fal, height=0.26, color=COL["red"], alpha=0.78, label="false alarms")
    for i in range(3):
        ax_b.text(det[i] + 0.5, yy[i] + 0.17, str(k13.iloc[i]["alarm_detected"]), va="center", fontsize=6.4)
        ax_b.text(fal[i] + 0.5, yy[i] - 0.17, str(k13.iloc[i]["false_alarms"]), va="center", fontsize=6.4)
    ax_b.set_yticks(yy)
    ax_b.set_yticklabels(sem_labels)
    ax_b.invert_yaxis()
    ax_b.set_xlabel("event count")
    ax_b.legend(loc="lower right", ncol=1)
    clean(ax_b, grid=True)

    panel(ax_c, "c", x=-0.10, y=1.04)
    ax_c.set_title("Few-shot evidence remains supplementary", loc="left", fontweight="bold", pad=6)
    shots = pd.to_numeric(k16["alarm_shots"])
    rec = pd.to_numeric(k16["alarm_recall_mean"])
    recstd = pd.to_numeric(k16["alarm_recall_std"])
    far = pd.to_numeric(k16["safe_false_alarm_rate_mean"])
    ax_c.errorbar(shots, rec, yerr=recstd, color=COL["navy"], marker="o", lw=1.0, capsize=2.0, label="recall")
    ax_c.plot(shots, far, color=COL["red"], marker="s", lw=0.9, label="safe FAR")
    ax_c.set_ylim(0, 1.05)
    ax_c.set_xticks(shots)
    ax_c.set_xlabel("alarm shots")
    ax_c.set_ylabel("rate")
    ax_c.text(0.04, 0.08, "mean +/- s.d., n=3", transform=ax_c.transAxes, fontsize=5.9, color=COL["muted"])
    ax_c.legend(loc="upper right")
    clean(ax_c)

    src = source_dir / "fig03_ablation_controls_source.csv"
    rows: list[dict[str, object]] = []
    for _, row in k12.iterrows():
        rows.append({"panel": "a", "kind": "k12", **row.drop(labels=["order"]).to_dict()})
    for _, row in k13.iterrows():
        rows.append({"panel": "b", "kind": "k13", **row.to_dict()})
    for _, row in k16.iterrows():
        rows.append({"panel": "c", "kind": "k16", **row.to_dict()})
    write_csv(src, rows)
    paths = save(fig, out_dir / "fig_acml03_ablation_controls_v4", dpi)
    return {"figure": "fig_acml03_ablation_controls_v4", "role": "ablation_controls", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def fig4(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k14 = table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k17 = table(tables_dir, "table9_k17_deployment.csv")
    k15 = table(tables_dir, "table7_k15_robustness.csv")
    hard = table(tables_dir, "table_k15_hard_negative_top_safe.csv")
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]

    fig = plt.figure(figsize=(7.2, 4.8))
    gs = fig.add_gridspec(2, 2, hspace=0.46, wspace=0.38)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    panel(ax_a, "a", x=-0.10, y=1.04)
    ax_a.set_title("Layered policy preserves notification recall", loc="left", fontweight="bold", pad=6)
    policy_order = ["single_default05", "single_recall1", "single_k5_false_stop", "layered_recall1_notify_k5_stop"]
    labels = ["default 0.5", "recall-1", "K5 stop", "layered"]
    df = k14.set_index("policy").loc[policy_order].reset_index()
    y = np.arange(len(df))[::-1]
    notif_false = np.array([ratio(v)[0] for v in df["false_notifications"]])
    stop_false = np.array([ratio(v)[0] for v in df["false_stops"]])
    ax_a.scatter(notif_false, y + 0.10, s=35, color=COL["navy"], label="notify", zorder=3)
    ax_a.scatter(stop_false, y - 0.10, s=35, marker="s", color=COL["red"], label="stop", zorder=3)
    for yi, nfa, sfa, row in zip(y, notif_false, stop_false, df.itertuples()):
        ax_a.plot([min(nfa, sfa), max(nfa, sfa)], [yi, yi], color=COL["grid"], lw=1.0, zorder=1)
        ax_a.text(max(nfa, sfa) + 0.55, yi, f"N {row.notification_alarm_detected} / S {row.stop_alarm_detected}", va="center", fontsize=6.1, color=COL["muted"])
    ax_a.set_yticks(y)
    ax_a.set_yticklabels(labels)
    ax_a.set_xlabel("false safe events per 520")
    ax_a.set_xlim(0, max(notif_false.max(), stop_false.max()) + 7)
    ax_a.legend(loc="upper left", bbox_to_anchor=(0.02, 0.98), ncol=2, handletextpad=0.4, columnspacing=0.9)
    clean(ax_a, grid=True)

    panel(ax_b, "b", x=-0.10, y=1.04)
    ax_b.set_title("Review band separates notify and stop", loc="left", fontweight="bold", pad=6)
    ax_b.set_xlim(0.825, 1.003)
    ax_b.set_ylim(0, 1)
    ax_b.axvspan(0.825, float(layered["notify_threshold"]), color=COL["blue_soft"], zorder=0)
    ax_b.axvspan(float(layered["notify_threshold"]), float(layered["stop_threshold"]), color=COL["gold_soft"], zorder=0)
    ax_b.axvspan(float(layered["stop_threshold"]), 1.003, color=COL["red_soft"], zorder=0)
    ax_b.axvline(float(layered["notify_threshold"]), color=COL["navy"], lw=1.4)
    ax_b.axvline(float(layered["stop_threshold"]), color=COL["red"], lw=1.4)
    ax_b.scatter(pd.to_numeric(hard["max_score"]).head(5), np.linspace(0.28, 0.70, min(5, len(hard))), marker="D", s=24, color=COL["red"], alpha=0.85)
    ax_b.text(float(layered["notify_threshold"]) - 0.004, 0.88, f"notify\n{float(layered['notify_threshold']):.3f}", ha="right", va="top", fontsize=6.6, color=COL["navy"])
    ax_b.text(float(layered["stop_threshold"]) + 0.004, 0.88, f"stop\n{float(layered['stop_threshold']):.3f}", ha="left", va="top", fontsize=6.6, color=COL["red"])
    ax_b.text(0.942, 0.50, "manual review\n2 alarms + 4 safes", ha="center", va="center", fontsize=6.8, color=COL["ink"])
    ax_b.set_xlabel("event alarm score")
    ax_b.set_yticks([])
    clean(ax_b)

    panel(ax_c, "c", x=-0.10, y=1.04)
    ax_c.set_title("CPU artifact latency", loc="left", fontweight="bold", pad=6)
    measured = k17[k17["status"] == "measured"].copy()
    order = ["pytorch_fp32", "onnx_fp32", "onnx_int8_qlinear"]
    measured["order"] = measured["artifact"].map({v: i for i, v in enumerate(order)})
    measured = measured.sort_values("order")
    y2 = np.arange(len(measured))[::-1]
    p95 = pd.to_numeric(measured["latency_p95_ms"])
    p50 = pd.to_numeric(measured["latency_p50_ms"])
    lab = ["PyTorch\nFP32", "ONNX\nFP32", "ONNX INT8\nQLinear"]
    colors = [COL["grey"], COL["teal"], COL["navy"]]
    ax_c.barh(y2, p95, color=[COL["grey_soft"], COL["teal_soft"], COL["navy_soft"]], edgecolor=colors, lw=0.8, height=0.55, label="p95")
    ax_c.scatter(p50, y2, color=colors, s=28, zorder=4, label="p50")
    for yi, row, p in zip(y2, measured.itertuples(), p95):
        speed = f"{float(row.speedup_vs_torch_fp32):.2f}x" if not pd.isna(row.speedup_vs_torch_fp32) else "baseline"
        ax_c.text(p + 0.18, yi, speed, va="center", fontsize=6.5, color=COL["muted"])
    ax_c.set_yticks(y2)
    ax_c.set_yticklabels(lab)
    ax_c.set_xlabel("latency (ms)")
    ax_c.legend(handles=[Line2D([0], [0], marker="s", color=COL["grey"], lw=0, label="p95 bar"), Line2D([0], [0], marker="o", color=COL["navy"], lw=0, label="p50 point")], loc="lower right")
    clean(ax_c, grid=True)

    panel(ax_d, "d", x=-0.10, y=1.04)
    ax_d.set_title("Stress tests remain a limitation", loc="left", fontweight="bold", pad=6)
    stress = k15[(k15["policy"] == "recall1") | ((k15["policy"] == "best_ba") & (pd.to_numeric(k15["range_noise_std"]) > 0))]
    if stress.empty:
        stress = k15[k15["policy"] == "best_ba"].copy()
    # Keep representative rows in a stable order.
    reps = [
        ("baseline", (k15["policy"] == "recall1") & (pd.to_numeric(k15["range_noise_std"]) == 0) & (pd.to_numeric(k15["beam_dropout_rate"]) == 0) & (pd.to_numeric(k15["frame_dropout_rate"]) == 0)),
        ("frame\n20%", pd.to_numeric(k15["frame_dropout_rate"]) >= 0.2),
        ("beam\n5%", pd.to_numeric(k15["beam_dropout_rate"]) >= 0.05),
        ("noise\n0.01", pd.to_numeric(k15["range_noise_std"]) >= 0.01),
    ]
    names: list[str] = []
    recs: list[float] = []
    fars: list[float] = []
    for name, mask in reps:
        sub = k15[mask]
        if sub.empty:
            continue
        row = sub.iloc[0]
        names.append(name)
        recs.append(float(row["alarm_recall_mean"]))
        fars.append(float(row["safe_false_alarm_rate_mean"]))
    x = np.arange(len(names))
    ax_d.plot(x, recs, color=COL["navy"], marker="o", lw=1.1, label="alarm recall")
    ax_d.plot(x, fars, color=COL["red"], marker="s", lw=1.1, label="safe FAR")
    ax_d.set_ylim(0, 1.05)
    ax_d.set_xlim(-0.15, len(names) - 0.58)
    ax_d.set_xticks(x)
    ax_d.set_xticklabels(names)
    ax_d.set_ylabel("rate")
    if names:
        ax_d.text(x[-1] + 0.08, recs[-1], "alarm recall", color=COL["navy"], va="center", fontsize=6.6)
        ax_d.text(x[-1] + 0.08, fars[-1], "safe FAR", color=COL["red"], va="center", fontsize=6.6)
    clean(ax_d)

    src = source_dir / "fig04_policy_deployment_limits_source.csv"
    rows: list[dict[str, object]] = []
    for _, row in k14.iterrows():
        rows.append({"panel": "a_b", "kind": "policy", **row.to_dict()})
    for _, row in k17.iterrows():
        rows.append({"panel": "c", "kind": "deployment", **row.to_dict()})
    for _, row in k15.iterrows():
        rows.append({"panel": "d", "kind": "robustness", **row.to_dict()})
    for _, row in hard.head(5).iterrows():
        rows.append({"panel": "b", "kind": "hard_negative", **row.to_dict()})
    write_csv(src, rows)
    paths = save(fig, out_dir / "fig_acml04_policy_deployment_limits_v4", dpi)
    return {"figure": "fig_acml04_policy_deployment_limits_v4", "role": "policy_deployment_limits", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def tex_escape(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    text = str(value)
    repl = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(repl.get(ch, ch) for ch in text)


def pct(value: object, digits: int = 1) -> str:
    return f"{100.0 * fnum(value):.{digits}f}"


def latex_table(path: Path, caption: str, label: str, headers: Sequence[str], rows: Sequence[Sequence[object]], align: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if align is None:
        align = "l" * len(headers)
    safe_label = str(label).replace("_", "-")
    lines = [
        r"\begin{table}[t]",
        r"\begin{center}",
        f"\\caption{{{tex_escape(caption)}}}\\label{{{safe_label}}}",
        r"\scriptsize",
        f"\\begin{{tabular}}{{{align}}}",
        r"\toprule",
        " & ".join(tex_escape(h) for h in headers) + r" \\",
        r"\midrule",
    ]
    for row in rows:
        lines.append(" & ".join(tex_escape(v) for v in row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{center}", r"\end{table}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def make_latex_tables(tables_dir: Path, latex_dir: Path) -> list[dict[str, object]]:
    dataset = table(tables_dir, "table1_dataset_updated.csv")
    k11 = table(tables_dir, "table3_k11_saliency_loao_main.csv")
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k13 = table(tables_dir, "table5_k13_semantic_aux_ablation.csv")
    k14 = table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k15 = table(tables_dir, "table7_k15_robustness.csv")
    k16 = table(tables_dir, "table8_k16_fewshot.csv")
    k17 = table(tables_dir, "table9_k17_deployment.csv")

    alarm = dataset[dataset["class"] == "alarm"].iloc[0]
    safe = dataset[dataset["class"] == "safe"].iloc[0]
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]

    outputs: list[dict[str, object]] = []

    p = latex_dir / "table_acml_dataset_protocol_v4.tex"
    latex_table(
        p,
        "Dataset and evaluation protocol used in the ACML figures.",
        "tab:acml_dataset_protocol",
        ["Item", "Value", "Used in"],
        [
            ["alarm events", int(fnum(alarm["events"])), "Fig. 1--3"],
            ["safe events", int(fnum(safe["events"])), "Fig. 1"],
            ["LOAO folds", int(fnum(sal8["folds"])), "Fig. 1--3"],
            ["safe evaluation windows", "520", "Fig. 2--4"],
            ["keyframes per event", int(fnum(alarm["keyframes_per_event"])), "Fig. 1, Fig. 3"],
            ["score bins", int(fnum(alarm["num_bins"])), "Fig. 1"],
        ],
        align="lll",
    )
    outputs.append({"table": "table_acml_dataset_protocol_v4", "role": "dataset_protocol", "path": rel(p)})

    tcn0 = k11[(k11["model"] == "tcn") & (k11["seed"] == 0)].iloc[0]
    int8 = k17[k17["artifact"] == "onnx_int8_qlinear"].iloc[0]
    p = latex_dir / "table_acml_evidence_boundary_v4.tex"
    latex_table(
        p,
        "Evidence ladder and claim boundary. K12 is the main supported result; K14 and K17 are engineering support only.",
        "tab:acml_evidence_boundary",
        ["Stage", "Role", "Evidence", "Claim use"],
        [
            ["K11", "baseline TCN", f"{tcn0['alarm_detected']}; P0 {tcn0['p0_detected']}", "context"],
            ["K12", "saliency K8", f"{sal8['alarm_detected']}; P0 {sal8['p0_detected']}", "main support"],
            ["K14", "layered policy", f"notify {layered['notification_alarm_detected']}; stop {layered['stop_alarm_detected']}", "bounded policy"],
            ["K17", "CPU artifact", f"{float(int8['speedup_vs_torch_fp32']):.2f}x vs PyTorch FP32", "runtime only"],
            ["Not claimed", "deployment boundary", "field/live/robustness", "out of scope"],
        ],
        align="llll",
    )
    outputs.append({"table": "table_acml_evidence_boundary_v4", "role": "evidence_boundary", "path": rel(p)})

    k12_ordered = k12.copy()
    k12_ordered["order"] = k12_ordered["variant"].map({v: i for i, v in enumerate(VARIANT_ORDER)})
    k12_ordered = k12_ordered.sort_values("order")
    rows = []
    for _, row in k12_ordered.iterrows():
        rows.append(
            [
                VARIANT_LABEL[row["variant"]],
                int(fnum(row["keyframes"])),
                pct(row["alarm_recall"]),
                row["false_alarms"],
                row["p0_detected"],
                f"{float(row['p0_score']):.3f}",
            ]
        )
    p = latex_dir / "table_acml_keyframe_ablation_v4.tex"
    latex_table(
        p,
        "Keyframe ablation summary. Saliency K8 is the only TCN variant with full alarm recall and P0 recovery.",
        "tab:acml_keyframe_ablation",
        ["Variant", "K", "Recall (%)", "False alarms", "P0", "P0 score"],
        rows,
        align="lclccc",
    )
    outputs.append({"table": "table_acml_keyframe_ablation_v4", "role": "keyframe_ablation", "path": rel(p)})

    sem_event = k13[k13["semantic_variant"] == "event_only"].iloc[0]
    sem_aux = k13[k13["semantic_variant"] == "human_semantic_aux"].iloc[0]
    few5 = k16[k16["alarm_shots"] == 5].iloc[0]
    few12 = k16[k16["alarm_shots"] == 12].iloc[0]
    stress_rows = [
        ("baseline", (k15["policy"] == "recall1") & (pd.to_numeric(k15["range_noise_std"]) == 0) & (pd.to_numeric(k15["beam_dropout_rate"]) == 0) & (pd.to_numeric(k15["frame_dropout_rate"]) == 0)),
        ("frame 20%", pd.to_numeric(k15["frame_dropout_rate"]) >= 0.2),
        ("beam 5%", pd.to_numeric(k15["beam_dropout_rate"]) >= 0.05),
        ("noise 0.01", pd.to_numeric(k15["range_noise_std"]) >= 0.01),
    ]
    rows = [
        ["semantic control", "event only", sem_event["alarm_detected"], sem_event["false_alarms"], "not semantic-causal"],
        ["semantic control", "human aux", sem_aux["alarm_detected"], sem_aux["false_alarms"], "not improved"],
        ["few-shot", "5 alarm shots", f"{pct(few5['alarm_recall_mean'])} +/- {pct(few5['alarm_recall_std'])}", f"{pct(few5['safe_false_alarm_rate_mean'])}", "supplementary"],
        ["few-shot", "12 alarm shots", f"{pct(few12['alarm_recall_mean'])} +/- {pct(few12['alarm_recall_std'])}", f"{pct(few12['safe_false_alarm_rate_mean'])}", "supplementary"],
    ]
    for name, mask in stress_rows:
        sub = k15[mask]
        if not sub.empty:
            row = sub.iloc[0]
            rows.append(["stress", name, pct(row["alarm_recall_mean"]), pct(row["safe_false_alarm_rate_mean"]), "limitation"])
    p = latex_dir / "table_acml_controls_limits_v4.tex"
    latex_table(
        p,
        "Controls and limits corresponding to the ablation and deployment-limit figures.",
        "tab:acml_controls_limits",
        ["Group", "Setting", "Recall", "False alarm / FAR", "Use"],
        rows,
        align="lllll",
    )
    outputs.append({"table": "table_acml_controls_limits_v4", "role": "controls_limits", "path": rel(p)})

    policy_order = ["single_default05", "single_recall1", "single_k5_false_stop", "layered_recall1_notify_k5_stop"]
    labels = {
        "single_default05": "default 0.5",
        "single_recall1": "recall-1",
        "single_k5_false_stop": "K5 stop",
        "layered_recall1_notify_k5_stop": "layered",
    }
    rows = []
    for _, row in k14.set_index("policy").loc[policy_order].reset_index().iterrows():
        rows.append(
            [
                labels[row["policy"]],
                f"{float(row['notify_threshold']):.3f}",
                f"{float(row['stop_threshold']):.3f}",
                row["notification_alarm_detected"],
                row["false_notifications"],
                row["stop_alarm_detected"],
                row["false_stops"],
            ]
        )
    p = latex_dir / "table_acml_policy_v4.tex"
    latex_table(
        p,
        "Operating policy thresholds and false-safe events.",
        "tab:acml_policy",
        ["Policy", "Notify th.", "Stop th.", "Notify recall", "False notify", "Stop recall", "False stop"],
        rows,
        align="lcccccc",
    )
    outputs.append({"table": "table_acml_policy_v4", "role": "policy", "path": rel(p)})

    rows = []
    for _, row in k17.iterrows():
        rows.append(
            [
                row["precision"],
                row["status"],
                "" if pd.isna(row["model_size_mb"]) else f"{float(row['model_size_mb']):.3f}",
                "" if pd.isna(row["latency_p50_ms"]) else f"{float(row['latency_p50_ms']):.3f}",
                "" if pd.isna(row["latency_p95_ms"]) else f"{float(row['latency_p95_ms']):.3f}",
                "" if pd.isna(row["speedup_vs_torch_fp32"]) else f"{float(row['speedup_vs_torch_fp32']):.2f}x",
            ]
        )
    p = latex_dir / "table_acml_deployment_v4.tex"
    latex_table(
        p,
        "CPU deployment artifact measurements. FP16 is unsupported and is not used for a speed claim.",
        "tab:acml_deployment",
        ["Artifact", "Status", "Size MB", "p50 ms", "p95 ms", "Speedup"],
        rows,
        align="llcccc",
    )
    outputs.append({"table": "table_acml_deployment_v4", "role": "deployment", "path": rel(p)})

    manifest = latex_dir / "acml_cs_v4_table_manifest.csv"
    write_csv(manifest, outputs)
    return outputs


def write_latex_snippets(snippet_dir: Path, figure_rows: Sequence[dict[str, object]], table_rows: Sequence[dict[str, object]]) -> Path:
    snippet_dir.mkdir(parents=True, exist_ok=True)
    path = snippet_dir / "acml_v4_figures_tables_snippets.tex"
    lines = [
        "% ACML v4 figure/table snippets.",
        "% Paths below assume compilation from ACML_camera_ready/ACML_camera_ready.",
        "",
    ]
    for row in figure_rows:
        pdf = [p for p in str(row["outputs"]).split(";") if p.endswith(".pdf")][0]
        fig_label = str(row["figure"]).replace("_", "-")
        lines += [
            r"\begin{figure}[t]",
            r"\begin{center}",
            f"\\includegraphics[width=\\textwidth]{{../../{pdf}}}",
            f"\\caption{{{tex_escape(str(row['role']).replace('_', ' ')).capitalize()}.}}\\label{{fig:{fig_label}}}",
            r"\end{center}",
            r"\end{figure}",
            "",
        ]
    for row in table_rows:
        lines.append(f"\\input{{../../{row['path']}}}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_contract(reports_dir: Path, figure_rows: Sequence[dict[str, object]], table_rows: Sequence[dict[str, object]], snippet_path: Path) -> Path:
    path = reports_dir / "acml_cs_figure_contract_v4_20260630.md"
    lines = [
        "# ACML CS-Style Figure/Table Contract v4",
        "",
        "Core conclusion: saliency-guided 8-keyframe TCN recovers the hard P0 alarm under full leave-one-alarm-out evaluation; the layered policy and CPU artifact measurements support only a bounded development-stage claim.",
        "",
        "Archetype: schematic-led composite for Fig. 1 and quantitative grid/evidence matrix for Figs. 2-4.",
        "",
        "Backend: Python/matplotlib only.",
        "",
        "Typography: Times New Roman serif family for ACML/computer-science paper compatibility; SVG text remains editable.",
        "",
        "Design choices:",
        "- Use aligned rounded rectangles only as compact information containers.",
        "- Move exact numeric evidence into companion ACML booktabs tables; keep figure callouts small.",
        "- Use vector icons for data, saliency, TCN, policy, review, speed, supported, and unsupported states.",
        "- Keep saliency K8/navy as the main method color throughout.",
        "- Reserve red for false alarms, stops, and limitations.",
        "- Keep controls and unsupported claims visible but visually quieter than the main positive result.",
        "",
        "Figure map:",
        "- Fig. 1: method overview, evaluation protocol, and P0 keyframe selection.",
        "- Fig. 2: evidence ladder and explicit claim boundary.",
        "- Fig. 3: keyframe ablation with semantic and few-shot controls.",
        "- Fig. 4: policy thresholds, score band, deployment latency, and robustness limits.",
        "",
        "Generated figure artifacts:",
        "",
    ]
    for row in figure_rows:
        lines.append(f"- {row['figure']}: {row['outputs']}")
    lines += ["", "Generated LaTeX tables:", ""]
    for row in table_rows:
        lines.append(f"- {row['table']}: {row['path']}")
    lines += ["", f"LaTeX snippets: {rel(snippet_path)}"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> None:
    args = parse_args()
    style()
    tables_dir = (ROOT / args.tables_dir).resolve()
    out_dir = (ROOT / args.out_dir).resolve()
    latex_tables_dir = (ROOT / args.latex_tables_dir).resolve()
    latex_snippet_dir = (ROOT / args.latex_snippet_dir).resolve()
    reports_dir = (ROOT / args.reports_dir).resolve()
    source_dir = out_dir / "source_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    source_dir.mkdir(parents=True, exist_ok=True)
    latex_tables_dir.mkdir(parents=True, exist_ok=True)
    latex_snippet_dir.mkdir(parents=True, exist_ok=True)

    rows = [
        fig1(tables_dir, out_dir, source_dir, args.dpi),
        fig2(tables_dir, out_dir, source_dir, args.dpi),
        fig3(tables_dir, out_dir, source_dir, args.dpi),
        fig4(tables_dir, out_dir, source_dir, args.dpi),
    ]
    manifest = out_dir / "acml_cs_v4_figure_manifest.csv"
    write_csv(manifest, rows)
    table_rows = make_latex_tables(tables_dir, latex_tables_dir)
    snippet = write_latex_snippets(latex_snippet_dir, rows, table_rows)
    contract = write_contract(reports_dir, rows, table_rows, snippet)
    print(f"Wrote v4 figure manifest: {manifest}")
    print(f"Wrote v4 table manifest: {latex_tables_dir / 'acml_cs_v4_table_manifest.csv'}")
    print(f"Wrote v4 LaTeX snippets: {snippet}")
    print(f"Wrote v4 figure/table contract: {contract}")
    for row in rows:
        print(f"Wrote {row['figure']}")
    for row in table_rows:
        print(f"Wrote {row['table']}")


if __name__ == "__main__":
    main()
