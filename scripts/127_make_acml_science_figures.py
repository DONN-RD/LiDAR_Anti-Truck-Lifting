"""Generate ACML submission figures with a restrained Science-like style.

The script uses completed K11-K18 evidence tables only. It does not train models
or modify raw data.
"""

from __future__ import annotations

import argparse
import csv
import math
import textwrap
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle


ROOT = Path(__file__).resolve().parents[1]

PALETTE = {
    "ink": "#202124",
    "muted": "#6E7175",
    "grid": "#D7D9DC",
    "paper": "#FFFFFF",
    "blue": "#245B9A",
    "blue_soft": "#D9E6F2",
    "teal": "#3A8C84",
    "teal_soft": "#DCEDEA",
    "gold": "#C59A3D",
    "gold_soft": "#F2E6C8",
    "coral": "#B65C4D",
    "coral_soft": "#F0D8D2",
    "slate": "#5A6170",
    "slate_soft": "#E5E8EC",
}

VARIANT_ORDER = ["fixed_k5", "uniform_k5", "saliency_k5", "saliency_k8", "saliency_window_k12"]
VARIANT_LABELS = {
    "fixed_k5": "fixed K5",
    "uniform_k5": "uniform K5",
    "saliency_k5": "saliency K5",
    "saliency_k8": "saliency K8",
    "saliency_window_k12": "saliency window K12",
}
VARIANT_COLORS = {
    "fixed_k5": "#9AA1AA",
    "uniform_k5": "#7B8493",
    "saliency_k5": "#88B7D5",
    "saliency_k8": PALETTE["blue"],
    "saliency_window_k12": PALETTE["gold"],
}

SEMANTIC_LABELS = {
    "event_only": "event only",
    "human_semantic_aux": "semantic aux",
    "shuffled_semantic_aux": "shuffled aux",
}

POLICY_LABELS = {
    "single_default05": "single 0.50",
    "single_recall1": "single recall-1",
    "single_k5_false_stop": "K5 false-stop",
    "layered_recall1_notify_k5_stop": "layered",
    "single_best_ba": "single best BA",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make ACML Science-style figures from completed evidence tables.")
    parser.add_argument("--tables-dir", default="reports/tables", help="Directory with evidence CSV tables.")
    parser.add_argument("--out-dir", default="paper/figures/acml_science", help="Output figure directory.")
    parser.add_argument("--reports-dir", default="reports", help="Report output directory.")
    parser.add_argument("--dpi", type=int, default=600, help="Raster export DPI.")
    return parser.parse_args()


def apply_style() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans", "Liberation Sans"]
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["ps.fonttype"] = 42
    plt.rcParams["font.size"] = 7.2
    plt.rcParams["axes.labelsize"] = 7.4
    plt.rcParams["axes.titlesize"] = 7.8
    plt.rcParams["xtick.labelsize"] = 6.6
    plt.rcParams["ytick.labelsize"] = 6.6
    plt.rcParams["legend.fontsize"] = 6.5
    plt.rcParams["axes.spines.right"] = False
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.linewidth"] = 0.7
    plt.rcParams["legend.frameon"] = False
    plt.rcParams["figure.facecolor"] = PALETTE["paper"]
    plt.rcParams["axes.facecolor"] = PALETTE["paper"]


def read_table(tables_dir: Path, name: str) -> pd.DataFrame:
    path = tables_dir / name
    if not path.exists():
        raise FileNotFoundError(path)
    return pd.read_csv(path)


def fnum(value: object, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, float) and math.isnan(value):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_ratio(value: object) -> tuple[float, float]:
    text = str(value)
    if "/" not in text:
        return (fnum(value), 0.0)
    left, right = text.split("/", 1)
    return (fnum(left), fnum(right))


def parse_indices(value: object) -> list[int]:
    out: list[int] = []
    for part in str(value).split(";"):
        part = part.strip()
        if not part:
            continue
        out.append(int(float(part)))
    return out


def percent(value: float) -> str:
    return f"{100.0 * value:.1f}%"


def add_panel_label(ax: plt.Axes, label: str, x: float = -0.08, y: float = 1.04) -> None:
    ax.text(
        x,
        y,
        label,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        color=PALETTE["ink"],
        fontweight="bold",
        fontsize=9.0,
    )


def wrapped(text: str, width: int = 24) -> str:
    return "\n".join(textwrap.wrap(text, width=width, break_long_words=False))


def draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fc: str,
    ec: str | None = None,
    fontsize: float = 7.0,
    weight: str = "normal",
    alpha: float = 1.0,
) -> FancyBboxPatch:
    if ec is None:
        ec = PALETTE["ink"]
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.018,rounding_size=0.012",
        linewidth=0.8,
        facecolor=fc,
        edgecolor=ec,
        alpha=alpha,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        color=PALETTE["ink"],
        fontsize=fontsize,
        fontweight=weight,
        linespacing=1.18,
    )
    return patch


def draw_arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str | None = None) -> None:
    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=9,
        linewidth=0.9,
        color=color or PALETTE["muted"],
        shrinkA=2,
        shrinkB=2,
    )
    ax.add_patch(arrow)


def thin_axes(ax: plt.Axes) -> None:
    ax.tick_params(length=2.5, width=0.6, color=PALETTE["muted"], labelcolor=PALETTE["ink"])
    ax.spines["left"].set_color(PALETTE["muted"])
    ax.spines["bottom"].set_color(PALETTE["muted"])


def save_figure(fig: plt.Figure, out_base: Path, dpi: int) -> list[Path]:
    out_base.parent.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for fmt in ["svg", "pdf", "png", "tiff"]:
        path = out_base.with_suffix(f".{fmt}")
        kwargs = {"bbox_inches": "tight", "facecolor": "white"}
        if fmt in {"png", "tiff"}:
            kwargs["dpi"] = dpi
        fig.savefig(path, **kwargs)
        saved.append(path)
    plt.close(fig)
    return saved


def relpath(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return path.name


def write_csv(path: Path, rows: Sequence[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def select_k15_record(df: pd.DataFrame, range_noise: float, beam_dropout: float, frame_dropout: float) -> pd.Series:
    sel = df[
        (df["policy"] == "recall1")
        & (np.isclose(pd.to_numeric(df["range_noise_std"]), range_noise))
        & (np.isclose(pd.to_numeric(df["beam_dropout_rate"]), beam_dropout))
        & (np.isclose(pd.to_numeric(df["frame_dropout_rate"]), frame_dropout))
    ]
    if sel.empty:
        raise ValueError(f"Missing K15 record: noise={range_noise}, beam={beam_dropout}, frame={frame_dropout}")
    return sel.iloc[0]


def make_architecture_figure(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    dataset = read_table(tables_dir, "table1_dataset_updated.csv")
    p0_indices = read_table(tables_dir, "table_k12_p0_keyframe_indices.csv")
    k14 = read_table(tables_dir, "table6_k14_risk_operating_policy.csv")
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]

    fig = plt.figure(figsize=(7.2, 4.75))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.28], width_ratios=[1.0, 1.25, 1.0], hspace=0.42, wspace=0.36)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1:])
    ax_c = fig.add_subplot(gs[1, :])

    # Panel a: data protocol summary.
    add_panel_label(ax_a, "a")
    ax_a.set_axis_off()
    ax_a.set_xlim(0, 1)
    ax_a.set_ylim(0, 1)
    alarm_row = dataset[dataset["class"] == "alarm"].iloc[0]
    safe_row = dataset[dataset["class"] == "safe"].iloc[0]
    frog_row = dataset[dataset["dataset"].astype(str).str.contains("FROG", case=False, na=False)].iloc[0]
    draw_box(ax_a, 0.03, 0.59, 0.43, 0.28, "13\nalarm events", PALETTE["coral_soft"], PALETTE["coral"], 7.0, "bold")
    draw_box(ax_a, 0.54, 0.59, 0.43, 0.28, "200\nsafe events", PALETTE["blue_soft"], PALETTE["blue"], 7.0, "bold")
    draw_box(ax_a, 0.03, 0.20, 0.94, 0.25, "8 keyframes per event\n720 beams per frame", PALETTE["slate_soft"], PALETTE["slate"], 6.7)
    ax_a.text(
        0.50,
        0.06,
        f"FROG context: {int(fnum(frog_row.get('total_source_frames'))):,} unlabeled frames",
        ha="center",
        va="center",
        fontsize=6.2,
        color=PALETTE["muted"],
    )

    # Panel b: P0 keyframe selection.
    add_panel_label(ax_b, "b")
    fixed = p0_indices[p0_indices["variant"] == "fixed_k5"].iloc[0]
    sal = p0_indices[p0_indices["variant"] == "saliency_k8"].iloc[0]
    frames = int(fnum(sal["source_frames"]))
    fixed_idx = parse_indices(fixed["selected_indices"])
    sal_idx = parse_indices(sal["selected_indices"])
    ax_b.set_xlim(0, frames - 1)
    ax_b.set_ylim(-0.1, 1.12)
    ax_b.hlines([0.72, 0.34], 0, frames - 1, colors=PALETTE["grid"], linewidth=1.0)
    ax_b.scatter(fixed_idx, [0.72] * len(fixed_idx), s=28, marker="o", color=VARIANT_COLORS["fixed_k5"], edgecolor="white", linewidth=0.45, zorder=3)
    ax_b.scatter(sal_idx, [0.34] * len(sal_idx), s=32, marker="o", color=PALETTE["blue"], edgecolor="white", linewidth=0.45, zorder=3)
    for x in sal_idx:
        ax_b.vlines(x, 0.24, 0.44, color=PALETTE["blue"], linewidth=0.7, alpha=0.45)
    ax_b.set_yticks([0.72, 0.34])
    ax_b.set_yticklabels(["fixed K5", "saliency K8"])
    ax_b.set_xlabel("P0 source-frame index")
    ax_b.set_title("P0 frame selection shifts from uniform progress to transient saliency", pad=5)
    ax_b.spines["left"].set_visible(False)
    ax_b.tick_params(axis="y", length=0)
    thin_axes(ax_b)
    ax_b.text(frames * 0.98, 0.03, "P0 alarm event", ha="right", va="bottom", fontsize=6.2, color=PALETTE["muted"])

    # Panel c: model and operating-policy architecture.
    add_panel_label(ax_c, "c", x=-0.025, y=1.02)
    ax_c.set_axis_off()
    ax_c.set_xlim(0, 1)
    ax_c.set_ylim(0, 1)
    boxes = [
        (0.02, 0.44, 0.13, 0.25, "event tensor\n8 x 720", PALETTE["slate_soft"], PALETTE["slate"]),
        (0.20, 0.44, 0.14, 0.25, "beam encoder\n1D CNN", PALETTE["blue_soft"], PALETTE["blue"]),
        (0.40, 0.44, 0.14, 0.25, "temporal model\nTCN", PALETTE["blue_soft"], PALETTE["blue"]),
        (0.60, 0.44, 0.14, 0.25, "event score\np(alarm)", PALETTE["gold_soft"], PALETTE["gold"]),
        (0.80, 0.44, 0.16, 0.25, "layered policy\nnotify / review / stop", PALETTE["teal_soft"], PALETTE["teal"]),
    ]
    centers: list[tuple[float, float]] = []
    for x, y, w, h, text, fc, ec in boxes:
        draw_box(ax_c, x, y, w, h, text, fc, ec, 6.8, "bold" if "TCN" in text or "policy" in text else "normal")
        centers.append((x + w / 2, y + h / 2))
    for a, b in zip(centers[:-1], centers[1:]):
        draw_arrow(ax_c, (a[0] + 0.07, a[1]), (b[0] - 0.07, b[1]))
    ax_c.add_patch(Rectangle((0.80, 0.18), 0.16, 0.055, facecolor=PALETTE["blue"], edgecolor="none", alpha=0.95))
    ax_c.add_patch(Rectangle((0.80, 0.235), 0.16, 0.055, facecolor=PALETTE["gold"], edgecolor="none", alpha=0.95))
    ax_c.add_patch(Rectangle((0.80, 0.29), 0.16, 0.055, facecolor=PALETTE["coral"], edgecolor="none", alpha=0.95))
    ax_c.text(0.78, 0.205, "score < notify", ha="right", va="center", fontsize=5.8, color=PALETTE["muted"])
    ax_c.text(0.78, 0.262, "review band", ha="right", va="center", fontsize=5.8, color=PALETTE["muted"])
    ax_c.text(0.78, 0.318, "score >= stop", ha="right", va="center", fontsize=5.8, color=PALETTE["muted"])
    ax_c.text(0.88, 0.08, f"notify {float(layered['notify_threshold']):.6f}   stop {float(layered['stop_threshold']):.6f}", ha="center", fontsize=6.1, color=PALETTE["muted"])
    ax_c.text(0.12, 0.18, "Full LOAO leaves one alarm out per fold; raw data are unchanged.", ha="left", fontsize=6.2, color=PALETTE["muted"])

    source_path = source_dir / "fig01_architecture_source.csv"
    rows: list[dict[str, object]] = [
        {"section": "dataset", "item": "alarm_events", "value": int(fnum(alarm_row["events"]))},
        {"section": "dataset", "item": "safe_events", "value": int(fnum(safe_row["events"]))},
        {"section": "dataset", "item": "keyframes_per_event", "value": int(fnum(alarm_row["keyframes_per_event"]))},
        {"section": "p0_fixed_k5", "item": "selected_indices", "value": fixed["selected_indices"]},
        {"section": "p0_saliency_k8", "item": "selected_indices", "value": sal["selected_indices"]},
        {"section": "policy", "item": "notify_threshold", "value": layered["notify_threshold"]},
        {"section": "policy", "item": "stop_threshold", "value": layered["stop_threshold"]},
    ]
    write_csv(source_path, rows)
    saved = save_figure(fig, out_dir / "fig_acml01_architecture", dpi)
    return {"figure": "fig_acml01_architecture", "archetype": "schematic-led composite", "source_data": relpath(source_path), "outputs": ";".join(relpath(p) for p in saved)}


def make_flow_figure(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k11 = read_table(tables_dir, "table3_k11_saliency_loao_main.csv")
    k12 = read_table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k14 = read_table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k13 = read_table(tables_dir, "table5_k13_semantic_aux_ablation.csv")
    k17 = read_table(tables_dir, "table9_k17_deployment.csv")

    tcn0 = k11[(k11["model"] == "tcn") & (k11["seed"] == 0)].iloc[0]
    sal8 = k12[k12["variant"] == "saliency_k8"].iloc[0]
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]
    event_only = k13[k13["semantic_variant"] == "event_only"].iloc[0]
    int8 = k17[k17["artifact"] == "onnx_int8_qlinear"].iloc[0]

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    add_panel_label(ax, "a", x=0.0, y=0.94)
    ax.text(0.055, 0.975, "Evidence route from diagnostic miss to bounded ACML claim", ha="left", va="top", fontsize=8.5, fontweight="bold", color=PALETTE["ink"])

    stages = [
        ("K11\nsaliency LOAO\nTCN seed0: " + f"{tcn0['alarm_detected']}, P0 {tcn0['p0_detected']}", 0.04, 0.63, PALETTE["gold_soft"], PALETTE["gold"]),
        ("K12\nkeyframe ablation\nsaliency K8: " + f"{sal8['alarm_detected']}, P0 {sal8['p0_detected']}", 0.31, 0.63, PALETTE["blue_soft"], PALETTE["blue"]),
        ("K14\noperating policy\nnotify " + f"{layered['notification_alarm_detected']}; stop {layered['stop_alarm_detected']}", 0.58, 0.63, PALETTE["teal_soft"], PALETTE["teal"]),
        ("ACML claim\nrepresentation +\ndevelopment policy", 0.81, 0.63, PALETTE["slate_soft"], PALETTE["slate"]),
    ]
    for text, x, y, fc, ec in stages:
        draw_box(ax, x, y, 0.16, 0.18, text, fc, ec, 6.35, "bold" if text.startswith(("K12", "ACML")) else "normal")
    for x0, x1 in [(0.20, 0.31), (0.47, 0.58), (0.74, 0.81)]:
        draw_arrow(ax, (x0, 0.72), (x1, 0.72))

    controls = [
        ("K13\nsemantic control\nevent-only " + f"{event_only['alarm_detected']}; aux misses P0", 0.16, 0.25, PALETTE["slate_soft"], PALETTE["slate"]),
        ("K15\nstress audit\nrobustness not supported", 0.39, 0.25, PALETTE["coral_soft"], PALETTE["coral"]),
        ("K16\nfew-shot\nsupplementary only", 0.62, 0.25, PALETTE["slate_soft"], PALETTE["slate"]),
        ("K17\nartifact latency\nINT8 speedup " + f"{float(int8['speedup_vs_torch_fp32']):.2f}x", 0.81, 0.25, PALETTE["teal_soft"], PALETTE["teal"]),
    ]
    for text, x, y, fc, ec in controls:
        draw_box(ax, x, y, 0.16, 0.18, text, fc, ec, 6.25)
    draw_arrow(ax, (0.39, 0.63), (0.24, 0.43), PALETTE["muted"])
    draw_arrow(ax, (0.66, 0.63), (0.47, 0.43), PALETTE["muted"])
    draw_arrow(ax, (0.66, 0.63), (0.70, 0.43), PALETTE["muted"])
    draw_arrow(ax, (0.88, 0.63), (0.89, 0.43), PALETTE["muted"])

    ax.text(0.05, 0.085, "Supported", color=PALETTE["blue"], fontweight="bold", fontsize=6.6)
    ax.text(0.18, 0.085, "K12 saliency K8 P0 recovery; K14 development notify/stop tradeoff; K17 measured CPU artifacts.", color=PALETTE["ink"], fontsize=6.4)
    ax.text(0.05, 0.035, "Not supported", color=PALETTE["coral"], fontweight="bold", fontsize=6.6)
    ax.text(0.18, 0.035, "semantic causality, perturbation robustness, field 0.001 risk, replay/live equivalence, FP16 speedup.", color=PALETTE["ink"], fontsize=6.4)

    source_path = source_dir / "fig02_evidence_flow_source.csv"
    rows = [
        {"stage": "K11", "claim_role": "diagnostic", "summary": f"TCN seed0 {tcn0['alarm_detected']}; P0 {tcn0['p0_detected']}"},
        {"stage": "K12", "claim_role": "primary", "summary": f"saliency_k8 {sal8['alarm_detected']}; P0 {sal8['p0_detected']}"},
        {"stage": "K14", "claim_role": "policy", "summary": f"layered notify {layered['notification_alarm_detected']}; stop {layered['stop_alarm_detected']}"},
        {"stage": "K13", "claim_role": "negative_control", "summary": f"event_only {event_only['alarm_detected']}; current semantic aux not causal"},
        {"stage": "K15", "claim_role": "limitation", "summary": "perturbation robustness not supported"},
        {"stage": "K16", "claim_role": "supplementary", "summary": "few-shot recall unstable"},
        {"stage": "K17", "claim_role": "artifact", "summary": f"ONNX INT8 QLinear speedup {float(int8['speedup_vs_torch_fp32']):.3f}"},
    ]
    write_csv(source_path, rows)
    saved = save_figure(fig, out_dir / "fig_acml02_evidence_flow", dpi)
    return {"figure": "fig_acml02_evidence_flow", "archetype": "schematic-led composite", "source_data": relpath(source_path), "outputs": ";".join(relpath(p) for p in saved)}


def make_ablation_figure(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k12 = read_table(tables_dir, "table4_k12_keyframe_ablation.csv")
    k13 = read_table(tables_dir, "table5_k13_semantic_aux_ablation.csv")
    k16 = read_table(tables_dir, "table8_k16_fewshot.csv")
    k12["order"] = k12["variant"].map({name: i for i, name in enumerate(VARIANT_ORDER)})
    k12 = k12.sort_values("order")

    fig = plt.figure(figsize=(7.2, 5.25))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.38)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    # Panel a: K12 operating tradeoff.
    add_panel_label(ax_a, "a")
    x = pd.to_numeric(k12["safe_false_alarm_rate"]) * 100.0
    y = pd.to_numeric(k12["alarm_recall"]) * 100.0
    sizes = pd.to_numeric(k12["keyframes"]) * 16.0
    colors = [VARIANT_COLORS[v] for v in k12["variant"]]
    ax_a.scatter(x, y, s=sizes, c=colors, edgecolor="white", linewidth=0.8, zorder=4)
    label_offsets = {
        "fixed_k5": (-0.18, -0.2),
        "uniform_k5": (0.16, 0.4),
        "saliency_k5": (0.16, 0.2),
        "saliency_k8": (0.16, 0.3),
        "saliency_window_k12": (-0.22, 2.1),
    }
    for _, row in k12.iterrows():
        dx, dy = label_offsets.get(row["variant"], (0.16, 0.2))
        ax_a.text(
            float(row["safe_false_alarm_rate"]) * 100.0 + dx,
            float(row["alarm_recall"]) * 100.0 + dy,
            VARIANT_LABELS[row["variant"]],
            fontsize=5.75,
            color=PALETTE["ink"],
            ha="right" if row["variant"] == "fixed_k5" else "left",
        )
        if str(row["p0_detected"]).lower() == "yes":
            ax_a.scatter(float(row["safe_false_alarm_rate"]) * 100.0, float(row["alarm_recall"]) * 100.0, marker="*", s=70, color=PALETTE["gold"], edgecolor=PALETTE["ink"], linewidth=0.35, zorder=5)
    ax_a.axhline(100, color=PALETTE["grid"], linewidth=0.8, linestyle="--")
    ax_a.set_xlabel("safe false-alarm rate (%)")
    ax_a.set_ylabel("alarm recall (%)")
    ax_a.set_xlim(1.5, 5.6)
    ax_a.set_ylim(74, 102.5)
    ax_a.set_title("K12: saliency K8 reaches full alarm recall")
    thin_axes(ax_a)

    # Panel b: P0 score at the held-out hard alarm.
    add_panel_label(ax_b, "b")
    labels = [VARIANT_LABELS[v] for v in k12["variant"]]
    vals = pd.to_numeric(k12["p0_score"]).to_numpy()
    ypos = np.arange(len(labels))
    ax_b.barh(ypos, vals, color=colors, edgecolor="white", linewidth=0.6)
    ax_b.axvline(0.5, color=PALETTE["coral"], linestyle="--", linewidth=0.9)
    for i, val in enumerate(vals):
        ax_b.text(min(val + 0.025, 0.96), i, f"{val:.2f}", va="center", fontsize=6.0, color=PALETTE["ink"])
    ax_b.set_yticks(ypos)
    ax_b.set_yticklabels(labels)
    ax_b.invert_yaxis()
    ax_b.set_xlim(0, 1.02)
    ax_b.set_xlabel("P0 alarm score")
    ax_b.set_title("Detection boundary: threshold 0.5")
    thin_axes(ax_b)

    # Panel c: K13 negative semantic control.
    add_panel_label(ax_c, "c")
    x_pos = np.arange(len(k13))
    alarm_counts = [parse_ratio(v)[0] for v in k13["alarm_detected"]]
    false_counts = [parse_ratio(v)[0] for v in k13["false_alarms"]]
    width = 0.36
    ax_c.bar(x_pos - width / 2, alarm_counts, width, color=PALETTE["blue"], edgecolor="white", linewidth=0.5, label="detected alarms")
    ax_c.bar(x_pos + width / 2, false_counts, width, color=PALETTE["coral"], edgecolor="white", linewidth=0.5, label="false alarms")
    for i, row in k13.iterrows():
        ax_c.text(i - width / 2, alarm_counts[i] + 0.55, str(row["alarm_detected"]), ha="center", fontsize=5.7)
        ax_c.text(i + width / 2, false_counts[i] + 0.55, str(row["false_alarms"]), ha="center", fontsize=5.7)
    ax_c.set_xticks(x_pos)
    ax_c.set_xticklabels([SEMANTIC_LABELS[v] for v in k13["semantic_variant"]], rotation=20, ha="right")
    ax_c.set_ylabel("event count")
    ax_c.set_ylim(0, 35)
    ax_c.set_title("K13: current semantic aux is not causal evidence")
    ax_c.legend(loc="upper right", ncols=1)
    thin_axes(ax_c)

    # Panel d: K16 supplementary few-shot behavior.
    add_panel_label(ax_d, "d")
    shots = pd.to_numeric(k16["alarm_shots"])
    recall = pd.to_numeric(k16["alarm_recall_mean"])
    recall_std = pd.to_numeric(k16["alarm_recall_std"])
    far = pd.to_numeric(k16["safe_false_alarm_rate_mean"])
    ax_d.errorbar(shots, recall, yerr=recall_std, marker="o", color=PALETTE["blue"], linewidth=1.1, capsize=2.5, label="alarm recall")
    ax_d.plot(shots, far, marker="s", color=PALETTE["coral"], linewidth=1.0, label="safe FAR")
    ax_d.set_xlabel("alarm shots")
    ax_d.set_ylabel("rate")
    ax_d.set_ylim(0, 1.05)
    ax_d.set_xticks(shots)
    ax_d.set_title("K16: scarce-label evidence remains supplementary")
    ax_d.legend(loc="upper right")
    ax_d.text(0.03, 0.08, "mean +/- s.d., n = 3 seeds", transform=ax_d.transAxes, fontsize=5.8, color=PALETTE["muted"])
    thin_axes(ax_d)

    source_path = source_dir / "fig03_ablation_source.csv"
    rows = []
    for _, row in k12.iterrows():
        rows.append({"panel": "a_b", "kind": "k12_keyframe_ablation", **row.drop(labels=["order"]).to_dict()})
    for _, row in k13.iterrows():
        rows.append({"panel": "c", "kind": "k13_semantic_negative_control", **row.to_dict()})
    for _, row in k16.iterrows():
        rows.append({"panel": "d", "kind": "k16_fewshot", **row.to_dict()})
    pd.DataFrame(rows).to_csv(source_path, index=False)
    saved = save_figure(fig, out_dir / "fig_acml03_ablation", dpi)
    return {"figure": "fig_acml03_ablation", "archetype": "quantitative grid", "source_data": relpath(source_path), "outputs": ";".join(relpath(p) for p in saved)}


def make_policy_limits_figure(tables_dir: Path, out_dir: Path, source_dir: Path, dpi: int) -> dict[str, object]:
    k14 = read_table(tables_dir, "table6_k14_risk_operating_policy.csv")
    k15 = read_table(tables_dir, "table7_k15_robustness.csv")
    k17 = read_table(tables_dir, "table9_k17_deployment.csv")
    hard = read_table(tables_dir, "table_k15_hard_negative_top_safe.csv")
    layered = k14[k14["policy"] == "layered_recall1_notify_k5_stop"].iloc[0]
    top_hard = hard.iloc[0]

    fig = plt.figure(figsize=(7.2, 5.2))
    gs = fig.add_gridspec(2, 2, hspace=0.43, wspace=0.35)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    # Panel a: K14 policy counts.
    add_panel_label(ax_a, "a")
    policy_order = ["single_default05", "single_recall1", "single_k5_false_stop", "layered_recall1_notify_k5_stop", "single_best_ba"]
    policy = k14.set_index("policy").loc[policy_order].reset_index()
    y = np.arange(len(policy))
    false_notify = [parse_ratio(v)[0] for v in policy["false_notifications"]]
    false_stop = [parse_ratio(v)[0] for v in policy["false_stops"]]
    ax_a.barh(y - 0.18, false_notify, height=0.32, color=PALETTE["blue"], label="false notify")
    ax_a.barh(y + 0.18, false_stop, height=0.32, color=PALETTE["coral"], label="false stop")
    for i, row in policy.iterrows():
        ax_a.text(max(false_notify[i], false_stop[i]) + 0.5, i, f"N {row['notification_alarm_detected']} / S {row['stop_alarm_detected']}", va="center", fontsize=5.8, color=PALETTE["muted"])
    ax_a.set_yticks(y)
    ax_a.set_yticklabels([POLICY_LABELS[p] for p in policy["policy"]])
    ax_a.invert_yaxis()
    ax_a.set_xlabel("false safe events per 520")
    ax_a.set_title("K14: notification and stop are separated")
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.56, -0.15), ncols=2)
    ax_a.set_xlim(0, 22)
    thin_axes(ax_a)

    # Panel b: score-axis policy band.
    add_panel_label(ax_b, "b", y=1.09)
    ax_b.set_xlim(0.82, 1.005)
    ax_b.set_ylim(0, 1)
    ax_b.set_yticks([])
    notify_t = float(layered["notify_threshold"])
    stop_t = float(layered["stop_threshold"])
    x0 = 0.82
    ax_b.add_patch(Rectangle((x0, 0.42), notify_t - x0, 0.22, facecolor=PALETTE["blue_soft"], edgecolor="none"))
    ax_b.add_patch(Rectangle((notify_t, 0.42), stop_t - notify_t, 0.22, facecolor=PALETTE["gold_soft"], edgecolor="none"))
    ax_b.add_patch(Rectangle((stop_t, 0.42), 1 - stop_t, 0.22, facecolor=PALETTE["coral_soft"], edgecolor="none"))
    ax_b.vlines([notify_t, stop_t], 0.35, 0.72, colors=[PALETTE["blue"], PALETTE["coral"]], linewidth=1.0)
    ax_b.text(notify_t - 0.006, 0.77, f"notify\n{notify_t:.6f}", ha="right", va="bottom", color=PALETTE["blue"], fontsize=5.9)
    ax_b.text(stop_t + 0.004, 0.77, f"stop\n{stop_t:.6f}", ha="left", va="bottom", color=PALETTE["coral"], fontsize=5.9)
    ax_b.text((x0 + notify_t) / 2, 0.53, "below notify", ha="center", va="center", fontsize=5.8)
    ax_b.text((notify_t + stop_t) / 2, 0.53, "review\n2 alarms + 4 safes", ha="center", va="center", fontsize=5.7)
    ax_b.text((stop_t + 1) / 2, 0.53, "stop", ha="center", va="center", fontsize=5.7)
    ax_b.scatter([float(top_hard["max_score"])], [0.25], marker="D", s=28, color=PALETTE["coral"], edgecolor="white", linewidth=0.5, zorder=4)
    ax_b.text(float(top_hard["max_score"]) - 0.008, 0.18, "top hard negative\n0.999", ha="right", va="top", fontsize=5.5, color=PALETTE["coral"])
    ax_b.set_xlabel("event alarm score (zoomed high-score region)")
    ax_b.set_title("Layered score policy")
    thin_axes(ax_b)

    # Panel c: K15 representative stress cases.
    add_panel_label(ax_c, "c")
    stress_specs = [
        ("baseline", select_k15_record(k15, 0.0, 0.0, 0.0)),
        ("frame drop\n20%", select_k15_record(k15, 0.0, 0.0, 0.2)),
        ("beam drop\n5%", select_k15_record(k15, 0.0, 0.05, 0.0)),
        ("range noise\n0.01", select_k15_record(k15, 0.01, 0.0, 0.0)),
    ]
    labels = [label for label, _ in stress_specs]
    recall = [float(row["alarm_recall_mean"]) for _, row in stress_specs]
    far = [float(row["safe_false_alarm_rate_mean"]) for _, row in stress_specs]
    x = np.arange(len(labels))
    width = 0.36
    ax_c.bar(x - width / 2, recall, width, color=PALETTE["blue"], label="alarm recall")
    ax_c.bar(x + width / 2, far, width, color=PALETTE["coral"], label="safe FAR")
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(labels)
    ax_c.set_ylim(0, 1.05)
    ax_c.set_ylabel("rate")
    ax_c.set_title("K15: perturbation stress blocks robustness claims")
    ax_c.legend(loc="upper right")
    thin_axes(ax_c)

    # Panel d: K17 deployment latency.
    add_panel_label(ax_d, "d")
    measured = k17[k17["status"] == "measured"].copy()
    measured["latency_p50_ms"] = pd.to_numeric(measured["latency_p50_ms"])
    measured["latency_p95_ms"] = pd.to_numeric(measured["latency_p95_ms"])
    labels_d = ["PyTorch FP32", "ONNX FP32", "ONNX INT8"]
    artifacts = ["pytorch_fp32", "onnx_fp32", "onnx_int8_qlinear"]
    measured = measured.set_index("artifact").loc[artifacts].reset_index()
    ypos = np.arange(len(measured))
    colors_d = [PALETTE["slate"], PALETTE["teal"], PALETTE["blue"]]
    for i, row in measured.iterrows():
        ax_d.plot([row["latency_p50_ms"], row["latency_p95_ms"]], [i, i], color=PALETTE["grid"], linewidth=3.0, solid_capstyle="round")
        ax_d.scatter(row["latency_p50_ms"], i, s=42, color=colors_d[i], edgecolor="white", linewidth=0.6, zorder=3)
        speed = row.get("speedup_vs_torch_fp32", "")
        label = "baseline" if not str(speed) or str(speed) == "nan" else f"{float(speed):.2f}x"
        ax_d.text(row["latency_p95_ms"] + 0.18, i, label, va="center", fontsize=5.9, color=PALETTE["muted"])
    ax_d.set_yticks(ypos)
    ax_d.set_yticklabels(labels_d)
    ax_d.invert_yaxis()
    ax_d.set_xlabel("CPU latency (ms): dot p50, line to p95")
    ax_d.set_title("K17: measured artifact latency")
    ax_d.set_xlim(0, max(measured["latency_p95_ms"]) + 1.3)
    ax_d.text(0.02, 0.94, "FP16 unsupported in this environment", transform=ax_d.transAxes, va="top", fontsize=5.7, color=PALETTE["muted"])
    thin_axes(ax_d)

    source_path = source_dir / "fig04_policy_limits_source.csv"
    rows = []
    for _, row in k14.iterrows():
        rows.append({"panel": "a_b", "kind": "k14_policy", **row.to_dict()})
    for label, row in stress_specs:
        rows.append({"panel": "c", "kind": f"k15_{label.replace(chr(10), '_')}", **row.to_dict()})
    for _, row in k17.iterrows():
        rows.append({"panel": "d", "kind": "k17_deployment", **row.to_dict()})
    pd.DataFrame(rows).to_csv(source_path, index=False)
    saved = save_figure(fig, out_dir / "fig_acml04_policy_limits_deployment", dpi)
    return {"figure": "fig_acml04_policy_limits_deployment", "archetype": "asymmetric mixed-modality figure", "source_data": relpath(source_path), "outputs": ";".join(relpath(p) for p in saved)}


def write_contract(report_path: Path, manifest_rows: Sequence[dict[str, object]]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ACML Science-Style Figure Contract",
        "",
        "Core conclusion: saliency-guided 8-keyframe representation with TCN recovers the hard P0 alarm under full LOAO and supports a development-stage layered operating policy.",
        "",
        "Figure archetypes:",
        "- Fig. 1: schematic-led composite for data, saliency keyframes, model architecture, and policy thresholds.",
        "- Fig. 2: schematic-led evidence flow from K11 to bounded ACML claim.",
        "- Fig. 3: quantitative grid for K12 ablation, P0 score, K13 negative control, and K16 supplementary few-shot behavior.",
        "- Fig. 4: mixed policy/limitation/deployment figure for K14, K15, and K17.",
        "",
        "Target journal/output: ACML submission with restrained Science-like styling; SVG is the primary editable format, with PDF, PNG, and TIFF secondary exports.",
        "",
        "Backend: Python/matplotlib only.",
        "",
        "Evidence hierarchy:",
        "- Hero evidence: K12 saliency_k8 reaches 13/13 alarms and P0 detection.",
        "- Validation evidence: K14 layered notify/stop operating policy.",
        "- Controls and limitations: K13 semantic auxiliary negative control, K15 perturbation fragility, K16 few-shot instability.",
        "- Deployment evidence: K17 ONNX FP32 and INT8 QLinear measured CPU artifact latency.",
        "",
        "Reviewer risks handled in the figures: small alarm count, offline LOAO scope, no field 0.001 certification, no replay/live equivalence, no semantic-causality claim, and no robustness claim.",
        "",
        "Generated artifacts:",
        "",
    ]
    for row in manifest_rows:
        lines.append(f"- {row['figure']}: {row['outputs']}")
    lines.append("")
    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    apply_style()

    tables_dir = (ROOT / args.tables_dir).resolve()
    out_dir = (ROOT / args.out_dir).resolve()
    reports_dir = (ROOT / args.reports_dir).resolve()
    source_dir = out_dir / "source_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    source_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows = [
        make_architecture_figure(tables_dir, out_dir, source_dir, args.dpi),
        make_flow_figure(tables_dir, out_dir, source_dir, args.dpi),
        make_ablation_figure(tables_dir, out_dir, source_dir, args.dpi),
        make_policy_limits_figure(tables_dir, out_dir, source_dir, args.dpi),
    ]
    manifest_path = out_dir / "acml_science_figure_manifest.csv"
    write_csv(manifest_path, manifest_rows)
    contract_path = reports_dir / "acml_science_figure_contract_20260630.md"
    write_contract(contract_path, manifest_rows)

    print(f"Wrote figure manifest: {manifest_path}")
    print(f"Wrote figure contract: {contract_path}")
    for row in manifest_rows:
        print(f"Wrote {row['figure']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
