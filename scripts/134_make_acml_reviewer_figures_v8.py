from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import patches
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.lines import Line2D


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "reports" / "tables"
OUT_DIR = ROOT / "paper" / "figures" / "acml_reviewer_v8"
SOURCE_DIR = OUT_DIR / "source_data"
TABLE_OUT_DIR = ROOT / "paper" / "tables" / "acml_reviewer_v8"
LATEX_OUT_DIR = ROOT / "paper" / "latex" / "acml_reviewer_v8"
REPORT_PATH = ROOT / "reports" / "acml_reviewer_figure_contract_v8_20260630.md"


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
    "blue": "#1f5aa6",
    "blue_l": "#9bb7d4",
    "teal": "#1f5aa6",
    "teal_l": "#c7d8eb",
    "rose": "#b85c5c",
    "rose_l": "#e0b2ad",
    "gold": "#bd8730",
    "gold_l": "#ead7aa",
    "violet": "#7567b1",
    "violet_l": "#d7d1ea",
    "gray": "#8d949d",
    "gray_l": "#c8ced5",
    "miss": "#d9aaa6",
    "hit": "#1f5aa6",
}

SEMANTIC_COLORS = {
    "container": "#2b6ea6",
    "chassis": "#d98a2b",
    "wheel": "#7b61b5",
    "ground": "#5d6670",
    "gap": "#c74343",
    "noise": "#8a8f96",
    "unknown": "#8b6a5e",
}

VARIANT_COLORS = {
    "fixed_k5": "#7a828c",
    "uniform_k5": "#a58c52",
    "saliency_k5": "#6ba0cc",
    "saliency_k8": "#1f5aa6",
    "saliency_window_k12": "#b96a70",
}

MAX_RANGE_M = 61.0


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
    text_kwargs = dict(ha="left", va="bottom", fontsize=8.5, fontweight="bold", color=COL["ink"])
    if hasattr(ax, "text2D"):
        ax.text2D(x, y, label, transform=ax.transAxes, **text_kwargs)
    else:
        ax.text(x, y, label, transform=ax.transAxes, **text_kwargs)


def panel_heading(ax: plt.Axes, label: str, title: str, label_x: float = -0.12, title_x: float = 0.0, y: float = 1.06) -> None:
    panel(ax, label, x=label_x, y=y)
    ax.text(
        title_x,
        y,
        title,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=7.8,
        fontweight="normal",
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


def measure_arrow(ax: plt.Axes, xy0: tuple[float, float], xy1: tuple[float, float], label: str, color: str) -> None:
    ax.annotate(
        "",
        xy=xy1,
        xytext=xy0,
        arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0, mutation_scale=8),
    )
    if label:
        ax.text(
            (xy0[0] + xy1[0]) / 2,
            (xy0[1] + xy1[1]) / 2,
            label,
            ha="center",
            va="center",
            fontsize=6.4,
            color=color,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.08", fc="white", ec="none", alpha=0.82),
        )


def draw_truck(ax: plt.Axes, x: float, y: float, scale: float = 1.0) -> None:
    body = patches.Rectangle((x, y), 2.15 * scale, 0.42 * scale, facecolor="#cfd7dc", edgecolor="#5d6a71", lw=0.8)
    cab = patches.Polygon(
        [
            (x + 2.15 * scale, y),
            (x + 2.72 * scale, y),
            (x + 2.52 * scale, y + 0.42 * scale),
            (x + 2.15 * scale, y + 0.42 * scale),
        ],
        closed=True,
        facecolor="#d8e0e4",
        edgecolor="#5d6a71",
        lw=0.8,
    )
    ax.add_patch(body)
    ax.add_patch(cab)
    for wx in [x + 0.55 * scale, x + 1.85 * scale]:
        ax.add_patch(patches.Circle((wx, y - 0.05 * scale), 0.22 * scale, facecolor=COL["ink"], edgecolor="white", lw=0.5))


def draw_lidar(ax: plt.Axes, x: float, y: float, scale: float = 1.0) -> None:
    ax.add_patch(patches.Circle((x, y + 0.36 * scale), 0.18 * scale, facecolor=COL["blue"], edgecolor="white", lw=0.5))
    ax.add_patch(patches.Rectangle((x - 0.05 * scale, y), 0.10 * scale, 0.34 * scale, facecolor=COL["blue"], edgecolor="none"))
    ax.text(x - 0.18 * scale, y - 0.22 * scale, "single-line\nLiDAR", fontsize=5.6, ha="center", va="top", color=COL["ink"], linespacing=0.95)


def draw_container(ax: plt.Axes, x: float, y: float, w: float, h: float) -> None:
    ax.add_patch(patches.Rectangle((x, y), w, h, facecolor="#dbe8f5", edgecolor=COL["blue"], lw=1.1))
    for frac in [0.25, 0.50, 0.75]:
        ax.plot([x + w * frac, x + w * frac], [y + 0.07 * h, y + h - 0.07 * h], color=COL["blue"], lw=0.65)
    ax.text(x + w / 2, y + h / 2, "lifted\ncontainer", fontsize=6.1, ha="center", va="center", color="#173b63", fontweight="bold", linespacing=0.9)


def draw_keyframe_strip(ax: plt.Axes, x: float, y: float, scale: float = 1.0) -> None:
    heights = [500, 650, 800]
    for i, height in enumerate(heights):
        x0 = x + i * 0.88 * scale
        draw_truck(ax, x0, y, scale=0.22 * scale)
        cx = x0 + 0.01 * scale
        cy = y + (0.50 + 0.12 * i) * scale
        cw = 0.50 * scale
        ch = 0.13 * scale
        ax.add_patch(patches.Rectangle((cx, cy), cw, ch, facecolor="#dbe8f5", edgecolor=COL["blue"], lw=0.9))
        for frac in [0.25, 0.50, 0.75]:
            ax.plot([cx + cw * frac, cx + cw * frac], [cy, cy + ch], color=COL["blue"], lw=0.45)
        gauge_x = cx + cw + 0.15 * scale
        gauge_y0 = y + 0.32 * scale
        gauge_y1 = cy + ch
        cap = 0.045 * scale
        ax.plot([gauge_x, gauge_x], [gauge_y0, gauge_y1], color=COL["gold"], lw=0.95)
        ax.plot([gauge_x - cap, gauge_x + cap], [gauge_y0, gauge_y0], color=COL["gold"], lw=0.95)
        ax.plot([gauge_x - cap, gauge_x + cap], [gauge_y1, gauge_y1], color=COL["gold"], lw=0.95)
        ax.text(x0 + 0.27 * scale, y - 0.24 * scale, f"{height} mm", fontsize=5.5, ha="center", va="top", fontweight="bold", color=COL["ink"])


def draw_geometry_panel(ax: plt.Axes) -> None:
    ax.set_axis_off()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.45)
    panel_heading(ax, "a", "Single-line LiDAR geometry and event evidence", label_x=-0.02, title_x=0.02, y=0.98)

    road_y = 0.48
    truck_x, truck_y, truck_scale = 2.35, 0.58, 1.34
    truck_deck_y = truck_y + 0.42 * truck_scale
    container_x, container_bottom_y, container_w, container_h = 2.62, 2.28, 2.50, 0.58
    container_top_y = container_bottom_y + container_h

    ax.plot([0.25, 6.85], [road_y, road_y], color="#ccd2d6", lw=1.0)
    draw_lidar(ax, 0.78, 0.62, 1.0)
    draw_truck(ax, truck_x, truck_y, truck_scale)
    draw_container(ax, container_x, container_bottom_y, container_w, container_h)
    ax.plot([4.36, 4.36], [0.45, 3.58], color="#c6ccd2", lw=1.0, ls=(0, (3, 2)))
    ax.text(4.50, 3.54, "scan plane", fontsize=5.9, color=COL["muted"], ha="left", va="bottom")

    origin = np.array([0.78, 0.98])
    beam_targets = [(2.66, 2.31), (4.32, 2.60), (5.12, 2.82), (3.45, 0.98), (1.42, 1.25)]
    for tx, ty in beam_targets:
        ax.plot([origin[0], tx], [origin[1], ty], color="#2f73bf", lw=0.85, alpha=0.92, zorder=0.6)
    for ang in np.linspace(-24, 24, 5):
        ax.plot([origin[0], origin[0] + 0.55 * np.cos(np.deg2rad(ang))], [origin[1], origin[1] + 0.55 * np.sin(np.deg2rad(ang))], color="#2f73bf", lw=0.65, ls=(0, (2, 1)), alpha=0.9, zorder=0.6)

    ax.plot([5.02, 5.36], [truck_deck_y, truck_deck_y], color=COL["gold_l"], lw=0.65, ls=(0, (2, 1)))
    ax.plot([5.02, 5.36], [container_bottom_y, container_bottom_y], color=COL["gold_l"], lw=0.65, ls=(0, (2, 1)))
    ax.plot([6.12, 6.44], [road_y, road_y], color=COL["violet_l"], lw=0.65, ls=(0, (2, 1)))
    ax.plot([6.12, 6.44], [container_top_y, container_top_y], color=COL["violet_l"], lw=0.65, ls=(0, (2, 1)))
    measure_arrow(ax, (6.44, road_y), (6.44, container_top_y), "lift", COL["violet"])
    measure_arrow(ax, (5.36, truck_deck_y), (5.36, container_bottom_y), "gap", COL["gold"])
    measure_arrow(ax, (4.38, 0.23), (6.28, 0.23), "side distance / drift", "#5d6a71")
    ax.text(3.66, 0.88, "truck chassis", fontsize=6.0, ha="center", va="center", color=COL["ink"])

    draw_keyframe_strip(ax, 7.12, 3.10, 1.0)
    flow_cx = 8.30
    feature_w = 2.30
    box(ax, flow_cx - feature_w / 2, 1.86, feature_w, 0.54, "gap and lift features\nseparate safe/risk states", "#f7f8f8", "#ccd2d6")
    small_w = 0.92
    small_gap = 0.32
    seed_x = flow_cx - small_gap / 2 - small_w
    key_x = flow_cx + small_gap / 2
    box(ax, seed_x, 0.78, small_w, 0.44, "seed vote", "#edf4fb", "#6ba0cc")
    box(ax, key_x, 0.78, small_w, 0.44, "keyframes", "#fbf3df", COL["gold"])
    arrow(ax, seed_x + small_w + 0.04, 1.00, key_x - 0.04, 1.00, None)
    policy_w = 1.82
    box(ax, flow_cx - policy_w / 2, 0.23, policy_w, 0.40, "four-state policy", "#eef3fb", COL["blue"], weight="bold")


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


def read_jsonl_rows(path: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def tensor_path_for_event(event_id: str) -> Path:
    class_name, event_name = event_id.split(":", 1)
    matches = sorted((ROOT / "processed" / "atl_tensors").glob(f"{class_name}_{event_name}_*.npz"))
    if not matches:
        raise FileNotFoundError(f"No tensor found for event {event_id}")
    return matches[0]


def semantic_labels_for_task(task: dict[str, object], n: int = 720) -> np.ndarray:
    labels = np.full(n, "unknown", dtype=object)
    for span in task.get("gold_labels", []):
        start = int(span.get("start_beam_idx", 0))
        end = int(span.get("end_beam_idx", start))
        label = str(span.get("label", "unknown"))
        labels[max(0, start) : min(n, end + 1)] = label
    return labels


def ranges_for_task(task: dict[str, object]) -> tuple[np.ndarray, np.ndarray]:
    path = tensor_path_for_event(str(task["event_id"]))
    source_idx = int(task.get("source_frame_idx", task.get("keyframe_idx", 0)))
    with np.load(path, allow_pickle=True) as data:
        x = np.asarray(data["x"], dtype=np.float32)
        angle_bins = np.asarray(data["angle_bins"])
    source_idx = max(0, min(source_idx, x.shape[0] - 1))
    ranges = x[source_idx] * MAX_RANGE_M
    if angle_bins.size >= 3:
        start = float(angle_bins[0]) / 100.0
        step = float(angle_bins[1]) / 100.0
        angles = start + step * np.arange(ranges.size)
    else:
        angles = np.linspace(0, 179.75, ranges.size)
    return ranges, angles


def semantic_profile_source(task: dict[str, object]) -> pd.DataFrame:
    ranges, angles = ranges_for_task(task)
    labels = semantic_labels_for_task(task, len(ranges))
    return pd.DataFrame(
        {
            "event_id": str(task["event_id"]),
            "keyframe_idx": int(task["keyframe_idx"]),
            "source_frame_idx": int(task.get("source_frame_idx", task["keyframe_idx"])),
            "beam_idx": np.arange(len(ranges)),
            "angle_deg": angles,
            "range_m": ranges,
            "semantic_label": labels,
        }
    )


def plot_semantic_profile(ax: plt.Axes, task: dict[str, object]) -> pd.DataFrame:
    prof = semantic_profile_source(task)
    for label, group in prof.groupby("semantic_label", sort=False):
        ax.scatter(group["beam_idx"], group["range_m"], s=3.0, color=SEMANTIC_COLORS.get(label, COL["gray"]), linewidth=0, label=label, alpha=0.96)
    ax.set_xlim(0, 719)
    ax.set_ylim(0, max(6.0, min(9.0, float(prof["range_m"].quantile(0.995)) + 0.4)))
    ax.set_xlabel("beam index")
    ax.set_ylabel("range (m)")
    ax.set_title("Human-confirmed semantic beam profile", loc="left", pad=4)
    clean(ax, grid="both")
    handles = [Line2D([], [], marker="o", lw=0, markersize=3.8, color=color, label=label) for label, color in SEMANTIC_COLORS.items()]
    ax.legend(handles=handles, ncol=4, loc="upper center", bbox_to_anchor=(0.50, 0.995), borderpad=0.1, columnspacing=0.8, handletextpad=0.3)
    return prof


def plot_semantic_stack(ax: plt.Axes, tasks: list[dict[str, object]]) -> pd.DataFrame:
    rows = []
    for task in tasks:
        prof = semantic_profile_source(task)
        prof = prof[prof["range_m"].between(0.05, 8.0)].copy()
        theta = np.deg2rad(prof["angle_deg"].to_numpy())
        prof["x_m"] = prof["range_m"].to_numpy() * np.cos(theta)
        prof["z_m"] = prof["range_m"].to_numpy() * np.sin(theta)
        prof["keyframe_axis"] = int(task["keyframe_idx"])
        rows.append(prof)
        for label, group in prof.groupby("semantic_label", sort=False):
            sample = group.iloc[:: max(1, len(group) // 120)]
            ax.scatter(
                sample["x_m"],
                np.full(len(sample), int(task["keyframe_idx"])),
                sample["z_m"],
                s=3,
                color=SEMANTIC_COLORS.get(label, COL["gray"]),
                alpha=0.82,
                depthshade=False,
            )
    ax.view_init(elev=18, azim=-64)
    ax.set_xlabel("scan x (m)", labelpad=-4)
    ax.set_ylabel("keyframe", labelpad=-5)
    ax.set_zlabel("height/range (m)", labelpad=-3)
    ax.set_title("Keyframe stack view", loc="left", pad=0)
    ax.grid(False)
    ax.xaxis.pane.set_visible(False)
    ax.yaxis.pane.set_visible(False)
    ax.zaxis.pane.set_visible(False)
    ax.tick_params(labelsize=5.4, pad=-2)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def make_fig1_study_design() -> dict[str, object]:
    dataset = read_table("table1_dataset_updated.csv")
    p0_idx = read_table("table_k12_p0_keyframe_indices.csv")
    summary = ordered(read_table("table4_k12_keyframe_ablation.csv"), "variant", VARIANT_ORDER)

    sal_row = p0_idx[p0_idx["variant"].eq("saliency_k8")].iloc[0]
    fixed_row = p0_idx[p0_idx["variant"].eq("fixed_k5")].iloc[0]
    sal_sel = [int(x) for x in str(sal_row["selected_indices"]).split(";") if x.strip()]
    fixed_sel = [int(x) for x in str(fixed_row["selected_indices"]).split(";") if x.strip()]
    n_frames = int(sal_row["source_frames"])

    fig = plt.figure(figsize=(7.2, 4.75), constrained_layout=False)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.18, 0.92], width_ratios=[1.05, 1.15], hspace=0.34, wspace=0.32)
    ax_design = fig.add_subplot(gs[0, :])
    ax_data = fig.add_subplot(gs[1, 0])
    ax_frames = fig.add_subplot(gs[1, 1])

    draw_geometry_panel(ax_design)

    panel_heading(ax_data, "b", "Dataset scale")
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

    panel_heading(ax_frames, "c", "Hard-alarm frame evidence")
    ax_frames.set_xlim(0, n_frames - 1)
    ax_frames.set_ylim(-0.65, 1.65)
    ax_frames.hlines([0, 1], 0, n_frames - 1, color=COL["grid"], lw=1.2)
    ax_frames.scatter(fixed_sel, np.zeros(len(fixed_sel)), marker="|", s=200, color=COL["gray"], linewidth=1.8, label="fixed progress")
    ax_frames.scatter(sal_sel, np.ones(len(sal_sel)), marker="|", s=200, color=COL["teal"], linewidth=2.0, label="saliency-guided")
    ax_frames.set_yticks([0, 1])
    ax_frames.set_yticklabels(["fixed progress", "saliency-guided"])
    ax_frames.set_xlabel("frame index within hard-alarm event")
    clean(ax_frames, grid="x")
    source_csv(dataset, "fig_acml01b_dataset_scale_source.csv")
    source_csv(p0_idx, "fig_acml01c_hard_alarm_frame_source.csv")
    source_csv(summary, "fig_acml01_summary_source.csv")
    paths = save_figure(fig, "fig_acml01_system_geometry_v8")
    return {"stem": "fig_acml01_system_geometry_v8", "paths": paths}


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
    gs = fig.add_gridspec(2, 3, height_ratios=[1.12, 1.0], width_ratios=[1.05, 0.95, 1.10], hspace=0.52, wspace=0.46)
    ax_hm = fig.add_subplot(gs[0, :])
    ax_p0 = fig.add_subplot(gs[1, 0])
    ax_count = fig.add_subplot(gs[1, 1])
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

    panel(ax_count, "c")
    recovered = summary["alarm_detected"].map(ratio_num)
    yy_count = np.arange(len(summary))
    ax_count.barh(
        yy_count,
        recovered,
        color=[VARIANT_COLORS[v] for v in summary["variant"]],
        edgecolor="white",
        linewidth=0.7,
    )
    for yi, value in zip(yy_count, recovered):
        ax_count.text(value - 0.20, yi, f"{int(value)}/13", va="center", ha="right", fontsize=5.6, color="white" if value >= 11 else COL["ink"])
    ax_count.set_yticks(yy_count)
    ax_count.set_yticklabels([SHORT_LABELS[v] for v in summary["variant"]])
    ax_count.invert_yaxis()
    ax_count.set_xlim(0, 13.8)
    ax_count.set_xlabel("held-out alarms recovered")
    ax_count.set_title("LOAO recovery count", loc="left", pad=4)
    clean(ax_count, grid="x")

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
    ax_full.set_yticklabels([])
    for yi, (variant, value) in enumerate(zip(sorted_r["variant"], pct(sorted_r["safe_false_alarm_rate"]))):
        label = VISIBLE_LABELS[variant]
        if value >= 14:
            ax_full.text(value - 0.9, yi, label, ha="right", va="center", fontsize=5.7, color="white")
        else:
            ax_full.text(value + 0.8, yi, label, ha="left", va="center", fontsize=5.7, color=COL["ink"])
    ax_full.invert_yaxis()
    ax_full.set_xlabel("safe false alarms (%)")
    ax_full.set_title("Cost of full recall", loc="left", pad=4)
    ax_full.set_xlim(0, max(55, pct(sorted_r["safe_false_alarm_rate"]).max() + 2))
    clean(ax_full, grid="x")
    ax_full.legend(loc="upper right", borderpad=0.2, handlelength=1.0)

    source_csv(detail, "fig_acml02a_loao_matrix_source.csv")
    source_csv(p0_scores, "fig_acml02b_hard_alarm_score_source.csv")
    source_csv(summary.assign(recovered_alarms=summary["alarm_detected"].map(ratio_num)), "fig_acml02c_loao_recovery_count_source.csv")
    source_csv(recall1, "fig_acml02d_full_recall_source.csv")
    paths = save_figure(fig, "fig_acml02_main_evidence_v8")
    return {"stem": "fig_acml02_main_evidence_v8", "paths": paths}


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
    stress = recall1[recall1["range_noise_std"].eq(0)].copy()
    beam_levels = sorted(stress["beam_dropout_rate"].unique())
    frame_levels = sorted(stress["frame_dropout_rate"].unique())
    recall_grid = np.full((len(beam_levels), len(frame_levels)), np.nan)
    far_grid = np.full_like(recall_grid, np.nan, dtype=float)
    for i, beam in enumerate(beam_levels):
        for j, frame in enumerate(frame_levels):
            row = stress[stress["beam_dropout_rate"].eq(beam) & stress["frame_dropout_rate"].eq(frame)]
            if row.empty:
                continue
            recall_grid[i, j] = pct(float(row.iloc[0]["alarm_recall_mean"]))
            far_grid[i, j] = pct(float(row.iloc[0]["safe_false_alarm_rate_mean"]))
    recall_cmap = LinearSegmentedColormap.from_list("recall_cmap", ["#e9b8b4", "#ead7aa", "#c7d8eb", COL["blue"]])
    im = ax_rob.imshow(recall_grid, vmin=40, vmax=100, cmap=recall_cmap, aspect="auto", interpolation="nearest")
    ax_rob.set_xticks(np.arange(len(frame_levels)))
    ax_rob.set_xticklabels([f"{int(v * 100)}%" for v in frame_levels])
    ax_rob.set_yticks(np.arange(len(beam_levels)))
    ax_rob.set_yticklabels([f"{int(v * 100)}%" for v in beam_levels])
    ax_rob.set_xlabel("frame dropout")
    ax_rob.set_ylabel("beam dropout")
    ax_rob.set_title("Dropout stress map", loc="left", pad=4)
    ax_rob.set_xticks(np.arange(-0.5, len(frame_levels), 1), minor=True)
    ax_rob.set_yticks(np.arange(-0.5, len(beam_levels), 1), minor=True)
    ax_rob.grid(which="minor", color="white", linewidth=0.8)
    ax_rob.tick_params(which="minor", bottom=False, left=False)
    for i in range(len(beam_levels)):
        for j in range(len(frame_levels)):
            if np.isfinite(recall_grid[i, j]):
                ax_rob.text(
                    j,
                    i,
                    f"R {recall_grid[i, j]:.0f}\nF {far_grid[i, j]:.1f}",
                    ha="center",
                    va="center",
                    fontsize=5.3,
                    color="white" if recall_grid[i, j] < 72 or far_grid[i, j] > 70 else COL["ink"],
                    linespacing=0.85,
                )
    cbar = fig.colorbar(im, ax=ax_rob, fraction=0.046, pad=0.03)
    cbar.set_label("alarm recall (%)", fontsize=6.0, labelpad=2)
    cbar.ax.tick_params(labelsize=5.6, length=2, pad=1)
    stress_rows = [stress.assign(alarm_recall_pct=pct(stress["alarm_recall_mean"]), safe_false_alarm_pct=pct(stress["safe_false_alarm_rate_mean"]))]

    source_csv(summary, "fig_acml03ab_representation_ablation_source.csv")
    source_csv(sem.drop(columns="_rank"), "fig_acml03c_semantic_control_source.csv")
    if stress_rows:
        source_csv(pd.concat(stress_rows, ignore_index=True), "fig_acml03d_dropout_stress_map_source.csv")
    source_csv(few, "fig_acml03_fewshot_source_available.csv")
    paths = save_figure(fig, "fig_acml03_ablation_controls_v8")
    return {"stem": "fig_acml03_ablation_controls_v8", "paths": paths}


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
    layered = policy[policy["policy"].eq("layered_recall1_notify_k5_stop")].iloc[0]
    single_points = policy[policy["policy"].isin(["single_default05", "single_k5_false_stop"])].copy()
    single_points["x_rate"] = single_points["false_stop_rate"].map(pct)
    single_points["y_recall"] = single_points["stop_recall"].map(pct)
    single_markers = {
        "single_default05": ("Default", COL["gray"], "o", (0.0, 0.0), (0.10, 0.7), "left", "center"),
        "single_k5_false_stop": ("Strict stop", COL["rose_l"], "^", (-0.12, 0.20), (-0.15, 1.10), "right", "bottom"),
    }
    for _, row in single_points.iterrows():
        label, color, marker, point_offset, label_offset, ha, va = single_markers[row["policy"]]
        x_val = float(row["x_rate"])
        y_val = float(row["y_recall"])
        x_draw = x_val + point_offset[0]
        y_draw = y_val + point_offset[1]
        if point_offset != (0.0, 0.0):
            ax_curve.plot([x_val, x_draw], [y_val, y_draw], color=COL["grid"], lw=0.65, zorder=2)
        ax_curve.scatter([x_draw], [y_draw], s=34, color=color, marker=marker, edgecolor=COL["ink"], linewidth=0.55, zorder=3)
        ax_curve.text(x_draw + label_offset[0], y_draw + label_offset[1], label, fontsize=5.6, ha=ha, va=va, color=COL["ink"])
    ax_curve.scatter(
        [pct(layered["false_notification_rate"])],
        [pct(layered["notification_recall"])],
        color=COL["blue"],
        edgecolor=COL["ink"],
        s=38,
        label="notify point",
        zorder=4,
    )
    ax_curve.text(pct(layered["false_notification_rate"]) + 0.10, pct(layered["notification_recall"]) + 0.9, "high-recall /\nlayered notify", fontsize=5.8, ha="left", va="bottom", color=COL["blue"], linespacing=0.9)
    stop_x = pct(layered["false_stop_rate"])
    stop_y = pct(layered["stop_recall"])
    stop_draw_x = stop_x + 0.12
    stop_draw_y = stop_y - 0.20
    ax_curve.plot([stop_x, stop_draw_x], [stop_y, stop_draw_y], color=COL["grid"], lw=0.65, zorder=2)
    ax_curve.scatter(
        [stop_draw_x],
        [stop_draw_y],
        color=COL["rose"],
        edgecolor=COL["ink"],
        s=38,
        label="stop point",
        zorder=4,
    )
    ax_curve.text(stop_draw_x + 0.18, stop_draw_y - 1.05, "layered stop", fontsize=5.8, ha="left", va="top", color=COL["rose"])
    ax_curve.set_title("Policy operating points", loc="left", pad=4)
    ax_curve.set_xlabel("safe false alarms (%)")
    ax_curve.set_ylabel("alarm recall (%)")
    ax_curve.set_xlim(0, 4.4)
    ax_curve.set_ylim(81, 102.5)
    clean(ax_curve, grid="both")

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

    op_source = pd.concat(
        [
            single_points.assign(point_type="single threshold"),
            pd.DataFrame(
                [
                    {
                        "policy": "layered_recall1_notify_k5_stop",
                        "point_type": "layered notify",
                        "x_rate": pct(layered["false_notification_rate"]),
                        "y_recall": pct(layered["notification_recall"]),
                    },
                    {
                        "policy": "layered_recall1_notify_k5_stop",
                        "point_type": "layered stop",
                        "x_rate": pct(layered["false_stop_rate"]),
                        "y_recall": pct(layered["stop_recall"]),
                    },
                ]
            ),
        ],
        ignore_index=True,
        sort=False,
    )
    source_csv(op_source, "fig_acml04a_policy_operating_points_source.csv")
    source_csv(pol, "fig_acml04b_policy_cost_source.csv")
    source_csv(rank, "fig_acml04c_hard_negative_source.csv")
    source_csv(dep, "fig_acml04d_deployment_source.csv")
    paths = save_figure(fig, "fig_acml04_policy_deployment_v8")
    return {"stem": "fig_acml04_policy_deployment_v8", "paths": paths}


def make_figS1_semantic_support() -> dict[str, object]:
    tasks = read_jsonl_rows(ROOT / "labels" / "gold_label_tasks_human_confirmed.jsonl")
    event_id = "alarm:portatl_alarm_0001"
    event_tasks = sorted([t for t in tasks if str(t.get("event_id")) == event_id], key=lambda t: int(t["keyframe_idx"]))
    if len(event_tasks) < 2:
        raise RuntimeError("Not enough semantic keyframes for supplemental figure.")
    gold = read_table("table_semantic_gold_metrics.csv")
    beam = read_table("table_semantic_beam_head_metrics.csv")
    boundary = read_table("table_semantic_gold_boundary.csv")

    fig = plt.figure(figsize=(7.2, 4.85), constrained_layout=False)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], width_ratios=[1.28, 1.0], hspace=0.48, wspace=0.36)
    ax_profile = fig.add_subplot(gs[0, :])
    ax_stack = fig.add_subplot(gs[1, 0], projection="3d")
    ax_metrics = fig.add_subplot(gs[1, 1])

    panel(ax_profile, "a", x=-0.035, y=1.05)
    profile_source = plot_semantic_profile(ax_profile, event_tasks[0])

    panel(ax_stack, "b", x=-0.10, y=1.02)
    stack_source = plot_semantic_stack(ax_stack, event_tasks[:5])

    panel(ax_metrics, "c", x=-0.12, y=1.05)
    metric_labels = ["container", "chassis", "ground", "gap", "unknown"]
    gold_m = gold[gold["label"].isin(metric_labels)].set_index("label")
    beam_m = beam[beam["label"].isin(metric_labels)].set_index("label")
    yy = np.arange(len(metric_labels))
    ax_metrics.barh(yy - 0.16, gold_m.loc[metric_labels, "iou"] * 100, height=0.30, color=COL["teal_l"], label="gold span IoU")
    ax_metrics.barh(yy + 0.16, beam_m.loc[metric_labels, "f1"] * 100, height=0.30, color=COL["blue_l"], label="beam-head F1")
    ax_metrics.set_yticks(yy)
    ax_metrics.set_yticklabels(metric_labels)
    ax_metrics.invert_yaxis()
    ax_metrics.set_xlim(0, 105)
    ax_metrics.set_xlabel("score (%)")
    ax_metrics.set_title("Semantic evidence quality", loc="left", pad=4)
    clean(ax_metrics, grid="x")
    ax_metrics.legend(loc="lower right", bbox_to_anchor=(1.0, 1.03), borderaxespad=0.0, borderpad=0.2, handlelength=1.0)
    source_csv(profile_source, "fig_acmlS01a_semantic_profile_source.csv")
    source_csv(stack_source, "fig_acmlS01b_keyframe_stack_source.csv")
    source_csv(gold, "fig_acmlS01c_gold_semantic_metrics_source.csv")
    source_csv(beam, "fig_acmlS01c_beam_head_metrics_source.csv")
    source_csv(boundary, "fig_acmlS01c_boundary_quality_source.csv")
    paths = save_figure(fig, "fig_acmlS01_semantic_support_v8")
    return {"stem": "fig_acmlS01_semantic_support_v8", "paths": paths}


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
    path = TABLE_OUT_DIR / "table_acml_v8_representation_evidence.tex"
    write_latex_table(
        rep_table,
        ["Representation", "Alarm recall", "False safe", "Hard alarm"],
        ["Representation", "Alarm recall", "False safe", "Hard alarm"],
        "Representation evidence with manuscript-level labels.",
        "tab:acml-v8-representation",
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
    path = TABLE_OUT_DIR / "table_acml_v8_policy_evidence.tex"
    write_latex_table(
        pol_table,
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop"],
        ["Policy", "Notify recall", "False notify", "Stop recall", "False stop"],
        "Risk-controlled policy evidence.",
        "tab:acml-v8-policy",
        path,
    )
    paths.append(path)

    manifest = pd.DataFrame({"table": [p.name for p in paths], "path": [str(p.relative_to(ROOT)) for p in paths]})
    manifest_path = TABLE_OUT_DIR / "acml_reviewer_v8_table_manifest.csv"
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
    path = OUT_DIR / "acml_reviewer_v8_figure_manifest.csv"
    out.to_csv(path, index=False)
    return path


def write_latex_snippet(figures: list[dict[str, object]], tables: list[Path]) -> Path:
    captions = {
        "fig_acml01_system_geometry_v8": ("fig:acml-system-geometry", "System geometry, data scale, and hard-alarm frame evidence."),
        "fig_acml02_main_evidence_v8": ("fig:acml-main-evidence", "LOAO recovery evidence for saliency-guided event representation."),
        "fig_acml03_ablation_controls_v8": ("fig:acml-ablation-controls", "Representation ablations, semantic controls, and dropout stress map."),
        "fig_acml04_policy_deployment_v8": ("fig:acml-policy-deployment", "Risk-controlled operating points, hard-negative review, and runtime reporting."),
        "fig_acmlS01_semantic_support_v8": ("fig:acml-semantic-support", "Supporting semantic beam profile and keyframe stack."),
    }
    lines = ["% Auto-generated by scripts/134_make_acml_reviewer_figures_v8.py", ""]
    for fig in figures:
        stem = str(fig["stem"])
        label, caption = captions[stem]
        lines.extend(
            [
                r"\begin{figure}[t]",
                r"\centering",
                rf"\includegraphics[width=\linewidth]{{paper/figures/acml_reviewer_v8/{stem}.pdf}}",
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
    path = LATEX_OUT_DIR / "acml_v8_figures_tables_snippets.tex"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_report(figures: list[dict[str, object]], tables: list[Path], manifest: Path, snippet: Path) -> None:
    lines = [
        "# ACML reviewer-oriented figure contract v8",
        "",
        "Date: 2026-06-30",
        "",
        "Core conclusion: saliency-guided event representation provides the main LOAO recovery evidence; system geometry, ablation controls, stress maps, policy operating points, and semantic support figures define the scope of the claim.",
        "",
        "Design changes from v7:",
        "- replaced the abstract Fig. 1 workflow boxes with a physical single-line LiDAR geometry schematic;",
        "- replaced the crowded Fig. 2 scatter/direct-label panel with a LOAO recovery-count panel;",
        "- replaced the Fig. 3 stress curve with a dropout stress map;",
        "- replaced the Fig. 4 operating curve with discrete policy operating points;",
        "- added a supporting semantic beam-profile/keyframe-stack figure from local human-confirmed labels;",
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
        make_figS1_semantic_support(),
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
