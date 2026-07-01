"""Redraw ACML paper figures with a cleaner Science-like visual language.

This version avoids box-flowchart composition. It uses geometry sketches,
timeline/ribbon structures, quantitative panels, and small vector icons drawn
directly with matplotlib patches.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Arc, Circle, Ellipse, FancyArrowPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath


ROOT = Path(__file__).resolve().parents[1]

COL = {
    "ink": "#242629",
    "muted": "#70767D",
    "hair": "#C9CDD1",
    "grid": "#E5E8EB",
    "blue": "#1768A6",
    "blue2": "#2F7DBD",
    "blue_soft": "#D9EAF5",
    "teal": "#2A9D8F",
    "teal_soft": "#DDF2EE",
    "gold": "#D18B21",
    "gold_soft": "#F3E5C5",
    "coral": "#B9564B",
    "coral_soft": "#EED4CF",
    "violet": "#7567B1",
    "violet_soft": "#E5E1F4",
    "grey": "#7D858C",
    "grey_soft": "#EEF0F2",
    "green": "#458A55",
    "green_soft": "#DDEDDD",
}

VARIANT_ORDER = ["fixed_k5", "uniform_k5", "saliency_k5", "saliency_k8", "saliency_window_k12"]
VARIANT_LABEL = {
    "fixed_k5": "fixed K5",
    "uniform_k5": "uniform K5",
    "saliency_k5": "saliency K5",
    "saliency_k8": "saliency K8",
    "saliency_window_k12": "window K12",
}
VARIANT_COLOR = {
    "fixed_k5": "#A3A9B0",
    "uniform_k5": "#7E8792",
    "saliency_k5": "#86BBD8",
    "saliency_k8": COL["blue"],
    "saliency_window_k12": COL["gold"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make ACML Science-style v2 figures.")
    parser.add_argument("--tables-dir", default="reports/tables")
    parser.add_argument("--out-dir", default="paper/figures/acml_science_v2")
    parser.add_argument("--reports-dir", default="reports")
    parser.add_argument("--dpi", type=int, default=600)
    return parser.parse_args()


def style() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans", "Liberation Sans"]
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["font.size"] = 7.5
    plt.rcParams["axes.labelsize"] = 7.5
    plt.rcParams["axes.titlesize"] = 8.8
    plt.rcParams["xtick.labelsize"] = 7.0
    plt.rcParams["ytick.labelsize"] = 7.0
    plt.rcParams["legend.fontsize"] = 6.8
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.spines.right"] = False
    plt.rcParams["axes.linewidth"] = 0.8
    plt.rcParams["legend.frameon"] = False
    plt.rcParams["figure.facecolor"] = "white"
    plt.rcParams["axes.facecolor"] = "white"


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
    paths = []
    for ext in ("svg", "pdf", "png", "tiff"):
        p = base.with_suffix(f".{ext}")
        kw = {"bbox_inches": "tight", "facecolor": "white"}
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
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def panel(ax: plt.Axes, label: str, x: float = -0.06, y: float = 1.04) -> None:
    ax.text(x, y, label, transform=ax.transAxes, ha="left", va="bottom", fontsize=10, fontweight="bold", color=COL["ink"])


def clean(ax: plt.Axes) -> None:
    ax.tick_params(length=2.5, width=0.7, color=COL["muted"], labelcolor=COL["ink"])
    ax.spines["left"].set_color(COL["muted"])
    ax.spines["bottom"].set_color(COL["muted"])


def ax_off(ax: plt.Axes) -> None:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_axis_off()


def txy(ax: plt.Axes, x: float, y: float, text: str, size: float = 7.0, color: str = COL["ink"], weight: str = "normal", **kw) -> None:
    ax.text(x, y, text, transform=ax.transAxes, fontsize=size, color=color, fontweight=weight, **kw)


def arrow(ax: plt.Axes, p0: tuple[float, float], p1: tuple[float, float], color: str = COL["muted"], rad: float = 0.0, lw: float = 1.1, scale: float = 10) -> None:
    a = FancyArrowPatch(
        p0,
        p1,
        transform=ax.transAxes,
        arrowstyle="-|>",
        mutation_scale=scale,
        color=color,
        linewidth=lw,
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=2,
        shrinkB=2,
    )
    ax.add_patch(a)


def icon_lidar(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["blue"]) -> None:
    tr = ax.transAxes
    ax.add_patch(Circle((x, y), 0.032 * s, transform=tr, facecolor="white", edgecolor=color, linewidth=1.3))
    ax.add_patch(Rectangle((x - 0.012 * s, y - 0.074 * s), 0.024 * s, 0.045 * s, transform=tr, facecolor="white", edgecolor=color, linewidth=1.3))
    for ang in np.linspace(-38, 38, 7):
        r1 = 0.045 * s
        r2 = 0.20 * s
        ax.plot(
            [x + r1 * np.cos(np.deg2rad(ang)), x + r2 * np.cos(np.deg2rad(ang))],
            [y + r1 * np.sin(np.deg2rad(ang)), y + r2 * np.sin(np.deg2rad(ang))],
            transform=tr,
            color=color,
            linewidth=0.8,
            alpha=0.85 if abs(ang) < 30 else 0.55,
        )


def icon_truck(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["muted"]) -> None:
    tr = ax.transAxes
    ax.add_patch(Rectangle((x - 0.08 * s, y - 0.025 * s), 0.16 * s, 0.05 * s, transform=tr, facecolor="#D7DEE1", edgecolor=color, linewidth=1.1))
    ax.add_patch(Polygon([[x + 0.08 * s, y - 0.025 * s], [x + 0.125 * s, y - 0.025 * s], [x + 0.108 * s, y + 0.025 * s], [x + 0.08 * s, y + 0.025 * s]], transform=tr, closed=True, facecolor="#D7DEE1", edgecolor=color, linewidth=1.1))
    for dx in (-0.04, 0.095):
        ax.add_patch(Circle((x + dx * s, y - 0.035 * s), 0.018 * s, transform=tr, facecolor=COL["ink"], edgecolor="white", linewidth=0.5))


def icon_container(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["teal"], fill: str = "#BFE8DF") -> None:
    tr = ax.transAxes
    ax.add_patch(Rectangle((x - 0.10 * s, y - 0.035 * s), 0.20 * s, 0.07 * s, transform=tr, facecolor=fill, edgecolor=color, linewidth=1.3))
    for dx in np.linspace(-0.06, 0.06, 3):
        ax.plot([x + dx * s, x + dx * s], [y - 0.033 * s, y + 0.033 * s], transform=tr, color=color, linewidth=0.8)


def icon_grid(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["gold"]) -> None:
    tr = ax.transAxes
    w = 0.11 * s
    ax.add_patch(Rectangle((x - w / 2, y - w / 2), w, w, transform=tr, facecolor="white", edgecolor=color, linewidth=1.2))
    for d in (-w / 6, w / 6):
        ax.plot([x - w / 2, x + w / 2], [y + d, y + d], transform=tr, color=color, linewidth=0.8)
        ax.plot([x + d, x + d], [y - w / 2, y + w / 2], transform=tr, color=color, linewidth=0.8)


def icon_tcn(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["blue"]) -> None:
    tr = ax.transAxes
    xs = np.linspace(-0.08, 0.08, 50) * s + x
    ys = y + 0.023 * s * np.sin(np.linspace(0, 2.6 * np.pi, 50))
    ax.plot(xs, ys, transform=tr, color=color, linewidth=1.2)
    for dx, h in zip([-0.06, -0.025, 0.015, 0.055], [0.025, 0.045, 0.065, 0.09]):
        ax.add_patch(Rectangle((x + dx * s, y - 0.06 * s), 0.018 * s, h * s, transform=tr, facecolor=color, edgecolor="none", alpha=0.85))


def icon_target(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["teal"]) -> None:
    tr = ax.transAxes
    for r in (0.023, 0.043, 0.064):
        ax.add_patch(Circle((x, y), r * s, transform=tr, facecolor="none", edgecolor=color, linewidth=1.0))
    ax.plot([x - 0.075 * s, x + 0.075 * s], [y, y], transform=tr, color=color, linewidth=0.9)
    ax.plot([x, x], [y - 0.075 * s, y + 0.075 * s], transform=tr, color=color, linewidth=0.9)


def icon_shield(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["green"]) -> None:
    tr = ax.transAxes
    pts = np.array([[0, 0.08], [0.055, 0.045], [0.045, -0.045], [0, -0.085], [-0.045, -0.045], [-0.055, 0.045]]) * s
    ax.add_patch(Polygon(pts + [x, y], transform=tr, closed=True, facecolor="white", edgecolor=color, linewidth=1.3))
    ax.plot([x - 0.023 * s, x - 0.006 * s, x + 0.03 * s], [y - 0.003 * s, y - 0.025 * s, y + 0.025 * s], transform=tr, color=color, linewidth=1.4)


def icon_chip(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["violet"]) -> None:
    tr = ax.transAxes
    w = 0.075 * s
    ax.add_patch(Rectangle((x - w / 2, y - w / 2), w, w, transform=tr, facecolor="white", edgecolor=color, linewidth=1.2))
    for k in np.linspace(-0.028, 0.028, 4) * s:
        ax.plot([x - w / 2 - 0.012 * s, x - w / 2], [y + k, y + k], transform=tr, color=color, linewidth=0.8)
        ax.plot([x + w / 2, x + w / 2 + 0.012 * s], [y + k, y + k], transform=tr, color=color, linewidth=0.8)
        ax.plot([x + k, x + k], [y - w / 2 - 0.012 * s, y - w / 2], transform=tr, color=color, linewidth=0.8)
        ax.plot([x + k, x + k], [y + w / 2, y + w / 2 + 0.012 * s], transform=tr, color=color, linewidth=0.8)


def icon_alert(ax: plt.Axes, x: float, y: float, s: float, color: str = COL["coral"]) -> None:
    tr = ax.transAxes
    ax.add_patch(Arc((x, y), 0.12 * s, 0.10 * s, theta1=0, theta2=180, transform=tr, edgecolor=color, linewidth=1.5))
    ax.add_patch(Rectangle((x - 0.06 * s, y - 0.02 * s), 0.12 * s, 0.025 * s, transform=tr, facecolor="none", edgecolor=color, linewidth=1.2))
    for dx in (-0.045, 0, 0.045):
        ax.plot([x + dx * s, x + dx * s], [y + 0.055 * s, y + 0.082 * s], transform=tr, color=color, linewidth=1.0)


def metric_circle(ax: plt.Axes, x: float, y: float, value: str, label: str, color: str, s: float = 1.0) -> None:
    tr = ax.transAxes
    ax.add_patch(Circle((x, y), 0.078 * s, transform=tr, facecolor="white", edgecolor=color, linewidth=1.4))
    ax.add_patch(Circle((x, y), 0.063 * s, transform=tr, facecolor=color, edgecolor="none", alpha=0.12))
    ax.text(x, y + 0.012 * s, value, transform=tr, ha="center", va="center", fontsize=9.0 * s, color=color, fontweight="bold")
    ax.text(x, y - 0.042 * s, label, transform=tr, ha="center", va="top", fontsize=5.9 * s, color=COL["muted"])


def fig1(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    dataset = table(tables_dir, "table1_dataset_updated.csv")
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    p0 = table(tables_dir, "table_k12_p0_keyframe_indices.csv")
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]
    alarm = dataset[dataset["class"] == "alarm"].iloc[0]
    safe = dataset[dataset["class"] == "safe"].iloc[0]
    fixed = p0[p0["variant"] == "fixed_k5"].iloc[0]
    sal = p0[p0["variant"] == "saliency_k8"].iloc[0]

    fig = plt.figure(figsize=(7.2, 5.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.18, 1.0], width_ratios=[1.25, 1.0, 1.0], hspace=0.33, wspace=0.35)
    ax_a = fig.add_subplot(gs[:, 0])
    ax_b = fig.add_subplot(gs[0, 1:])
    ax_c = fig.add_subplot(gs[1, 1:])
    for ax in (ax_a, ax_c):
        ax_off(ax)

    panel(ax_a, "a", x=-0.03, y=0.98)
    txy(ax_a, 0.08, 0.98, "LiDAR event geometry", size=9.4, weight="bold", ha="left", va="top")
    icon_lidar(ax_a, 0.12, 0.18, 1.35)
    icon_truck(ax_a, 0.58, 0.15, 2.0)
    icon_container(ax_a, 0.61, 0.55, 2.4)
    for y in [0.42, 0.55, 0.68]:
        ax_a.plot([0.17, 0.80], [0.19, y], transform=ax_a.transAxes, color=COL["blue"], linewidth=1.0, alpha=0.75)
    ax_a.plot([0.52, 0.52], [0.10, 0.79], transform=ax_a.transAxes, color=COL["hair"], linestyle="--", linewidth=1.0)
    txy(ax_a, 0.49, 0.70, "scan plane", size=6.4, color=COL["muted"], rotation=90, ha="right", va="center")
    ax_a.annotate("", xy=(0.83, 0.08), xytext=(0.47, 0.08), xycoords=ax_a.transAxes, arrowprops=dict(arrowstyle="<->", lw=1.2, color=COL["muted"]))
    txy(ax_a, 0.64, 0.03, "side drift", size=6.8, color=COL["muted"], weight="bold", ha="center")
    ax_a.annotate("", xy=(0.90, 0.66), xytext=(0.90, 0.18), xycoords=ax_a.transAxes, arrowprops=dict(arrowstyle="<->", lw=1.2, color=COL["gold"]))
    txy(ax_a, 0.92, 0.40, "lift", size=7.0, color=COL["gold"], weight="bold", rotation=90, va="center")
    metric_circle(ax_a, 0.17, 0.82, "13", "alarms", COL["coral"], 0.84)
    metric_circle(ax_a, 0.38, 0.82, "200", "safe", COL["blue"], 0.84)
    metric_circle(ax_a, 0.62, 0.82, "8x720", "event tensor", COL["teal"], 0.82)

    panel(ax_b, "b")
    ax_b.set_title("Saliency keyframes recover the hard P0 event", pad=7, fontweight="bold")
    frames = int(fnum(sal["source_frames"]))
    ax_b.set_xlim(0, frames - 1)
    ax_b.set_ylim(-0.05, 1.05)
    ax_b.hlines([0.68, 0.30], 0, frames - 1, color=COL["hair"], linewidth=1.0)
    fixed_idx = indices(fixed["selected_indices"])
    sal_idx = indices(sal["selected_indices"])
    ax_b.scatter(fixed_idx, [0.68] * len(fixed_idx), s=26, color="#A2AAB2", edgecolor="white", linewidth=0.5, zorder=3)
    ax_b.scatter(sal_idx, [0.30] * len(sal_idx), s=34, color=COL["blue"], edgecolor="white", linewidth=0.5, zorder=4)
    for x in sal_idx:
        ax_b.vlines(x, 0.21, 0.39, color=COL["blue"], linewidth=0.7, alpha=0.45)
    ax_b.set_yticks([0.68, 0.30])
    ax_b.set_yticklabels(["fixed K5", "saliency K8"])
    ax_b.set_xlabel("P0 source-frame index")
    ax_b.text(frames * 0.99, 0.87, "P0 score 0.91 -> detected", ha="right", color=COL["blue"], fontsize=7.4, fontweight="bold")
    ax_b.spines["left"].set_visible(False)
    ax_b.tick_params(axis="y", length=0)
    clean(ax_b)

    panel(ax_c, "c")
    txy(ax_c, 0.02, 0.96, "Event representation and scoring", size=9.2, weight="bold", ha="left", va="top")
    xs = [0.10, 0.28, 0.47, 0.66, 0.84]
    icons = [icon_grid, icon_lidar, icon_tcn, icon_target, icon_shield]
    labels = ["saliency\nkeyframes", "beam\nfeatures", "TCN\ntemporal head", "alarm\nscore", "layered\npolicy"]
    colors = [COL["gold"], COL["blue"], COL["blue"], COL["teal"], COL["green"]]
    for i, (x, fn, label, color) in enumerate(zip(xs, icons, labels, colors)):
        ax_c.add_patch(Circle((x, 0.55), 0.075, transform=ax_c.transAxes, facecolor="white", edgecolor=color, linewidth=1.2))
        fn(ax_c, x, 0.55, 0.70, color)
        txy(ax_c, x, 0.32, label, size=6.6, ha="center", va="center", color=COL["ink"])
        if i < len(xs) - 1:
            arrow(ax_c, (x + 0.085, 0.55), (xs[i + 1] - 0.085, 0.55), color=COL["muted"])
    txy(ax_c, 0.50, 0.11, "Full leave-one-alarm-out evaluation; raw data unchanged.", size=6.5, color=COL["muted"], ha="center", weight="bold")

    src = source_dir / "fig01_system_geometry_source.csv"
    write_csv(
        src,
        [
            {"item": "alarm_events", "value": int(fnum(alarm["events"]))},
            {"item": "safe_events", "value": int(fnum(safe["events"]))},
            {"item": "saliency_k8_alarm_detected", "value": sal8["alarm_detected"]},
            {"item": "saliency_k8_false_alarms", "value": sal8["false_alarms"]},
            {"item": "p0_fixed_indices", "value": fixed["selected_indices"]},
            {"item": "p0_saliency_indices", "value": sal["selected_indices"]},
        ],
    )
    paths = save(fig, out_dir / "fig_acml01_system_geometry_v2", dpi)
    return {"figure": "fig_acml01_system_geometry_v2", "role": "method_geometry", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def fig2(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k11 = table(tables_dir, "table3_k11_saliency_loao_main.csv")
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k14 = table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k17 = table(tables_dir, "table9_k17_deployment.csv")
    tcn0 = k11[(k11["model"] == "tcn") & (k11["seed"] == 0)].iloc[0]
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]
    int8 = k17[k17["artifact"] == "onnx_int8_qlinear"].iloc[0]

    fig = plt.figure(figsize=(7.2, 4.25))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.62], hspace=0.18)
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[1, 0])
    ax_off(ax)
    ax_off(ax2)
    panel(ax, "a", x=0.0, y=0.98)
    txy(ax, 0.06, 1.00, "Evidence path emphasizes the positive full-LOAO recovery", size=9.5, weight="bold", ha="left", va="top")

    x0, x1, y = 0.10, 0.90, 0.43
    ax.plot([x0, x1], [y, y], transform=ax.transAxes, color=COL["blue"], linewidth=4.5, solid_capstyle="round", alpha=0.18, zorder=0)
    stages = [
        ("K11", "TCN miss\nP0", tcn0["alarm_detected"], COL["gold"], icon_tcn),
        ("K12", "saliency K8\nP0 recovered", sal8["alarm_detected"], COL["blue"], icon_grid),
        ("K14", "notify\n13/13", layered["notification_alarm_detected"], COL["teal"], icon_shield),
        ("K17", "INT8\n4.27x", f"{float(int8['speedup_vs_torch_fp32']):.2f}x", COL["violet"], icon_chip),
    ]
    xs = np.linspace(x0, x1, len(stages))
    for idx, (x, (tag, caption, value, color, fn)) in enumerate(zip(xs, stages)):
        ax.add_patch(Circle((x, y), 0.078, transform=ax.transAxes, facecolor="white", edgecolor=color, linewidth=1.5, zorder=1))
        fn(ax, x, y + 0.004, 0.92, color)
        txy(ax, x, y + 0.16, tag, size=7.8, weight="bold", ha="center", color=color)
        txy(ax, x, y - 0.17, caption, size=6.5, ha="center", va="top", color=COL["ink"])
        if idx > 0:
            ax.plot([xs[idx - 1] + 0.08, x - 0.08], [y, y], transform=ax.transAxes, color=COL["blue"], linewidth=1.2, zorder=0)
    metric_circle(ax, 0.34, 0.78, "13/13", "alarms detected", COL["blue"], 0.95)
    metric_circle(ax, 0.50, 0.78, "P0", "recovered", COL["teal"], 0.95)
    metric_circle(ax, 0.66, 0.78, "13/520", "false notify", COL["gold"], 0.95)

    panel(ax2, "b", x=0.0, y=0.95)
    txy(ax2, 0.06, 0.95, "Claim boundary carried as quiet evidence bands", size=8.5, weight="bold", ha="left", va="top")
    bands = [
        (0.10, 0.50, 0.16, 0.22, COL["blue_soft"], COL["blue"], "Supported: saliency K8 representation + development policy"),
        (0.10, 0.21, 0.16, 0.22, COL["grey_soft"], COL["grey"], "Supplementary: semantic audit labels and few-shot behavior"),
        (0.10, -0.08, 0.16, 0.22, COL["coral_soft"], COL["coral"], "Not claimed: field certification, robustness, replay/live equivalence"),
    ]
    for x, y0, w, h, fc, ec, txt in bands:
        ax2.add_patch(Rectangle((x, y0), 0.80, h, transform=ax2.transAxes, facecolor=fc, edgecolor="none", alpha=0.95))
        ax2.plot([x, x + 0.80], [y0 + h, y0 + h], transform=ax2.transAxes, color=ec, linewidth=1.4)
        txy(ax2, x + 0.04, y0 + h / 2, txt, size=6.8, ha="left", va="center", color=COL["ink"])

    src = source_dir / "fig02_evidence_path_source.csv"
    write_csv(
        src,
        [
            {"stage": "K11", "summary": f"TCN seed0 {tcn0['alarm_detected']}, P0 {tcn0['p0_detected']}"},
            {"stage": "K12", "summary": f"saliency_k8 {sal8['alarm_detected']}, P0 {sal8['p0_detected']}"},
            {"stage": "K14", "summary": f"layered notify {layered['notification_alarm_detected']}, stop {layered['stop_alarm_detected']}"},
            {"stage": "K17", "summary": f"INT8 QLinear speedup {float(int8['speedup_vs_torch_fp32']):.6f}"},
        ],
    )
    paths = save(fig, out_dir / "fig_acml02_evidence_path_v2", dpi)
    return {"figure": "fig_acml02_evidence_path_v2", "role": "positive_evidence_route", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def fig3(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k12 = table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k13 = table(tables_dir, "table5_k13_semantic_aux_ablation.csv")
    k16 = table(tables_dir, "table8_k16_fewshot.csv")
    k12["order"] = k12["variant"].map({v: i for i, v in enumerate(VARIANT_ORDER)})
    k12 = k12.sort_values("order")
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]

    fig = plt.figure(figsize=(7.2, 5.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.42, wspace=0.34)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1])

    panel(ax_a, "a", x=-0.025, y=1.04)
    ax_a.set_title("Keyframe ablation: saliency K8 is the only full-recall P0-recovery TCN variant", loc="left", fontweight="bold", pad=8)
    x = np.arange(len(k12))
    recall = pd.to_numeric(k12["alarm_recall"]) * 100
    far = pd.to_numeric(k12["safe_false_alarm_rate"]) * 100
    colors = [VARIANT_COLOR[v] for v in k12["variant"]]
    ax_a.bar(x, recall, color=colors, width=0.58, edgecolor="white", linewidth=0.6)
    ax_a.plot(x, far * 4.0 + 72, marker="o", color=COL["coral"], linewidth=1.0, markersize=4, label="safe FAR, scaled")
    for i, row in enumerate(k12.itertuples()):
        ax_a.text(i, recall.iloc[i] + 1.2, str(getattr(row, "alarm_detected")), ha="center", fontsize=6.4, fontweight="bold" if row.variant == "saliency_k8" else "normal", color=COL["ink"])
        if str(getattr(row, "p0_detected")).lower() == "yes":
            ax_a.scatter(i, recall.iloc[i] - 4.3, marker="*", s=65, color=COL["gold"], edgecolor=COL["ink"], linewidth=0.4, zorder=5)
    ax_a.text(list(k12["variant"]).index("saliency_k8"), 83, "P0 score 0.91", ha="center", va="center", color=COL["blue"], fontsize=7.0, fontweight="bold")
    ax_a.axhline(100, color=COL["grid"], linewidth=0.9, linestyle="--")
    ax_a.set_ylim(70, 105)
    ax_a.set_ylabel("alarm recall (%)")
    ax_a.set_xticks(x)
    ax_a.set_xticklabels([VARIANT_LABEL[v] for v in k12["variant"]], rotation=0)
    ax_a.text(0.04, 0.94, "coral line: safe FAR, scaled", transform=ax_a.transAxes, color=COL["coral"], fontsize=6.0, va="top")
    clean(ax_a)

    panel(ax_b, "b")
    ax_b.set_title("Semantic auxiliary labels are not the cause", loc="left", fontweight="bold", pad=7)
    labels = ["event\nonly", "semantic\naux", "shuffled\naux"]
    y = np.arange(3)
    det = [ratio(v)[0] for v in k13["alarm_detected"]]
    false = [ratio(v)[0] for v in k13["false_alarms"]]
    ax_b.barh(y + 0.16, det, height=0.26, color=COL["blue"], label="detected alarms")
    ax_b.barh(y - 0.16, false, height=0.26, color=COL["coral"], alpha=0.82, label="false alarms")
    for i in range(3):
        ax_b.text(det[i] + 0.35, i + 0.16, str(k13.iloc[i]["alarm_detected"]), va="center", fontsize=6.0)
        ax_b.text(false[i] + 0.35, i - 0.16, str(k13.iloc[i]["false_alarms"]), va="center", fontsize=6.0)
    ax_b.set_yticks(y)
    ax_b.set_yticklabels(labels)
    ax_b.invert_yaxis()
    ax_b.set_xlabel("event count")
    ax_b.legend(loc="lower right")
    clean(ax_b)

    panel(ax_c, "c")
    ax_c.set_title("Few-shot evidence remains supplementary", loc="left", fontweight="bold", pad=7)
    shots = pd.to_numeric(k16["alarm_shots"])
    rec = pd.to_numeric(k16["alarm_recall_mean"])
    recstd = pd.to_numeric(k16["alarm_recall_std"])
    far2 = pd.to_numeric(k16["safe_false_alarm_rate_mean"])
    ax_c.errorbar(shots, rec, yerr=recstd, color=COL["blue"], marker="o", linewidth=1.1, capsize=2.5, label="alarm recall")
    ax_c.plot(shots, far2, color=COL["coral"], marker="s", linewidth=1.0, label="safe FAR")
    ax_c.set_ylim(0, 1.05)
    ax_c.set_xticks(shots)
    ax_c.set_xlabel("alarm shots")
    ax_c.set_ylabel("rate")
    ax_c.text(0.02, 0.08, "mean +/- s.d., n = 3 seeds", transform=ax_c.transAxes, fontsize=5.8, color=COL["muted"])
    ax_c.legend(loc="upper right")
    clean(ax_c)

    src = source_dir / "fig03_ablation_positive_source.csv"
    rows = []
    for _, row in k12.iterrows():
        rows.append({"panel": "a", "kind": "k12", **row.drop(labels=["order"]).to_dict()})
    for _, row in k13.iterrows():
        rows.append({"panel": "b", "kind": "k13", **row.to_dict()})
    for _, row in k16.iterrows():
        rows.append({"panel": "c", "kind": "k16", **row.to_dict()})
    pd.DataFrame(rows).to_csv(src, index=False)
    paths = save(fig, out_dir / "fig_acml03_positive_ablation_v2", dpi)
    return {"figure": "fig_acml03_positive_ablation_v2", "role": "main_ablation", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def k15_record(df: pd.DataFrame, noise: float, beam: float, frame: float) -> pd.Series:
    sel = df[
        (df["policy"] == "recall1")
        & np.isclose(pd.to_numeric(df["range_noise_std"]), noise)
        & np.isclose(pd.to_numeric(df["beam_dropout_rate"]), beam)
        & np.isclose(pd.to_numeric(df["frame_dropout_rate"]), frame)
    ]
    if sel.empty:
        raise ValueError("Missing K15 stress record")
    return sel.iloc[0]


def fig4(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k14 = table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k15 = table(tables_dir, "table7_k15_robustness.csv")
    k17 = table(tables_dir, "table9_k17_deployment.csv")
    hard = table(tables_dir, "table_k15_hard_negative_top_safe.csv")
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]
    measured = k17[k17["status"] == "measured"].set_index("artifact").loc[["pytorch_fp32", "onnx_fp32", "onnx_int8_qlinear"]].reset_index()

    fig = plt.figure(figsize=(7.2, 5.3))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.98, 1.02], hspace=0.42, wspace=0.35)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    panel(ax_a, "a")
    ax_a.set_title("Layered policy preserves notification recall", loc="left", fontweight="bold", pad=7)
    policies = ["single_default05", "single_recall1", "single_k5_false_stop", "layered_recall1_notify_k5_stop"]
    lab = ["0.50", "recall-1", "K5-stop", "layered"]
    p = k14.set_index("policy").loc[policies].reset_index()
    y = np.arange(len(p))
    notify = [ratio(v)[0] for v in p["false_notifications"]]
    stop = [ratio(v)[0] for v in p["false_stops"]]
    ax_a.plot(notify, y, "o-", color=COL["blue"], linewidth=1.2, markersize=4.5, label="false notify")
    ax_a.plot(stop, y, "s-", color=COL["coral"], linewidth=1.2, markersize=4.5, label="false stop")
    for i, row in p.iterrows():
        ax_a.text(max(notify[i], stop[i]) + 0.7, i, f"N {row['notification_alarm_detected']} / S {row['stop_alarm_detected']}", va="center", fontsize=6.0, color=COL["muted"])
    ax_a.set_yticks(y)
    ax_a.set_yticklabels(lab)
    ax_a.invert_yaxis()
    ax_a.set_xlabel("false safe events per 520")
    ax_a.set_xlim(0, 22)
    ax_a.legend(loc="lower right")
    clean(ax_a)

    panel(ax_b, "b")
    ax_b.set_title("Score band exposes review cases", loc="left", fontweight="bold", pad=7)
    ax_b.set_xlim(0.82, 1.005)
    ax_b.set_ylim(0, 1)
    ax_b.set_yticks([])
    notify_t = float(layered["notify_threshold"])
    stop_t = float(layered["stop_threshold"])
    ax_b.axvspan(0.82, notify_t, ymin=0.38, ymax=0.62, color=COL["blue_soft"])
    ax_b.axvspan(notify_t, stop_t, ymin=0.38, ymax=0.62, color=COL["gold_soft"])
    ax_b.axvspan(stop_t, 1.0, ymin=0.38, ymax=0.62, color=COL["coral_soft"])
    ax_b.vlines([notify_t, stop_t], 0.30, 0.70, colors=[COL["blue"], COL["coral"]], linewidth=1.2)
    ax_b.text(notify_t - 0.004, 0.76, "notify\n0.911111", ha="right", color=COL["blue"], fontsize=6.2)
    ax_b.text(stop_t + 0.004, 0.76, "stop\n0.971397", ha="left", color=COL["coral"], fontsize=6.2)
    ax_b.text((notify_t + stop_t) / 2, 0.50, "review\n2 alarms + 4 safes", ha="center", va="center", fontsize=6.2)
    ax_b.scatter(float(hard.iloc[0]["max_score"]), 0.19, marker="D", s=26, color=COL["coral"], zorder=3)
    ax_b.text(float(hard.iloc[0]["max_score"]) - 0.01, 0.10, "top hard negative\n0.999", ha="right", va="top", fontsize=5.8, color=COL["coral"])
    ax_b.set_xlabel("event alarm score (zoomed)")
    clean(ax_b)

    panel(ax_c, "c")
    ax_c.set_title("Measured CPU artifact latency", loc="left", fontweight="bold", pad=7)
    names = ["PyTorch\nFP32", "ONNX\nFP32", "ONNX INT8\nQLinear"]
    x = np.arange(len(measured))
    p50 = pd.to_numeric(measured["latency_p50_ms"])
    p95 = pd.to_numeric(measured["latency_p95_ms"])
    colors = [COL["grey"], COL["teal"], COL["blue"]]
    for i, row in measured.iterrows():
        ax_c.plot([i, i], [p50.iloc[i], p95.iloc[i]], color=COL["hair"], linewidth=3.0, solid_capstyle="round")
        ax_c.scatter(i, p50.iloc[i], s=46, color=colors[i], edgecolor="white", linewidth=0.6, zorder=3)
        speed = row["speedup_vs_torch_fp32"]
        txt = "baseline" if pd.isna(speed) else f"{float(speed):.2f}x"
        ax_c.text(i + 0.08, p50.iloc[i] + 0.10, txt, fontsize=6.2, color=COL["muted"])
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(names)
    ax_c.set_ylabel("latency (ms), p50 to p95")
    ax_c.set_ylim(0, max(p95) + 1)
    ax_c.text(0.02, 0.93, "FP16 unsupported; no speed claim", transform=ax_c.transAxes, fontsize=5.8, color=COL["muted"])
    clean(ax_c)

    panel(ax_d, "d")
    ax_d.set_title("Stress tests remain a limitation", loc="left", fontweight="bold", pad=7)
    stress = [
        ("baseline", k15_record(k15, 0.0, 0.0, 0.0)),
        ("frame\n20%", k15_record(k15, 0.0, 0.0, 0.2)),
        ("beam\n5%", k15_record(k15, 0.0, 0.05, 0.0)),
        ("noise\n0.01", k15_record(k15, 0.01, 0.0, 0.0)),
    ]
    labels = [s[0] for s in stress]
    rec = [float(s[1]["alarm_recall_mean"]) for s in stress]
    far = [float(s[1]["safe_false_alarm_rate_mean"]) for s in stress]
    x = np.arange(len(labels))
    ax_d.plot(x, rec, marker="o", color=COL["blue"], linewidth=1.1, label="alarm recall")
    ax_d.plot(x, far, marker="s", color=COL["coral"], linewidth=1.1, label="safe FAR")
    ax_d.fill_between(x, rec, far, color=COL["grey_soft"], alpha=0.5)
    ax_d.set_xticks(x)
    ax_d.set_xticklabels(labels)
    ax_d.set_ylim(0, 1.05)
    ax_d.set_ylabel("rate")
    ax_d.legend(loc="upper right")
    clean(ax_d)

    src = source_dir / "fig04_policy_deployment_limits_source.csv"
    rows = []
    for _, row in k14.iterrows():
        rows.append({"panel": "a_b", "kind": "k14", **row.to_dict()})
    for _, row in measured.iterrows():
        rows.append({"panel": "c", "kind": "k17", **row.to_dict()})
    for label, row in stress:
        rows.append({"panel": "d", "kind": f"k15_{label.replace(chr(10), '_')}", **row.to_dict()})
    pd.DataFrame(rows).to_csv(src, index=False)
    paths = save(fig, out_dir / "fig_acml04_policy_deployment_limits_v2", dpi)
    return {"figure": "fig_acml04_policy_deployment_limits_v2", "role": "policy_deployment_limits", "source_data": rel(src), "outputs": ";".join(rel(p) for p in paths)}


def write_contract(path: Path, manifest: Sequence[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ACML Science-Style Figure Contract v2",
        "",
        "Core conclusion: saliency-guided 8-keyframe TCN recovers the hard P0 alarm under full LOAO, while the K14 layered policy and K17 artifacts support a bounded development-stage ACML claim.",
        "",
        "Design change from v1: avoid box-flowchart composition; use geometry sketches, circular icon stages, score bands, and quantitative panels. Positive results are visually dominant, while negative controls and limitations are quieter but still visible.",
        "",
        "Backend: Python/matplotlib only.",
        "",
        "Figure map:",
        "- Fig. 1: system geometry, P0 saliency keyframes, and icon-based representation/scoring path.",
        "- Fig. 2: positive evidence path from K11 miss to K12 recovery, K14 policy, and K17 artifact latency.",
        "- Fig. 3: main keyframe ablation with K13 and K16 controls.",
        "- Fig. 4: K14 policy, score-band review zone, K17 deployment latency, and K15 limitation.",
        "",
        "Export contract: SVG primary with editable text; PDF, PNG, and TIFF secondary exports at 600 dpi for raster formats.",
        "",
        "Generated artifacts:",
        "",
    ]
    for row in manifest:
        lines.append(f"- {row['figure']}: {row['outputs']}")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    style()
    tables_dir = (ROOT / args.tables_dir).resolve()
    out_dir = (ROOT / args.out_dir).resolve()
    reports_dir = (ROOT / args.reports_dir).resolve()
    src_dir = out_dir / "source_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    src_dir.mkdir(parents=True, exist_ok=True)

    manifest = [
        fig1(tables_dir, out_dir, src_dir, args.dpi),
        fig2(tables_dir, out_dir, src_dir, args.dpi),
        fig3(tables_dir, out_dir, src_dir, args.dpi),
        fig4(tables_dir, out_dir, src_dir, args.dpi),
    ]
    write_csv(out_dir / "acml_science_v2_figure_manifest.csv", manifest)
    write_contract(reports_dir / "acml_science_figure_contract_v2_20260630.md", manifest)
    print(f"Wrote v2 figure manifest: {out_dir / 'acml_science_v2_figure_manifest.csv'}")
    for row in manifest:
        print(f"Wrote {row['figure']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
