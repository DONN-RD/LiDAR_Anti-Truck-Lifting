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
OUT_DIR = ROOT / "paper" / "figures" / "acml_science_v7"
SOURCE_DIR = OUT_DIR / "source_data"
TABLE_OUT_DIR = ROOT / "paper" / "tables" / "acml_science_v7"
LATEX_OUT_DIR = ROOT / "paper" / "latex" / "acml_science_v7"
REPORT_PATH = ROOT / "reports" / "acml_science_figure_contract_v7_20260630.md"


VARIANT_ORDER = [
    "fixed_k5",
    "uniform_k5",
    "saliency_k5",
    "saliency_k8",
    "saliency_window_k12",
]

VISIBLE_LABELS = {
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

POLICY_LABELS = {
    "single_default05": "Default threshold",
    "single_recall1": "High-recall threshold",
    "single_k5_false_stop": "Strict stop threshold",
    "layered_recall1_notify_k5_stop": "Layered policy",
    "single_best_ba": "Balanced point",
}

COL = {
    "ink": "#202326",
    "muted": "#6d747c",
    "grid": "#dfe4e8",
    "light": "#f4f6f7",
    "blue": "#2b5f9e",
    "blue_l": "#94b0cf",
    "teal": "#1f8178",
    "teal_l": "#a5d1cc",
    "rose": "#b65f63",
    "rose_l": "#dfb4b0",
    "gold": "#b98b35",
    "gold_l": "#e8d7ab",
    "gray": "#8d949d",
    "gray_l": "#c8ced5",
    "miss": "#d9aaa6",
    "hit": "#277a70",
}

VARIANT_COLORS = {
    "fixed_k5": "#7a828c",
    "uniform_k5": "#a58c52",
    "saliency_k5": "#6ba0cc",
    "saliency_k8": "#1f8178",
    "saliency_window_k12": "#b96a70",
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
            "axes.titlesize": 7.8,
            "axes.labelsize": 7.0,
            "xtick.labelsize": 6.3,
            "ytick.labelsize": 6.3,
            "legend.fontsize": 6.1,
            "axes.linewidth": 0.65,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "legend.frameon": False,
            "xtick.major.size": 2.5,
            "ytick.major.size": 2.5,
            "xtick.major.width": 0.55,
            "ytick.major.width": 0.55,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.dpi": 600,
        }
    )


def read_table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLE_DIR / name)


def pct(v):
    return 100.0 * v


def ratio_num(value: object) -> float:
    text = "" if pd.isna(value) else str(value)
    if "/" in text:
        return float(text.split("/", 1)[0])
    return float(text)


def ordered(df: pd.DataFrame, column: str, order: list[str]) -> pd.DataFrame:
    ranks = {name: idx for idx, name in enumerate(order)}
    out = df.copy()
    out["_rank"] = out[column].map(ranks)
    return out.sort_values("_rank").drop(columns="_rank")


def source_csv(df: pd.DataFrame, name: str) -> None:
    df.to_csv(SOURCE_DIR / name, index=False)


def save_figure(fig: plt.Figure, stem: str) -> list[Path]:
    paths: list[Path] = []
    for suffix in ["svg", "pdf", "png", "tiff"]:
        path = OUT_DIR / f"{stem}.{suffix}"
        kwargs = {"bbox_inches": "tight", "pad_inches": 0.035}
        if suffix in {"png", "tiff"}:
            kwargs["dpi"] = 600
        if suffix == "tiff":
            kwargs["pil_kwargs"] = {"compression": "tiff_lzw"}
        fig.savefig(path, **kwargs)
        paths.append(path)
    plt.close(fig)
    return paths


def clean(ax: plt.Axes, grid: str | None = None) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=COL["ink"], labelcolor=COL["ink"], pad=2)
    if grid:
        ax.grid(True, axis=grid, color=COL["grid"], linewidth=0.45)
        ax.set_axisbelow(True)


def panel(ax: plt.Axes, label: str, x: float = -0.12, y: float = 1.06) -> None:
    ax.text(
        x,
        y,
        label,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
        color=COL["ink"],
    )


def box(ax: plt.Axes, x: float, y: float, w: float, h: float, text: str, fc: str, ec: str, weight: str = "normal") -> None:
    rect = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.010,rounding_size=0.018",
        facecolor=fc,
        edgecolor=ec,
        linewidth=0.8,
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6.6, linespacing=1.05, fontweight=weight, color=COL["ink"])


def draw_stage_icon(ax: plt.Axes, kind: str, cx: float, cy: float, s: float, color: str) -> None:
    """Small vector marks for method stages; drawn from primitive patches/lines."""
    lw = 0.75
    if kind == "lidar":
        ax.plot([cx - s, cx, cx + s], [cy - 0.55 * s, cy + 0.65 * s, cy - 0.55 * s], color=color, lw=lw)
        for dx in [-0.9 * s, -0.3 * s, 0.35 * s, 0.85 * s]:
            ax.add_patch(patches.Circle((cx + dx, cy - 0.72 * s), 0.10 * s, facecolor=color, edgecolor="none"))
    elif kind == "repr":
        for j, width in enumerate([1.45, 1.05, 1.30]):
            ax.add_patch(
                patches.FancyBboxPatch(
                    (cx - 0.5 * width * s, cy + (j - 1) * 0.42 * s),
                    width * s,
                    0.18 * s,
                    boxstyle="round,pad=0,rounding_size=0.01",
                    facecolor=color,
                    edgecolor="none",
                    alpha=0.95,
                )
            )
    elif kind == "classifier":
        xs = np.linspace(cx - 1.0 * s, cx + 1.0 * s, 30)
        ys = cy + 0.38 * s * np.sin(np.linspace(-np.pi, np.pi, 30))
        ax.plot(xs, ys, color=color, lw=lw)
        ax.add_patch(patches.Circle((cx + 0.72 * s, cy + 0.22 * s), 0.13 * s, facecolor=color, edgecolor="none"))
    elif kind == "policy":
        ax.add_patch(patches.Arc((cx, cy - 0.05 * s), 1.65 * s, 1.25 * s, theta1=20, theta2=160, color=color, lw=lw))
        ax.plot([cx, cx + 0.48 * s], [cy - 0.05 * s, cy + 0.33 * s], color=color, lw=lw)
        ax.add_patch(patches.Circle((cx, cy - 0.05 * s), 0.09 * s, facecolor=color, edgecolor="none"))
    elif kind == "runtime":
        ax.add_patch(patches.Rectangle((cx - 0.62 * s, cy - 0.48 * s), 1.24 * s, 0.96 * s, facecolor="none", edgecolor=color, lw=lw))
        for dx in [-0.35 * s, 0, 0.35 * s]:
            ax.plot([cx + dx, cx + dx], [cy - 0.68 * s, cy - 0.50 * s], color=color, lw=lw)
            ax.plot([cx + dx, cx + dx], [cy + 0.50 * s, cy + 0.68 * s], color=color, lw=lw)


def stage_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fc: str,
    ec: str,
    icon: str,
    icon_color: str,
    weight: str = "normal",
) -> None:
    rect = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.010,rounding_size=0.018",
        facecolor=fc,
        edgecolor=ec,
        linewidth=0.8,
    )
    ax.add_patch(rect)
    draw_stage_icon(ax, icon, x + w / 2, y + h * 0.68, h * 0.18, icon_color)
    ax.text(
        x + w / 2,
        y + h * 0.34,
        text,
        ha="center",
        va="center",
        fontsize=5.95,
        linespacing=0.98,
        fontweight=weight,
        color=COL["ink"],
    )


def arrow(ax: plt.Axes, x0: float, y0: float, x1: float, y1: float, label: str | None = None) -> None:
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>", color=COL["muted"], lw=0.8, shrinkA=2, shrinkB=2, mutation_scale=8),
    )
    if label:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.055, label, fontsize=5.7, ha="center", va="bottom", color=COL["muted"])


def dual_metric_legend(ax: plt.Axes, loc: str = "lower right") -> None:
    handles = [
        patches.Patch(facecolor=COL["teal"], edgecolor="white", label="alarm recall"),
        patches.Patch(facecolor=COL["gray_l"], edgecolor="white", label="false safe events"),
    ]
    ax.legend(handles=handles, loc=loc, handlelength=1.1, borderpad=0.2)


def downsample_curve(df: pd.DataFrame, n: int = 260) -> pd.DataFrame:
    df = df.sort_values(["safe_false_alarm_rate", "alarm_recall", "threshold"]).reset_index(drop=True)
    if len(df) <= n:
        return df
    idx = np.unique(np.linspace(0, len(df) - 1, n, dtype=int))
    jumps = df["alarm_recall"].diff().fillna(1).ne(0)
    idx = np.unique(np.concatenate([idx, df.index[jumps].to_numpy()]))
    return df.iloc[idx]


def make_fig1_study_design() -> dict[str, object]:
    dataset = read_table("table1_dataset_updated.csv")
    p0_idx = read_table("table_k12_p0_keyframe_indices.csv")
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)

    sal_row = p0_idx[p0_idx["variant"].eq("saliency_k8")].iloc[0]
    fixed_row = p0_idx[p0_idx["variant"].eq("fixed_k5")].iloc[0]
    sal_sel = [int(x) for x in str(sal_row["selected_indices"]).split(";") if x.strip()]
    fixed_sel = [int(x) for x in str(fixed_row["selected_indices"]).split(";") if x.strip()]
    n_frames = int(sal_row["source_frames"])

    fig = plt.figure(figsize=(7.2, 4.05), constrained_layout=False)
    gs = fig.add_gridspec(2, 2, height_ratios=[0.66, 1.08], width_ratios=[1.05, 1.15], hspace=0.30, wspace=0.32)
    ax_design = fig.add_subplot(gs[0, :])
    ax_data = fig.add_subplot(gs[1, 0])
    ax_frames = fig.add_subplot(gs[1, 1])

    ax_design.set_axis_off()
    ax_design.set_xlim(0, 1)
    ax_design.set_ylim(0, 1)
    panel(ax_design, "a", x=-0.02, y=1.00)
    ax_design.set_title("Study design and evidence path", loc="left", pad=4)
    stages = [
        (0.035, "single-line\nLiDAR", COL["light"], "#c7cdd3", "lidar", COL["gray"]),
        (0.245, "event\nrepresentation", "#e6f1ef", "#b5d2ce", "repr", COL["teal"]),
        (0.455, "temporal\nclassifier", "#e9f0f8", "#bdccdc", "classifier", COL["blue"]),
        (0.665, "calibrated\npolicy", "#f4ecd8", "#dac68b", "policy", COL["gold"]),
        (0.850, "edge\nruntime", "#eeeeef", "#cacfd4", "runtime", COL["gray"]),
    ]
    for i, (x, text, fc, ec, icon, icon_color) in enumerate(stages):
        stage_box(ax_design, x, 0.42, 0.13, 0.32, text, fc, ec, icon, icon_color, weight="bold" if i == 1 else "normal")
        if i < len(stages) - 1:
            arrow(ax_design, x + 0.13, 0.58, stages[i + 1][0], 0.58, ["tensor", "score", "thresholds", "artifact"][i])
    ax_design.text(0.035, 0.26, "validation/test use real alarm events", fontsize=6.1, color=COL["muted"], ha="left")
    ax_design.text(0.665, 0.26, "notify / stop / review states", fontsize=6.1, color=COL["muted"], ha="left")
    ax_design.legend(
        handles=[
            patches.Patch(facecolor="#e6f1ef", edgecolor="#b5d2ce", label="learned evidence"),
            patches.Patch(facecolor="#f4ecd8", edgecolor="#dac68b", label="risk control"),
            patches.Patch(facecolor="#eeeeef", edgecolor="#cacfd4", label="deployment"),
        ],
        loc="lower right",
        ncol=3,
        handlelength=1.0,
        columnspacing=0.9,
        borderpad=0.2,
    )

    panel(ax_data, "b")
    ax_data.set_title("Dataset scale", loc="left", pad=4)
    rows = []
    for _, r in dataset.iterrows():
        if str(r["class"]) == "alarm":
            rows.append(("rare alarm", float(r["events"]), COL["rose"]))
        elif str(r["class"]) == "safe":
            rows.append(("safe", float(r["events"]), COL["gray_l"]))
        elif "FROG" in str(r["dataset"]):
            rows.append(("public scans", float(r["total_source_frames"]), COL["blue_l"]))
    x = np.arange(len(rows))
    vals = [np.log10(v + 1) for _, v, _ in rows]
    ax_data.bar(x, vals, color=[c for _, _, c in rows], edgecolor="white", linewidth=0.8)
    for xi, (_, raw, _) in zip(x, rows):
        label = f"{int(raw):,}" if raw >= 1000 else f"{int(raw)}"
        ax_data.text(xi, np.log10(raw + 1) + 0.10, label, ha="center", va="bottom", fontsize=6.1, color=COL["ink"])
    ax_data.set_xticks(x)
    ax_data.set_xticklabels([name for name, _, _ in rows])
    ax_data.set_ylabel("log10(count + 1)")
    ax_data.set_ylim(0, max(vals) + 0.55)
    clean(ax_data, grid="y")
    ax_data.legend(
        handles=[
            patches.Patch(facecolor=COL["rose"], label="alarm"),
            patches.Patch(facecolor=COL["gray_l"], label="safe"),
            patches.Patch(facecolor=COL["blue_l"], label="public LiDAR"),
        ],
        loc="upper left",
        borderpad=0.2,
        handlelength=1.0,
    )

    panel(ax_frames, "c")
    ax_frames.set_title("Hard-alarm frame evidence", loc="left", pad=4)
    ax_frames.set_xlim(0, n_frames - 1)
    ax_frames.set_ylim(-0.65, 1.65)
    ax_frames.hlines([0, 1], 0, n_frames - 1, color=COL["grid"], lw=1.2)
    ax_frames.scatter(fixed_sel, np.zeros(len(fixed_sel)), marker="|", s=200, color=COL["gray"], linewidth=1.8, label="fixed progress")
    ax_frames.scatter(sal_sel, np.ones(len(sal_sel)), marker="|", s=200, color=COL["teal"], linewidth=2.0, label="saliency-guided")
    ax_frames.set_yticks([0, 1])
    ax_frames.set_yticklabels(["fixed progress", "saliency-guided"])
    ax_frames.set_xlabel("frame index within hard-alarm event")
    clean(ax_frames, grid="x")
    ax_frames.text(0.02, 0.90, "selected frames are data-derived", transform=ax_frames.transAxes, fontsize=6.1, color=COL["muted"], ha="left", va="top")

    source_csv(dataset, "fig_acml01b_dataset_scale_source.csv")
    source_csv(p0_idx, "fig_acml01c_hard_alarm_frame_source.csv")
    source_csv(summary, "fig_acml01_summary_source.csv")
    paths = save_figure(fig, "fig_acml01_study_design_v7")
    return {"stem": "fig_acml01_study_design_v7", "paths": paths}


def heatmap_binary(ax: plt.Axes, matrix: np.ndarray, row_labels: list[str], col_labels: list[str], title: str) -> None:
    cmap = ListedColormap([COL["miss"], COL["hit"]])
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
    ax.axvspan(-0.5, 0.5, color="white", alpha=0.20, zorder=2)
    ax.add_patch(patches.Rectangle((-0.5, -0.5), 1, len(row_labels), fill=False, edgecolor=COL["ink"], linewidth=1.0, zorder=4))
    for spine in ax.spines.values():
        spine.set_color("#c6ccd2")
        spine.set_linewidth(0.55)
    ax.legend(
        handles=[
            patches.Patch(facecolor=COL["hit"], label="recovered"),
            patches.Patch(facecolor=COL["miss"], label="missed"),
            patches.Patch(facecolor="white", edgecolor=COL["ink"], label="hard alarm"),
        ],
        loc="upper right",
        bbox_to_anchor=(1.0, 1.16),
        ncol=3,
        handlelength=1.0,
        columnspacing=0.9,
        borderpad=0.2,
        borderaxespad=0.0,
    )


def make_fig2_main_evidence() -> dict[str, object]:
    detail = read_table("table_k12_keyframe_ablation_detail.csv")
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    p0_scores = ordered(read_table("table_k12_p0_scores.csv"), "variant", VARIANT_ORDER)
    recall1 = ordered(read_table("table_k14_recall1_thresholds.csv"), "variant", VARIANT_ORDER)

    detail = detail[detail["variant"].isin(VARIANT_ORDER)].copy()
    detail["fold_int"] = detail["fold"].astype(int)
    detail["detected_int"] = detail["heldout_detected"].eq("yes").astype(int)
    matrix = []
    for variant in VARIANT_ORDER:
        row = detail[detail["variant"].eq(variant)].sort_values("fold_int").set_index("fold_int")["detected_int"]
        matrix.append([int(row.get(i, 0)) for i in range(13)])

    fig = plt.figure(figsize=(7.2, 4.85), constrained_layout=False)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.12, 1.0], width_ratios=[1.05, 0.95, 1.05], hspace=0.50, wspace=0.35)
    ax_hm = fig.add_subplot(gs[0, :])
    ax_p0 = fig.add_subplot(gs[1, 0])
    ax_scatter = fig.add_subplot(gs[1, 1])
    ax_full = fig.add_subplot(gs[1, 2])

    panel(ax_hm, "a", x=-0.035, y=1.05)
    heatmap_binary(
        ax_hm,
        np.asarray(matrix),
        [VISIBLE_LABELS[v] for v in VARIANT_ORDER],
        [f"E{i + 1:02d}" for i in range(13)],
        "Leave-one-alarm-out recovery matrix",
    )

    panel(ax_p0, "b")
    p0 = p0_scores.set_index("variant")
    summ = summary.set_index("variant")
    ypos = np.arange(len(VARIANT_ORDER))
    for i, variant in enumerate(VARIANT_ORDER):
        score = float(p0.loc[variant, "p0_score"])
        recovered = str(summ.loc[variant, "p0_detected"]).lower() == "yes"
        ax_p0.hlines(i, 0, score, color=VARIANT_COLORS[variant], lw=1.8, alpha=0.65)
        ax_p0.scatter(
            score,
            i,
            s=38,
            color=VARIANT_COLORS[variant],
            marker="o" if recovered else "X",
            edgecolor=COL["ink"] if recovered else "white",
            linewidth=0.7,
            zorder=3,
        )
    ax_p0.axvline(0.5, color=COL["muted"], lw=0.85, ls=(0, (3, 2)), label="default threshold")
    ax_p0.set_yticks(ypos)
    ax_p0.set_yticklabels([SHORT_LABELS[v] for v in VARIANT_ORDER])
    ax_p0.invert_yaxis()
    ax_p0.set_xlim(0, 1.02)
    ax_p0.set_xlabel("hard-alarm score")
    ax_p0.set_title("Hard-alarm score", loc="left", pad=4)
    clean(ax_p0, grid="x")
    ax_p0.legend(
        handles=[
            Line2D([], [], marker="o", lw=0, color=COL["ink"], label="recovered", markersize=4.3),
            Line2D([], [], marker="X", lw=0, color=COL["ink"], label="missed", markersize=4.3),
            Line2D([], [], color=COL["muted"], lw=0.85, ls=(0, (3, 2)), label="threshold"),
        ],
        loc="lower right",
        bbox_to_anchor=(1.0, 1.18),
        ncol=3,
        borderpad=0.2,
        handlelength=1.0,
        columnspacing=0.65,
        handletextpad=0.35,
        borderaxespad=0.0,
        fontsize=5.6,
    )

    panel(ax_scatter, "c")
    direct_labels = {
        "fixed_k5": ("fixed\nprogress", 4.82, 79.2, "left"),
        "uniform_k5": ("uniform\nprogress", 3.54, 84.2, "left"),
        "saliency_k5": ("top-saliency\nframes", 3.15, 74.8, "left"),
        "saliency_k8": ("saliency-guided\nevent", 2.35, 101.0, "left"),
        "saliency_window_k12": ("local saliency\ncontext", 0.78, 78.8, "left"),
    }
    for _, row in summary.iterrows():
        variant = row["variant"]
        xval = pct(row["safe_false_alarm_rate"])
        yval = pct(row["alarm_recall"])
        ax_scatter.scatter(
            xval,
            yval,
            s=48 if variant == "saliency_k8" else 30,
            color=VARIANT_COLORS[variant],
            edgecolor=COL["ink"] if variant == "saliency_k8" else "white",
            linewidth=0.7,
            zorder=3,
        )
        text, tx, ty, ha = direct_labels[variant]
        ax_scatter.text(
            tx,
            ty,
            text,
            fontsize=5.7,
            linespacing=0.96,
            color=COL["ink"],
            ha=ha,
            va="center",
        )
    ax_scatter.set_title("Recall-FAR trade-off", loc="left", pad=4)
    ax_scatter.set_xlabel("safe false alarms (%)")
    ax_scatter.set_ylabel("alarm recall (%)")
    ax_scatter.set_xlim(0, 7.0)
    ax_scatter.set_ylim(73, 103)
    ax_scatter.set_yticks([75, 85, 95, 100])
    clean(ax_scatter, grid="both")

    panel(ax_full, "d")
    recall1 = recall1.assign(false_alarm_count=recall1["false_alarms"].map(ratio_num))
    sorted_r = recall1.sort_values("safe_false_alarm_rate", ascending=True)
    yy = np.arange(len(sorted_r))
    ax_full.barh(
        yy,
        pct(sorted_r["safe_false_alarm_rate"]),
        color=[VARIANT_COLORS[v] for v in sorted_r["variant"]],
        edgecolor="white",
        linewidth=0.7,
        label="recall = 100%",
    )
    ax_full.set_yticks(yy)
    ax_full.set_yticklabels([VISIBLE_LABELS[v] for v in sorted_r["variant"]])
    ax_full.invert_yaxis()
    ax_full.set_xlabel("safe false alarms (%)")
    ax_full.set_title("Cost of full recall", loc="left", pad=4)
    ax_full.set_xlim(0, max(55, pct(sorted_r["safe_false_alarm_rate"]).max() + 2))
    clean(ax_full, grid="x")
    ax_full.legend(loc="upper right", borderpad=0.2, handlelength=1.0)

    source_csv(detail, "fig_acml02a_loao_matrix_source.csv")
    source_csv(p0_scores, "fig_acml02b_hard_alarm_score_source.csv")
    source_csv(summary, "fig_acml02c_recall_far_source.csv")
    source_csv(recall1, "fig_acml02d_full_recall_source.csv")
    paths = save_figure(fig, "fig_acml02_main_evidence_v7")
    return {"stem": "fig_acml02_main_evidence_v7", "paths": paths}


def make_fig3_ablation_controls() -> dict[str, object]:
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    semantic = read_table("table_k13_semantic_aux_ablation_summary.csv")
    robust = read_table("table7_k15_robustness.csv")
    few = read_table("table_k16_fewshot_summary.csv")

    fig = plt.figure(figsize=(7.2, 4.85), constrained_layout=False)
    gs = fig.add_gridspec(2, 2, hspace=0.48, wspace=0.36)
    ax_recall = fig.add_subplot(gs[0, 0])
    ax_false = fig.add_subplot(gs[0, 1])
    sem_gs = gs[1, 0].subgridspec(1, 2, width_ratios=[1.18, 0.82], wspace=0.08)
    ax_sem = fig.add_subplot(sem_gs[0, 0])
    ax_sem_false = fig.add_subplot(sem_gs[0, 1], sharey=ax_sem)
    ax_rob = fig.add_subplot(gs[1, 1])

    panel(ax_recall, "a")
    y = np.arange(len(summary))
    ax_recall.barh(y, pct(summary["alarm_recall"]), color=[VARIANT_COLORS[v] for v in summary["variant"]], edgecolor="white", linewidth=0.7)
    ax_recall.set_yticks(y)
    ax_recall.set_yticklabels([VISIBLE_LABELS[v] for v in summary["variant"]])
    ax_recall.invert_yaxis()
    ax_recall.set_xlim(70, 103)
    ax_recall.set_xlabel("alarm recall (%)")
    ax_recall.set_title("Representation recall", loc="left", pad=4)
    clean(ax_recall, grid="x")

    panel(ax_false, "b")
    false_counts = summary["false_alarms"].map(ratio_num)
    ax_false.barh(y, false_counts, color=[VARIANT_COLORS[v] for v in summary["variant"]], alpha=0.78, edgecolor="white", linewidth=0.7)
    ax_false.set_yticks(y)
    ax_false.set_yticklabels([VISIBLE_LABELS[v] for v in summary["variant"]])
    ax_false.invert_yaxis()
    ax_false.set_xlabel("false safe events")
    ax_false.set_title("False-alarm cost", loc="left", pad=4)
    ax_false.set_xlim(0, max(false_counts) + 5)
    clean(ax_false, grid="x")

    panel(ax_sem, "c")
    sem = semantic[semantic["semantic_variant"].isin(SEMANTIC_ORDER)].copy()
    sem["_rank"] = sem["semantic_variant"].map({name: i for i, name in enumerate(SEMANTIC_ORDER)})
    sem = sem.sort_values("_rank")
    yy = np.arange(len(sem))
    ax_sem.barh(
        yy,
        pct(sem["alarm_recall"]),
        color=[COL["teal"], COL["blue_l"], COL["rose_l"]],
        edgecolor="white",
        linewidth=0.7,
    )
    ax_sem.set_yticks(yy)
    ax_sem.set_yticklabels([SEMANTIC_LABELS[v] for v in sem["semantic_variant"]])
    ax_sem.invert_yaxis()
    ax_sem.set_xlim(75, 103)
    ax_sem.set_xlabel("alarm recall (%)")
    ax_sem.set_title("Semantic-control check", loc="left", pad=4)
    clean(ax_sem, grid="x")
    false_sem = sem["false_alarms"].map(ratio_num)
    ax_sem_false.barh(yy, false_sem, color=COL["gray"], alpha=0.78, edgecolor="white", linewidth=0.7)
    ax_sem_false.set_xlim(0, max(false_sem) + 6)
    ax_sem_false.set_xlabel("false safe events")
    ax_sem_false.set_title("Cost", loc="left", pad=4)
    ax_sem_false.set_yticks(yy)
    ax_sem_false.tick_params(axis="y", left=False, labelleft=False)
    ax_sem_false.spines["left"].set_visible(False)
    clean(ax_sem_false, grid="x")

    panel(ax_rob, "d")
    recall1 = robust[robust["policy"].eq("recall1")].copy()
    base = recall1[
        recall1["range_noise_std"].eq(0)
        & recall1["beam_dropout_rate"].eq(0)
        & recall1["frame_dropout_rate"].eq(0)
    ].iloc[0]
    stress_defs = [
        ("range noise", "range_noise_std", COL["blue"], "o"),
        ("beam dropout", "beam_dropout_rate", COL["gold"], "s"),
        ("frame dropout", "frame_dropout_rate", COL["rose"], "^"),
    ]
    ax_rob.scatter([pct(base["safe_false_alarm_rate_mean"])], [pct(base["alarm_recall_mean"])], color=COL["teal"], edgecolor=COL["ink"], s=44, marker="D", label="baseline", zorder=4)
    stress_rows = []
    for label, col, color, marker in stress_defs:
        other_cols = [c for c in ["range_noise_std", "beam_dropout_rate", "frame_dropout_rate"] if c != col]
        data = recall1[recall1[col].gt(0)].copy()
        for oc in other_cols:
            data = data[data[oc].eq(0)]
        data = data.sort_values(col)
        if data.empty:
            continue
        ax_rob.plot(
            pct(data["safe_false_alarm_rate_mean"]),
            pct(data["alarm_recall_mean"]),
            color=color,
            marker=marker,
            markersize=3.8,
            linewidth=1.15,
            label=label,
        )
        tmp = data.assign(stress=label, level=data[col])
        stress_rows.append(tmp[["stress", "level", "alarm_recall_mean", "safe_false_alarm_rate_mean"]])
    ax_rob.set_xlabel("safe false alarms (%)")
    ax_rob.set_ylabel("alarm recall (%)")
    ax_rob.set_title("Stress boundary", loc="left", pad=4)
    ax_rob.set_xlim(0, 105)
    ax_rob.set_ylim(35, 103)
    clean(ax_rob, grid="both")
    ax_rob.legend(loc="lower right", ncol=2, borderpad=0.2, handlelength=1.1, columnspacing=0.9)

    source_csv(summary, "fig_acml03ab_representation_ablation_source.csv")
    source_csv(sem.drop(columns="_rank"), "fig_acml03c_semantic_control_source.csv")
    if stress_rows:
        source_csv(pd.concat(stress_rows, ignore_index=True), "fig_acml03d_stress_boundary_source.csv")
    source_csv(few, "fig_acml03_fewshot_source_available.csv")
    paths = save_figure(fig, "fig_acml03_ablation_controls_v7")
    return {"stem": "fig_acml03_ablation_controls_v7", "paths": paths}


def make_fig4_policy_deployment() -> dict[str, object]:
    curve = read_table("table_k14_operating_curve.csv")
    policy = read_table("table6_k14_risk_operating_policy.csv")
    hard = read_table("table_k15_hard_negative_top_safe.csv")
    deploy = read_table("table9_k17_deployment.csv")

    fig = plt.figure(figsize=(7.2, 4.85), constrained_layout=False)
    gs = fig.add_gridspec(2, 2, hspace=0.48, wspace=0.36)
    ax_curve = fig.add_subplot(gs[0, 0])
    ax_policy = fig.add_subplot(gs[0, 1])
    ax_hard = fig.add_subplot(gs[1, 0])
    ax_dep = fig.add_subplot(gs[1, 1])

    panel(ax_curve, "a")
    main_curve = downsample_curve(curve[curve["variant"].eq("saliency_k8")])
    ax_curve.plot(pct(main_curve["safe_false_alarm_rate"]), pct(main_curve["alarm_recall"]), color=COL["teal"], lw=1.6, label="saliency-guided event")
    layered = policy[policy["policy"].eq("layered_recall1_notify_k5_stop")].iloc[0]
    ax_curve.scatter(
        [pct(layered["false_notification_rate"])],
        [pct(layered["notification_recall"])],
        color=COL["blue"],
        edgecolor=COL["ink"],
        s=38,
        label="notify point",
        zorder=4,
    )
    ax_curve.scatter(
        [pct(layered["false_stop_rate"])],
        [pct(layered["stop_recall"])],
        color=COL["rose"],
        edgecolor=COL["ink"],
        s=38,
        label="stop point",
        zorder=4,
    )
    ax_curve.set_title("Operating curve", loc="left", pad=4)
    ax_curve.set_xlabel("safe false alarms (%)")
    ax_curve.set_ylabel("alarm recall (%)")
    ax_curve.set_xlim(0, 6)
    ax_curve.set_ylim(75, 103)
    clean(ax_curve, grid="both")
    ax_curve.legend(loc="lower right", borderpad=0.2, handlelength=1.2)

    panel(ax_policy, "b")
    pol = policy.copy()
    pol["notify_false"] = pol["false_notifications"].map(ratio_num)
    pol["stop_false"] = pol["false_stops"].map(ratio_num)
    pol_order = ["single_default05", "single_recall1", "layered_recall1_notify_k5_stop", "single_k5_false_stop"]
    pol = pol[pol["policy"].isin(pol_order)].copy()
    pol["_rank"] = pol["policy"].map({p: i for i, p in enumerate(pol_order)})
    pol = pol.sort_values("_rank")
    yy = np.arange(len(pol))
    ax_policy.barh(yy - 0.16, pol["notify_false"], height=0.30, color=COL["blue_l"], label="false notify")
    ax_policy.barh(yy + 0.16, pol["stop_false"], height=0.30, color=COL["rose_l"], label="false stop")
    ax_policy.set_yticks(yy)
    ax_policy.set_yticklabels([POLICY_LABELS[p] for p in pol["policy"]])
    ax_policy.invert_yaxis()
    ax_policy.set_xlabel("false safe events (count)")
    ax_policy.set_title("Policy false-event cost", loc="left", pad=4)
    ax_policy.set_xlim(0, max(pol["notify_false"].max(), pol["stop_false"].max()) + 4)
    clean(ax_policy, grid="x")
    ax_policy.legend(loc="lower right", borderpad=0.2, handlelength=1.0)

    panel(ax_hard, "c")
    rank = hard.sort_values("max_score", ascending=False).reset_index(drop=True).copy()
    rank["rank"] = np.arange(1, len(rank) + 1)
    notify_th = float(layered["notify_threshold"])
    stop_th = float(layered["stop_threshold"])
    ax_hard.plot(rank["rank"], rank["max_score"], color=COL["gray"], lw=1.05, marker="o", markersize=2.2, label="safe hard negatives")
    ax_hard.axhline(notify_th, color=COL["blue"], lw=1.05, label="notify threshold")
    ax_hard.axhline(stop_th, color=COL["rose"], lw=1.05, ls=(0, (3, 2)), label="stop threshold")
    ax_hard.set_title("Hard-negative boundary", loc="left", pad=4)
    ax_hard.set_xlabel("hard-negative rank")
    ax_hard.set_ylabel("event score")
    ax_hard.set_xlim(1, len(rank))
    ax_hard.set_ylim(max(0, rank["max_score"].min() - 0.04), 1.01)
    clean(ax_hard, grid="y")
    ax_hard.legend(loc="center right", borderpad=0.2, handlelength=1.2)

    panel(ax_dep, "d")
    labels = {
        "pytorch_fp32": "PyTorch FP32",
        "onnx_fp32": "ONNX FP32",
        "onnx_fp16": "ONNX FP16",
        "onnx_int8_qlinear": "ONNX INT8",
    }
    dep = deploy.copy()
    dep["display"] = dep["artifact"].map(labels)
    dep["latency_p95_ms"] = pd.to_numeric(dep["latency_p95_ms"], errors="coerce")
    dep["latency_p50_ms"] = pd.to_numeric(dep["latency_p50_ms"], errors="coerce")
    yy = np.arange(len(dep))
    measured = dep["status"].eq("measured")
    ax_dep.barh(yy[measured], dep.loc[measured, "latency_p95_ms"], color=COL["blue_l"], edgecolor="white", linewidth=0.7, label="p95 latency")
    ax_dep.scatter(dep.loc[measured, "latency_p50_ms"], yy[measured], color=COL["gold"], edgecolor=COL["ink"], s=24, zorder=4, label="p50 latency")
    if (~measured).any():
        ax_dep.scatter([0.15] * int((~measured).sum()), yy[~measured], marker="X", color=COL["rose"], s=34, label="unsupported")
    ax_dep.set_yticks(yy)
    ax_dep.set_yticklabels(dep["display"])
    ax_dep.invert_yaxis()
    ax_dep.set_title("Runtime reporting", loc="left", pad=4)
    ax_dep.set_xlabel("latency (ms)")
    ax_dep.set_xlim(0, max(7.3, dep["latency_p95_ms"].max(skipna=True) + 0.45))
    clean(ax_dep, grid="x")
    ax_dep.legend(loc="lower right", borderpad=0.2, handlelength=1.0)

    source_csv(main_curve, "fig_acml04a_operating_curve_source.csv")
    source_csv(pol, "fig_acml04b_policy_cost_source.csv")
    source_csv(rank, "fig_acml04c_hard_negative_source.csv")
    source_csv(dep, "fig_acml04d_deployment_source.csv")
    paths = save_figure(fig, "fig_acml04_policy_deployment_v7")
    return {"stem": "fig_acml04_policy_deployment_v7", "paths": paths}


def latex_escape(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    for src, dst in [("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"), ("&", r"\&"), ("#", r"\#")]:
        text = text.replace(src, dst)
    return text


def write_latex_table(df: pd.DataFrame, cols: list[str], headers: list[str], caption: str, label: str, path: Path) -> None:
    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\small",
        rf"\caption{{{caption}}}",
        rf"\label{{{label}}}",
        r"\begin{tabular}{" + "l" * len(cols) + "}",
        r"\toprule",
        " & ".join(headers) + r" \\",
        r"\midrule",
    ]
    for _, row in df.iterrows():
        lines.append(" & ".join(latex_escape(row[c]) for c in cols) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def make_tables() -> list[Path]:
    paths: list[Path] = []
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    rep_table = pd.DataFrame(
        {
            "Representation": summary["variant"].map(VISIBLE_LABELS),
            "Alarm recall": summary["alarm_detected"],
            "False safe": summary["false_alarms"],
            "Hard alarm": summary["p0_detected"].map({"yes": "recovered", "no": "missed"}),
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v7_representation_evidence.tex"
    write_latex_table(
        rep_table,
        ["Representation", "Alarm recall", "False safe", "Hard alarm"],
        ["Representation", "Alarm recall", "False safe", "Hard alarm"],
        "Representation evidence with manuscript-level labels.",
        "tab:acml-v7-representation",
        path,
    )
    paths.append(path)

    policy = read_table("table6_k14_risk_operating_policy.csv")
    pol_table = pd.DataFrame(
        {
            "Policy": policy["policy"].map(POLICY_LABELS),
            "Notify recall": policy["notification_alarm_detected"],
            "False notify": policy["false_notifications"],
            "Stop recall": policy["stop_alarm_detected"],
            "False stop": policy["false_stops"],
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v7_policy_evidence.tex"
    write_latex_table(
        pol_table,
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop"],
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop"],
        "Risk-controlled policy evidence.",
        "tab:acml-v7-policy",
        path,
    )
    paths.append(path)

    manifest = pd.DataFrame({"table": [p.name for p in paths], "path": [str(p.relative_to(ROOT)) for p in paths]})
    manifest_path = TABLE_OUT_DIR / "acml_science_v7_table_manifest.csv"
    manifest.to_csv(manifest_path, index=False)
    paths.append(manifest_path)
    return paths


def write_manifest(figures: list[dict[str, object]]) -> Path:
    rows = []
    for fig in figures:
        for path in fig["paths"]:
            assert isinstance(path, Path)
            rows.append(
                {
                    "figure": fig["stem"],
                    "format": path.suffix.lstrip("."),
                    "path": str(path.relative_to(ROOT)),
                    "source_data_dir": str(SOURCE_DIR.relative_to(ROOT)),
                }
            )
    out = pd.DataFrame(rows)
    path = OUT_DIR / "acml_science_v7_figure_manifest.csv"
    out.to_csv(path, index=False)
    return path


def write_latex_snippet(figures: list[dict[str, object]], tables: list[Path]) -> Path:
    captions = {
        "fig_acml01_study_design_v7": ("fig:acml-study-design", "Study design, data scale, and hard-alarm frame evidence."),
        "fig_acml02_main_evidence_v7": ("fig:acml-main-evidence", "LOAO recovery evidence for saliency-guided event representation."),
        "fig_acml03_ablation_controls_v7": ("fig:acml-ablation-controls", "Representation ablations, semantic controls, and stress boundary."),
        "fig_acml04_policy_deployment_v7": ("fig:acml-policy-deployment", "Risk-controlled operating policy, hard-negative review, and runtime reporting."),
    }
    lines = ["% Auto-generated by scripts/133_make_acml_science_review_figures_v7.py", ""]
    for fig in figures:
        stem = str(fig["stem"])
        label, caption = captions[stem]
        lines.extend(
            [
                r"\begin{figure}[t]",
                r"\centering",
                rf"\includegraphics[width=\linewidth]{{paper/figures/acml_science_v7/{stem}.pdf}}",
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
    path = LATEX_OUT_DIR / "acml_v7_figures_tables_snippets.tex"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_report(figures: list[dict[str, object]], tables: list[Path], manifest: Path, snippet: Path) -> None:
    lines = [
        "# ACML Science-style figure contract v7",
        "",
        "Date: 2026-06-30",
        "",
        "Core conclusion: saliency-guided event representation provides the main LOAO recovery evidence, while semantic controls, stress tests, policy calibration, and deployment reporting define the supported boundary.",
        "",
        "Design changes from v6:",
        "- removed large illustrative scene-style panels;",
        "- reduced empty space through compact 2x2 / 3-panel Science-style layouts;",
        "- made all arrows and plotted lines carry explicit labels or legends;",
        "- kept implementation-count tags out of visible figure text;",
        "- exported source data for every quantitative panel.",
        "",
        "Figures:",
    ]
    for fig in figures:
        lines.append(f"- `{fig['stem']}`: SVG/PDF/PNG/TIFF")
    lines.append("")
    lines.append("Tables:")
    for table in tables:
        lines.append(f"- `{table.relative_to(ROOT)}`")
    lines.extend(
        [
            "",
            f"Figure manifest: `{manifest.relative_to(ROOT)}`",
            f"LaTeX snippet: `{snippet.relative_to(ROOT)}`",
            "",
            "QA note: figure text uses manuscript-level labels; source data retains original implementation identifiers for auditability.",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ensure_dirs()
    apply_style()
    figures = [
        make_fig1_study_design(),
        make_fig2_main_evidence(),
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
