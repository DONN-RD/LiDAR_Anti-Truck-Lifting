from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "reports" / "tables"
OUT_DIR = ROOT / "paper" / "figures" / "acml_data_v5"
SOURCE_DIR = OUT_DIR / "source_data"
TABLE_OUT_DIR = ROOT / "paper" / "tables" / "acml_data_v5"
LATEX_OUT_DIR = ROOT / "paper" / "latex" / "acml_data_v5"
REPORT_PATH = ROOT / "reports" / "acml_data_figure_contract_v5_20260630.md"


VARIANT_ORDER = [
    "fixed_k5",
    "uniform_k5",
    "saliency_k5",
    "saliency_k8",
    "saliency_window_k12",
]

VARIANT_LABELS = {
    "fixed_k5": "Fixed K5",
    "uniform_k5": "Uniform K5",
    "saliency_k5": "Saliency K5",
    "saliency_k8": "Saliency K8",
    "saliency_window_k12": "Window K12",
}

SHORT_LABELS = {
    "fixed_k5": "Fixed\nK5",
    "uniform_k5": "Uniform\nK5",
    "saliency_k5": "Saliency\nK5",
    "saliency_k8": "Saliency\nK8",
    "saliency_window_k12": "Window\nK12",
}

SEMANTIC_ORDER = ["event_only", "human_semantic_aux", "shuffled_semantic_aux"]
SEMANTIC_LABELS = {
    "event_only": "Event only",
    "human_semantic_aux": "Human aux",
    "shuffled_semantic_aux": "Shuffled aux",
}

POLICY_LABELS = {
    "single_default05": "Default 0.50",
    "single_recall1": "Recall-1",
    "single_k5_false_stop": "K5 stop",
    "layered_recall1_notify_k5_stop": "Layered",
    "single_best_ba": "Best BA",
}

COLORS = {
    "ink": "#232323",
    "muted": "#6c7178",
    "grid": "#d8dde3",
    "blue": "#355c9a",
    "teal": "#178f84",
    "green": "#4f8f3a",
    "gold": "#c7932b",
    "red": "#b54a4a",
    "violet": "#7167a8",
    "pale": "#f5f7f9",
    "miss": "#d9a5a2",
    "hit": "#2f7f72",
    "p0": "#2b2b2b",
}

VARIANT_COLORS = {
    "fixed_k5": "#59616d",
    "uniform_k5": "#8b6f3e",
    "saliency_k5": "#4b8ac4",
    "saliency_k8": "#167c72",
    "saliency_window_k12": "#a34f52",
}


def ensure_dirs() -> None:
    for path in [OUT_DIR, SOURCE_DIR, TABLE_OUT_DIR, LATEX_OUT_DIR, REPORT_PATH.parent]:
        path.mkdir(parents=True, exist_ok=True)


def apply_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 7.2,
            "axes.titlesize": 8.2,
            "axes.labelsize": 7.2,
            "xtick.labelsize": 6.6,
            "ytick.labelsize": 6.6,
            "legend.fontsize": 6.3,
            "axes.linewidth": 0.65,
            "xtick.major.width": 0.55,
            "ytick.major.width": 0.55,
            "xtick.major.size": 2.4,
            "ytick.major.size": 2.4,
            "savefig.dpi": 600,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def read_table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLE_DIR / name)


def ratio_num(value: object) -> float:
    if pd.isna(value):
        return math.nan
    text = str(value)
    if "/" in text:
        return float(text.split("/", 1)[0])
    return float(text)


def ratio_den(value: object) -> float:
    if pd.isna(value):
        return math.nan
    text = str(value)
    if "/" in text:
        return float(text.split("/", 1)[1])
    return math.nan


def pct(series: pd.Series | np.ndarray | float) -> pd.Series | np.ndarray | float:
    return 100.0 * series


def source_csv(df: pd.DataFrame, name: str) -> None:
    df.to_csv(SOURCE_DIR / name, index=False)


def clean_axes(ax: plt.Axes, grid_axis: str | None = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=COLORS["ink"], labelcolor=COLORS["ink"], pad=2)
    if grid_axis:
        ax.grid(True, axis=grid_axis, color=COLORS["grid"], linewidth=0.45, alpha=0.75)
        ax.set_axisbelow(True)


def panel_label(ax: plt.Axes, label: str) -> None:
    ax.text(
        -0.08,
        1.045,
        label,
        transform=ax.transAxes,
        fontsize=8.6,
        fontweight="bold",
        color=COLORS["ink"],
        ha="left",
        va="bottom",
    )


def save_figure(fig: plt.Figure, stem: str) -> list[Path]:
    paths: list[Path] = []
    for suffix in ["pdf", "svg", "png", "tiff"]:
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


def ordered(df: pd.DataFrame, column: str, order: list[str]) -> pd.DataFrame:
    rank = {name: idx for idx, name in enumerate(order)}
    out = df.copy()
    out["_rank"] = out[column].map(rank)
    return out.sort_values(["_rank"]).drop(columns=["_rank"])


def downsample_curve(df: pd.DataFrame, n: int = 240) -> pd.DataFrame:
    if len(df) <= n:
        return df.sort_values("safe_false_alarm_rate")
    df = df.sort_values(["safe_false_alarm_rate", "alarm_recall", "threshold"]).reset_index(drop=True)
    idx = np.unique(np.linspace(0, len(df) - 1, n, dtype=int))
    key_idx = []
    changed = df["alarm_recall"].diff().fillna(1).ne(0)
    key_idx.extend(df.index[changed].tolist())
    key_idx.extend(idx.tolist())
    key_idx = np.unique(np.asarray(key_idx, dtype=int))
    return df.iloc[key_idx].sort_values("safe_false_alarm_rate")


def heatmap_binary(
    ax: plt.Axes,
    matrix: np.ndarray,
    row_labels: list[str],
    col_labels: list[str],
    title: str,
    p0_col: int = 0,
) -> None:
    cmap = ListedColormap([COLORS["miss"], COLORS["hit"]])
    norm = BoundaryNorm([-0.5, 0.5, 1.5], cmap.N)
    ax.imshow(matrix, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")
    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_xticklabels(col_labels)
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_yticklabels(row_labels)
    ax.set_title(title, loc="left", pad=4)
    ax.set_xlabel("Held-out alarm fold")
    ax.set_xlim(-0.5, len(col_labels) - 0.5)
    ax.set_ylim(len(row_labels) - 0.5, -0.5)
    ax.set_xticks(np.arange(-0.5, len(col_labels), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(row_labels), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.75)
    ax.tick_params(which="minor", bottom=False, left=False)
    for spine in ax.spines.values():
        spine.set_linewidth(0.55)
        spine.set_color("#c7ccd2")
    ax.axvspan(p0_col - 0.5, p0_col + 0.5, color="white", alpha=0.18, zorder=2)
    ax.add_patch(
        patches.Rectangle(
            (p0_col - 0.5, -0.5),
            1,
            len(row_labels),
            fill=False,
            edgecolor=COLORS["p0"],
            linewidth=1.05,
            zorder=4,
        )
    )


def binary_legend(ax: plt.Axes, ncol: int = 3, loc: str = "upper right") -> None:
    handles = [
        patches.Patch(facecolor=COLORS["hit"], edgecolor="none", label="Detected"),
        patches.Patch(facecolor=COLORS["miss"], edgecolor="none", label="Missed"),
        patches.Patch(facecolor="white", edgecolor=COLORS["p0"], linewidth=0.9, label="P0 fold"),
    ]
    ax.legend(
        handles=handles,
        loc=loc,
        ncol=ncol,
        frameon=False,
        handlelength=1.0,
        columnspacing=1.0,
        borderpad=0.2,
    )


def make_fig1_main_evidence() -> dict[str, list[Path] | str]:
    detail = read_table("table_k12_keyframe_ablation_detail.csv")
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)
    p0_scores = ordered(read_table("table_k12_p0_scores.csv"), "variant", VARIANT_ORDER)

    detail = detail[detail["variant"].isin(VARIANT_ORDER)].copy()
    detail["fold_int"] = detail["fold"].astype(int)
    detail["detected_int"] = detail["heldout_detected"].eq("yes").astype(int)

    row_labels = [VARIANT_LABELS[v] for v in VARIANT_ORDER]
    col_labels = [f"A{i + 1:02d}" for i in range(13)]
    matrix = []
    for variant in VARIANT_ORDER:
        row = (
            detail[detail["variant"].eq(variant)]
            .sort_values("fold_int")
            .set_index("fold_int")["detected_int"]
        )
        matrix.append([int(row.get(i, 0)) for i in range(13)])
    matrix_arr = np.asarray(matrix)

    fig = plt.figure(figsize=(7.2, 5.05), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.08, 1.0], width_ratios=[1.08, 0.92])
    ax_hm = fig.add_subplot(gs[0, :])
    ax_trade = fig.add_subplot(gs[1, 0])
    ax_p0 = fig.add_subplot(gs[1, 1])

    heatmap_binary(ax_hm, matrix_arr, row_labels, col_labels, "LOAO recovery by keyframe representation")
    binary_legend(ax_hm, loc="upper right")
    panel_label(ax_hm, "a")

    for _, row in summary.iterrows():
        variant = row["variant"]
        marker = "D" if variant == "saliency_k8" else "o"
        ax_trade.scatter(
            pct(row["safe_false_alarm_rate"]),
            pct(row["alarm_recall"]),
            s=58 if variant == "saliency_k8" else 38,
            color=VARIANT_COLORS[variant],
            edgecolor=COLORS["ink"] if variant == "saliency_k8" else "white",
            linewidth=0.85,
            marker=marker,
            zorder=3,
            label=VARIANT_LABELS[variant],
        )
    ax_trade.set_title("Recall versus safe false-alarm rate", loc="left", pad=4)
    ax_trade.set_xlabel("Safe false-alarm rate (%)")
    ax_trade.set_ylabel("Alarm recall (%)")
    ax_trade.set_xlim(0, max(6, pct(summary["safe_false_alarm_rate"]).max() + 1.5))
    ax_trade.set_ylim(72, 103)
    ax_trade.set_yticks([75, 85, 95, 100])
    clean_axes(ax_trade)
    ax_trade.legend(
        loc="lower right",
        frameon=False,
        ncol=1,
        handletextpad=0.35,
        borderpad=0.2,
        labelspacing=0.28,
    )
    panel_label(ax_trade, "b")

    x = np.arange(len(VARIANT_ORDER))
    p0_by_variant = p0_scores.set_index("variant")
    summary_by_variant = summary.set_index("variant")
    for idx, variant in enumerate(VARIANT_ORDER):
        score = float(p0_by_variant.loc[variant, "p0_score"])
        recovered = str(summary_by_variant.loc[variant, "p0_detected"]).lower() == "yes"
        ax_p0.scatter(
            idx,
            score,
            s=54,
            marker="o" if recovered else "X",
            color=VARIANT_COLORS[variant],
            edgecolor=COLORS["ink"] if recovered else VARIANT_COLORS[variant],
            linewidth=0.8,
            zorder=4,
        )
        ax_p0.vlines(idx, 0, score, color=VARIANT_COLORS[variant], linewidth=2.4, alpha=0.55)
    ax_p0.axhline(0.5, color=COLORS["muted"], linestyle=(0, (3, 2)), linewidth=0.9)
    ax_p0.set_title("P0 score under the default threshold", loc="left", pad=4)
    ax_p0.set_ylabel("Held-out P0 score")
    ax_p0.set_ylim(0, 1.05)
    ax_p0.set_xlim(-0.55, len(VARIANT_ORDER) - 0.45)
    ax_p0.set_xticks(x)
    ax_p0.set_xticklabels([SHORT_LABELS[v] for v in VARIANT_ORDER])
    clean_axes(ax_p0)
    handles = [
        Line2D([], [], marker="o", linestyle="None", color=COLORS["ink"], label="P0 recovered", markersize=4.8),
        Line2D([], [], marker="X", linestyle="None", color=COLORS["ink"], label="P0 missed", markersize=4.8),
        Line2D([], [], color=COLORS["muted"], linestyle=(0, (3, 2)), label="Default 0.50"),
    ]
    ax_p0.legend(handles=handles, loc="lower right", frameon=False, handlelength=1.6, borderpad=0.2)
    panel_label(ax_p0, "c")

    source_csv(detail, "fig_acml01a_loao_matrix_source.csv")
    source_csv(summary, "fig_acml01b_keyframe_summary_source.csv")
    source_csv(p0_scores, "fig_acml01c_p0_scores_source.csv")
    paths = save_figure(fig, "fig_acml01_main_evidence_v5")
    return {"stem": "fig_acml01_main_evidence_v5", "paths": paths}


def make_fig2_policy() -> dict[str, list[Path] | str]:
    curve = read_table("table_k14_operating_curve.csv")
    recall1 = ordered(read_table("table_k14_recall1_thresholds.csv"), "variant", VARIANT_ORDER)
    policy = read_table("table6_k14_risk_operating_policy.csv")
    hard = read_table("table_k15_hard_negative_top_safe.csv")

    fig = plt.figure(figsize=(7.2, 5.35), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.08, 0.92], height_ratios=[1.05, 1.0])
    ax_curve = fig.add_subplot(gs[0, 0])
    ax_full = fig.add_subplot(gs[0, 1])
    ax_policy = fig.add_subplot(gs[1, 0])
    ax_hard = fig.add_subplot(gs[1, 1])

    for variant in VARIANT_ORDER:
        group = downsample_curve(curve[curve["variant"].eq(variant)])
        lw = 1.65 if variant == "saliency_k8" else 1.0
        alpha = 0.96 if variant == "saliency_k8" else 0.68
        ax_curve.plot(
            pct(group["safe_false_alarm_rate"]),
            pct(group["alarm_recall"]),
            color=VARIANT_COLORS[variant],
            linewidth=lw,
            alpha=alpha,
            label=VARIANT_LABELS[variant],
        )
    sal = recall1[recall1["variant"].eq("saliency_k8")].iloc[0]
    ax_curve.scatter(
        pct(sal["safe_false_alarm_rate"]),
        pct(sal["alarm_recall"]),
        marker="D",
        s=34,
        color=VARIANT_COLORS["saliency_k8"],
        edgecolor=COLORS["ink"],
        linewidth=0.8,
        zorder=5,
    )
    ax_curve.set_title("Low-FAR operating curves", loc="left", pad=4)
    ax_curve.set_xlabel("Safe false-alarm rate (%)")
    ax_curve.set_ylabel("Alarm recall (%)")
    ax_curve.set_xlim(0, 8)
    ax_curve.set_ylim(0, 103)
    ax_curve.set_yticks([0, 25, 50, 75, 100])
    clean_axes(ax_curve)
    ax_curve.legend(loc="lower right", frameon=False, ncol=1, handlelength=1.4, borderpad=0.2)
    panel_label(ax_curve, "a")

    recall1 = recall1.assign(false_alarm_count=recall1["false_alarms"].map(ratio_num))
    recall1_sorted = recall1.sort_values("safe_false_alarm_rate", ascending=True)
    y = np.arange(len(recall1_sorted))
    ax_full.barh(
        y,
        pct(recall1_sorted["safe_false_alarm_rate"]),
        height=0.54,
        color=[VARIANT_COLORS[v] for v in recall1_sorted["variant"]],
        alpha=0.92,
        edgecolor="white",
        linewidth=0.6,
        label="Recall=100% point",
    )
    ax_full.set_yticks(y)
    ax_full.set_yticklabels([VARIANT_LABELS[v] for v in recall1_sorted["variant"]])
    ax_full.invert_yaxis()
    ax_full.set_title("Cost of full recall", loc="left", pad=4)
    ax_full.set_xlabel("Safe false-alarm rate (%)")
    ax_full.set_xlim(0, max(55, pct(recall1_sorted["safe_false_alarm_rate"]).max() + 2))
    clean_axes(ax_full, grid_axis="x")
    ax_full.legend(loc="upper right", frameon=False, handlelength=1.1, borderpad=0.2)
    panel_label(ax_full, "b")

    single_mask = ~policy["policy"].eq("layered_recall1_notify_k5_stop")
    single = policy[single_mask].copy()
    layered = policy[policy["policy"].eq("layered_recall1_notify_k5_stop")].iloc[0]
    ax_policy.scatter(
        single["false_notifications"].map(ratio_num),
        pct(single["notification_recall"]),
        s=25,
        color="#aeb5bf",
        edgecolor="white",
        linewidth=0.55,
        label="single threshold",
        zorder=2,
    )
    notify_x = ratio_num(layered["false_notifications"])
    stop_x = ratio_num(layered["false_stops"])
    notify_y = pct(layered["notification_recall"])
    stop_y = pct(layered["stop_recall"])
    ax_policy.plot([notify_x, stop_x], [notify_y, stop_y], color=COLORS["muted"], linewidth=0.9, zorder=1)
    ax_policy.scatter(
        notify_x,
        notify_y,
        s=48,
        color=COLORS["blue"],
        edgecolor=COLORS["ink"],
        linewidth=0.75,
        marker="o",
        label="layered notify",
        zorder=4,
    )
    ax_policy.scatter(
        stop_x,
        stop_y,
        s=48,
        color=COLORS["red"],
        edgecolor=COLORS["ink"],
        linewidth=0.75,
        marker="s",
        label="layered stop",
        zorder=4,
    )
    ax_policy.set_title("Policy trade-off for saliency K8", loc="left", pad=4)
    ax_policy.set_xlabel("False safe events")
    ax_policy.set_ylabel("Alarm recall (%)")
    ax_policy.set_xlim(7.2, policy["false_notifications"].map(ratio_num).max() + 1.6)
    ax_policy.set_ylim(78, 103)
    ax_policy.set_yticks([80, 90, 100])
    clean_axes(ax_policy)
    ax_policy.legend(loc="lower right", frameon=False, handlelength=1.0, borderpad=0.2)
    panel_label(ax_policy, "c")

    hard_rank = hard.sort_values("max_score", ascending=False).reset_index(drop=True).copy()
    hard_rank["rank"] = np.arange(1, len(hard_rank) + 1)
    ax_hard.plot(
        hard_rank["rank"],
        hard_rank["max_score"].astype(float),
        color="#939ba7",
        linewidth=1.05,
        marker="o",
        markersize=2.3,
        markerfacecolor="#c6cbd3",
        markeredgecolor="white",
        markeredgewidth=0.35,
        label="top-50 safe scores",
    )
    ax_hard.axhline(layered["notify_threshold"], color=COLORS["blue"], linewidth=1.2, label="notify threshold")
    ax_hard.axhline(layered["stop_threshold"], color=COLORS["red"], linewidth=1.2, linestyle=(0, (3, 2)), label="stop threshold")
    ax_hard.set_title("Hard-negative score boundary", loc="left", pad=4)
    ax_hard.set_xlabel("Hard-negative rank")
    ax_hard.set_ylabel("Safe event max score")
    ax_hard.set_xlim(1, len(hard_rank))
    ax_hard.set_ylim(max(0, hard_rank["max_score"].min() - 0.04), 1.01)
    clean_axes(ax_hard)
    ax_hard.legend(loc="center right", frameon=False, handlelength=1.4, borderpad=0.2)
    panel_label(ax_hard, "d")

    source_csv(curve, "fig_acml02a_operating_curves_source.csv")
    source_csv(recall1, "fig_acml02b_recall1_thresholds_source.csv")
    source_csv(policy, "fig_acml02c_policy_source.csv")
    source_csv(hard, "fig_acml02d_hard_negative_source.csv")
    paths = save_figure(fig, "fig_acml02_operating_policy_v5")
    return {"stem": "fig_acml02_operating_policy_v5", "paths": paths}


def robustness_single_axis(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df["policy"].eq("recall1")].copy()
    baseline = df[
        df["range_noise_std"].eq(0)
        & df["beam_dropout_rate"].eq(0)
        & df["frame_dropout_rate"].eq(0)
    ].copy()
    baseline["stress_type"] = "Baseline"
    baseline["stress_level"] = 0.0

    range_rows = df[
        df["range_noise_std"].gt(0)
        & df["beam_dropout_rate"].eq(0)
        & df["frame_dropout_rate"].eq(0)
    ].copy()
    range_rows["stress_type"] = "Range noise"
    range_rows["stress_level"] = range_rows["range_noise_std"]

    beam_rows = df[
        df["range_noise_std"].eq(0)
        & df["beam_dropout_rate"].gt(0)
        & df["frame_dropout_rate"].eq(0)
    ].copy()
    beam_rows["stress_type"] = "Beam dropout"
    beam_rows["stress_level"] = beam_rows["beam_dropout_rate"]

    frame_rows = df[
        df["range_noise_std"].eq(0)
        & df["beam_dropout_rate"].eq(0)
        & df["frame_dropout_rate"].gt(0)
    ].copy()
    frame_rows["stress_type"] = "Frame dropout"
    frame_rows["stress_level"] = frame_rows["frame_dropout_rate"]

    out = pd.concat([baseline, range_rows, beam_rows, frame_rows], ignore_index=True)
    return out.sort_values(["stress_type", "stress_level"])


def make_fig3_controls_limits() -> dict[str, list[Path] | str]:
    semantic = read_table("table_k13_semantic_aux_alarm_by_alarm.csv")
    few_seed = read_table("table_k16_fewshot_by_seed.csv")
    few_summary = read_table("table_k16_fewshot_summary.csv")
    robust = robustness_single_axis(read_table("table7_k15_robustness.csv"))
    deploy = read_table("table9_k17_deployment.csv")

    fig = plt.figure(figsize=(7.2, 5.35), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 0.95], height_ratios=[1.0, 1.0])
    ax_sem = fig.add_subplot(gs[0, 0])
    ax_few = fig.add_subplot(gs[0, 1])
    ax_rob = fig.add_subplot(gs[1, 0])
    ax_dep = fig.add_subplot(gs[1, 1])

    semantic = semantic[semantic["semantic_variant"].isin(SEMANTIC_ORDER)].copy()
    semantic["fold_int"] = semantic["fold"].astype(int)
    semantic["detected_int"] = semantic["detected"].eq("yes").astype(int)
    sem_matrix = []
    for variant in SEMANTIC_ORDER:
        row = (
            semantic[semantic["semantic_variant"].eq(variant)]
            .sort_values("fold_int")
            .set_index("fold_int")["detected_int"]
        )
        sem_matrix.append([int(row.get(i, 0)) for i in range(13)])
    heatmap_binary(
        ax_sem,
        np.asarray(sem_matrix),
        [SEMANTIC_LABELS[v] for v in SEMANTIC_ORDER],
        [f"A{i + 1:02d}" for i in range(13)],
        "Semantic-control LOAO matrix",
    )
    binary_legend(ax_sem, loc="lower right")
    panel_label(ax_sem, "a")

    few_seed = few_seed.sort_values(["alarm_shots", "seed"]).copy()
    for seed, group in few_seed.groupby("seed"):
        ax_few.scatter(
            group["alarm_shots"],
            pct(group["alarm_recall"]),
            s=24,
            color="#aeb5bf",
            edgecolor="white",
            linewidth=0.45,
            alpha=0.95,
            label="seed runs" if seed == few_seed["seed"].min() else None,
            zorder=3,
        )
    few_summary = few_summary.sort_values("alarm_shots").copy()
    ax_few.errorbar(
        few_summary["alarm_shots"],
        pct(few_summary["alarm_recall_mean"]),
        yerr=pct(few_summary["alarm_recall_std"].fillna(0)),
        color=COLORS["teal"],
        marker="o",
        markersize=4.0,
        linewidth=1.35,
        elinewidth=0.75,
        capsize=2.2,
        label="mean +/- SD",
        zorder=4,
    )
    ax_few.set_title("Few-shot recall by seed", loc="left", pad=4)
    ax_few.set_xlabel("Training alarm shots")
    ax_few.set_ylabel("Alarm recall (%)")
    ax_few.set_xticks(sorted(few_seed["alarm_shots"].unique()))
    ax_few.set_ylim(-2, 105)
    clean_axes(ax_few)
    ax_few.legend(loc="lower right", frameon=False, handlelength=1.4, borderpad=0.2)
    panel_label(ax_few, "b")

    stress_colors = {
        "Baseline": COLORS["ink"],
        "Range noise": COLORS["blue"],
        "Beam dropout": COLORS["gold"],
        "Frame dropout": COLORS["red"],
    }
    for stress, group in robust.groupby("stress_type"):
        label = stress
        if stress == "Baseline":
            ax_rob.scatter(
                pct(group["safe_false_alarm_rate_mean"]),
                pct(group["alarm_recall_mean"]),
                s=44,
                color=stress_colors[stress],
                edgecolor="white",
                linewidth=0.6,
                marker="D",
                label=label,
                zorder=5,
            )
            continue
        ax_rob.plot(
            pct(group["safe_false_alarm_rate_mean"]),
            pct(group["alarm_recall_mean"]),
            color=stress_colors[stress],
            marker="o",
            markersize=3.4,
            linewidth=1.15,
            label=label,
        )
    ax_rob.set_title("Single-axis stress response", loc="left", pad=4)
    ax_rob.set_xlabel("Safe false-alarm rate (%)")
    ax_rob.set_ylabel("Alarm recall (%)")
    ax_rob.set_xlim(0, max(8, pct(robust["safe_false_alarm_rate_mean"]).max() + 1.0))
    ax_rob.set_ylim(35, 103)
    ax_rob.set_yticks([40, 60, 80, 100])
    clean_axes(ax_rob)
    ax_rob.legend(loc="lower left", frameon=False, ncol=2, handlelength=1.2, borderpad=0.2)
    panel_label(ax_rob, "c")

    deploy_plot = deploy[deploy["status"].isin(["measured", "unsupported"])].copy()
    label_map = {
        "pytorch_fp32": "PyTorch\nFP32",
        "onnx_fp32": "ONNX\nFP32",
        "onnx_fp16": "ONNX\nFP16",
        "onnx_int8_qlinear": "ONNX\nINT8",
    }
    deploy_plot["display"] = deploy_plot["artifact"].map(label_map)
    deploy_plot["latency_p50_ms"] = pd.to_numeric(deploy_plot["latency_p50_ms"], errors="coerce")
    deploy_plot["latency_p95_ms"] = pd.to_numeric(deploy_plot["latency_p95_ms"], errors="coerce")
    y = np.arange(len(deploy_plot))
    measured = deploy_plot["status"].eq("measured")
    ax_dep.barh(
        y[measured],
        deploy_plot.loc[measured, "latency_p95_ms"],
        height=0.52,
        color=COLORS["blue"],
        alpha=0.82,
        label="p95 latency",
    )
    ax_dep.scatter(
        deploy_plot.loc[measured, "latency_p50_ms"],
        y[measured],
        s=24,
        color=COLORS["gold"],
        edgecolor=COLORS["ink"],
        linewidth=0.55,
        label="p50 latency",
        zorder=4,
    )
    unsupported_y = y[~measured]
    if len(unsupported_y):
        ax_dep.scatter(
            [0.15] * len(unsupported_y),
            unsupported_y,
            marker="X",
            s=35,
            color=COLORS["red"],
            label="unsupported",
            zorder=5,
        )
    ax_dep.set_yticks(y)
    ax_dep.set_yticklabels(deploy_plot["display"])
    ax_dep.invert_yaxis()
    ax_dep.set_title("Deployment runtime boundary", loc="left", pad=4)
    ax_dep.set_xlabel("Latency (ms)")
    ax_dep.set_xlim(0, max(7.5, deploy_plot["latency_p95_ms"].max(skipna=True) + 0.7))
    clean_axes(ax_dep, grid_axis="x")
    ax_dep.legend(loc="lower right", frameon=False, handlelength=1.2, borderpad=0.2)
    panel_label(ax_dep, "d")

    source_csv(semantic, "fig_acml03a_semantic_control_source.csv")
    source_csv(few_seed, "fig_acml03b_fewshot_seed_source.csv")
    source_csv(robust, "fig_acml03c_robustness_single_axis_source.csv")
    source_csv(deploy, "fig_acml03d_deployment_source.csv")
    paths = save_figure(fig, "fig_acml03_controls_limits_v5")
    return {"stem": "fig_acml03_controls_limits_v5", "paths": paths}


def latex_escape(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    repl = {
        "\\": r"\textbackslash{}",
        "_": r"\_",
        "%": r"\%",
        "&": r"\&",
        "#": r"\#",
    }
    for src, dst in repl.items():
        text = text.replace(src, dst)
    return text


def write_latex_table(df: pd.DataFrame, columns: list[str], headers: list[str], caption: str, label: str, path: Path) -> None:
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
            "Variant": key["variant"].map(VARIANT_LABELS),
            "K": key["keyframes"].astype(str),
            "LOAO recall": key["alarm_detected"],
            "False safe events": key["false_alarms"],
            "P0 recovered": key["p0_detected"].map({"yes": "yes", "no": "no"}),
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v5_keyframe_evidence.tex"
    write_latex_table(
        key_table,
        ["Variant", "K", "LOAO recall", "False safe events", "P0 recovered"],
        ["Variant", "K", "LOAO recall", "False safe", "P0"],
        "Keyframe ablation evidence used in Fig.~\\ref{fig:acml-main-evidence}.",
        "tab:acml-v5-keyframe-evidence",
        path,
    )
    paths.append(path)

    pol = read_table("table6_k14_risk_operating_policy.csv")
    pol_table = pd.DataFrame(
        {
            "Policy": pol["policy"].map(POLICY_LABELS),
            "Notify recall": pol["notification_alarm_detected"],
            "False notify": pol["false_notifications"],
            "Stop recall": pol["stop_alarm_detected"],
            "False stop": pol["false_stops"],
            "Unknown": pol["unknown_alarm_count"].astype(str) + " alarm / " + pol["unknown_safe_count"].astype(str) + " safe",
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v5_policy_evidence.tex"
    write_latex_table(
        pol_table,
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop", "Unknown"],
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop", "Unknown"],
        "Operating-policy evidence used in Fig.~\\ref{fig:acml-operating-policy}.",
        "tab:acml-v5-policy-evidence",
        path,
    )
    paths.append(path)

    sem = read_table("table_k13_semantic_aux_ablation_summary.csv")
    sem_table = pd.DataFrame(
        {
            "Control": sem["semantic_variant"].map(SEMANTIC_LABELS),
            "LOAO recall": sem["alarm_detected"],
            "False safe events": sem["false_alarms"],
            "P0 recovered": sem["p0_detected"],
        }
    )
    path = TABLE_OUT_DIR / "table_acml_v5_controls_evidence.tex"
    write_latex_table(
        sem_table,
        ["Control", "LOAO recall", "False safe events", "P0 recovered"],
        ["Control", "LOAO recall", "False safe", "P0"],
        "Semantic-control evidence used in Fig.~\\ref{fig:acml-controls-limits}.",
        "tab:acml-v5-controls-evidence",
        path,
    )
    paths.append(path)

    manifest = pd.DataFrame(
        {
            "table": [p.name for p in paths],
            "path": [str(p.relative_to(ROOT)) for p in paths],
        }
    )
    manifest_path = TABLE_OUT_DIR / "acml_data_v5_table_manifest.csv"
    manifest.to_csv(manifest_path, index=False)
    paths.append(manifest_path)
    return paths


def write_latex_snippet(figures: list[dict[str, list[Path] | str]], tables: list[Path]) -> Path:
    figure_labels = {
        "fig_acml01_main_evidence_v5": ("fig:acml-main-evidence", "LOAO keyframe-ablation evidence and P0 recovery."),
        "fig_acml02_operating_policy_v5": ("fig:acml-operating-policy", "Operating-threshold and policy evidence for saliency K8."),
        "fig_acml03_controls_limits_v5": ("fig:acml-controls-limits", "Controls, robustness limits, few-shot behavior, and deployment boundary."),
    }
    lines = ["% Auto-generated by scripts/131_make_acml_data_figures_v5.py", ""]
    for fig in figures:
        stem = str(fig["stem"])
        label, caption = figure_labels[stem]
        lines.extend(
            [
                r"\begin{figure}[t]",
                r"\centering",
                rf"\includegraphics[width=\linewidth]{{paper/figures/acml_data_v5/{stem}.pdf}}",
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
    path = LATEX_OUT_DIR / "acml_v5_figures_tables_snippets.tex"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_manifest(figures: list[dict[str, list[Path] | str]]) -> Path:
    rows = []
    for fig in figures:
        stem = str(fig["stem"])
        for path in fig["paths"]:
            assert isinstance(path, Path)
            rows.append(
                {
                    "figure": stem,
                    "format": path.suffix.lstrip("."),
                    "path": str(path.relative_to(ROOT)),
                    "source_data_dir": str(SOURCE_DIR.relative_to(ROOT)),
                }
            )
    manifest = pd.DataFrame(rows)
    manifest_path = OUT_DIR / "acml_data_v5_figure_manifest.csv"
    manifest.to_csv(manifest_path, index=False)
    return manifest_path


def write_report(figures: list[dict[str, list[Path] | str]], tables: list[Path], manifest_path: Path, snippet_path: Path) -> None:
    lines = [
        "# ACML v5 data-first figure contract",
        "",
        "Date: 2026-06-30",
        "",
        "This version removes the previous icon-heavy/flowchart-style main figures and uses only table-backed panels.",
        "Each panel has an exported source-data CSV and categorical encodings are accompanied by legends.",
        "",
        "## Main figures",
    ]
    for fig in figures:
        stem = str(fig["stem"])
        paths = ", ".join(sorted({p.suffix.lstrip(".") for p in fig["paths"] if isinstance(p, Path)}))
        lines.append(f"- `{stem}`: formats {paths}; source data in `{SOURCE_DIR.relative_to(ROOT)}`.")
    lines.extend(
        [
            "",
            "## Tables",
        ]
    )
    for table in tables:
        lines.append(f"- `{table.relative_to(ROOT)}`")
    lines.extend(
        [
            "",
            "## Manifest and LaTeX",
            f"- Figure manifest: `{manifest_path.relative_to(ROOT)}`",
            f"- LaTeX snippet: `{snippet_path.relative_to(ROOT)}`",
            "",
            "## Scope boundary",
            "- The main-text figure set emphasizes LOAO recovery, P0 recovery, threshold trade-offs, controls, stress limits, and deployment latency.",
            "- Claim-boundary prose and method-flow exposition should be carried by tables, captions, or supplementary material rather than large text blocks inside the main figures.",
        ]
    )
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ensure_dirs()
    apply_style()
    figures = [
        make_fig1_main_evidence(),
        make_fig2_policy(),
        make_fig3_controls_limits(),
    ]
    tables = make_tables()
    manifest_path = write_manifest(figures)
    snippet_path = write_latex_snippet(figures, tables)
    write_report(figures, tables, manifest_path, snippet_path)
    print(f"Wrote figures to {OUT_DIR}")
    print(f"Wrote source data to {SOURCE_DIR}")
    print(f"Wrote tables to {TABLE_OUT_DIR}")
    print(f"Wrote report to {REPORT_PATH}")


if __name__ == "__main__":
    main()
