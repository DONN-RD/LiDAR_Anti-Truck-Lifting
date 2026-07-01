"""Prepare Label Studio tasks for ATL beam/span semantic annotation."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


LABELS = ["container", "chassis", "wheel", "ground", "gap", "noise", "unknown"]
COLORS = {
    "container": "#1f77b4",
    "chassis": "#ff7f0e",
    "wheel": "#9467bd",
    "ground": "#2ca02c",
    "gap": "#d62728",
    "noise": "#7f7f7f",
    "unknown": "#8c564b",
}
MAX_RANGE_M = 61.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare Label Studio semantic annotation tasks.")
    parser.add_argument("--config", default="configs/paths.yaml", help="Path to paths.yaml.")
    parser.add_argument("--gold", default="labels/gold_label_tasks.jsonl", help="Gold task JSONL.")
    parser.add_argument("--pseudo", default="labels/pseudo_labels.jsonl", help="Pseudo label JSONL.")
    parser.add_argument("--prelabels", default=None, help="Optional model prelabel JSONL from script 90.")
    parser.add_argument("--out-dir", default="labels/label_studio_semantic", help="Output directory.")
    parser.add_argument("--limit-tasks", type=int, default=None, help="Optional task limit.")
    parser.add_argument("--skip-images", action="store_true", help="Skip PNG rendering.")
    return parser.parse_args()


def load_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key.strip()] = value
    return data


def read_jsonl(path: Path, limit: Optional[int] = None) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
                if limit is not None and len(rows) >= limit:
                    break
    return rows


def safe_name(task_id: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", task_id)
    return value[:180]


def task_key(task: Dict[str, object]) -> Tuple[str, int, int]:
    return (str(task["event_id"]), int(task["source_frame_idx"]), int(task["keyframe_idx"]))


def pseudo_key(row: Dict[str, object]) -> Tuple[str, int, int]:
    return (str(row["event_id"]), int(row["source_frame_idx"]), int(row["keyframe_idx"]))


def load_pseudo_for_tasks(pseudo_path: Path, keys: set[Tuple[str, int, int]]) -> Dict[Tuple[str, int, int], List[Dict[str, object]]]:
    grouped: Dict[Tuple[str, int, int], List[Dict[str, object]]] = defaultdict(list)
    with pseudo_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            key = pseudo_key(row)
            if key in keys:
                grouped[key].append(row)
    for rows in grouped.values():
        rows.sort(key=lambda item: int(item["beam_idx"]))
    return grouped


def load_prelabels(path: Optional[str]) -> Dict[str, Dict[str, object]]:
    if not path:
        return {}
    prelabel_path = Path(path)
    if not prelabel_path.exists():
        return {}
    out: Dict[str, Dict[str, object]] = {}
    with prelabel_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            task_id = str(row.get("task_id", ""))
            if task_id:
                out[task_id] = row
    return out


def load_ranges(task: Dict[str, object]) -> np.ndarray:
    tensor_path = Path(str(task["keyframe_tensor_path"]))
    keyframe_idx = int(task["keyframe_idx"])
    with np.load(tensor_path, allow_pickle=True) as data:
        x = np.asarray(data["x"], dtype=np.float32)
    return x[keyframe_idx] * MAX_RANGE_M


def pseudo_spans(rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    spans: List[Dict[str, object]] = []
    if not rows:
        return spans
    start = int(rows[0]["beam_idx"])
    end = start
    label = str(rows[0]["pseudo_label"])
    confs = [float(rows[0]["confidence"])]
    for row in rows[1:]:
        beam_idx = int(row["beam_idx"])
        row_label = str(row["pseudo_label"])
        if beam_idx == end + 1 and row_label == label:
            end = beam_idx
            confs.append(float(row["confidence"]))
        else:
            spans.append(
                {
                    "start_beam_idx": start,
                    "end_beam_idx": end,
                    "label": label,
                    "mean_confidence": round(sum(confs) / len(confs), 4),
                    "source": "weak_profile_rule_v1",
                }
            )
            start = beam_idx
            end = beam_idx
            label = row_label
            confs = [float(row["confidence"])]
    spans.append(
        {
            "start_beam_idx": start,
            "end_beam_idx": end,
            "label": label,
            "mean_confidence": round(sum(confs) / len(confs), 4),
            "source": "weak_profile_rule_v1",
        }
    )
    return spans


def write_profile_csv(path: Path, ranges: np.ndarray, pseudo_rows: List[Dict[str, object]]) -> None:
    labels = {int(row["beam_idx"]): str(row["pseudo_label"]) for row in pseudo_rows}
    confs = {int(row["beam_idx"]): float(row["confidence"]) for row in pseudo_rows}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["beam_idx", "range_m", "pseudo_label", "confidence"])
        writer.writeheader()
        for idx, value in enumerate(ranges):
            writer.writerow(
                {
                    "beam_idx": idx,
                    "range_m": f"{float(value):.6f}",
                    "pseudo_label": labels.get(idx, "unknown"),
                    "confidence": f"{confs.get(idx, 0.0):.6f}",
                }
            )


def render_profile(path: Path, task: Dict[str, object], ranges: np.ndarray, pseudo_rows: List[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(12, 4), dpi=140)
    beams = np.arange(len(ranges))
    if pseudo_rows:
        labels = [str(row["pseudo_label"]) for row in pseudo_rows]
        colors = [COLORS.get(label, "#222222") for label in labels]
        ax.scatter(beams, ranges, c=colors, s=4, linewidths=0, alpha=0.95)
    else:
        ax.plot(beams, ranges, color="#1f77b4", linewidth=0.8)
    ax.set_title(
        f"{task['task_id']} | class={task['class_label']} | frame={task['source_frame_idx']}",
        fontsize=9,
    )
    ax.set_xlabel("beam_idx")
    ax.set_ylabel("range_m")
    ax.set_xlim(0, len(ranges) - 1)
    finite = ranges[np.isfinite(ranges)]
    if finite.size:
        upper = min(MAX_RANGE_M, max(6.0, float(np.percentile(finite, 99)) + 0.5))
        ax.set_ylim(0.0, upper)
    ax.grid(True, linewidth=0.25, alpha=0.4)
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=COLORS[label], markersize=5, label=label)
        for label in LABELS
    ]
    ax.legend(handles=handles, ncol=7, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def label_config() -> str:
    labels_xml = "\n".join(
        f'    <Label value="{label}" background="{COLORS[label]}"/>' for label in LABELS
    )
    choices_xml = "\n".join(
        [
            '    <Choice value="usable"/>',
            '    <Choice value="ambiguous"/>',
            '    <Choice value="bad_profile"/>',
            '    <Choice value="needs_second_review"/>',
        ]
    )
    return f"""<View>
  <Header value="ATL beam/span semantic annotation"/>
  <Text name="meta" value="$meta"/>
  <Text name="pseudo_spans" value="$pseudo_spans_text"/>
  <Text name="model_prelabels" value="$model_prelabels_text"/>
  <TimeSeries name="beam_profile" value="$profile_csv" valueType="url" timeColumn="beam_idx">
    <Channel column="range_m" units="m"/>
  </TimeSeries>
  <TimeSeriesLabels name="semantic_spans" toName="beam_profile">
{labels_xml}
  </TimeSeriesLabels>
  <Image name="profile_image" value="$image" zoom="true" zoomControl="true"/>
  <Choices name="quality_flags" toName="meta" choice="multiple" showInline="true">
{choices_xml}
  </Choices>
  <TextArea name="gold_labels_json" toName="meta" rows="8" editable="true"
            placeholder='Optional JSON: [{{"start_beam_idx": 10, "end_beam_idx": 120, "label": "container"}}]'/>
</View>
"""


def build_task(
    task: Dict[str, object],
    out_root: Path,
    labels_root: Path,
    pseudo_rows: List[Dict[str, object]],
    prelabel_row: Optional[Dict[str, object]],
    skip_images: bool,
) -> Dict[str, object]:
    name = safe_name(str(task["task_id"]))
    ranges = load_ranges(task)
    profile_csv = out_root / "profiles" / f"{name}.csv"
    image_path = out_root / "images" / f"{name}.png"
    write_profile_csv(profile_csv, ranges, pseudo_rows)
    if not skip_images:
        render_profile(image_path, task, ranges, pseudo_rows)
    spans = pseudo_spans(pseudo_rows)
    prelabel_spans = []
    prelabel_model = "none"
    prelabel_status = "not_available"
    if prelabel_row:
        value = prelabel_row.get("prelabels", [])
        if isinstance(value, list):
            prelabel_spans = value
        prelabel_model = str(prelabel_row.get("model", "unknown"))
        prelabel_status = str(prelabel_row.get("status", "unknown"))
    rel_profile = profile_csv.relative_to(labels_root).as_posix()
    rel_image = image_path.relative_to(labels_root).as_posix()
    meta = (
        f"task_id={task['task_id']} | event_id={task['event_id']} | "
        f"class={task['class_label']} | keyframe_idx={task['keyframe_idx']} | "
        f"source_frame_idx={task['source_frame_idx']} | selection={task['selection_mode']}"
    )
    return {
        "data": {
            "task_id": task["task_id"],
            "event_id": task["event_id"],
            "class_label": task["class_label"],
            "label_id": task["label_id"],
            "keyframe_idx": task["keyframe_idx"],
            "source_frame_idx": task["source_frame_idx"],
            "selection_mode": task["selection_mode"],
            "target_value": task["target_value"],
            "beam_count": task["beam_count"],
            "meta": meta,
            "profile_csv": f"/data/local-files/?d={rel_profile}",
            "image": f"/data/local-files/?d={rel_image}",
            "absolute_profile_csv": str(profile_csv),
            "absolute_image": str(image_path),
            "pseudo_spans_json": json.dumps(spans, ensure_ascii=False),
            "pseudo_spans_text": "Pseudo spans are weak suggestions only: "
            + json.dumps(spans[:30], ensure_ascii=False),
            "model_prelabels_json": json.dumps(prelabel_spans, ensure_ascii=False),
            "model_prelabels_text": f"Model prelabels ({prelabel_model}, {prelabel_status}) for review only: "
            + json.dumps(prelabel_spans[:30], ensure_ascii=False),
        }
    }


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def build_report(out_root: Path, labels_root: Path, task_count: int, smoke: bool) -> str:
    return "\n".join(
        [
            "# Label Studio Semantic Task Package",
            "",
            f"- Output directory: `{out_root}`",
            f"- Task count: {task_count}",
            f"- Mode: {'smoke' if smoke else 'full'}",
            "",
            "## Files",
            "",
            f"- Import tasks: `{out_root / 'label_studio_tasks.json'}`",
            f"- Label config: `{out_root / 'label_config.xml'}`",
            f"- Profiles: `{out_root / 'profiles'}`",
            f"- Images: `{out_root / 'images'}`",
            "",
            "## Start Label Studio",
            "",
            "Use the generated ASCII script:",
            "",
            "`cmd /c scripts\\run_label_studio_semantic.cmd`",
            "",
            "Then create a project, paste label_config.xml, and import label_studio_tasks.json.",
            "",
            "## Important Boundary",
            "",
            "- Pseudo spans are weak suggestions only.",
            "- Gold labels are created only after human review in Label Studio.",
            "- Event-level alarm/safe labels already exist and are not part of this semantic annotation task.",
            f"- Local file serving root should be `{labels_root}`.",
            "",
        ]
    )


def main() -> int:
    args = parse_args()
    paths = load_simple_yaml(Path(args.config))
    labels_root = Path(paths["labels_dir"]).resolve()
    reports_dir = Path(paths["reports_dir"]).resolve()
    out_root = Path(args.out_dir).resolve()
    tasks = read_jsonl(Path(args.gold), args.limit_tasks)
    keys = {task_key(task) for task in tasks}
    pseudo_grouped = load_pseudo_for_tasks(Path(args.pseudo), keys)
    prelabels = load_prelabels(args.prelabels)

    ls_tasks = [
        build_task(
            task,
            out_root,
            labels_root,
            pseudo_grouped.get(task_key(task), []),
            prelabels.get(str(task.get("task_id", ""))),
            args.skip_images,
        )
        for task in tasks
    ]
    write_json(out_root / "label_studio_tasks.json", ls_tasks)
    (out_root / "label_config.xml").write_text(label_config(), encoding="utf-8")
    report = build_report(out_root, labels_root, len(ls_tasks), args.limit_tasks is not None)
    (out_root / "README.md").write_text(report, encoding="utf-8")
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "label_studio_semantic_prep.md").write_text(report, encoding="utf-8")

    print(f"Wrote {out_root / 'label_studio_tasks.json'}")
    print(f"Wrote {out_root / 'label_config.xml'}")
    print(f"Wrote {reports_dir / 'label_studio_semantic_prep.md'}")
    print(f"Tasks: {len(ls_tasks)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
