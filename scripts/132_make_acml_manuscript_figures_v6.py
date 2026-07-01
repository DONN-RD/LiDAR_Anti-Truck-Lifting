from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "reports" / "tables"
OUT_DIR = ROOT / "paper" / "figures" / "acml_manuscript_v6"
SOURCE_DIR = OUT_DIR / "source_data"
TABLE_OUT_DIR = ROOT / "paper" / "tables" / "acml_manuscript_v6"
LATEX_OUT_DIR = ROOT / "paper" / "latex" / "acml_manuscript_v6"
REPORT_PATH = ROOT / "reports" / "acml_manuscript_figure_contract_v6_20260630.md"


VARIANT_ORDER = [
    "fixed_k5",
    "uniform_k5",
    "saliency_k5",
    "saliency_k8",
    "saliency_window_k12",
]

# Visible manuscript labels intentionally avoid implementation-count tags.
VARIANT_LABELS = {
    "fixed_k5": "Fixed progress",
    "uniform_k5": "Uniform progress",
    "saliency_k5": "Top-saliency frames",
    "saliency_k8": "Saliency-guided event",
    "saliency_window_k12": "Local saliency context",
}

SHORT_LABELS = {
    "fixed_k5": "Fixed\nprogress",
    "uniform_k5": "Uniform\nprogress",
    "saliency_k5": "Top-saliency\nframes",
    "saliency_k8": "Saliency-guided\nevent",
    "saliency_window_k12": "Local saliency\ncontext",
}

SEMANTIC_ORDER = ["event_only", "human_semantic_aux", "shuffled_semantic_aux"]
SEMANTIC_LABELS = {
    "event_only": "Event labels only",
    "human_semantic_aux": "Human semantic aid",
    "shuffled_semantic_aux": "Shuffled semantic aid",
}

COLORS = {
    "ink": "#24272b",
    "muted": "#717780",
    "grid": "#e2e6ea",
    "paper": "#ffffff",
    "wash": "#f5f7f9",
    "wash2": "#eef3f6",
    "blue": "#2f5f9a",
    "blue2": "#8ea9c7",
    "teal": "#247f76",
    "teal2": "#9ccdc7",
    "rose": "#b45b5b",
    "rose2": "#ddb3ae",
    "gold": "#b88a32",
    "gold2": "#e5d3aa",
    "violet": "#6e679c",
    "hit": "#267a70",
    "miss": "#d9aaa6",
    "safe": "#c9ced5",
}

VARIANT_COLORS = {
    "fixed_k5": "#737b86",
    "uniform_k5": "#9c844e",
    "saliency_k5": "#5e95c7",
    "saliency_k8": "#1b8177",
    "saliency_window_k12": "#ae6064",
}


def ensure_dirs() -> None:
    for path in [OUT_DIR, SOURCE_DIR, TABLE_OUT_DIR, LATEX_OUT_DIR, REPORT_PATH.parent]:
        path.mkdir(parents=True, exist_ok=True)


def apply_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 7.0,
            "axes.titlesize": 8.0,
            "axes.labelsize": 7.0,
            "xtick.labelsize": 6.4,
            "ytick.labelsize": 6.4,
            "legend.fontsize": 6.2,
            "axes.linewidth": 0.65,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "legend.frameon": False,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.dpi": 600,
        }
    )


def read_table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLE_DIR / name)


def ratio_num(value: object) -> float:
    text = "" if pd.isna(value) else str(value)
    if "/" in text:
        return float(text.split("/", 1)[0])
    return float(text)


def pct(value):
    return 100.0 * value


def ordered(df: pd.DataFrame, column: str, order: list[str]) -> pd.DataFrame:
    ranks = {name: idx for idx, name in enumerate(order)}
    out = df.copy()
    out["_rank"] = out[column].map(ranks)
    return out.sort_values("_rank").drop(columns=["_rank"])


def source_csv(df: pd.DataFrame, name: str) -> None:
    df.to_csv(SOURCE_DIR / name, index=False)


def save_figure(fig: plt.Figure, stem: str) -> list[Path]:
    paths: list[Path] = []
    for suffix in ["svg", "pdf", "png", "tiff"]:
        path = OUT_DIR / f"{stem}.{suffix}"
        kwargs = {"bbox_inches": "tight", "pad_inches": 0.04}
        if suffix in {"png", "tiff"}:
            kwargs["dpi"] = 600
        if suffix == "tiff":
            kwargs["pil_kwargs"] = {"compression": "tiff_lzw"}
        fig.savefig(path, **kwargs)
        paths.append(path)
    plt.close(fig)
    return paths


def panel_label(ax: plt.Axes, label: str, x: float = -0.085, y: float = 1.08) -> None:
    ax.text(
        x,
        y,
        label,
        transform=ax.transAxes,
        fontsize=8.5,
        fontweight="bold",
        ha="left",
        va="bottom",
        color=COLORS["ink"],
    )


def clean_axis(ax: plt.Axes, grid: str | None = None) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=COLORS["ink"], labelcolor=COLORS["ink"], length=2.4, width=0.55, pad=2)
    if grid:
        ax.grid(True, axis=grid, color=COLORS["grid"], linewidth=0.5)
        ax.set_axisbelow(True)


def rounded_box(
    ax: plt.Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    text: str,
    fc: str,
    ec: str | None = None,
    lw: float = 0.8,
    fontsize: float = 7.0,
    weight: str = "normal",
    radius: float = 0.035,
) -> patches.FancyBboxPatch:
    x, y = xy
    box = patches.FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle=f"round,pad=0.012,rounding_size={radius}",
        facecolor=fc,
        edgecolor=ec or fc,
        linewidth=lw,
    )
    ax.add_patch(box)
    ax.text(
        x + width / 2,
        y + height / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight=weight,
        color=COLORS["ink"],
        linespacing=1.05,
    )
    return box


def arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str = "#7c848c", lw: float = 0.9) -> None:
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, shrinkA=2, shrinkB=2, mutation_scale=8),
    )


def draw_lidar_scene(ax: plt.Axes, x0: float, y0: float, w: float, h: float) -> None:
    # Ground and mast
    ax.plot([x0 + 0.03 * w, x0 + 0.97 * w], [y0 + 0.18 * h, y0 + 0.18 * h], color="#9aa0a8", lw=1.2)
    mast_x = x0 + 0.16 * w
    ax.plot([mast_x, mast_x], [y0 + 0.18 * h, y0 + 0.82 * h], color=COLORS["ink"], lw=1.2)
    ax.add_patch(patches.Circle((mast_x, y0 + 0.64 * h), 0.018 * w, facecolor=COLORS["blue"], edgecolor=COLORS["ink"], lw=0.5))

    # Truck base and wheels
    bed_y = y0 + 0.29 * h
    ax.add_patch(patches.Rectangle((x0 + 0.34 * w, bed_y), 0.47 * w, 0.075 * h, facecolor="#8c949d", edgecolor=COLORS["ink"], lw=0.7))
    for wx in [x0 + 0.43 * w, x0 + 0.69 * w]:
        ax.add_patch(patches.Circle((wx, y0 + 0.24 * h), 0.035 * w, facecolor=COLORS["ink"], edgecolor="none"))
        ax.add_patch(patches.Circle((wx, y0 + 0.24 * h), 0.017 * w, facecolor="#eef0f2", edgecolor="none"))

    # Lifted container
    cont = patches.FancyBboxPatch(
        (x0 + 0.32 * w, y0 + 0.47 * h),
        0.54 * w,
        0.17 * h,
        boxstyle="round,pad=0.004,rounding_size=0.012",
        facecolor="#d9e7ea",
        edgecolor=COLORS["teal"],
        linewidth=1.0,
    )
    ax.add_patch(cont)
    for frac in np.linspace(0.38, 0.80, 5):
        ax.plot([x0 + frac * w, x0 + frac * w], [y0 + 0.48 * h, y0 + 0.63 * h], color="#b9ced3", lw=0.5)

    # Gap callout
    ax.annotate(
        "",
        xy=(x0 + 0.88 * w, y0 + 0.47 * h),
        xytext=(x0 + 0.88 * w, bed_y + 0.075 * h),
        arrowprops=dict(arrowstyle="<->", color=COLORS["rose"], lw=1.0, mutation_scale=7),
    )
    ax.text(x0 + 0.90 * w, y0 + 0.415 * h, "lift gap", fontsize=6.3, color=COLORS["rose"], va="center")

    # Scan beams
    for ty in np.linspace(y0 + 0.26 * h, y0 + 0.63 * h, 8):
        ax.plot([mast_x, x0 + 0.31 * w], [y0 + 0.64 * h, ty], color=COLORS["blue"], alpha=0.20, lw=0.65)
    ax.text(x0 + 0.05 * w, y0 + 0.88 * h, "single-line\nvertical LiDAR", fontsize=6.6, ha="left", va="top", color=COLORS["ink"])


def draw_timeline(ax: plt.Axes, x0: float, y0: float, w: float, h: float, selected: list[int], total: int) -> None:
    y = y0 + 0.45 * h
    ax.plot([x0, x0 + w], [y, y], color="#bfc6ce", lw=1.0)
    for frac in np.linspace(0, 1, 22):
        ax.plot([x0 + frac * w, x0 + frac * w], [y - 0.035 * h, y + 0.035 * h], color="#d7dce1", lw=0.55)
    if not selected:
        selected = [0, int(total * 0.25), int(total * 0.5), int(total * 0.75), total - 1]
    for idx in selected:
        frac = min(max(idx / max(total - 1, 1), 0), 1)
        ax.plot([x0 + frac * w, x0 + frac * w], [y - 0.15 * h, y + 0.15 * h], color=COLORS["teal"], lw=2.0)
        ax.add_patch(patches.Circle((x0 + frac * w, y + 0.20 * h), 0.012 * w, facecolor=COLORS["teal"], edgecolor="white", lw=0.5))
    ax.text(x0, y0 + 0.83 * h, "saliency-guided\nevent representation", fontsize=6.9, ha="left", va="top", color=COLORS["ink"])
    ax.text(x0, y0 + 0.10 * h, "event time", fontsize=5.9, color=COLORS["muted"], ha="left")


def make_fig1_system_overview() -> dict[str, object]:
    dataset = read_table("table1_dataset_updated.csv")
    p0_idx = read_table("table_k12_p0_keyframe_indices.csv")
    policy = read_table("table6_k14_risk_operating_policy.csv")

    sal_row = p0_idx[p0_idx["variant"].eq("saliency_k8")].iloc[0]
    selected = [int(x) for x in str(sal_row["selected_indices"]).split(";") if str(x).strip()]
    total_frames = int(sal_row["source_frames"])

    fig = plt.figure(figsize=(7.2, 5.15), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.75, 1.0], width_ratios=[1.3, 1.25, 1.0], hspace=0.18, wspace=0.22)
    ax_top = fig.add_subplot(gs[0, :])
    ax_data = fig.add_subplot(gs[1, 0])
    ax_protocol = fig.add_subplot(gs[1, 1])
    ax_policy = fig.add_subplot(gs[1, 2])

    ax_top.set_xlim(0, 1)
    ax_top.set_ylim(0, 1)
    ax_top.set_axis_off()
    panel_label(ax_top, "a", x=-0.01, y=1.0)
    draw_lidar_scene(ax_top, 0.02, 0.05, 0.30, 0.82)
    arrow(ax_top, (0.335, 0.50), (0.395, 0.50))
    draw_timeline(ax_top, 0.405, 0.20, 0.25, 0.56, selected, total_frames)
    arrow(ax_top, (0.665, 0.50), (0.720, 0.50))
    rounded_box(ax_top, (0.73, 0.58), 0.20, 0.15, "temporal\nLiDAR evidence", COLORS["wash2"], ec="#c4cbd2", fontsize=6.7, weight="bold")
    rounded_box(ax_top, (0.73, 0.34), 0.20, 0.15, "calibrated\nsafety policy", "#f3ead7", ec="#d5c08a", fontsize=6.7, weight="bold")
    arrow(ax_top, (0.83, 0.57), (0.83, 0.50), color=COLORS["gold"])
    arrow(ax_top, (0.83, 0.34), (0.83, 0.28), color=COLORS["gold"])
    for i, (label, color) in enumerate([("notify", COLORS["blue2"]), ("stop", COLORS["rose2"]), ("review", COLORS["safe"])]):
        ax_top.add_patch(
            patches.FancyBboxPatch(
                (0.705 + i * 0.082, 0.13),
                0.074,
                0.08,
                boxstyle="round,pad=0.01,rounding_size=0.018",
                facecolor=color,
                edgecolor="white",
                lw=0.8,
            )
        )
        ax_top.text(0.742 + i * 0.082, 0.17, label, ha="center", va="center", fontsize=5.9, color=COLORS["ink"])
    ax_top.text(0.02, 0.94, "Rare-event ATL detection under single-line LiDAR", fontsize=9.2, fontweight="bold", ha="left", va="top", color=COLORS["ink"])

    alarm = dataset[dataset["class"].eq("alarm")].iloc[0]
    safe = dataset[dataset["class"].eq("safe")].iloc[0]
    frog = dataset[dataset["dataset"].str.contains("FROG", na=False)].iloc[0]
    ax_data.set_title("Real and public evidence sources", loc="left", pad=4)
    panel_label(ax_data, "b")
    bars = [
        ("rare alarm\nevents", float(alarm["events"]), COLORS["rose"]),
        ("safe\nevents", float(safe["events"]), COLORS["safe"]),
        ("public\nscans", float(frog["total_source_frames"]), COLORS["blue2"]),
    ]
    heights = [np.log10(v + 1) for _, v, _ in bars]
    x = np.arange(len(bars))
    ax_data.bar(x, heights, color=[c for _, _, c in bars], edgecolor="white", linewidth=0.8)
    ax_data.set_xticks(x)
    ax_data.set_xticklabels([b[0] for b in bars])
    ax_data.set_ylabel("log-scaled count")
    ax_data.set_ylim(0, max(heights) + 0.35)
    clean_axis(ax_data, grid="y")
    handles = [
        patches.Patch(facecolor=COLORS["rose"], label="alarm"),
        patches.Patch(facecolor=COLORS["safe"], label="safe"),
        patches.Patch(facecolor=COLORS["blue2"], label="public LiDAR"),
    ]
    ax_data.legend(handles=handles, loc="upper left", borderpad=0.2, handlelength=1.1)

    ax_protocol.set_xlim(0, 1)
    ax_protocol.set_ylim(0, 1)
    ax_protocol.set_axis_off()
    ax_protocol.set_title("Protocol granularity", loc="left", pad=4)
    panel_label(ax_protocol, "c")
    nodes = [
        (0.08, "event-level\nsplits"),
        (0.34, "LOAO hard-\nalarm audit"),
        (0.61, "operating\ncurve"),
        (0.85, "edge\nruntime"),
    ]
    for i, (cx, text) in enumerate(nodes):
        ax_protocol.add_patch(patches.Circle((cx, 0.52), 0.055, facecolor=COLORS["wash2"], edgecolor="#b7c0c9", lw=0.8))
        ax_protocol.text(cx, 0.25, text, fontsize=6.4, ha="center", va="top", linespacing=1.05, color=COLORS["ink"])
        if i < len(nodes) - 1:
            arrow(ax_protocol, (cx + 0.06, 0.52), (nodes[i + 1][0] - 0.06, 0.52), color="#8e969e")
    ax_protocol.text(0.02, 0.90, "real held-out events only", fontsize=6.5, color=COLORS["muted"], ha="left")

    ax_policy.set_title("Layered output states", loc="left", pad=4)
    panel_label(ax_policy, "d")
    ax_policy.set_axis_off()
    for j, (label, fc, y) in enumerate(
        [
            ("notification", COLORS["blue2"], 0.70),
            ("confirmed stop", COLORS["rose2"], 0.48),
            ("review / fail-safe", COLORS["safe"], 0.26),
        ]
    ):
        rounded_box(ax_policy, (0.05, y), 0.82, 0.13, label, fc, ec="white", fontsize=6.7)
    ax_policy.text(0.05, 0.12, "development-stage policy;\nnot field certification", fontsize=6.0, color=COLORS["muted"], ha="left", va="top", linespacing=1.05)

    source_csv(dataset, "fig_acml01_dataset_source.csv")
    source_csv(p0_idx, "fig_acml01_representation_timeline_source.csv")
    source_csv(policy, "fig_acml01_policy_source.csv")
    paths = save_figure(fig, "fig_acml01_system_overview_v6")
    return {"stem": "fig_acml01_system_overview_v6", "paths": paths}


def heatmap_binary(ax: plt.Axes, matrix: np.ndarray, row_labels: list[str], col_labels: list[str], title: str) -> None:
    cmap = ListedColormap([COLORS["miss"], COLORS["hit"]])
    norm = BoundaryNorm([-0.5, 0.5, 1.5], cmap.N)
    ax.imshow(matrix, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")
    ax.set_title(title, loc="left", pad=4)
    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_xticklabels(col_labels)
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_yticklabels(row_labels)
    ax.set_xlabel("held-out alarm event")
    ax.set_xticks(np.arange(-0.5, len(col_labels), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(row_labels), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.75)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.axvspan(-0.5, 0.5, color="white", alpha=0.18, zorder=2)
    ax.add_patch(patches.Rectangle((-0.5, -0.5), 1, len(row_labels), fill=False, edgecolor=COLORS["ink"], linewidth=1.0, zorder=4))
    for spine in ax.spines.values():
        spine.set_color("#c5cbd1")
        spine.set_linewidth(0.55)


def make_fig2_evidence_protocol() -> dict[str, object]:
    detail = read_table("table_k12_keyframe_ablation_detail.csv")
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    p0_scores = ordered(read_table("table_k12_p0_scores.csv"), "variant", VARIANT_ORDER)

    detail = detail[detail["variant"].isin(VARIANT_ORDER)].copy()
    detail["fold_int"] = detail["fold"].astype(int)
    detail["detected_int"] = detail["heldout_detected"].eq("yes").astype(int)

    matrix = []
    for variant in VARIANT_ORDER:
        row = (
            detail[detail["variant"].eq(variant)]
            .sort_values("fold_int")
            .set_index("fold_int")["detected_int"]
        )
        matrix.append([int(row.get(i, 0)) for i in range(13)])

    fig = plt.figure(figsize=(7.2, 5.0), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.2, 1.0], width_ratios=[1.15, 1.05, 0.95], hspace=0.20, wspace=0.28)
    ax_hm = fig.add_subplot(gs[0, :])
    ax_score = fig.add_subplot(gs[1, 0])
    ax_region = fig.add_subplot(gs[1, 1])
    ax_trace = fig.add_subplot(gs[1, 2])

    heatmap_binary(
        ax_hm,
        np.asarray(matrix),
        [VARIANT_LABELS[v] for v in VARIANT_ORDER],
        [f"E{i + 1:02d}" for i in range(13)],
        "Representation audit under leave-one-alarm-out",
    )
    panel_label(ax_hm, "a")
    ax_hm.legend(
        handles=[
            patches.Patch(facecolor=COLORS["hit"], label="recovered"),
            patches.Patch(facecolor=COLORS["miss"], label="missed"),
            patches.Patch(facecolor="white", edgecolor=COLORS["ink"], label="hard alarm"),
        ],
        loc="upper right",
        ncol=3,
        handlelength=1.0,
        columnspacing=1.0,
        borderpad=0.2,
    )

    p0 = p0_scores.set_index("variant")
    summ = summary.set_index("variant")
    ypos = np.arange(len(VARIANT_ORDER))
    for i, variant in enumerate(VARIANT_ORDER):
        score = float(p0.loc[variant, "p0_score"])
        recovered = str(summ.loc[variant, "p0_detected"]).lower() == "yes"
        ax_score.hlines(i, 0, score, color=VARIANT_COLORS[variant], lw=2.0, alpha=0.62)
        ax_score.scatter(score, i, s=44, color=VARIANT_COLORS[variant], marker="o" if recovered else "X", edgecolor=COLORS["ink"] if recovered else "white", lw=0.7, zorder=3)
    ax_score.axvline(0.5, color=COLORS["muted"], lw=0.85, ls=(0, (3, 2)))
    ax_score.set_yticks(ypos)
    ax_score.set_yticklabels([SHORT_LABELS[v] for v in VARIANT_ORDER])
    ax_score.invert_yaxis()
    ax_score.set_xlim(0, 1.02)
    ax_score.set_xlabel("hard-alarm score")
    ax_score.set_title("Hard-alarm recovery", loc="left", pad=4)
    clean_axis(ax_score, grid="x")
    panel_label(ax_score, "b")
    ax_score.legend(
        handles=[
            Line2D([], [], marker="o", color=COLORS["ink"], lw=0, label="recovered", markersize=4.5),
            Line2D([], [], marker="X", color=COLORS["ink"], lw=0, label="missed", markersize=4.5),
            Line2D([], [], color=COLORS["muted"], lw=0.85, ls=(0, (3, 2)), label="default threshold"),
        ],
        loc="lower right",
        handlelength=1.3,
        borderpad=0.2,
    )

    for _, row in summary.iterrows():
        variant = row["variant"]
        ax_region.scatter(
            pct(row["safe_false_alarm_rate"]),
            pct(row["alarm_recall"]),
            s=54 if variant == "saliency_k8" else 31,
            color=VARIANT_COLORS[variant],
            edgecolor=COLORS["ink"] if variant == "saliency_k8" else "white",
            lw=0.75,
            zorder=4,
        )
    ax_region.text(
        pct(summ.loc["saliency_k8", "safe_false_alarm_rate"]) + 0.25,
        pct(summ.loc["saliency_k8", "alarm_recall"]) - 1.2,
        "saliency-guided\nevent",
        fontsize=6.1,
        color=COLORS["teal"],
        ha="left",
        va="top",
    )
    ax_region.set_title("Low-false-alarm region", loc="left", pad=4)
    ax_region.set_xlabel("safe false alarms (%)")
    ax_region.set_ylabel("alarm recall (%)")
    ax_region.set_xlim(0, 6.5)
    ax_region.set_ylim(73, 103)
    ax_region.set_yticks([75, 85, 95, 100])
    clean_axis(ax_region, grid="both")
    panel_label(ax_region, "c")

    # A compact visual trace: implementation choices are recorded in the source data, not visible labels.
    ax_trace.set_title("Manuscript-level readout", loc="left", pad=4)
    ax_trace.set_xlim(0, 1)
    ax_trace.set_ylim(0, 1)
    ax_trace.set_axis_off()
    panel_label(ax_trace, "d")
    rounded_box(ax_trace, (0.08, 0.68), 0.82, 0.16, "progress sampling\ncan miss hard evidence", "#f2e4e1", ec="#d7b0aa", fontsize=6.4)
    rounded_box(ax_trace, (0.08, 0.42), 0.82, 0.16, "saliency-guided event\nrecovers all alarms", "#e1efed", ec="#a9cbc6", fontsize=6.4, weight="bold")
    rounded_box(ax_trace, (0.08, 0.16), 0.82, 0.16, "policy calibration\nbounds deployment use", "#f2ead8", ec="#d8c58d", fontsize=6.4)
    arrow(ax_trace, (0.49, 0.67), (0.49, 0.59), color="#8c949c")
    arrow(ax_trace, (0.49, 0.41), (0.49, 0.33), color="#8c949c")

    source_csv(detail, "fig_acml02_loao_matrix_source.csv")
    source_csv(summary, "fig_acml02_representation_summary_source.csv")
    source_csv(p0_scores, "fig_acml02_hard_alarm_scores_source.csv")
    paths = save_figure(fig, "fig_acml02_evidence_protocol_v6")
    return {"stem": "fig_acml02_evidence_protocol_v6", "paths": paths}


def make_fig3_ablation_controls() -> dict[str, object]:
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    semantic = read_table("table_k13_semantic_aux_ablation_summary.csv")
    robust = read_table("table7_k15_robustness.csv")

    fig = plt.figure(figsize=(7.2, 4.95), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.15, 1.0], width_ratios=[1.2, 0.95, 0.95], hspace=0.24, wspace=0.30)
    ax_ab = fig.add_subplot(gs[:, 0])
    ax_sem = fig.add_subplot(gs[0, 1:])
    ax_rob = fig.add_subplot(gs[1, 1:])

    y = np.arange(len(summary))
    far = pct(summary["safe_false_alarm_rate"])
    recall = pct(summary["alarm_recall"])
    colors = [VARIANT_COLORS[v] for v in summary["variant"]]
    ax_ab.barh(y, recall, color=colors, alpha=0.92, edgecolor="white", linewidth=0.8)
    ax_ab.set_yticks(y)
    ax_ab.set_yticklabels([VARIANT_LABELS[v] for v in summary["variant"]])
    ax_ab.invert_yaxis()
    ax_ab.set_xlim(70, 104)
    ax_ab.set_xlabel("alarm recall (%)")
    ax_ab.set_title("Representation ablation", loc="left", pad=4)
    clean_axis(ax_ab, grid="x")
    panel_label(ax_ab, "a")
    ax_ab.text(101.0, list(summary["variant"]).index("saliency_k8"), "all alarms", fontsize=6.1, color=COLORS["teal"], ha="left", va="center")

    semantic = semantic[semantic["semantic_variant"].isin(SEMANTIC_ORDER)].copy()
    sem_y = np.arange(len(semantic))
    ax_sem.barh(
        sem_y,
        pct(semantic["alarm_recall"]),
        color=[COLORS["teal"], COLORS["blue2"], COLORS["rose2"]],
        edgecolor="white",
        linewidth=0.8,
    )
    ax_sem.set_yticks(sem_y)
    ax_sem.set_yticklabels([SEMANTIC_LABELS[v] for v in semantic["semantic_variant"]])
    ax_sem.invert_yaxis()
    ax_sem.set_xlim(75, 103)
    ax_sem.set_xlabel("alarm recall (%)")
    ax_sem.set_title("Semantic control does not explain recovery", loc="left", pad=4)
    clean_axis(ax_sem, grid="x")
    panel_label(ax_sem, "b")

    recall1 = robust[robust["policy"].eq("recall1")].copy()
    baseline = recall1[
        recall1["range_noise_std"].eq(0)
        & recall1["beam_dropout_rate"].eq(0)
        & recall1["frame_dropout_rate"].eq(0)
    ].iloc[0]
    groups = []
    groups.append(
        (
            "baseline",
            pd.DataFrame(
                {
                    "level": [0.0],
                    "alarm_recall": [pct(baseline["alarm_recall_mean"])],
                    "safe_false_alarm_rate": [pct(baseline["safe_false_alarm_rate_mean"])],
                }
            ),
            COLORS["teal"],
            "D",
        )
    )
    groups.append(
        (
            "range noise",
            recall1[
                recall1["range_noise_std"].gt(0)
                & recall1["beam_dropout_rate"].eq(0)
                & recall1["frame_dropout_rate"].eq(0)
            ]
            .sort_values("range_noise_std")
            .assign(
                level=lambda d: d["range_noise_std"],
                alarm_recall=lambda d: pct(d["alarm_recall_mean"]),
                safe_false_alarm_rate=lambda d: pct(d["safe_false_alarm_rate_mean"]),
            )[["level", "alarm_recall", "safe_false_alarm_rate"]],
            COLORS["blue"],
            "o",
        )
    )
    groups.append(
        (
            "beam dropout",
            recall1[
                recall1["beam_dropout_rate"].gt(0)
                & recall1["range_noise_std"].eq(0)
                & recall1["frame_dropout_rate"].eq(0)
            ]
            .sort_values("beam_dropout_rate")
            .assign(
                level=lambda d: d["beam_dropout_rate"],
                alarm_recall=lambda d: pct(d["alarm_recall_mean"]),
                safe_false_alarm_rate=lambda d: pct(d["safe_false_alarm_rate_mean"]),
            )[["level", "alarm_recall", "safe_false_alarm_rate"]],
            COLORS["gold"],
            "o",
        )
    )
    groups.append(
        (
            "frame dropout",
            recall1[
                recall1["frame_dropout_rate"].gt(0)
                & recall1["range_noise_std"].eq(0)
                & recall1["beam_dropout_rate"].eq(0)
            ]
            .sort_values("frame_dropout_rate")
            .assign(
                level=lambda d: d["frame_dropout_rate"],
                alarm_recall=lambda d: pct(d["alarm_recall_mean"]),
                safe_false_alarm_rate=lambda d: pct(d["safe_false_alarm_rate_mean"]),
            )[["level", "alarm_recall", "safe_false_alarm_rate"]],
            COLORS["rose"],
            "o",
        )
    )
    rob_rows = []
    for label, data, color, marker in groups:
        if data.empty:
            continue
        ax_rob.plot(
            data["safe_false_alarm_rate"],
            data["alarm_recall"],
            color=color,
            marker=marker,
            markersize=4.0,
            linewidth=1.2 if label != "baseline" else 0,
            label=label,
        )
        tmp = data.copy()
        tmp["stress"] = label
        rob_rows.append(tmp)
    rob_df = pd.concat(rob_rows, ignore_index=True)
    ax_rob.set_xlim(0, max(6, rob_df["safe_false_alarm_rate"].max() + 5))
    ax_rob.set_ylim(35, 103)
    ax_rob.set_xlabel("safe false alarms (%)")
    ax_rob.set_ylabel("alarm recall (%)")
    ax_rob.set_title("Stress tests define the current boundary", loc="left", pad=4)
    clean_axis(ax_rob, grid="both")
    panel_label(ax_rob, "c")
    ax_rob.legend(loc="lower left", ncol=2, borderpad=0.2, handlelength=1.2, columnspacing=0.9)

    source_csv(summary, "fig_acml03a_representation_ablation_source.csv")
    source_csv(semantic, "fig_acml03b_semantic_control_source.csv")
    source_csv(rob_df, "fig_acml03c_stress_boundary_source.csv")
    paths = save_figure(fig, "fig_acml03_ablation_controls_v6")
    return {"stem": "fig_acml03_ablation_controls_v6", "paths": paths}


def downsample_curve(df: pd.DataFrame, n: int = 300) -> pd.DataFrame:
    df = df.sort_values(["safe_false_alarm_rate", "alarm_recall", "threshold"]).reset_index(drop=True)
    if len(df) <= n:
        return df
    idx = np.unique(np.linspace(0, len(df) - 1, n, dtype=int))
    jumps = df["alarm_recall"].diff().fillna(1).ne(0)
    idx = np.unique(np.concatenate([idx, df.index[jumps].to_numpy()]))
    return df.iloc[idx]


def make_fig4_policy_deployment() -> dict[str, object]:
    curve = read_table("table_k14_operating_curve.csv")
    policy = read_table("table6_k14_risk_operating_policy.csv")
    hard = read_table("table_k15_hard_negative_top_safe.csv")
    deploy = read_table("table9_k17_deployment.csv")

    layered = policy[policy["policy"].eq("layered_recall1_notify_k5_stop")].iloc[0]
    notify_th = float(layered["notify_threshold"])
    stop_th = float(layered["stop_threshold"])

    fig = plt.figure(figsize=(7.2, 5.05), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.2, 1.0], width_ratios=[1.15, 1.05, 0.95], hspace=0.23, wspace=0.30)
    ax_policy = fig.add_subplot(gs[0, :])
    ax_curve = fig.add_subplot(gs[1, 0])
    ax_hard = fig.add_subplot(gs[1, 1])
    ax_dep = fig.add_subplot(gs[1, 2])

    ax_policy.set_xlim(0, 1)
    ax_policy.set_ylim(0, 1)
    ax_policy.set_axis_off()
    panel_label(ax_policy, "a", x=-0.01, y=1.0)
    ax_policy.text(0.02, 0.96, "Layered safety decision from a calibrated event score", fontsize=9.0, fontweight="bold", ha="left", va="top")
    x0, x1, y = 0.08, 0.92, 0.54
    ax_policy.plot([x0, x1], [y, y], color="#b3bac1", lw=2.2, solid_capstyle="round")
    for th, label, color, dy, dx in [
        (notify_th, "notification", COLORS["blue"], 0.18, -0.035),
        (stop_th, "confirmed stop", COLORS["rose"], -0.19, 0.035),
    ]:
        x = x0 + (x1 - x0) * th
        ax_policy.plot([x, x], [y - 0.18, y + 0.18], color=color, lw=1.4)
        ax_policy.text(x + dx, y + dy, label, fontsize=6.7, ha="center", va="center", color=color)
    ax_policy.text(x0, y - 0.12, "safe", fontsize=6.6, ha="left", color=COLORS["muted"])
    ax_policy.text(x1, y + 0.12, "intervention", fontsize=6.6, ha="right", color=COLORS["muted"])
    rounded_box(ax_policy, (0.13, 0.17), 0.21, 0.14, "real held-out\nevaluation", COLORS["wash2"], ec="#c1c8cf", fontsize=6.5)
    rounded_box(ax_policy, (0.40, 0.17), 0.21, 0.14, "hard-negative\nreview queue", "#f2ead8", ec="#d6c28d", fontsize=6.5)
    rounded_box(ax_policy, (0.67, 0.17), 0.21, 0.14, "edge runtime\nreporting", "#e5eef8", ec="#bbcadb", fontsize=6.5)
    arrow(ax_policy, (0.34, 0.24), (0.40, 0.24))
    arrow(ax_policy, (0.61, 0.24), (0.67, 0.24))

    sal_curve = downsample_curve(curve[curve["variant"].eq("saliency_k8")])
    ax_curve.plot(pct(sal_curve["safe_false_alarm_rate"]), pct(sal_curve["alarm_recall"]), color=COLORS["teal"], lw=1.7, label="saliency-guided event")
    ax_curve.scatter(
        [pct(layered["false_notification_rate"]), pct(layered["false_stop_rate"])],
        [pct(layered["notification_recall"]), pct(layered["stop_recall"])],
        color=[COLORS["blue"], COLORS["rose"]],
        edgecolor=COLORS["ink"],
        s=34,
        zorder=4,
    )
    ax_curve.set_title("Operating curve", loc="left", pad=4)
    ax_curve.set_xlabel("safe false alarms (%)")
    ax_curve.set_ylabel("alarm recall (%)")
    ax_curve.set_xlim(0, 6)
    ax_curve.set_ylim(75, 103)
    clean_axis(ax_curve, grid="both")
    panel_label(ax_curve, "b")
    ax_curve.legend(loc="lower right", borderpad=0.2, handlelength=1.3)

    hard_rank = hard.sort_values("max_score", ascending=False).reset_index(drop=True).copy()
    hard_rank["rank"] = np.arange(1, len(hard_rank) + 1)
    ax_hard.plot(hard_rank["rank"], hard_rank["max_score"], color="#9aa2ad", marker="o", markersize=2.2, lw=1.0, label="safe hard negatives")
    ax_hard.axhline(notify_th, color=COLORS["blue"], lw=1.0, label="notify")
    ax_hard.axhline(stop_th, color=COLORS["rose"], lw=1.0, ls=(0, (3, 2)), label="stop")
    ax_hard.set_title("Review boundary", loc="left", pad=4)
    ax_hard.set_xlabel("hard-negative rank")
    ax_hard.set_ylabel("event score")
    ax_hard.set_xlim(1, len(hard_rank))
    ax_hard.set_ylim(max(0, hard_rank["max_score"].min() - 0.04), 1.01)
    clean_axis(ax_hard, grid="y")
    panel_label(ax_hard, "c")
    ax_hard.legend(loc="center right", borderpad=0.2, handlelength=1.3)

    label_map = {
        "pytorch_fp32": "PyTorch\nFP32",
        "onnx_fp32": "ONNX\nFP32",
        "onnx_fp16": "ONNX\nFP16",
        "onnx_int8_qlinear": "ONNX\nINT8",
    }
    dep = deploy.copy()
    dep["display"] = dep["artifact"].map(label_map)
    dep["latency_p95_ms"] = pd.to_numeric(dep["latency_p95_ms"], errors="coerce")
    dep["latency_p50_ms"] = pd.to_numeric(dep["latency_p50_ms"], errors="coerce")
    yy = np.arange(len(dep))
    measured = dep["status"].eq("measured")
    ax_dep.barh(yy[measured], dep.loc[measured, "latency_p95_ms"], color=COLORS["blue2"], edgecolor="white", lw=0.7, label="p95")
    ax_dep.scatter(dep.loc[measured, "latency_p50_ms"], yy[measured], color=COLORS["gold"], edgecolor=COLORS["ink"], s=24, zorder=4, label="p50")
    if (~measured).any():
        ax_dep.scatter([0.12] * int((~measured).sum()), yy[~measured], marker="X", color=COLORS["rose"], s=34, label="unsupported")
    ax_dep.set_yticks(yy)
    ax_dep.set_yticklabels(dep["display"])
    ax_dep.invert_yaxis()
    ax_dep.set_title("Runtime reporting", loc="left", pad=4)
    ax_dep.set_xlabel("latency (ms)")
    ax_dep.set_xlim(0, max(7.2, dep["latency_p95_ms"].max(skipna=True) + 0.4))
    clean_axis(ax_dep, grid="x")
    panel_label(ax_dep, "d")
    ax_dep.legend(loc="lower right", borderpad=0.2, handlelength=1.0)

    source_csv(policy, "fig_acml04a_policy_source.csv")
    source_csv(sal_curve, "fig_acml04b_operating_curve_source.csv")
    source_csv(hard_rank, "fig_acml04c_hard_negative_source.csv")
    source_csv(deploy, "fig_acml04d_deployment_source.csv")
    paths = save_figure(fig, "fig_acml04_safety_deployment_v6")
    return {"stem": "fig_acml04_safety_deployment_v6", "paths": paths}


def latex_escape(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    for src, dst in [("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"), ("&", r"\&"), ("#", r"\#")]:
        text = text.replace(src, dst)
    return text


def write_table(df: pd.DataFrame, columns: list[str], headers: list[str], caption: str, label: str, path: Path) -> None:
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{{caption}}}",
        rf"\label{{{label}}}",
        r"\begin{tabular}{" + "l" * len(columns) + r"}",
        r"\toprule",
        " & ".join(headers) + r" \\",
        r"\midrule",
    ]
    for _, row in df.iterrows():
        lines.append(" & ".join(latex_escape(row[col]) for col in columns) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def make_tables() -> list[Path]:
    paths: list[Path] = []
    key = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    key_table = pd.DataFrame(
        {
            "Representation": key["variant"].map(VARIANT_LABELS),
            "Alarm recall": key["alarm_detected"],
            "False safe events": key["false_alarms"],
            "Hard alarm": key["p0_detected"].map({"yes": "recovered", "no": "missed"}),
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v6_representation_evidence.tex"
    write_table(
        key_table,
        ["Representation", "Alarm recall", "False safe events", "Hard alarm"],
        ["Representation", "Alarm recall", "False safe", "Hard alarm"],
        "Manuscript-level representation labels corresponding to the implementation ablation.",
        "tab:acml-v6-representation",
        path,
    )
    paths.append(path)

    policy = read_table("table6_k14_risk_operating_policy.csv")
    label_map = {
        "single_default05": "Default threshold",
        "single_recall1": "High-recall threshold",
        "single_k5_false_stop": "Strict stop threshold",
        "layered_recall1_notify_k5_stop": "Layered notification/stop",
        "single_best_ba": "Balanced operating point",
    }
    policy_table = pd.DataFrame(
        {
            "Policy": policy["policy"].map(label_map),
            "Notify recall": policy["notification_alarm_detected"],
            "False notify": policy["false_notifications"],
            "Stop recall": policy["stop_alarm_detected"],
            "False stop": policy["false_stops"],
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v6_policy_evidence.tex"
    write_table(
        policy_table,
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop"],
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop"],
        "Layered safety-policy operating points.",
        "tab:acml-v6-policy",
        path,
    )
    paths.append(path)

    manifest = pd.DataFrame({"table": [p.name for p in paths], "path": [str(p.relative_to(ROOT)) for p in paths]})
    manifest_path = TABLE_OUT_DIR / "acml_manuscript_v6_table_manifest.csv"
    manifest.to_csv(manifest_path, index=False)
    paths.append(manifest_path)
    return paths


def write_latex_snippet(figures: list[dict[str, object]], tables: list[Path]) -> Path:
    captions = {
        "fig_acml01_system_overview_v6": ("fig:acml-system-overview", "Rare-event ATL detection framework under single-line vertical LiDAR."),
        "fig_acml02_evidence_protocol_v6": ("fig:acml-evidence-protocol", "LOAO evidence protocol for saliency-guided event representation."),
        "fig_acml03_ablation_controls_v6": ("fig:acml-ablation-controls", "Representation ablation, semantic controls, and stress boundary."),
        "fig_acml04_safety_deployment_v6": ("fig:acml-safety-deployment", "Layered safety policy, hard-negative review boundary, and runtime reporting."),
    }
    lines = ["% Auto-generated by scripts/132_make_acml_manuscript_figures_v6.py", ""]
    for fig in figures:
        stem = str(fig["stem"])
        label, caption = captions[stem]
        lines.extend(
            [
                r"\begin{figure}[t]",
                r"\centering",
                rf"\includegraphics[width=\linewidth]{{paper/figures/acml_manuscript_v6/{stem}.pdf}}",
                rf"\caption{{{caption}}}",
                rf"\label{{{label}}}",
                r"\end{figure}",
                "",
            ]
        )
    lines.append("% Related tables")
    for table in tables:
        if table.suffix == ".tex":
            lines.append(rf"\input{{{table.relative_to(ROOT).as_posix()}}}")
    path = LATEX_OUT_DIR / "acml_v6_figures_tables_snippets.tex"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_manifest(figures: list[dict[str, object]]) -> Path:
    rows = []
    for fig in figures:
        stem = str(fig["stem"])
        for path in fig["paths"]:
            assert isinstance(path, Path)
            rows.append({"figure": stem, "format": path.suffix.lstrip("."), "path": str(path.relative_to(ROOT)), "source_data_dir": str(SOURCE_DIR.relative_to(ROOT))})
    out = pd.DataFrame(rows)
    path = OUT_DIR / "acml_manuscript_v6_figure_manifest.csv"
    out.to_csv(path, index=False)
    return path


def write_report(figures: list[dict[str, object]], tables: list[Path], manifest: Path, snippet: Path) -> None:
    lines = [
        "# ACML v6 manuscript-aligned figure contract",
        "",
        "Date: 2026-06-30",
        "",
        "Core conclusion: saliency-guided event representation is the manuscript-level method concept; implementation-count tags are kept out of visible figure labels and remain only in auditable source data.",
        "",
        "Archetypes:",
        "- Fig. 1: schematic-led composite.",
        "- Fig. 2: asymmetric mixed-modality evidence figure.",
        "- Fig. 3: ablation/control figure with manuscript-level labels.",
        "- Fig. 4: schematic-led policy figure with compact quantitative support.",
        "",
        "Outputs:",
    ]
    for fig in figures:
        lines.append(f"- `{fig['stem']}` in SVG/PDF/PNG/TIFF.")
    lines.extend(["", "Tables:"])
    for table in tables:
        lines.append(f"- `{table.relative_to(ROOT)}`")
    lines.extend(
        [
            "",
            f"Figure manifest: `{manifest.relative_to(ROOT)}`",
            f"LaTeX snippet: `{snippet.relative_to(ROOT)}`",
            "",
            "Visible-label rule: no implementation-count tags such as K5, K8, or K12 are used in figure text.",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ensure_dirs()
    apply_style()
    figures = [
        make_fig1_system_overview(),
        make_fig2_evidence_protocol(),
        make_fig3_ablation_controls(),
        make_fig4_policy_deployment(),
    ]
    tables = make_tables()
    manifest = write_manifest(figures)
    snippet = write_latex_snippet(figures, tables)
    write_report(figures, tables, manifest, snippet)
    print(f"Wrote figures to {OUT_DIR}")
    print(f"Wrote source data to {SOURCE_DIR}")
    print(f"Wrote tables to {TABLE_OUT_DIR}")
    print(f"Wrote report to {REPORT_PATH}")


if __name__ == "__main__":
    main()
